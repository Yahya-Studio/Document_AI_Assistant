"""Text language detection and bilingual tokenization helpers."""

import re
from typing import Literal

_ARABIC_CHAR_RE = re.compile(
    r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]"
)
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)


def detect_language(text: str, default: Literal["ar", "en"] = "ar") -> Literal["ar", "en"]:
    """Detect whether text is Arabic (including Arabic with English technical terms) or English."""
    if not text or not text.strip():
        return default
    arabic_count = len(_ARABIC_CHAR_RE.findall(text))
    latin_count = len(_LATIN_CHAR_RE.findall(text))
    if arabic_count == 0 and latin_count == 0:
        return default
    if arabic_count == 0:
        return "en"
    # Mixed queries like "اشرح لي ال error debugging" are Arabic questions with English terms
    if arabic_count >= 3 or arabic_count >= latin_count:
        return "ar"
    return "en"


def normalize_arabic_for_search(text: str) -> str:
    """Normalize Arabic variants and remove diacritics strictly for keyword matching."""
    cleaned = _ARABIC_DIACRITICS_RE.sub("", text)
    cleaned = re.sub(r"[أإآٱ]", "ا", cleaned)
    cleaned = cleaned.replace("ى", "ي").replace("ة", "ه")
    return cleaned


def tokenize_bilingual(text: str) -> list[str]:
    """Tokenize Arabic and English text for BM25 keyword retrieval and metrics."""
    normalized = normalize_arabic_for_search(text.lower())
    return [tok for tok in _TOKEN_RE.findall(normalized) if len(tok) > 1 or tok.isdigit()]
