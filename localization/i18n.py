"""Centralized bilingual localization manager (Arabic RTL / English LTR)."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

_LOCALIZATION_DIR = Path(__file__).parent


@lru_cache(maxsize=4)
def _load_locale(language: Literal["ar", "en"]) -> dict[str, Any]:
    path = _LOCALIZATION_DIR / f"{language}.json"
    if not path.exists():
        path = _LOCALIZATION_DIR / "ar.json"
    return json.loads(path.read_text(encoding="utf-8"))


class Translator:
    """Provides localized UI strings, error messages, and text direction metadata."""

    def __init__(self, language: Literal["ar", "en"] = "ar") -> None:
        self.language: Literal["ar", "en"] = language if language in ("ar", "en") else "ar"
        self._strings = _load_locale(self.language)

    @property
    def direction(self) -> Literal["rtl", "ltr"]:
        return "rtl" if self.language == "ar" else "ltr"

    @property
    def is_rtl(self) -> bool:
        return self.language == "ar"

    def t(self, key: str, **kwargs: Any) -> str:
        """Look up a localized string by dot-separated key and format placeholders."""
        node: Any = self._strings
        for part in key.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return key
        text = str(node)
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, ValueError):
                return text
        return text

    def translate_error(self, error_code: str, fallback: str | None = None) -> str:
        """Return localized error message for a domain error_code."""
        errors = self._strings.get("errors", {})
        if isinstance(errors, dict) and error_code in errors:
            return str(errors[error_code])
        return fallback or self.t("errors.internal_error")
