"""Hybrid retriever combining Semantic Search and BM25 Keyword Search via RRF."""

from core.models import RetrievedChunk
from retrieval.keyword_retriever import BM25KeywordRetriever
from retrieval.semantic_retriever import SemanticRetriever
from vectorstore.chroma_store import ChromaVectorStore


class HybridRetriever:
    """Fuses semantic and keyword retrieval results using Reciprocal Rank Fusion."""

    def __init__(
        self,
        vector_store: ChromaVectorStore,
        semantic_weight: float = 0.6,
        keyword_weight: float = 0.4,
        rrf_k: int = 60,
    ) -> None:
        self.semantic_retriever = SemanticRetriever(vector_store)
        self.keyword_retriever = BM25KeywordRetriever(vector_store)
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.rrf_k = rrf_k

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve and fuse semantic + keyword candidates via RRF."""
        if not query or not query.strip():
            return []

        candidate_k = max(top_k * 3, 12)
        semantic_hits = self.semantic_retriever.retrieve(
            query=query, top_k=candidate_k, doc_ids=doc_ids
        )
        keyword_hits = self.keyword_retriever.retrieve(
            query=query, top_k=candidate_k, doc_ids=doc_ids
        )

        if not semantic_hits and not keyword_hits:
            return []

        rrf_scores: dict[str, float] = {}
        chunk_map: dict[str, RetrievedChunk] = {}

        for rank, chunk in enumerate(semantic_hits, start=1):
            chunk_map[chunk.chunk_id] = chunk
            rrf_scores[chunk.chunk_id] = rrf_scores.get(chunk.chunk_id, 0.0) + (
                self.semantic_weight / (self.rrf_k + rank)
            )

        for rank, chunk in enumerate(keyword_hits, start=1):
            if chunk.chunk_id not in chunk_map:
                chunk_map[chunk.chunk_id] = chunk
            rrf_scores[chunk.chunk_id] = rrf_scores.get(chunk.chunk_id, 0.0) + (
                self.keyword_weight / (self.rrf_k + rank)
            )

        max_rrf = max(rrf_scores.values()) or 1.0
        fused: list[RetrievedChunk] = []
        for chunk_id, score in rrf_scores.items():
            normalized = score / max_rrf
            fused.append(
                chunk_map[chunk_id].model_copy(update={"score": round(normalized, 4)})
            )

        fused.sort(key=lambda c: c.score, reverse=True)
        return fused[:top_k]
