"""Shared utility helpers."""

from utils.hashing import build_doc_id, compute_bytes_sha256, compute_file_sha256
from utils.logger import get_logger, redact_secrets
from utils.preferences import load_preferences, save_preferences
from utils.text_utils import detect_language, normalize_arabic_for_search, tokenize_bilingual
from utils.validators import (
    validate_file_extension,
    validate_file_signature,
    validate_file_size,
    validate_uploaded_file,
)

__all__ = [
    "build_doc_id",
    "compute_bytes_sha256",
    "compute_file_sha256",
    "detect_language",
    "get_logger",
    "load_preferences",
    "normalize_arabic_for_search",
    "redact_secrets",
    "save_preferences",
    "tokenize_bilingual",
    "validate_file_extension",
    "validate_file_signature",
    "validate_file_size",
    "validate_uploaded_file",
]
