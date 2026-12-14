"""FastAPI web server and REST API entrypoint for Document AI Assistant."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config.settings import Settings, get_settings
from core.exceptions import (
    APIAuthenticationError,
    APIConnectionError,
    APIRateLimitError,
    ConfigurationError,
    DocumentAssistantError,
    DocumentProcessingError,
    FileTooLargeError,
    ScannedPDFNeedsOCRError,
    UnsupportedFileError,
)
from core.models import DocumentRecord, EvaluationMetrics, RAGResponse
from core.pipeline import RAGPipeline
from evaluation.metrics import RAGEvaluator
from localization.i18n import Translator
from utils.logger import get_logger, redact_secrets
from utils.preferences import load_preferences, save_preferences

logger = get_logger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"


class PreferencesPayload(BaseModel):
    """User language and appearance theme preferences."""

    language: Literal["ar", "en"]
    theme: Literal["light", "dark"]


class ChatRequest(BaseModel):
    """Request payload for asking a question against indexed documents."""

    question: str = Field(..., min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    search_mode: Literal["semantic", "keyword", "hybrid"] = "semantic"
    enable_reranking: bool = False
    doc_ids: list[str] | None = None


class ReprocessRequest(BaseModel):
    """Parameters for reprocessing an already uploaded document."""

    chunk_size: int = Field(default=1000, ge=100, le=8000)
    chunk_overlap: int = Field(default=200, ge=0, le=4000)


class EvaluateRequest(BaseModel):
    """Request payload for running RAG quality evaluation."""

    question: str = Field(..., min_length=1, max_length=4000)
    ground_truth: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    search_mode: Literal["semantic", "keyword", "hybrid"] = "semantic"
    enable_reranking: bool = False


class EvaluateResponse(BaseModel):
    """Combined RAG answer and quality metrics."""

    metrics: EvaluationMetrics
    rag_response: RAGResponse


class UploadItemResult(BaseModel):
    """Per-file outcome returned for batch document uploads."""

    filename: str
    outcome: Literal["success", "duplicate", "needs_ocr", "failed"]
    record: DocumentRecord | None = None
    error_code: str | None = None
    message: str | None = None


@lru_cache(maxsize=1)
def get_pipeline_singleton() -> RAGPipeline:
    """Create cached RAGPipeline reusing persistent ChromaDB client."""
    return RAGPipeline(settings=get_settings())


def get_pipeline() -> RAGPipeline:
    """FastAPI dependency returning the active RAGPipeline."""
    return get_pipeline_singleton()


def _map_exception_to_status(exc: DocumentAssistantError) -> int:
    if isinstance(exc, (UnsupportedFileError, FileTooLargeError, ConfigurationError)):
        return 400
    if isinstance(exc, APIAuthenticationError):
        return 401
    if isinstance(exc, APIRateLimitError):
        return 429
    if isinstance(exc, APIConnectionError):
        return 503
    if isinstance(exc, DocumentProcessingError):
        return 400
    return 500


app = FastAPI(
    title="Document AI Assistant",
    description="Bilingual (Arabic/English) RAG Document AI Assistant API & Web UI",
    version="0.2.0",
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.exception_handler(DocumentAssistantError)
def handle_domain_error(_, exc: DocumentAssistantError) -> JSONResponse:
    status_code = _map_exception_to_status(exc)
    return JSONResponse(
        status_code=status_code,
        content={
            "error_code": exc.error_code,
            "detail": redact_secrets(str(exc)),
        },
    )


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    """Serve the single-page Tailwind + JS web interface."""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(index_path)


@app.get("/api/health")
def get_health(pipeline: RAGPipeline = Depends(get_pipeline)) -> dict:
    """Return service status, model names, and live vector index stats."""
    records = pipeline.list_documents()
    indexed_docs = sum(1 for r in records if r.status.value == "success")
    return {
        "status": "ok",
        "api_key_configured": pipeline.settings.has_api_key(),
        "chat_model": pipeline.settings.gemini_chat_model,
        "embedding_model": pipeline.settings.gemini_embedding_model,
        "indexed_documents": indexed_docs,
        "total_documents": len(records),
        "total_chunks": pipeline.count_indexed_chunks(),
        "max_file_size_mb": pipeline.settings.max_file_size_mb,
        "defaults": {
            "chunk_size": pipeline.settings.chunk_size,
            "chunk_overlap": pipeline.settings.chunk_overlap,
            "top_k": pipeline.settings.retrieval_top_k,
            "search_mode": pipeline.settings.search_mode,
            "enable_reranking": pipeline.settings.enable_reranking,
        },
    }


@app.get("/api/preferences")
def get_preferences(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Return persisted language and theme preferences."""
    return load_preferences(
        settings.preferences_path,
        default_language=settings.default_language,
        default_theme=settings.default_theme,
    )


@app.put("/api/preferences")
def update_preferences(
    payload: PreferencesPayload,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Persist updated language and theme preferences locally."""
    save_preferences(
        settings.preferences_path,
        language=payload.language,
        theme=payload.theme,
    )
    return {"language": payload.language, "theme": payload.theme}


@app.get("/api/locales/{language}")
def get_locale_strings(language: Literal["ar", "en"]) -> dict:
    """Return centralized localization dictionary for the requested language."""
    translator = Translator(language=language)
    return {
        "language": translator.language,
        "direction": translator.direction,
        "strings": translator._strings,
    }


@app.get("/api/documents", response_model=list[DocumentRecord])
def list_documents(pipeline: RAGPipeline = Depends(get_pipeline)) -> list[DocumentRecord]:
    """List all uploaded documents and their processing status."""
    return pipeline.list_documents()


@app.post("/api/documents/upload", response_model=list[UploadItemResult])
def upload_documents(
    files: list[UploadFile] = File(...),
    chunk_size: int = Form(1000),
    chunk_overlap: int = Form(200),
    force_reprocess: bool = Form(False),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> list[UploadItemResult]:
    """Upload, extract, chunk, embed, and index one or more documents."""
    if chunk_overlap >= chunk_size:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "processing_error",
                "detail": "chunk_overlap must be strictly less than chunk_size.",
            },
        )

    results: list[UploadItemResult] = []
    for upload in files:
        filename = upload.filename or "document"
        raw_bytes = upload.file.read()
        try:
            record, skipped = pipeline.ingest_file(
                filename=filename,
                content=raw_bytes,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                force_reprocess=force_reprocess,
            )
            results.append(
                UploadItemResult(
                    filename=record.filename,
                    outcome="duplicate" if skipped else "success",
                    record=record,
                )
            )
        except ScannedPDFNeedsOCRError as exc:
            record = pipeline.list_documents()[0] if pipeline.list_documents() else None
            results.append(
                UploadItemResult(
                    filename=filename,
                    outcome="needs_ocr",
                    record=record,
                    error_code=exc.error_code,
                    message=redact_secrets(str(exc)),
                )
            )
        except DocumentAssistantError as exc:
            results.append(
                UploadItemResult(
                    filename=filename,
                    outcome="failed",
                    error_code=exc.error_code,
                    message=redact_secrets(str(exc)),
                )
            )
        except Exception as exc:
            logger.error("Upload failed for '%s': %s", filename, redact_secrets(str(exc)))
            results.append(
                UploadItemResult(
                    filename=filename,
                    outcome="failed",
                    error_code="processing_error",
                    message=redact_secrets(str(exc)),
                )
            )
    return results


@app.post("/api/documents/{doc_id}/reprocess", response_model=DocumentRecord)
def reprocess_document(
    doc_id: str,
    payload: ReprocessRequest,
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> DocumentRecord:
    """Reprocess an indexed or failed document using new chunk settings."""
    if payload.chunk_overlap >= payload.chunk_size:
        raise HTTPException(
            status_code=400,
            detail={"error_code": "processing_error", "detail": "Invalid chunk overlap."},
        )
    return pipeline.reprocess_document(
        doc_id=doc_id,
        chunk_size=payload.chunk_size,
        chunk_overlap=payload.chunk_overlap,
    )


@app.delete("/api/documents/{doc_id}")
def delete_document(
    doc_id: str,
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> dict[str, bool]:
    """Delete a document and all associated vectors from ChromaDB."""
    deleted = pipeline.delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True}


@app.post("/api/chat", response_model=RAGResponse)
def chat_with_documents(
    payload: ChatRequest,
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> RAGResponse:
    """Retrieve relevant chunks and generate a grounded answer via Gemini."""
    return pipeline.ask(
        question=payload.question.strip(),
        top_k=payload.top_k,
        search_mode=payload.search_mode,
        enable_reranking=payload.enable_reranking,
        doc_ids=payload.doc_ids or None,
    )


@app.post("/api/evaluate", response_model=EvaluateResponse)
def evaluate_rag(
    payload: EvaluateRequest,
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> EvaluateResponse:
    """Run RAG pipeline and compute Precision, Recall, and Faithfulness metrics."""
    rag_response = pipeline.ask(
        question=payload.question.strip(),
        top_k=payload.top_k,
        search_mode=payload.search_mode,
        enable_reranking=payload.enable_reranking,
    )
    evaluator = RAGEvaluator()
    metrics = evaluator.evaluate_response(
        question=payload.question.strip(),
        response=rag_response,
        ground_truth=payload.ground_truth.strip() if payload.ground_truth else None,
    )
    return EvaluateResponse(metrics=metrics, rag_response=rag_response)


if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
