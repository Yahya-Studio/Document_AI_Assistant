"""Base interface for document loaders."""

from abc import ABC, abstractmethod

from core.models import FileType, LoadedDocument


class BaseDocumentLoader(ABC):
    """Abstract base class for file-type-specific document loaders."""

    file_type: FileType

    @abstractmethod
    def load(self, filename: str, content: bytes) -> LoadedDocument:
        """Extract structured text sections from raw file bytes."""
