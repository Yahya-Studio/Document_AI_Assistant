"""Persistent ChromaDB vector store isolated from UI and framework layers."""

from pathlib import Path
from typing import Any

import chromadb
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

from core.exceptions import VectorStoreError
from core.models import DocumentChunk, RetrievedChunk
from utils.logger import get_logger

logger = get_logger(__name__)


class ChromaVectorStore:
    """Persistent vector storage and semantic search over ChromaDB."""

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str,
        embedding_function: Embeddings | None = None,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        try:
            self._client = chromadb.PersistentClient(path=str(self.persist_dir))
            self._vectorstore = Chroma(
                client=self._client,
                collection_name=self.collection_name,
                embedding_function=embedding_function,
                collection_metadata={"hnsw:space": "cosine"},
                create_collection_if_not_exists=True,
            )
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to initialize ChromaDB at '{self.persist_dir}': {exc}",
                error_code="vectorstore_error",
            ) from exc

    @staticmethod
    def _serialize_metadata(chunk: DocumentChunk) -> dict[str, str | int | float | bool]:
        meta = chunk.metadata
        return {
            "doc_id": meta.doc_id,
            "chunk_id": meta.chunk_id,
            "filename": meta.filename,
            "file_type": meta.file_type,
            "source": meta.source,
            # Chroma metadata values cannot be None; -1 indicates unavailable page
            "page_number": meta.page_number if meta.page_number is not None else -1,
            "chunk_index": meta.chunk_index,
            "language": meta.language,
        }

    @staticmethod
    def _to_retrieved_chunk(
        text: str, metadata: dict[str, Any], score: float = 0.0
    ) -> RetrievedChunk:
        raw_page = metadata.get("page_number", -1)
        page_number = int(raw_page) if isinstance(raw_page, int) and raw_page > 0 else None
        return RetrievedChunk(
            chunk_id=str(metadata.get("chunk_id", "")),
            doc_id=str(metadata.get("doc_id", "")),
            text=text,
            filename=str(metadata.get("filename", "")),
            file_type=str(metadata.get("file_type", "")),
            page_number=page_number,
            score=score,
            source=str(metadata.get("source", "")),
        )

    def add_chunks(self, chunks: list[DocumentChunk]) -> int:
        """Embed and store document chunks in ChromaDB."""
        if not chunks:
            return 0
        texts = [c.text for c in chunks]
        metadatas = [self._serialize_metadata(c) for c in chunks]
        ids = [c.metadata.chunk_id for c in chunks]
        try:
            self._vectorstore.add_texts(texts=texts, metadatas=metadatas, ids=ids)
            return len(chunks)
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to index chunks in ChromaDB: {exc}",
                error_code="vectorstore_error",
            ) from exc

    def delete_document(self, doc_id: str) -> int:
        """Delete all chunks belonging to doc_id and return number deleted."""
        try:
            existing = self._collection.get(where={"doc_id": doc_id}, include=[])
            ids = existing.get("ids", []) if existing else []
            if ids:
                self._collection.delete(ids=ids)
            return len(ids)
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to delete document '{doc_id}' from ChromaDB: {exc}",
                error_code="vectorstore_error",
            ) from exc

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Perform semantic similarity search and return scored RetrievedChunks."""
        if self.count_chunks() == 0:
            return []
        filter_clause: dict[str, Any] | None = None
        if doc_ids:
            filter_clause = (
                {"doc_id": doc_ids[0]}
                if len(doc_ids) == 1
                else {"doc_id": {"$in": doc_ids}}
            )
        try:
            results = self._vectorstore.similarity_search_with_score(
                query=query,
                k=k,
                filter=filter_clause,
            )
            retrieved: list[RetrievedChunk] = []
            for lc_doc, distance in results:
                # Cosine distance is in [0, 2]; convert to bounded similarity in [0, 1]
                similarity = max(0.0, min(1.0, 1.0 - float(distance)))
                retrieved.append(
                    self._to_retrieved_chunk(
                        lc_doc.page_content,
                        lc_doc.metadata or {},
                        score=similarity,
                    )
                )
            return retrieved
        except Exception as exc:
            raise VectorStoreError(
                f"Semantic search failed: {exc}",
                error_code="vectorstore_error",
            ) from exc

    def get_all_chunks(self, doc_ids: list[str] | None = None) -> list[RetrievedChunk]:
        """Fetch stored chunks (text + metadata) for keyword/hybrid indexing."""
        where_clause: dict[str, Any] | None = None
        if doc_ids:
            where_clause = (
                {"doc_id": doc_ids[0]}
                if len(doc_ids) == 1
                else {"doc_id": {"$in": doc_ids}}
            )
        try:
            raw = self._collection.get(
                where=where_clause,
                include=["documents", "metadatas"],
            )
            docs = raw.get("documents") or []
            metas = raw.get("metadatas") or []
            return [
                self._to_retrieved_chunk(text, meta or {}, score=0.0)
                for text, meta in zip(docs, metas)
            ]
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to read chunks from ChromaDB: {exc}",
                error_code="vectorstore_error",
            ) from exc

    def count_chunks(self) -> int:
        """Return total number of stored chunks in the collection."""
        try:
            return int(self._collection.count())
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to count ChromaDB chunks: {exc}",
                error_code="vectorstore_error",
            ) from exc

    def list_doc_ids(self) -> set[str]:
        """Return distinct document IDs present in ChromaDB."""
        try:
            raw = self._collection.get(include=["metadatas"])
            metas = raw.get("metadatas") or []
            return {
                str(m["doc_id"])
                for m in metas
                if isinstance(m, dict) and m.get("doc_id")
            }
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to list document IDs from ChromaDB: {exc}",
                error_code="vectorstore_error",
            ) from exc
