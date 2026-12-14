"""Core domain models shared across ingestion, retrieval, generation, and UI."""

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class FileType(str, Enum):
    """Supported document file formats."""

    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"
    HTML = "html"


class ProcessingStatus(str, Enum):
    """Lifecycle status of an uploaded document."""

    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    NEEDS_OCR = "needs_ocr"
    FAILED = "failed"


class ExtractedSection(BaseModel):
    """A unit of text extracted from a document (e.g., one PDF page or whole file)."""

    text: str
    page_number: int | None = None
    section_title: str | None = None


class LoadedDocument(BaseModel):
    """Raw extracted content returned by a document loader."""

    filename: str
    file_type: FileType
    sections: list[ExtractedSection]
    total_pages: int | None = None


class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk stored in ChromaDB."""

    doc_id: str
    chunk_id: str
    filename: str
    file_type: str
    source: str
    page_number: int | None = None
    chunk_index: int
    language: str = "unknown"


class DocumentChunk(BaseModel):
    """A processed text chunk ready for embedding and indexing."""

    text: str
    metadata: ChunkMetadata


class DocumentRecord(BaseModel):
    """Persistent registry record tracking an uploaded document and its status."""

    doc_id: str
    filename: str
    file_type: FileType
    file_hash: str
    file_size_bytes: int
    status: ProcessingStatus
    chunk_count: int = 0
    page_count: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    uploaded_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    chunk_size: int = 1000
    chunk_overlap: int = 200


class RetrievedChunk(BaseModel):
    """A chunk returned by the retrieval stage with relevance score."""

    chunk_id: str
    doc_id: str
    text: str
    filename: str
    file_type: str
    page_number: int | None = None
    score: float = 0.0
    source: str = ""


class SourceCitation(BaseModel):
    """Formatted source citation presented alongside a generated answer."""

    filename: str
    file_type: str
    page_number: int | None = None
    chunk_id: str
    snippet: str
    score: float = 0.0


class RAGResponse(BaseModel):
    """Complete RAG answer payload returned to the UI or caller."""

    answer: str
    citations: list[SourceCitation] = Field(default_factory=list)
    language: Literal["ar", "en"] = "ar"
    has_sufficient_context: bool = True
    search_mode: str = "semantic"
    reranked: bool = False
    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)


class EvaluationMetrics(BaseModel):
    """RAG quality evaluation results."""

    context_precision: float | None = None
    context_recall: float | None = None
    faithfulness: float | None = None
    requires_ground_truth: list[str] = Field(default_factory=lambda: ["context_recall"])
    notes: str = ""
