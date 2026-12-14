"""Domain-specific exception hierarchy for Document AI Assistant."""

from typing import Any


class DocumentAssistantError(Exception):
    """Base exception carrying a localization-friendly error_code."""

    def __init__(
        self,
        message: str,
        error_code: str = "internal_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}


class ConfigurationError(DocumentAssistantError):
    """Raised when required configuration or API credentials are missing/invalid."""

    def __init__(
        self,
        message: str,
        error_code: str = "configuration_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class UnsupportedFileError(DocumentAssistantError):
    """Raised when a file extension or signature is not supported."""

    def __init__(
        self,
        message: str,
        error_code: str = "unsupported_file",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class FileTooLargeError(DocumentAssistantError):
    """Raised when an uploaded file exceeds the configured maximum size."""

    def __init__(
        self,
        message: str,
        error_code: str = "file_too_large",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class EmptyDocumentError(DocumentAssistantError):
    """Raised when a document contains no extractable text."""

    def __init__(
        self,
        message: str,
        error_code: str = "empty_document",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class CorruptedDocumentError(DocumentAssistantError):
    """Raised when a document cannot be parsed due to corruption or invalid structure."""

    def __init__(
        self,
        message: str,
        error_code: str = "corrupted_document",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class ScannedPDFNeedsOCRError(DocumentAssistantError):
    """Raised when a PDF is image-based and requires OCR to extract text."""

    def __init__(
        self,
        message: str,
        error_code: str = "scanned_pdf_needs_ocr",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class DocumentProcessingError(DocumentAssistantError):
    """Raised when text cleaning, chunking, or indexing fails."""

    def __init__(
        self,
        message: str,
        error_code: str = "processing_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class VectorStoreError(DocumentAssistantError):
    """Raised on ChromaDB storage, query, or deletion errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "vectorstore_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class APIConnectionError(DocumentAssistantError):
    """Raised when the external Gemini API cannot be reached."""

    def __init__(
        self,
        message: str,
        error_code: str = "api_connection_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class APIRateLimitError(DocumentAssistantError):
    """Raised when Gemini API rate limits or quotas are exceeded."""

    def __init__(
        self,
        message: str,
        error_code: str = "api_rate_limit",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)


class APIAuthenticationError(DocumentAssistantError):
    """Raised when Gemini API rejects authentication credentials."""

    def __init__(
        self,
        message: str,
        error_code: str = "api_auth_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, error_code=error_code, details=details)
