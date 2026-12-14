"""Hashing utilities for document deduplication and deterministic IDs."""

import hashlib
from pathlib import Path


def compute_bytes_sha256(data: bytes) -> str:
    """Compute SHA-256 hex digest for in-memory file bytes."""
    return hashlib.sha256(data).hexdigest()


def compute_file_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest for a file on disk using streaming reads."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_doc_id(file_hash: str) -> str:
    """Create a short, deterministic document ID from content hash."""
    return f"doc_{file_hash[:16]}"
