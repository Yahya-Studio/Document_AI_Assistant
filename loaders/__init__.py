"""Document loaders package."""

from loaders.base import BaseDocumentLoader
from loaders.docx_loader import DocxLoader
from loaders.factory import load_document
from loaders.html_loader import HTMLLoader
from loaders.pdf_loader import PDFLoader
from loaders.text_loader import TextLoader

__all__ = [
    "BaseDocumentLoader",
    "DocxLoader",
    "HTMLLoader",
    "PDFLoader",
    "TextLoader",
    "load_document",
]
