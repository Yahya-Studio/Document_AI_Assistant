"""Factory for validating and loading supported document formats."""

from pathlib import Path

from core.models import FileType, LoadedDocument
from loaders.base import BaseDocumentLoader
from loaders.docx_loader import DocxLoader
from loaders.html_loader import HTMLLoader
from loaders.pdf_loader import PDFLoader
from loaders.text_loader import TextLoader
from utils.validators import validate_uploaded_file

_LOADERS: dict[FileType, BaseDocumentLoader] = {
    FileType.PDF: PDFLoader(),
    FileType.DOCX: DocxLoader(),
    FileType.TXT: TextLoader(FileType.TXT),
    FileType.MD: TextLoader(FileType.MD),
    FileType.HTML: HTMLLoader(),
}


def load_document(filename: str, content: bytes, max_size_mb: int = 25) -> LoadedDocument:
    """Validate an uploaded file and extract its text using the appropriate loader."""
    safe_name = Path(filename).name
    file_type = validate_uploaded_file(safe_name, content, max_size_mb=max_size_mb)
    loader = _LOADERS[file_type]
    return loader.load(safe_name, content)
