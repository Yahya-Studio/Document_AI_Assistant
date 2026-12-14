"""Google Gemini Embeddings service with batching, retry handling, and safe errors."""

from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from core.exceptions import (
    APIAuthenticationError,
    APIConnectionError,
    APIRateLimitError,
)
from utils.logger import get_logger, redact_secrets

logger = get_logger(__name__)


def _is_transient_api_error(exc: BaseException) -> bool:
    """Return True for transient network or rate-limit errors worth retrying."""
    msg = str(exc).lower()
    transient_markers = (
        "429",
        "rate limit",
        "resource exhausted",
        "quota",
        "timeout",
        "timed out",
        "temporarily unavailable",
        "503",
        "502",
        "connection",
    )
    return any(marker in msg for marker in transient_markers)


def classify_gemini_error(exc: Exception) -> Exception:
    """Map raw SDK exceptions to domain API exceptions with redacted messages."""
    safe_msg = redact_secrets(str(exc))
    lowered = safe_msg.lower()
    if any(k in lowered for k in ("401", "403", "api key not valid", "permission_denied", "unauthenticated", "invalid api key")):
        return APIAuthenticationError(
            f"Gemini API authentication failed: {safe_msg}",
            error_code="api_auth_error",
        )
    if any(k in lowered for k in ("429", "rate limit", "resource exhausted", "quota")):
        return APIRateLimitError(
            f"Gemini API rate limit or quota exceeded: {safe_msg}",
            error_code="api_rate_limit",
        )
    return APIConnectionError(
        f"Gemini API connection error: {safe_msg}",
        error_code="api_connection_error",
    )


class GeminiEmbeddingService(Embeddings):
    """LangChain-compatible embedding wrapper over Google Gemini Embeddings API."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        batch_size: int = 64,
    ) -> None:
        self.model = model
        self.batch_size = batch_size
        self._doc_client = GoogleGenerativeAIEmbeddings(
            model=model,
            google_api_key=api_key,
            task_type="RETRIEVAL_DOCUMENT",
        )
        self._query_client = GoogleGenerativeAIEmbeddings(
            model=model,
            google_api_key=api_key,
            task_type="RETRIEVAL_QUERY",
        )

    @retry(
        retry=retry_if_exception(_is_transient_api_error),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        return self._doc_client.embed_documents(batch)

    @retry(
        retry=retry_if_exception(_is_transient_api_error),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def _embed_single_query(self, text: str) -> list[float]:
        return self._query_client.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of document chunks in safe batches."""
        if not texts:
            return []
        vectors: list[list[float]] = []
        try:
            for start in range(0, len(texts), self.batch_size):
                batch = texts[start : start + self.batch_size]
                vectors.extend(self._embed_batch(batch))
            return vectors
        except Exception as exc:
            logger.error("Embedding batch failed: %s", redact_secrets(str(exc)))
            raise classify_gemini_error(exc) from exc

    def embed_query(self, text: str) -> list[float]:
        """Embed a user search query using RETRIEVAL_QUERY task type."""
        try:
            return self._embed_single_query(text)
        except Exception as exc:
            logger.error("Query embedding failed: %s", redact_secrets(str(exc)))
            raise classify_gemini_error(exc) from exc
