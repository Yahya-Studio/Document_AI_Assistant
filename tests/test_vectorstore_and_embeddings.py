"""Phase 4 tests: Gemini embeddings wrapper, DocumentRegistry, and persistent ChromaDB."""

import hashlib
from pathlib import Path

import pytest
from langchain_core.embeddings import Embeddings

from core.exceptions import (
    APIAuthenticationError,
    APIConnectionError,
    APIRateLimitError,
)
from core.models import (
    ChunkMetadata,
    DocumentChunk,
    DocumentRecord,
    FileType,
    ProcessingStatus,
)
from embeddings.gemini_embeddings import classify_gemini_error
from vectorstore.chroma_store import ChromaVectorStore
from vectorstore.registry import DocumentRegistry


class _DeterministicTestEmbeddings(Embeddings):
    """Lightweight deterministic embeddings for offline ChromaDB unit tests."""

    _DIM = 16

    def _encode(self, text: str) -> list[float]:
        # Simple character/word n-gram bag-of-hashes so similar words cluster together
        vec = [0.0] * self._DIM
        tokens = text.lower().split()
        for tok in tokens:
            digest = hashlib.md5(tok.encode("utf-8")).digest()
            idx = digest[0] % self._DIM
            vec[idx] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._encode(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._encode(text)


def test_document_registry_persistence(tmp_path: Path):
    reg_path = tmp_path / "registry.json"
    registry = DocumentRegistry(reg_path)

    record = DocumentRecord(
        doc_id="doc_1234",
        filename="policy.pdf",
        file_type=FileType.PDF,
        file_hash="hash_1234",
        file_size_bytes=2048,
        status=ProcessingStatus.SUCCESS,
        chunk_count=4,
        page_count=2,
    )
    registry.upsert(record)

    # Re-open from disk to verify persistence
    reloaded = DocumentRegistry(reg_path)
    fetched = reloaded.get_by_hash("hash_1234")
    assert fetched is not None
    assert fetched.filename == "policy.pdf"
    assert fetched.chunk_count == 4

    assert reloaded.delete("doc_1234") is True
    assert reloaded.get_by_doc_id("doc_1234") is None


def test_chroma_store_persistence_search_and_delete(tmp_path: Path):
    persist_dir = tmp_path / "chroma_db"
    embedder = _DeterministicTestEmbeddings()

    store = ChromaVectorStore(
        persist_dir=persist_dir,
        collection_name="test_docs",
        embedding_function=embedder,
    )

    chunks = [
        DocumentChunk(
            text="سياسة الإجازات السنوية تمنح الموظف ثلاثين يومًا مدفوعة الأجر.",
            metadata=ChunkMetadata(
                doc_id="doc_ar",
                chunk_id="doc_ar_c0000",
                filename="hr_ar.pdf",
                file_type="pdf",
                source="hr_ar.pdf (p. 2)",
                page_number=2,
                chunk_index=0,
                language="ar",
            ),
        ),
        DocumentChunk(
            text="Annual remote work allowance permits two days per week.",
            metadata=ChunkMetadata(
                doc_id="doc_en",
                chunk_id="doc_en_c0000",
                filename="remote.docx",
                file_type="docx",
                source="remote.docx",
                page_number=None,
                chunk_index=0,
                language="en",
            ),
        ),
    ]

    added = store.add_chunks(chunks)
    assert added == 2
    assert store.count_chunks() == 2

    # Re-initialize store pointing to the same directory to verify persistence across restarts
    reopened = ChromaVectorStore(
        persist_dir=persist_dir,
        collection_name="test_docs",
        embedding_function=embedder,
    )
    assert reopened.count_chunks() == 2
    assert reopened.list_doc_ids() == {"doc_ar", "doc_en"}

    results = reopened.similarity_search("الإجازات السنوية الموظف", k=2)
    assert len(results) == 2
    assert results[0].doc_id == "doc_ar"
    assert results[0].page_number == 2
    assert results[0].filename == "hr_ar.pdf"

    # Non-page file preserves None for page_number
    en_chunks = reopened.get_all_chunks(doc_ids=["doc_en"])
    assert len(en_chunks) == 1
    assert en_chunks[0].page_number is None

    deleted = reopened.delete_document("doc_ar")
    assert deleted == 1
    assert reopened.count_chunks() == 1
    assert reopened.list_doc_ids() == {"doc_en"}


def test_gemini_error_classification_redacts_secrets():
    auth_err = classify_gemini_error(Exception("403 API key not valid: AIzaSySecret12345678901234567"))
    assert isinstance(auth_err, APIAuthenticationError)
    assert "AIzaSySecret" not in str(auth_err)

    rate_err = classify_gemini_error(Exception("429 ResourceExhausted quota exceeded"))
    assert isinstance(rate_err, APIRateLimitError)

    conn_err = classify_gemini_error(Exception("Connection timed out"))
    assert isinstance(conn_err, APIConnectionError)
