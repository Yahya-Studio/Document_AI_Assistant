"""BM25 keyword retriever supporting Arabic and English tokenization."""

from rank_bm25 import BM25Okapi

from core.models import RetrievedChunk
from utils.text_utils import tokenize_bilingual
from vectorstore.chroma_store import ChromaVectorStore


class BM25KeywordRetriever:
    """Lightweight keyword retriever over stored chunks using BM25Okapi."""

    def __init__(self, vector_store: ChromaVectorStore) -> None:
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Rank stored chunks by BM25 keyword relevance for the query."""
        query_tokens = tokenize_bilingual(query)
        if not query_tokens:
            return []

        all_chunks = self.vector_store.get_all_chunks(doc_ids=doc_ids)
        if not all_chunks:
            return []

        corpus_tokens = [tokenize_bilingual(chunk.text) for chunk in all_chunks]
        bm25 = BM25Okapi(corpus_tokens)
        raw_scores = bm25.get_scores(query_tokens)

        max_score = float(max(raw_scores)) if len(raw_scores) > 0 else 0.0
        if max_score <= 0.0:
            return []

        scored: list[RetrievedChunk] = []
        for chunk, raw_score in zip(all_chunks, raw_scores):
            if raw_score <= 0.0:
                continue
            normalized = float(raw_score) / max_score
            scored.append(chunk.model_copy(update={"score": round(normalized, 4)}))

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:top_k]
