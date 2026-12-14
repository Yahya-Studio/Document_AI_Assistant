"""Phase 2 verification tests: configuration, security, hashing, and file validation."""

import pytest

from config.settings import Settings
from core.exceptions import (
    ConfigurationError,
    FileTooLargeError,
    UnsupportedFileError,
)
from core.models import FileType
from utils.hashing import build_doc_id, compute_bytes_sha256
from utils.logger import redact_secrets
from utils.text_utils import detect_language, tokenize_bilingual
from utils.validators import validate_uploaded_file


def test_settings_chunking_validation():
    with pytest.raises(ValueError):
        Settings(chunk_size=500, chunk_overlap=500)


def test_settings_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = Settings(_env_file=None, gemini_api_key=None)
    assert settings.has_api_key() is False
    with pytest.raises(ConfigurationError):
        settings.get_api_key()


def test_secret_redaction():
    msg = "Failed with api_key=AIzaSyDummyKey12345678901234567 and AQ.Ab8RN6DummyToken123456789012345"
    redacted = redact_secrets(msg)
    assert "AIzaSyDummyKey" not in redacted
    assert "AQ.Ab8RN6DummyToken" not in redacted
    assert "[REDACTED]" in redacted


def test_hashing_deterministic():
    h1 = compute_bytes_sha256(b"hello world")
    h2 = compute_bytes_sha256(b"hello world")
    assert h1 == h2
    assert build_doc_id(h1).startswith("doc_")


def test_validate_uploaded_file_types():
    assert validate_uploaded_file("report.pdf", b"%PDF-1.4\n...", 5) == FileType.PDF
    assert validate_uploaded_file("notes.docx", b"PK\x03\x04...", 5) == FileType.DOCX
    assert validate_uploaded_file("readme.md", "# مرحبا".encode("utf-8"), 5) == FileType.MD
    assert validate_uploaded_file("plain.txt", b"Hello world", 5) == FileType.TXT
    assert validate_uploaded_file("page.html", b"<html><body>Hi</body></html>", 5) == FileType.HTML


def test_validate_uploaded_file_rejections():
    with pytest.raises(UnsupportedFileError):
        validate_uploaded_file("script.exe", b"MZ...", 5)
    with pytest.raises(UnsupportedFileError):
        validate_uploaded_file("fake.pdf", b"not a pdf", 5)
    with pytest.raises(UnsupportedFileError):
        validate_uploaded_file("empty.txt", b"", 5)
    with pytest.raises(FileTooLargeError):
        validate_uploaded_file("huge.txt", b"a" * (2 * 1024 * 1024), max_size_mb=1)


def test_language_detection_and_tokenization():
    assert detect_language("ما هي سياسة الإجازات السنوية؟") == "ar"
    assert detect_language("اشرح لي ال error debugging") == "ar"
    assert detect_language("What is the annual leave policy?") == "en"
    tokens = tokenize_bilingual("الإدارة الذكية للمستندات RAG system")
    assert "الاداره" in tokens
    assert "rag" in tokens
