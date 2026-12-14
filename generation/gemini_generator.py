"""Google Gemini answer generation with strict grounding and citation extraction."""

import re
from typing import Any, Literal

from langchain_google_genai import ChatGoogleGenerativeAI
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from core.models import RAGResponse, RetrievedChunk, SourceCitation
from embeddings.gemini_embeddings import _is_transient_api_error, classify_gemini_error
from generation.prompts import (
    INSUFFICIENT_CONTEXT_MARKER,
    build_rag_prompt,
    format_context_blocks,
)
from utils.logger import get_logger, redact_secrets

logger = get_logger(__name__)

_NO_CONTEXT_MESSAGES: dict[Literal["ar", "en"], str] = {
    "ar": "لم يتم العثور على معلومات ذات صلة داخل المستندات المرفوعة للإجابة على هذا السؤال.",
    "en": "No relevant information was found in the uploaded documents to answer this question.",
}


def extract_text_from_ai_content(content: Any) -> str:
    """Extract clean text from LangChain AIMessage content (str or structured block list)."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                text_val = item.get("text")
                if isinstance(text_val, str):
                    parts.append(text_val)
        return "\n".join(parts).strip()
    return str(content).strip()


def build_citations(chunks: list[RetrievedChunk]) -> list[SourceCitation]:
    """Convert retrieved chunks into ordered, deduplicated SourceCitation records."""
    citations: list[SourceCitation] = []
    seen_keys: set[tuple[str, int | None, str]] = set()
    for chunk in chunks:
        key = (chunk.filename, chunk.page_number, chunk.chunk_id)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        snippet = chunk.text[:260].strip()
        if len(chunk.text) > 260:
            snippet += "..."
        citations.append(
            SourceCitation(
                filename=chunk.filename,
                file_type=chunk.file_type,
                page_number=chunk.page_number,
                chunk_id=chunk.chunk_id,
                snippet=snippet,
                score=round(chunk.score, 4),
            )
        )
    return citations


class GeminiAnswerGenerator:
    """Generates grounded answers and citations via LangChain + Google Gemini API."""

    _INTERNAL_CHUNK_RE = re.compile(r"\s*\|\s*Chunk:\s*doc_[a-zA-Z0-9_]+")

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        temperature: float = 0.2,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self._llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
            timeout=30,
        )
        self._prompt = build_rag_prompt()
        self._chain = self._prompt | self._llm

    @retry(
        retry=retry_if_exception(_is_transient_api_error),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def _invoke_chain(
        self, response_language: str, context_text: str, question: str
    ) -> Any:
        return self._chain.invoke(
            {
                "response_language": response_language,
                "context_text": context_text,
                "question": question,
            }
        )

    def generate(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        language: Literal["ar", "en"],
        search_mode: str = "semantic",
        reranked: bool = False,
    ) -> RAGResponse:
        """Generate a grounded RAGResponse from retrieved chunks."""
        if not chunks:
            return RAGResponse(
                answer=_NO_CONTEXT_MESSAGES[language],
                citations=[],
                language=language,
                has_sufficient_context=False,
                search_mode=search_mode,
                reranked=reranked,
                retrieved_chunks=[],
            )

        context_text = format_context_blocks(chunks)
        response_language_name = "Arabic" if language == "ar" else "English"

        try:
            ai_message = self._invoke_chain(
                response_language=response_language_name,
                context_text=context_text,
                question=question,
            )
        except Exception as exc:
            logger.error("Gemini generation failed: %s", redact_secrets(str(exc)))
            raise classify_gemini_error(exc) from exc

        raw_answer = extract_text_from_ai_content(ai_message.content)
        raw_answer = self._INTERNAL_CHUNK_RE.sub("", raw_answer).strip()
        has_sufficient = True
        if INSUFFICIENT_CONTEXT_MARKER in raw_answer:
            has_sufficient = False
            raw_answer = raw_answer.replace(INSUFFICIENT_CONTEXT_MARKER, "").strip()
            if not raw_answer:
                raw_answer = _NO_CONTEXT_MESSAGES[language]

        citations = build_citations(chunks) if has_sufficient else []
        return RAGResponse(
            answer=raw_answer,
            citations=citations,
            language=language,
            has_sufficient_context=has_sufficient,
            search_mode=search_mode,
            reranked=reranked,
            retrieved_chunks=chunks,
        )
