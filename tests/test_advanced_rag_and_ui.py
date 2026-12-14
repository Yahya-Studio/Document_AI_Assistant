"""Phase 6 & 7 tests: Hybrid search, BM25, reranking, evaluation, i18n, theme, and FastAPI/Web UI."""

import json
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from config.settings import Settings
from core.models import ChunkMetadata, DocumentChunk, RAGResponse, RetrievedChunk
from core.pipeline import RAGPipeline
from evaluation.metrics import RAGEvaluator
from generation.gemini_generator import GeminiAnswerGenerator
from localization.i18n import Translator
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.keyword_retriever import BM25KeywordRetriever
from retrieval.reranker import RelevanceReranker
from tests.test_vectorstore_and_embeddings import _DeterministicTestEmbeddings
from utils.preferences import load_preferences, save_preferences
from vectorstore.chroma_store import ChromaVectorStore
from vectorstore.registry import DocumentRegistry


def _seed_store(tmp_path: Path) -> ChromaVectorStore:
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="adv_test",
        embedding_function=_DeterministicTestEmbeddings(),
    )
    chunks = [
        DocumentChunk(
            text="بروتوكول الأمان الداخلي رقم ISO-27001 يفرض تشفير قواعد البيانات.",
            metadata=ChunkMetadata(
                doc_id="d1",
                chunk_id="d1_c0",
                filename="security.pdf",
                file_type="pdf",
                source="security.pdf (p. 3)",
                page_number=3,
                chunk_index=0,
                language="ar",
            ),
        ),
        DocumentChunk(
            text="تقرير المبيعات السنوي للربع الأول يوضح نمو الإيرادات بنسبة 18%.",
            metadata=ChunkMetadata(
                doc_id="d2",
                chunk_id="d2_c0",
                filename="sales.pdf",
                file_type="pdf",
                source="sales.pdf (p. 1)",
                page_number=1,
                chunk_index=0,
                language="ar",
            ),
        ),
        DocumentChunk(
            text="Quarterly engineering roadmap covers API latency reduction and caching.",
            metadata=ChunkMetadata(
                doc_id="d3",
                chunk_id="d3_c0",
                filename="roadmap.md",
                file_type="md",
                source="roadmap.md",
                page_number=None,
                chunk_index=0,
                language="en",
            ),
        ),
    ]
    store.add_chunks(chunks)
    return store


def test_bm25_and_hybrid_retrieval(tmp_path: Path):
    store = _seed_store(tmp_path)
    bm25 = BM25KeywordRetriever(store)
    kw_hits = bm25.retrieve("ISO-27001 تشفير", top_k=2)
    assert len(kw_hits) >= 1
    assert kw_hits[0].chunk_id == "d1_c0"

    hybrid = HybridRetriever(store)
    hyb_hits = hybrid.retrieve("API latency roadmap", top_k=2)
    assert len(hyb_hits) >= 1
    assert hyb_hits[0].chunk_id == "d3_c0"


def test_reranker_improves_top_rank_on_exact_match():
    query = "نسبة نمو الإيرادات في الربع الأول"
    candidates = [
        RetrievedChunk(
            chunk_id="c_weak",
            doc_id="d1",
            text="معلومات عامة عن الموارد البشرية والإجازات.",
            filename="hr.txt",
            file_type="txt",
            score=0.72,
        ),
        RetrievedChunk(
            chunk_id="c_exact",
            doc_id="d2",
            text="نسبة نمو الإيرادات في الربع الأول بلغت 18% وفق التقرير المالي.",
            filename="finance.txt",
            file_type="txt",
            score=0.65,
        ),
    ]
    reranked = RelevanceReranker().rerank(query=query, chunks=candidates, top_k=2)
    assert reranked[0].chunk_id == "c_exact"

    evaluator = RAGEvaluator()
    precision_before = evaluator.compute_context_precision(query, candidates[:1])
    precision_after = evaluator.compute_context_precision(query, reranked[:1])
    assert precision_after >= precision_before


def test_pipeline_hybrid_and_rerank_modes(tmp_path: Path):
    settings = Settings(
        _env_file=None,
        gemini_api_key="dummy-key",
        data_dir=tmp_path / "data",
        chroma_persist_dir=tmp_path / "data" / "chroma",
        uploads_dir=tmp_path / "data" / "uploads",
        registry_path=tmp_path / "data" / "registry.json",
        preferences_path=tmp_path / "data" / "prefs.json",
    )
    embedder = _DeterministicTestEmbeddings()
    store = ChromaVectorStore(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
        embedding_function=embedder,
    )
    generator = GeminiAnswerGenerator.__new__(GeminiAnswerGenerator)
    generator.model = "mock"
    generator.temperature = 0.0
    generator._invoke_chain = MagicMock(
        return_value=AIMessage(content="نمو الإيرادات 18% [Source: sales.txt]")
    )

    pipeline = RAGPipeline(
        settings=settings,
        embedding_service=embedder,  # type: ignore[arg-type]
        vector_store=store,
        registry=DocumentRegistry(settings.registry_path),
        generator=generator,
    )
    pipeline.ingest_file(
        "sales.txt",
        "تقرير المبيعات السنوي للربع الأول يوضح نمو الإيرادات بنسبة 18%.".encode("utf-8"),
    )

    resp = pipeline.ask(
        "ما هي نسبة نمو الإيرادات؟",
        search_mode="hybrid",
        enable_reranking=True,
    )
    assert resp.search_mode == "hybrid"
    assert resp.reranked is True
    assert resp.has_sufficient_context is True


def test_rag_evaluator_metrics():
    evaluator = RAGEvaluator()
    chunks = [
        RetrievedChunk(
            chunk_id="c1",
            doc_id="d1",
            text="تبلغ الإجازة السنوية للموظفين 30 يومًا مدفوعة الأجر.",
            filename="hr.pdf",
            file_type="pdf",
            page_number=1,
            score=0.9,
        )
    ]
    grounded_resp = RAGResponse(
        answer="تبلغ الإجازة السنوية للموظفين 30 يومًا مدفوعة الأجر.",
        citations=[],
        language="ar",
        has_sufficient_context=True,
        retrieved_chunks=chunks,
    )
    metrics_no_gt = evaluator.evaluate_response("كم الإجازة السنوية؟", grounded_resp)
    assert metrics_no_gt.context_recall is None
    assert "context_recall" in metrics_no_gt.requires_ground_truth
    assert (metrics_no_gt.faithfulness or 0.0) >= 0.8

    metrics_with_gt = evaluator.evaluate_response(
        "كم الإجازة السنوية؟",
        grounded_resp,
        ground_truth="الإجازة السنوية 30 يومًا مدفوعة الأجر",
    )
    assert metrics_with_gt.context_recall is not None
    assert metrics_with_gt.context_recall >= 0.8

    hallucinated_resp = grounded_resp.model_copy(
        update={"answer": "يحصل الموظف على سيارة مجانية وتذكرة طيران دولية."}
    )
    low_faith = evaluator.compute_faithfulness(hallucinated_resp.answer, chunks)
    assert low_faith < 0.3


def test_localization_parity_and_direction():
    ar_loc = json.loads(Path("localization/ar.json").read_text(encoding="utf-8"))
    en_loc = json.loads(Path("localization/en.json").read_text(encoding="utf-8"))
    assert set(ar_loc.keys()) == set(en_loc.keys())
    assert set(ar_loc["errors"].keys()) == set(en_loc["errors"].keys())

    tr_ar = Translator("ar")
    tr_en = Translator("en")
    assert tr_ar.direction == "rtl"
    assert tr_en.direction == "ltr"
    assert tr_ar.translate_error("scanned_pdf_needs_ocr") != ""
    assert tr_en.translate_error("scanned_pdf_needs_ocr") != ""


def test_theme_preferences_persistence_and_frontend_files(tmp_path: Path):
    prefs_path = tmp_path / "preferences.json"
    initial = load_preferences(prefs_path, default_language="ar", default_theme="light")
    assert initial == {"language": "ar", "theme": "light"}

    save_preferences(prefs_path, language="en", theme="dark")
    reloaded = load_preferences(prefs_path, default_language="ar", default_theme="light")
    assert reloaded == {"language": "en", "theme": "dark"}

    index_html = Path("frontend/index.html").read_text(encoding="utf-8")
    styles_css = Path("frontend/styles.css").read_text(encoding="utf-8")
    assert "/static/tailwind.css" in index_html
    assert 'meta name="color-scheme"' in index_html
    assert "color-scheme: light dark" in styles_css
    assert "[hidden]" in styles_css


def test_fastapi_web_app_endpoints_and_ui_serving(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(tmp_path / "data" / "chroma"))
    monkeypatch.setenv("UPLOADS_DIR", str(tmp_path / "data" / "uploads"))
    monkeypatch.setenv("REGISTRY_PATH", str(tmp_path / "data" / "registry.json"))
    monkeypatch.setenv("PREFERENCES_PATH", str(tmp_path / "data" / "preferences.json"))

    from config.settings import get_settings
    import app as web_app

    get_settings.cache_clear()
    settings = get_settings()
    embedder = _DeterministicTestEmbeddings()
    store = ChromaVectorStore(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
        embedding_function=embedder,
    )
    generator = GeminiAnswerGenerator.__new__(GeminiAnswerGenerator)
    generator.model = "mock"
    generator.temperature = 0.0
    generator._invoke_chain = MagicMock(
        return_value=AIMessage(content="الإجازة السنوية 30 يومًا [Source: hr.txt]")
    )
    test_pipeline = RAGPipeline(
        settings=settings,
        embedding_service=embedder,  # type: ignore[arg-type]
        vector_store=store,
        registry=DocumentRegistry(settings.registry_path),
        generator=generator,
    )

    web_app.app.dependency_overrides[web_app.get_pipeline] = lambda: test_pipeline
    client = TestClient(web_app.app)

    try:
        # 1. Serves index.html & static assets
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "<!DOCTYPE html>" in r_home.text
        assert "/static/app.js" in r_home.text

        assert client.get("/static/styles.css").status_code == 200
        assert client.get("/static/app.js").status_code == 200

        # 2. Preferences & Localization
        assert client.get("/api/preferences").json() == {"language": "ar", "theme": "light"}
        assert client.put("/api/preferences", json={"language": "en", "theme": "dark"}).status_code == 200
        assert client.get("/api/preferences").json() == {"language": "en", "theme": "dark"}
        assert client.get("/api/locales/ar").json()["direction"] == "rtl"
        assert client.get("/api/locales/en").json()["direction"] == "ltr"

        # 3. Upload, Chat, Evaluate, Reprocess, Delete
        r_up = client.post(
            "/api/documents/upload",
            files=[("files", ("hr.txt", "الإجازة السنوية للموظفين 30 يومًا.".encode("utf-8"), "text/plain"))],
            data={"chunk_size": "500", "chunk_overlap": "50", "force_reprocess": "false"},
        )
        assert r_up.status_code == 200
        up_items = r_up.json()
        assert up_items[0]["outcome"] == "success"
        doc_id = up_items[0]["record"]["doc_id"]

        r_chat = client.post(
            "/api/chat",
            json={"question": "كم مدة الإجازة؟", "top_k": 3, "search_mode": "hybrid", "enable_reranking": True},
        )
        assert r_chat.status_code == 200
        chat_data = r_chat.json()
        assert chat_data["has_sufficient_context"] is True
        assert chat_data["citations"][0]["filename"] == "hr.txt"

        r_eval = client.post(
            "/api/evaluate",
            json={"question": "كم مدة الإجازة؟", "ground_truth": "الإجازة السنوية 30 يومًا"},
        )
        assert r_eval.status_code == 200
        assert r_eval.json()["metrics"]["context_recall"] is not None

        r_reproc = client.post(
            f"/api/documents/{doc_id}/reprocess",
            json={"chunk_size": 300, "chunk_overlap": 30},
        )
        assert r_reproc.status_code == 200
        assert r_reproc.json()["chunk_size"] == 300

        r_del = client.delete(f"/api/documents/{doc_id}")
        assert r_del.status_code == 200
        assert client.get("/api/health").json()["total_chunks"] == 0
    finally:
        web_app.app.dependency_overrides.clear()
        get_settings.cache_clear()
