"""Phase 5 tests: RAG pipeline, deduplication, grounded generation, and citations."""

from pathlib import Path
from unittest.mock import MagicMock

import pymupdf
import pytest
from langchain_core.messages import AIMessage

from config.settings import Settings
from core.exceptions import ScannedPDFNeedsOCRError
from core.models import ProcessingStatus, RetrievedChunk
from core.pipeline import RAGPipeline
from generation.gemini_generator import (
    GeminiAnswerGenerator,
    extract_text_from_ai_content,
)
from generation.prompts import INSUFFICIENT_CONTEXT_MARKER
from tests.test_loaders_and_processing import _make_scanned_pdf, _make_text_pdf
from tests.test_vectorstore_and_embeddings import _DeterministicTestEmbeddings
from vectorstore.chroma_store import ChromaVectorStore
from vectorstore.registry import DocumentRegistry


def _build_offline_pipeline(tmp_path: Path, mock_answer: str) -> RAGPipeline:
    settings = Settings(
        _env_file=None,
        gemini_api_key="dummy-test-key",
        data_dir=tmp_path / "data",
        chroma_persist_dir=tmp_path / "data" / "chroma",
        uploads_dir=tmp_path / "data" / "uploads",
        registry_path=tmp_path / "data" / "registry.json",
        preferences_path=tmp_path / "data" / "prefs.json",
        chunk_size=400,
        chunk_overlap=50,
    )
    embedder = _DeterministicTestEmbeddings()
    store = ChromaVectorStore(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
        embedding_function=embedder,
    )
    registry = DocumentRegistry(settings.registry_path)

    generator = GeminiAnswerGenerator.__new__(GeminiAnswerGenerator)
    generator.model = "mock-gemini"
    generator.temperature = 0.0
    generator._invoke_chain = MagicMock(return_value=AIMessage(content=mock_answer))

    return RAGPipeline(
        settings=settings,
        embedding_service=embedder,  # type: ignore[arg-type]
        vector_store=store,
        registry=registry,
        generator=generator,
    )


def test_extract_text_from_ai_content_handles_list_and_str():
    assert extract_text_from_ai_content("Hello") == "Hello"
    blocks = [
        {"type": "thinking", "thinking": "internal thought"},
        {"type": "text", "text": "الإجابة النهائية"},
    ]
    assert extract_text_from_ai_content(blocks) == "الإجابة النهائية"


def test_pipeline_ingest_deduplication_and_reprocess(tmp_path: Path):
    pipeline = _build_offline_pipeline(tmp_path, "إجابة مستندة للملف [Source: policy.txt]")
    content = "تمنح الشركة الموظف إجازة سنوية مدتها 30 يومًا.".encode("utf-8")

    rec1, skipped1 = pipeline.ingest_file("policy.txt", content)
    assert skipped1 is False
    assert rec1.status == ProcessingStatus.SUCCESS
    assert rec1.chunk_count >= 1

    # Duplicate upload should be skipped
    rec2, skipped2 = pipeline.ingest_file("policy.txt", content)
    assert skipped2 is True
    assert rec2.doc_id == rec1.doc_id

    # Force reprocess should re-run indexing
    rec3, skipped3 = pipeline.ingest_file("policy.txt", content, force_reprocess=True)
    assert skipped3 is False
    assert rec3.doc_id == rec1.doc_id

    # 1-click reprocess with new chunk_size should work from stored upload copy
    rec4 = pipeline.reprocess_document(rec1.doc_id, chunk_size=250, chunk_overlap=25)
    assert rec4.chunk_size == 250
    assert (pipeline.settings.uploads_dir / f"{rec1.doc_id}.txt").exists()

    # Delete removes vectors, registry entry, and stored upload copy
    assert pipeline.delete_document(rec1.doc_id) is True
    assert not (pipeline.settings.uploads_dir / f"{rec1.doc_id}.txt").exists()
    assert pipeline.count_indexed_chunks() == 0


def test_pipeline_records_scanned_pdf_status_without_claiming_success(tmp_path: Path):
    pipeline = _build_offline_pipeline(tmp_path, "unused")
    scanned = _make_scanned_pdf()

    with pytest.raises(ScannedPDFNeedsOCRError):
        pipeline.ingest_file("scan.pdf", scanned)

    records = pipeline.list_documents()
    assert len(records) == 1
    assert records[0].status == ProcessingStatus.NEEDS_OCR
    assert records[0].chunk_count == 0
    assert pipeline.count_indexed_chunks() == 0


def test_pipeline_ask_when_no_documents(tmp_path: Path):
    pipeline = _build_offline_pipeline(tmp_path, "should not be called")
    resp_ar = pipeline.ask("ما هي ساعات العمل؟")
    assert resp_ar.has_sufficient_context is False
    assert resp_ar.language == "ar"
    assert resp_ar.citations == []

    resp_en = pipeline.ask("What are the working hours?")
    assert resp_en.has_sufficient_context is False
    assert resp_en.language == "en"


def test_pipeline_ask_returns_citations_and_page_numbers(tmp_path: Path):
    pipeline = _build_offline_pipeline(
        tmp_path,
        "تبلغ مدة الإجازة السنوية 30 يومًا [Source: hr.pdf | Page: 1].",
    )
    pdf_bytes = _make_text_pdf(
        ["<p dir='rtl'>تمنح سياسة الموارد البشرية إجازة سنوية مدفوعة لمدة ثلاثين يوماً.</p>"]
    )
    pipeline.ingest_file("hr.pdf", pdf_bytes)

    resp = pipeline.ask("كم مدة الإجازة السنوية؟")
    assert resp.has_sufficient_context is True
    assert resp.language == "ar"
    assert len(resp.citations) >= 1
    assert resp.citations[0].filename == "hr.pdf"
    assert resp.citations[0].page_number == 1


def test_generator_handles_insufficient_context_marker(tmp_path: Path):
    pipeline = _build_offline_pipeline(
        tmp_path,
        f"{INSUFFICIENT_CONTEXT_MARKER} لا تتوفر معلومات كافية في المستندات المرفوعة.",
    )
    pipeline.ingest_file("doc.txt", "محتوى تقني عن قواعد البيانات.".encode("utf-8"))
    resp = pipeline.ask("ما هو سعر تذكرة السفر؟")
    assert resp.has_sufficient_context is False
    assert INSUFFICIENT_CONTEXT_MARKER not in resp.answer
    assert resp.citations == []
