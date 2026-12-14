"""Secure structured logging with automatic secret redaction."""

import logging
import os
import re
from typing import Iterable

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"AQ\.[0-9A-Za-z\-_]{20,}"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)([^\s,;\"']+)"),
    re.compile(r"(?i)(bearer\s+)([0-9A-Za-z\-_.]+)"),
)


def redact_secrets(text: str, extra_secrets: Iterable[str] = ()) -> str:
    """Redact API keys and credentials from log messages and error strings."""
    sanitized = text
    for secret in extra_secrets:
        if secret and len(secret) > 6:
            sanitized = sanitized.replace(secret, "[REDACTED]")
    for pattern in _SECRET_PATTERNS:
        if pattern.groups >= 2:
            sanitized = pattern.sub(r"\1[REDACTED]", sanitized)
        else:
            sanitized = pattern.sub("[REDACTED]", sanitized)
    return sanitized


class SecretRedactionFilter(logging.Filter):
    """Logging filter that strips potential API secrets from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        env_key = os.getenv("GEMINI_API_KEY", "")
        extras = (env_key,) if env_key else ()
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg, extras)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(str(arg), extras) if isinstance(arg, str) else arg
                    for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(str(v), extras) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def get_logger(name: str, level: str | None = None) -> logging.Logger:
    """Create or retrieve a configured logger with secret redaction enabled."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactionFilter())
        logger.addHandler(handler)
        logger.propagate = False

    target_level = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    logger.setLevel(getattr(logging, target_level, logging.INFO))
    return logger
