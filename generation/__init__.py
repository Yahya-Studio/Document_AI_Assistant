"""Answer generation and prompt management package."""

from generation.gemini_generator import (
    GeminiAnswerGenerator,
    build_citations,
    extract_text_from_ai_content,
)
from generation.prompts import (
    INSUFFICIENT_CONTEXT_MARKER,
    build_rag_prompt,
    format_context_blocks,
)

__all__ = [
    "GeminiAnswerGenerator",
    "INSUFFICIENT_CONTEXT_MARKER",
    "build_citations",
    "build_rag_prompt",
    "extract_text_from_ai_content",
    "format_context_blocks",
]
