"""Core RAG pipeline orchestrating document ingestion, retrieval, and generation."""

from pathlib import Path
from typing import Literal

from config.settings import Settings, get_settings
from core.exceptions import (
    DocumentAssistantError,
    DocumentProcessingError,
    FileTooLargeError,
    ScannedPDFNeedsOCRError,
    UnsupportedFileError,
)
from core.models import (
    DocumentRecord,
    FileType,
    ProcessingStatus,
    RAGResponse,
    RetrievedChunk,
)
from embeddings.gemini_embeddings import GeminiEmbeddingService
from generation.gemini_generator import GeminiAnswerGenerator
from loaders.factory import load_document
from processing.chunker import DocumentChunker
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.keyword_retriever import BM25KeywordRetriever
from retrieval.reranker import RelevanceReranker
from retrieval.semantic_retriever import SemanticRetriever
from utils.hashing import build_doc_id, compute_bytes_sha256
from utils.logger import get_logger, redact_secrets
from utils.text_utils import detect_language
from utils.validators import validate_uploaded_file
from vectorstore.chroma_store import ChromaVectorStore
from vectorstore.registry import DocumentRegistry

logger = get_logger(__name__)

_NO_DOCUMENTS_MESSAGES: dict[Literal["ar", "en"], str] = {
    "ar": "لا توجد مستندات مفهرسة حاليًا. يرجى رفع مستند واحد على الأقل للبدء في طرح الأسئلة.",
    "en": "There are currently no indexed documents. Please upload at least one document to start asking questions.",
}


class RAGPipeline:
    """High-level facade connecting loaders, chunking, embeddings, ChromaDB, and Gemini."""

    def __init__(
        self,
        settings: Settings | None = None,
        embedding_service: GeminiEmbeddingService | None = None,
        vector_store: ChromaVectorStore | None = None,
        registry: DocumentRegistry | None = None,
        generator: GeminiAnswerGenerator | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.settings.ensure_directories()

        self.registry = registry or DocumentRegistry(self.settings.registry_path)
        self._embedding_service = embedding_service
        self._vector_store = vector_store
        self._readonly_store: ChromaVectorStore | None = vector_store
        self._generator = generator

    def _get_readonly_store(self) -> ChromaVectorStore:
        if self._vector_store is not None:
            return self._vector_store
        if self._readonly_store is None:
            self._readonly_store = ChromaVectorStore(
                persist_dir=self.settings.chroma_persist_dir,
                collection_name=self.settings.chroma_collection_name,
                embedding_function=None,
            )
        return self._readonly_store

    def _get_embeddings(self) -> GeminiEmbeddingService:
        if self._embedding_service is None:
            api_key = self.settings.get_api_key()
            self._embedding_service = GeminiEmbeddingService(
                api_key=api_key,
                model=self.settings.gemini_embedding_model,
            )
        return self._embedding_service

    def _get_vector_store(self) -> ChromaVectorStore:
        if self._vector_store is None:
            self._vector_store = ChromaVectorStore(
                persist_dir=self.settings.chroma_persist_dir,
                collection_name=self.settings.chroma_collection_name,
                embedding_function=self._get_embeddings(),
            )
        return self._vector_store

    def _get_generator(self) -> GeminiAnswerGenerator:
        if self._generator is None:
            api_key = self.settings.get_api_key()
            self._generator = GeminiAnswerGenerator(
                api_key=api_key,
                model=self.settings.gemini_chat_model,
                temperature=self.settings.gemini_temperature,
            )
        return self._generator

    def list_documents(self) -> list[DocumentRecord]:
        """Return all tracked documents and their processing statuses."""
        return self.registry.list_records()

    def count_indexed_chunks(self) -> int:
        """Return total vectors currently stored in ChromaDB."""
        return self._get_readonly_store().count_chunks()

    def ingest_file(
        self,
        filename: str,
        content: bytes,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        force_reprocess: bool = False,
    ) -> tuple[DocumentRecord, bool]:
        """Process and index a document. Returns (record, was_duplicate_skipped)."""
        safe_name = Path(filename).name
        target_chunk_size = chunk_size or self.settings.chunk_size
        target_overlap = (
            chunk_overlap if chunk_overlap is not None else self.settings.chunk_overlap
        )
        if target_overlap >= target_chunk_size:
            raise ValueError("chunk_overlap must be strictly less than chunk_size.")

        # Validate extension, size, and signature before tracking
        file_type: FileType = validate_uploaded_file(
            safe_name, content, max_size_mb=self.settings.max_file_size_mb
        )

        file_hash = compute_bytes_sha256(content)
        doc_id = build_doc_id(file_hash)
        stored_path = self._stored_upload_path(doc_id, file_type)
        stored_path.parent.mkdir(parents=True, exist_ok=True)
        stored_path.write_bytes(content)

        existing = self.registry.get_by_hash(file_hash)
        if (
            existing is not None
            and existing.status == ProcessingStatus.SUCCESS
            and not force_reprocess
            and existing.chunk_size == target_chunk_size
            and existing.chunk_overlap == target_overlap
        ):
            # Verify chunks actually exist in ChromaDB before skipping
            if doc_id in self._get_vector_store().list_doc_ids():
                return existing, True

        if force_reprocess and existing is not None:
            self._get_vector_store().delete_document(existing.doc_id)

        try:
            loaded_doc = load_document(
                safe_name, content, max_size_mb=self.settings.max_file_size_mb
            )
            chunker = DocumentChunker(
                chunk_size=target_chunk_size,
                chunk_overlap=target_overlap,
            )
            chunks = chunker.chunk_document(loaded_doc, doc_id=doc_id)

            store = self._get_vector_store()
            # Ensure clean re-index if partial data existed
            store.delete_document(doc_id)
            indexed_count = store.add_chunks(chunks)

            record = DocumentRecord(
                doc_id=doc_id,
                filename=safe_name,
                file_type=file_type,
                file_hash=file_hash,
                file_size_bytes=len(content),
                status=ProcessingStatus.SUCCESS,
                chunk_count=indexed_count,
                page_count=loaded_doc.total_pages,
                chunk_size=target_chunk_size,
                chunk_overlap=target_overlap,
            )
            self.registry.upsert(record)
            return record, False

        except ScannedPDFNeedsOCRError as exc:
            record = DocumentRecord(
                doc_id=doc_id,
                filename=safe_name,
                file_type=file_type,
                file_hash=file_hash,
                file_size_bytes=len(content),
                status=ProcessingStatus.NEEDS_OCR,
                chunk_count=0,
                page_count=exc.details.get("total_pages"),
                error_code=exc.error_code,
                error_message=redact_secrets(str(exc)),
                chunk_size=target_chunk_size,
                chunk_overlap=target_overlap,
            )
            self.registry.upsert(record)
            raise

        except (UnsupportedFileError, FileTooLargeError):
            raise

        except DocumentAssistantError as exc:
            record = DocumentRecord(
                doc_id=doc_id,
                filename=safe_name,
                file_type=file_type,
                file_hash=file_hash,
                file_size_bytes=len(content),
                status=ProcessingStatus.FAILED,
                chunk_count=0,
                error_code=exc.error_code,
                error_message=redact_secrets(str(exc)),
                chunk_size=target_chunk_size,
                chunk_overlap=target_overlap,
            )
            self.registry.upsert(record)
            raise

        except Exception as exc:
            safe_err = redact_secrets(str(exc))
            record = DocumentRecord(
                doc_id=doc_id,
                filename=safe_name,
                file_type=file_type,
                file_hash=file_hash,
                file_size_bytes=len(content),
                status=ProcessingStatus.FAILED,
                chunk_count=0,
                error_code="processing_error",
                error_message=safe_err,
                chunk_size=target_chunk_size,
                chunk_overlap=target_overlap,
            )
            self.registry.upsert(record)
            raise

    def _stored_upload_path(self, doc_id: str, file_type: FileType) -> Path:
        return self.settings.uploads_dir / f"{doc_id}.{file_type.value}"

    def reprocess_document(
        self,
        doc_id: str,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> DocumentRecord:
        """Reprocess an already uploaded document from its local stored copy."""
        record = self.registry.get_by_doc_id(doc_id)
        if record is None:
            raise DocumentProcessingError(
                f"Document '{doc_id}' was not found in the registry.",
                error_code="processing_error",
            )
        stored_path = self._stored_upload_path(record.doc_id, record.file_type)
        if not stored_path.exists():
            raise DocumentProcessingError(
                f"Source file for '{record.filename}' is not available on disk.",
                error_code="processing_error",
            )
        updated, _ = self.ingest_file(
            filename=record.filename,
            content=stored_path.read_bytes(),
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            force_reprocess=True,
        )
        return updated

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document's vectors from ChromaDB, stored copy, and registry record."""
        record = self.registry.get_by_doc_id(doc_id)
        if record is not None:
            stored_path = self._stored_upload_path(record.doc_id, record.file_type)
            if stored_path.exists():
                stored_path.unlink()
        self._get_readonly_store().delete_document(doc_id)
        return self.registry.delete(doc_id)

    def retrieve(
        self,
        question: str,
        top_k: int | None = None,
        search_mode: Literal["semantic", "keyword", "hybrid"] | None = None,
        enable_reranking: bool | None = None,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve relevant chunks using semantic, keyword, or hybrid search + optional reranking."""
        k = top_k or self.settings.retrieval_top_k
        mode = search_mode or self.settings.search_mode
        use_rerank = (
            enable_reranking
            if enable_reranking is not None
            else self.settings.enable_reranking
        )

        fetch_k = max(k * 2, 10) if use_rerank else k
        store = self._get_vector_store()

        if mode == "keyword":
            chunks = BM25KeywordRetriever(store).retrieve(
                query=question, top_k=fetch_k, doc_ids=doc_ids
            )
        elif mode == "hybrid":
            chunks = HybridRetriever(store).retrieve(
                query=question, top_k=fetch_k, doc_ids=doc_ids
            )
        else:
            chunks = SemanticRetriever(store).retrieve(
                query=question, top_k=fetch_k, doc_ids=doc_ids
            )

        if use_rerank and chunks:
            chunks = RelevanceReranker().rerank(query=question, chunks=chunks, top_k=k)
        return chunks[:k]

    def ask(
        self,
        question: str,
        top_k: int | None = None,
        search_mode: Literal["semantic", "keyword", "hybrid"] | None = None,
        enable_reranking: bool | None = None,
        doc_ids: list[str] | None = None,
    ) -> RAGResponse:
        """Answer a user question grounded in the uploaded documents."""
        lang = detect_language(question, default=self.settings.default_language)
        mode = search_mode or self.settings.search_mode
        use_rerank = (
            enable_reranking
            if enable_reranking is not None
            else self.settings.enable_reranking
        )

        if self.count_indexed_chunks() == 0:
            return RAGResponse(
                answer=_NO_DOCUMENTS_MESSAGES[lang],
                citations=[],
                language=lang,
                has_sufficient_context=False,
                search_mode=mode,
                reranked=False,
                retrieved_chunks=[],
            )

        chunks = self.retrieve(
            question=question,
            top_k=top_k,
            search_mode=mode,
            enable_reranking=use_rerank,
            doc_ids=doc_ids,
        )

        generator = self._get_generator()
        return generator.generate(
            question=question,
            chunks=chunks,
            language=lang,
            search_mode=mode,
            reranked=use_rerank,
        )
