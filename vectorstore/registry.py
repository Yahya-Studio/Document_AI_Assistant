"""Persistent JSON registry tracking uploaded documents and processing status."""

import json
import os
from pathlib import Path

from core.models import DocumentRecord


class DocumentRegistry:
    """Thread/process-safe atomic JSON store for DocumentRecord items."""

    def __init__(self, registry_path: Path) -> None:
        self.registry_path = registry_path
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

    def _read_all(self) -> dict[str, DocumentRecord]:
        if not self.registry_path.exists():
            return {}
        try:
            raw = self.registry_path.read_text(encoding="utf-8").strip()
            if not raw:
                return {}
            data = json.loads(raw)
            return {
                doc_id: DocumentRecord.model_validate(item)
                for doc_id, item in data.items()
            }
        except (json.JSONDecodeError, ValueError):
            return {}

    def _write_all(self, records: dict[str, DocumentRecord]) -> None:
        payload = {
            doc_id: record.model_dump(mode="json")
            for doc_id, record in records.items()
        }
        tmp_path = self.registry_path.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_path, self.registry_path)

    def list_records(self) -> list[DocumentRecord]:
        """Return all document records sorted newest-first by uploaded_at."""
        records = list(self._read_all().values())
        records.sort(key=lambda r: r.uploaded_at, reverse=True)
        return records

    def get_by_doc_id(self, doc_id: str) -> DocumentRecord | None:
        """Look up a record by document ID."""
        return self._read_all().get(doc_id)

    def get_by_hash(self, file_hash: str) -> DocumentRecord | None:
        """Look up a record by file SHA-256 hash."""
        for record in self._read_all().values():
            if record.file_hash == file_hash:
                return record
        return None

    def upsert(self, record: DocumentRecord) -> None:
        """Insert or update a document record."""
        records = self._read_all()
        records[record.doc_id] = record
        self._write_all(records)

    def delete(self, doc_id: str) -> bool:
        """Remove a document record by doc_id. Returns True if it existed."""
        records = self._read_all()
        if doc_id not in records:
            return False
        del records[doc_id]
        self._write_all(records)
        return True
