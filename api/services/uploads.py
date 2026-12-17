"""Temporary, opaque-ID staging for browser uploads."""

from __future__ import annotations

import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from config.settings import settings
from ingestion.document_loader import SUPPORTED_EXTENSIONS

_UPLOAD_TTL_SECONDS = 24 * 60 * 60
_READ_CHUNK_SIZE = 1024 * 1024
_TEMP_DIRECTORY = tempfile.TemporaryDirectory(prefix="rag-knowledge-uploads-")


@dataclass
class StagedUpload:
    upload_id: str
    client_id: str
    name: str
    path: Path
    status: str = "Uploaded"
    error: str | None = None
    chunks_added: int | None = None
    updated_at: float = field(default_factory=time.monotonic)

    def as_response(self) -> dict:
        return {
            "upload_id": self.upload_id,
            "name": self.name,
            "status": self.status,
            "error": self.error,
            "chunks_added": self.chunks_added,
        }


class UploadRegistry:
    """Keep staged file bytes outside the project and resolve only owned IDs."""

    def __init__(self) -> None:
        self._directory = Path(_TEMP_DIRECTORY.name)
        self._uploads: dict[str, StagedUpload] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _safe_name(filename: str | None) -> str:
        normalized = (filename or "").replace("\\", "/")
        name = Path(normalized).name
        if not name or name in {".", ".."}:
            raise ValueError("The uploaded file must have a filename.")
        if Path(name).suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                "Unsupported file type. Upload PDF, DOCX, TXT, MD, or CSV files."
            )
        return name

    async def stage(self, client_id: str, upload: UploadFile) -> StagedUpload:
        name = self._safe_name(upload.filename)
        maximum_bytes = settings.max_upload_mb * 1024 * 1024
        upload_id = uuid4().hex
        destination = self._directory / f"{upload_id}{Path(name).suffix.lower()}"
        total_bytes = 0

        try:
            with destination.open("xb") as staged_file:
                while True:
                    chunk = await upload.read(_READ_CHUNK_SIZE)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > maximum_bytes:
                        raise ValueError(
                            f"{name} exceeds the {settings.max_upload_mb} MB per-file limit."
                        )
                    staged_file.write(chunk)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()

        if total_bytes == 0:
            destination.unlink(missing_ok=True)
            raise ValueError(f"{name} is empty.")

        record = StagedUpload(
            upload_id=upload_id,
            client_id=client_id,
            name=name,
            path=destination,
        )
        with self._lock:
            self._prune_expired()
            self._uploads[upload_id] = record
        return record

    def get_owned(self, client_id: str, upload_id: str) -> StagedUpload | None:
        with self._lock:
            self._prune_expired()
            record = self._uploads.get(upload_id)
            if record is None or record.client_id != client_id:
                return None
            return record

    def list_owned(self, client_id: str) -> list[dict]:
        with self._lock:
            self._prune_expired()
            return [
                record.as_response()
                for record in self._uploads.values()
                if record.client_id == client_id and record.status != "Indexed"
            ]

    def update(
        self,
        record: StagedUpload,
        *,
        status: str,
        error: str | None = None,
        chunks_added: int | None = None,
        remove_file: bool = False,
    ) -> None:
        with self._lock:
            record.status = status
            record.error = error
            record.chunks_added = chunks_added
            record.updated_at = time.monotonic()
            if remove_file:
                record.path.unlink(missing_ok=True)

    def _prune_expired(self) -> None:
        cutoff = time.monotonic() - _UPLOAD_TTL_SECONDS
        expired_ids = [
            upload_id
            for upload_id, record in self._uploads.items()
            if record.updated_at < cutoff
        ]
        for upload_id in expired_ids:
            record = self._uploads.pop(upload_id)
            record.path.unlink(missing_ok=True)


upload_registry = UploadRegistry()
indexing_lock = threading.Lock()
