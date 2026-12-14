"""Semantic vector retriever backed by ChromaVectorStore."""

from core.models import RetrievedChunk
from vectorstore.chroma_store import ChromaVectorStore


class SemanticRetriever:
    """Retrieves top-k semantically similar document chunks from ChromaDB."""

    def __init__(self, vector_store: ChromaVectorStore) -> None:
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Search ChromaDB for chunks closest to the query embedding."""
        if not query or not query.strip():
            return []
        return self.vector_store.similarity_search(query=query, k=top_k, doc_ids=doc_ids)
