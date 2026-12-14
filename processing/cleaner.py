"""Text cleaning utilities preserving Arabic and English readability."""

import re
import unicodedata

# Strip ASCII control characters (except \n, \t) and invisible zero-width BOM/markers
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff]")
_HORIZONTAL_SPACE_RE = re.compile(r"[ \t\u00a0]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Normalize Unicode presentation forms and whitespace while keeping content intact."""
    if not text:
        return ""

    # NFKC turns legacy Arabic PDF presentation forms into standard searchable letters
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = _CONTROL_CHARS_RE.sub("", normalized)

    lines = [
        _HORIZONTAL_SPACE_RE.sub(" ", line).strip()
        for line in normalized.split("\n")
    ]
    joined = "\n".join(lines)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()
