"""Plain text (.txt) and Markdown (.md) loaders with multilingual encoding detection."""

from core.exceptions import CorruptedDocumentError, EmptyDocumentError
from core.models import ExtractedSection, FileType, LoadedDocument
from loaders.base import BaseDocumentLoader

_TEXT_ENCODINGS: tuple[str, ...] = ("utf-8-sig", "utf-8", "cp1256", "iso-8859-6")


def decode_text_bytes(filename: str, content: bytes) -> str:
    """Decode raw text bytes trying UTF-16 (with BOM), UTF-8, and Arabic encodings."""
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return content.decode("utf-16")
        except UnicodeDecodeError:
            pass
    for encoding in _TEXT_ENCODINGS:
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CorruptedDocumentError(
        f"Unable to decode text file '{filename}' with supported encodings.",
        error_code="corrupted_document",
        details={"filename": filename},
    )


class TextLoader(BaseDocumentLoader):
    """Loader for plain text (.txt) and Markdown (.md) files."""

    def __init__(self, file_type: FileType = FileType.TXT) -> None:
        self.file_type = file_type

    def load(self, filename: str, content: bytes) -> LoadedDocument:
        text = decode_text_bytes(filename, content)
        if not text.strip():
            raise EmptyDocumentError(
                f"File '{filename}' is empty.",
                error_code="empty_document",
                details={"filename": filename},
            )
        return LoadedDocument(
            filename=filename,
            file_type=self.file_type,
            sections=[ExtractedSection(text=text)],
        )
