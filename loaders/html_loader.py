"""HTML document loader using BeautifulSoup."""

from bs4 import BeautifulSoup

from core.exceptions import CorruptedDocumentError, EmptyDocumentError
from core.models import ExtractedSection, FileType, LoadedDocument
from loaders.base import BaseDocumentLoader
from loaders.text_loader import decode_text_bytes


class HTMLLoader(BaseDocumentLoader):
    """Extracts clean readable text from HTML files while stripping scripts and styles."""

    file_type = FileType.HTML
    _NOISE_TAGS: tuple[str, ...] = ("script", "style", "noscript", "svg", "template")

    def load(self, filename: str, content: bytes) -> LoadedDocument:
        raw_html = decode_text_bytes(filename, content)
        try:
            soup = BeautifulSoup(raw_html, "lxml")
        except Exception:
            try:
                soup = BeautifulSoup(raw_html, "html.parser")
            except Exception as exc:
                raise CorruptedDocumentError(
                    f"Failed to parse HTML '{filename}': {exc}",
                    error_code="corrupted_document",
                    details={"filename": filename},
                ) from exc

        for tag in soup(self._NOISE_TAGS):
            tag.decompose()

        # Format tables with pipe delimiters before extracting text
        for table in soup.find_all("table"):
            rows: list[str] = []
            for tr in table.find_all("tr"):
                cells = [
                    cell.get_text(" ", strip=True)
                    for cell in tr.find_all(["th", "td"])
                ]
                if any(cells):
                    rows.append(" | ".join(cells))
            table.replace_with("\n" + "\n".join(rows) + "\n")

        text = soup.get_text(separator="\n")
        if not text.strip():
            raise EmptyDocumentError(
                f"HTML '{filename}' contains no extractable text.",
                error_code="empty_document",
                details={"filename": filename},
            )

        return LoadedDocument(
            filename=filename,
            file_type=FileType.HTML,
            sections=[ExtractedSection(text=text)],
        )
