"""Persistent user preferences (language and light/dark theme) stored locally."""

import json
import os
from pathlib import Path
from typing import Any, Literal


def load_preferences(
    prefs_path: Path,
    default_language: Literal["ar", "en"] = "ar",
    default_theme: Literal["light", "dark"] = "light",
) -> dict[str, str]:
    """Load persisted language and theme preferences from disk."""
    defaults: dict[str, Any] = {
        "language": default_language,
        "theme": default_theme,
    }
    if not prefs_path.exists():
        return defaults
    try:
        data = json.loads(prefs_path.read_text(encoding="utf-8"))
        lang = data.get("language")
        theme = data.get("theme")
        return {
            "language": lang if lang in ("ar", "en") else default_language,
            "theme": theme if theme in ("light", "dark") else default_theme,
        }
    except (json.JSONDecodeError, OSError):
        return defaults


def save_preferences(
    prefs_path: Path,
    language: Literal["ar", "en"],
    theme: Literal["light", "dark"],
) -> None:
    """Persist user language and theme preferences atomically."""
    prefs_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = prefs_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps({"language": language, "theme": theme}, indent=2),
        encoding="utf-8",
    )
    os.replace(tmp_path, prefs_path)
