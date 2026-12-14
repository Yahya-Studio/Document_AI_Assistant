"""Lightweight bilingual reranker combining retrieval score and query term coverage."""

from core.models import RetrievedChunk
from utils.text_utils import normalize_arabic_for_search, tokenize_bilingual


class RelevanceReranker:
    """Re-scores candidate chunks using query-term coverage, exact phrase match, and base score."""

    def __init__(
        self,
        base_weight: float = 0.55,
        coverage_weight: float = 0.35,
        phrase_weight: float = 0.10,
    ) -> None:
        self.base_weight = base_weight
        self.coverage_weight = coverage_weight
        self.phrase_weight = phrase_weight

    def rerank(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        """Re-order retrieved chunks by combined relevance score."""
        if not chunks:
            return []

        query_tokens = set(tokenize_bilingual(query))
        normalized_query = normalize_arabic_for_search(query.lower()).strip()

        reranked: list[RetrievedChunk] = []
        for chunk in chunks:
            chunk_tokens = set(tokenize_bilingual(chunk.text))
            if query_tokens:
                coverage = len(query_tokens & chunk_tokens) / len(query_tokens)
            else:
                coverage = 0.0

            normalized_chunk = normalize_arabic_for_search(chunk.text.lower())
            phrase_bonus = (
                1.0
                if normalized_query and len(normalized_query) > 3 and normalized_query in normalized_chunk
                else 0.0
            )

            combined = (
                self.base_weight * chunk.score
                + self.coverage_weight * coverage
                + self.phrase_weight * phrase_bonus
            )
            reranked.append(
                chunk.model_copy(update={"score": round(min(1.0, combined), 4)})
            )

        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked[:top_k] if top_k is not None else reranked
