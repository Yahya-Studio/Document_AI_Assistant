"""Phase 3 tests: document loaders, OCR detection, text cleaning, and chunking."""

import io

import docx
import pymupdf
import pytest

from core.exceptions import (
    CorruptedDocumentError,
    EmptyDocumentError,
    ScannedPDFNeedsOCRError,
)
from core.models import FileType
from loaders.factory import load_document
from processing.chunker import DocumentChunker
from processing.cleaner import clean_text


def _make_text_pdf(pages_html: list[str]) -> bytes:
    css = """
    @font-face {
        font-family: DejaVuArabic;
        src: url("/usr/share/fonts/TTF/DejaVuSans.ttf");
    }
    body { font-family: DejaVuArabic, sans-serif; font-size: 12pt; }
    """
    doc = pymupdf.open()
    for html in pages_html:
        page = doc.new_page()
        page.insert_htmlbox(pymupdf.Rect(50, 50, 540, 750), html, css=css)
    data = doc.tobytes()
    doc.close()
    return data


def _make_scanned_pdf() -> bytes:
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 200), False)
    pix.clear_with(255)
    img_bytes = pix.tobytes("png")
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(20, 20, 220, 220), stream=img_bytes)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes() -> bytes:
    document = docx.Document()
    document.add_heading("سياسة العمل عن بعد", level=1)
    document.add_paragraph("يُسمح بالعمل عن بعد يومين أسبوعيًا للموظفين المؤهلين.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Department"
    table.cell(0, 1).text = "Allowance"
    table.cell(1, 0).text = "Engineering"
    table.cell(1, 1).text = "3 days"
    document.add_paragraph("Final policy note in English.")
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_pdf_loader_multilingual_and_page_numbers():
    pdf_bytes = _make_text_pdf(
        [
            "<p dir='rtl'>تقرير الذكاء الاصطناعي للمستندات العربية في الصفحة الأولى.</p>",
            "<p>Second page explains retrieval augmented generation and citations.</p>",
        ]
    )
    loaded = load_document("guide.pdf", pdf_bytes)
    assert loaded.file_type == FileType.PDF
    assert loaded.total_pages == 2
    assert len(loaded.sections) == 2
    assert loaded.sections[0].page_number == 1
    assert loaded.sections[1].page_number == 2
    cleaned_p1 = clean_text(loaded.sections[0].text)
    assert "تقرير الذكاء الاصطناعي" in cleaned_p1
    assert "الصفحة" in cleaned_p1
    assert "retrieval augmented generation" in loaded.sections[1].text.lower()


def test_pdf_loader_detects_scanned_pdf_needs_ocr():
    scanned_bytes = _make_scanned_pdf()
    with pytest.raises(ScannedPDFNeedsOCRError) as exc_info:
        load_document("scanned.pdf", scanned_bytes)
    assert exc_info.value.error_code == "scanned_pdf_needs_ocr"


def test_pdf_loader_corrupted_bytes():
    with pytest.raises(CorruptedDocumentError):
        load_document("broken.pdf", b"%PDF-1.4\nnot-valid-xref-corrupted-body")


def test_docx_loader_headings_paragraphs_and_tables_order():
    docx_bytes = _make_docx_bytes()
    loaded = load_document("policy.docx", docx_bytes)
    text = loaded.sections[0].text
    assert "سياسة العمل عن بعد" in text
    assert "Engineering | 3 days" in text
    assert text.index("سياسة العمل عن بعد") < text.index("Engineering | 3 days")
    assert text.index("Engineering | 3 days") < text.index("Final policy note")


def test_txt_and_md_loaders_with_arabic_encodings():
    arabic_text = "مرحبًا بكم في المساعد الذكي للمستندات.\nيدعم النظام اللغتين العربية والإنجليزية."
    loaded_utf8 = load_document("notes.txt", arabic_text.encode("utf-8"))
    assert "المساعد الذكي" in loaded_utf8.sections[0].text

    loaded_cp1256 = load_document("legacy.txt", arabic_text.encode("cp1256", errors="ignore"))
    assert "للمستندات" in loaded_cp1256.sections[0].text

    md_content = "# Architecture\n\n- Retrieval\n- Generation\n\n## العربية\nدعم كامل."
    loaded_md = load_document("arch.md", md_content.encode("utf-8"))
    assert loaded_md.file_type == FileType.MD
    assert "Architecture" in loaded_md.sections[0].text

    with pytest.raises(EmptyDocumentError):
        load_document("blank.txt", b"   \n\t  ")


def test_html_loader_strips_noise_and_keeps_tables():
    html = """
    <html>
      <head><style>body { color: red; }</style><script>alert('xss');</script></head>
      <body>
        <h1>دليل النظام</h1>
        <p>هذا نص عربي داخل صفحة HTML.</p>
        <table><tr><th>Key</th><th>Value</th></tr><tr><td>RAG</td><td>Enabled</td></tr></table>
      </body>
    </html>
    """
    loaded = load_document("page.html", html.encode("utf-8"))
    text = loaded.sections[0].text
    assert "alert" not in text
    assert "color: red" not in text
    assert "دليل النظام" in text
    assert "RAG | Enabled" in text


def test_cleaner_and_chunker_metadata():
    raw = "مرحباً\u200b   بالعالم\r\n\r\n\r\nParagraph two.\x00"
    cleaned = clean_text(raw)
    assert "\u200b" not in cleaned
    assert "\x00" not in cleaned
    assert "\n\n\n" not in cleaned

    pdf_bytes = _make_text_pdf(
        [
            "<p>" + ("Sentence about vector databases and embeddings. " * 25) + "</p>",
            "<p>" + ("مقطع عربي يشرح آلية تقسيم النصوص وحفظ البيانات الوصفية. " * 15) + "</p>",
        ]
    )
    loaded = load_document("manual.pdf", pdf_bytes)
    chunker = DocumentChunker(chunk_size=300, chunk_overlap=50)
    chunks = chunker.chunk_document(loaded, doc_id="doc_abc123")

    assert len(chunks) >= 3
    assert all(len(c.text) <= 300 for c in chunks)
    assert chunks[0].metadata.doc_id == "doc_abc123"
    assert chunks[0].metadata.filename == "manual.pdf"
    assert chunks[0].metadata.file_type == "pdf"
    assert chunks[0].metadata.page_number == 1
    assert "(p. 1)" in chunks[0].metadata.source
    assert any(c.metadata.page_number == 2 and c.metadata.language == "ar" for c in chunks)
