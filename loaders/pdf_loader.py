"""PDF document loader with page tracking and scanned-PDF (OCR) detection."""

import pymupdf

from core.exceptions import (
    CorruptedDocumentError,
    EmptyDocumentError,
    ScannedPDFNeedsOCRError,
)
from core.models import ExtractedSection, FileType, LoadedDocument
from loaders.base import BaseDocumentLoader


class PDFLoader(BaseDocumentLoader):
    """Extracts text per page from PDF files using PyMuPDF."""

    file_type = FileType.PDF
    _MIN_TOTAL_CHARS_THRESHOLD = 20
    _MIN_AVG_CHARS_PER_PAGE = 15.0

    def load(self, filename: str, content: bytes) -> LoadedDocument:
        try:
            doc = pymupdf.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise CorruptedDocumentError(
                f"Failed to open PDF '{filename}': {exc}",
                error_code="corrupted_document",
                details={"filename": filename},
            ) from exc

        try:
            if doc.is_encrypted and not doc.authenticate(""):
                raise CorruptedDocumentError(
                    f"PDF '{filename}' is password-protected or encrypted.",
                    error_code="encrypted_pdf",
                    details={"filename": filename},
                )

            total_pages = len(doc)
            if total_pages == 0:
                raise EmptyDocumentError(
                    f"PDF '{filename}' contains no pages.",
                    error_code="empty_document",
                    details={"filename": filename},
                )

            sections: list[ExtractedSection] = []
            total_text_chars = 0
            pages_with_images = 0

            for page_idx in range(total_pages):
                page = doc[page_idx]
                # Keep logical stream order (sort=False) so RTL Arabic word order is preserved
                raw_text = page.get_text("text", sort=False) or ""
                stripped = raw_text.strip()
                if stripped:
                    total_text_chars += len(stripped)
                    sections.append(
                        ExtractedSection(
                            text=raw_text,
                            page_number=page_idx + 1,
                        )
                    )
                if page.get_images(full=True):
                    pages_with_images += 1

            avg_chars = total_text_chars / total_pages
            has_minimal_text = (
                total_text_chars < self._MIN_TOTAL_CHARS_THRESHOLD
                or (pages_with_images > 0 and avg_chars < self._MIN_AVG_CHARS_PER_PAGE)
            )

            if has_minimal_text:
                if pages_with_images > 0:
                    raise ScannedPDFNeedsOCRError(
                        f"PDF '{filename}' appears to be scanned/image-based and requires OCR.",
                        error_code="scanned_pdf_needs_ocr",
                        details={
                            "filename": filename,
                            "total_pages": total_pages,
                            "pages_with_images": pages_with_images,
                        },
                    )
                raise EmptyDocumentError(
                    f"PDF '{filename}' contains no extractable text.",
                    error_code="empty_document",
                    details={"filename": filename},
                )

            return LoadedDocument(
                filename=filename,
                file_type=FileType.PDF,
                sections=sections,
                total_pages=total_pages,
            )
        finally:
            doc.close()
