"""RAG quality evaluation metrics: Context Precision, Context Recall, and Faithfulness."""

import re

from core.models import EvaluationMetrics, RAGResponse, RetrievedChunk
from utils.text_utils import tokenize_bilingual

_STOPWORDS: set[str] = {
    # English
    "the", "is", "are", "was", "were", "be", "been", "to", "of", "and", "in",
    "that", "have", "it", "for", "not", "on", "with", "as", "do", "at", "this",
    "by", "from", "or", "an", "what", "which", "who", "how", "when", "where",
    # Arabic
    "في", "من", "على", "إلى", "الى", "عن", "مع", "هذا", "هذه", "ذلك", "التي",
    "الذي", "الذين", "ما", "هو", "هي", "هم", "كان", "كانت", "يكون", "أن", "ان",
    "إن", "او", "أو", "ثم", "لا", "لم", "لن", "قد", "كل", "بين", "عند", "كم",
    "هل", "كيف", "متى", "أين", "اين", "لماذا",
}

_CITATION_TAG_RE = re.compile(r"\[Source:[^\]]+\]")


def _content_tokens(text: str) -> list[str]:
    cleaned = _CITATION_TAG_RE.sub(" ", text)
    return [tok for tok in tokenize_bilingual(cleaned) if tok not in _STOPWORDS]


class RAGEvaluator:
    """Computes transparent retrieval and generation quality metrics."""

    def __init__(self, relevance_threshold: float = 0.15) -> None:
        self.relevance_threshold = relevance_threshold

    def compute_context_precision(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        reference_text: str | None = None,
    ) -> float:
        """Compute rank-weighted precision@k over retrieved chunks."""
        if not chunks:
            return 0.0

        anchor_tokens = set(_content_tokens(question))
        if reference_text:
            anchor_tokens |= set(_content_tokens(reference_text))

        if not anchor_tokens:
            return 0.0

        relevant_count = 0
        precision_sum = 0.0

        for rank, chunk in enumerate(chunks, start=1):
            chunk_tokens = set(_content_tokens(chunk.text))
            overlap = (
                len(anchor_tokens & chunk_tokens) / len(anchor_tokens)
                if anchor_tokens
                else 0.0
            )
            is_relevant = overlap >= self.relevance_threshold or chunk.score >= 0.45
            if is_relevant:
                relevant_count += 1
                precision_sum += relevant_count / rank

        return round(precision_sum / relevant_count, 4) if relevant_count > 0 else 0.0

    def compute_context_recall(
        self,
        chunks: list[RetrievedChunk],
        ground_truth: str | None,
    ) -> float | None:
        """Compute fraction of ground-truth tokens covered by retrieved chunks.

        Returns None when ground_truth is not supplied.
        """
        if not ground_truth or not ground_truth.strip():
            return None
        gt_tokens = set(_content_tokens(ground_truth))
        if not gt_tokens:
            return None
        if not chunks:
            return 0.0

        context_tokens: set[str] = set()
        for chunk in chunks:
            context_tokens.update(_content_tokens(chunk.text))

        covered = len(gt_tokens & context_tokens)
        return round(covered / len(gt_tokens), 4)

    def compute_faithfulness(
        self,
        answer: str,
        chunks: list[RetrievedChunk],
    ) -> float:
        """Compute fraction of non-stopword answer tokens grounded in retrieved chunks."""
        if not answer or not answer.strip() or not chunks:
            return 0.0

        answer_tokens = _content_tokens(answer)
        if not answer_tokens:
            return 1.0

        context_tokens: set[str] = set()
        for chunk in chunks:
            context_tokens.update(_content_tokens(chunk.text))

        grounded = sum(1 for tok in answer_tokens if tok in context_tokens)
        return round(grounded / len(answer_tokens), 4)

    def evaluate_response(
        self,
        question: str,
        response: RAGResponse,
        ground_truth: str | None = None,
    ) -> EvaluationMetrics:
        """Evaluate a full RAGResponse and report which metrics need ground truth."""
        precision = self.compute_context_precision(
            question=question,
            chunks=response.retrieved_chunks,
            reference_text=ground_truth or response.answer,
        )
        recall = self.compute_context_recall(
            chunks=response.retrieved_chunks,
            ground_truth=ground_truth,
        )
        faithfulness = (
            self.compute_faithfulness(
                answer=response.answer,
                chunks=response.retrieved_chunks,
            )
            if response.has_sufficient_context
            else 1.0
        )
        notes = (
            "All metrics computed with supplied ground-truth reference."
            if recall is not None
            else "Context Recall requires a ground-truth reference answer."
        )
        return EvaluationMetrics(
            context_precision=precision,
            context_recall=recall,
            faithfulness=faithfulness,
            requires_ground_truth=["context_recall"],
            notes=notes,
        )
