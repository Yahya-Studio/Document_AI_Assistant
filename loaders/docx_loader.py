"""Microsoft Word (.docx) loader preserving paragraphs, headings, and tables in order."""

import io
from zipfile import BadZipFile

from docx import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

from core.exceptions import CorruptedDocumentError, EmptyDocumentError
from core.models import ExtractedSection, FileType, LoadedDocument
from loaders.base import BaseDocumentLoader


class DocxLoader(BaseDocumentLoader):
    """Extracts paragraphs, headings, and tables in reading order from DOCX files."""

    file_type = FileType.DOCX

    @staticmethod
    def _format_table(table: Table) -> str:
        rows_text: list[str] = []
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            if any(cells):
                rows_text.append(" | ".join(cells))
        return "\n".join(rows_text)

    def load(self, filename: str, content: bytes) -> LoadedDocument:
        try:
            doc = DocxDocument(io.BytesIO(content))
        except (BadZipFile, ValueError, KeyError, Exception) as exc:
            raise CorruptedDocumentError(
                f"Failed to parse DOCX '{filename}': {exc}",
                error_code="corrupted_document",
                details={"filename": filename},
            ) from exc

        blocks: list[str] = []
        for child in doc.element.body.iterchildren():
            if isinstance(child, CT_P):
                para = Paragraph(child, doc)
                text = para.text.strip()
                if text:
                    style_name = (para.style.name or "").lower() if para.style else ""
                    if "heading" in style_name or "title" in style_name:
                        blocks.append(f"\n{text}")
                    else:
                        blocks.append(text)
            elif isinstance(child, CT_Tbl):
                table_text = self._format_table(Table(child, doc))
                if table_text:
                    blocks.append(table_text)

        combined = "\n\n".join(blocks).strip()
        if not combined:
            raise EmptyDocumentError(
                f"DOCX '{filename}' contains no extractable text.",
                error_code="empty_document",
                details={"filename": filename},
            )

        return LoadedDocument(
            filename=filename,
            file_type=FileType.DOCX,
            sections=[ExtractedSection(text=combined)],
        )
