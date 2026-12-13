from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import BinaryIO

from app.storage.base import FileMetadata, FileStorage, StoredFile


class LocalFileStorage(FileStorage):
    """Simple local filesystem storage implementation.

    This is a temporary implementation for MVP/local development.
    A remote object-storage implementation can replace it later using the same contract.
    """

    def __init__(self, base_dir: str | Path = "data/uploads"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        stream: BinaryIO,
        metadata: FileMetadata,
        *,
        target_path: str | None = None,
    ) -> StoredFile:
        file_id = str(uuid.uuid4())
        safe_name = self._sanitize_filename(metadata.original_name or "upload.bin")

        if target_path:
            relative = Path(self._sanitize_user_path(target_path))
            destination = (self.base_dir / relative).resolve()
            self._ensure_within_base(destination)
        else:
            destination = (self.base_dir / file_id[:2] / file_id[2:4] / f"{file_id}_{safe_name}").resolve()
            self._ensure_within_base(destination)

        destination.parent.mkdir(parents=True, exist_ok=True)

        size = 0
        with destination.open("wb") as out:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                size += len(chunk)

        storage_path = str(destination.relative_to(self.base_dir.resolve())).replace("\\", "/")
        return StoredFile(
            file_id=file_id,
            storage_path=storage_path,
            original_name=metadata.original_name,
            content_type=metadata.content_type,
            size_bytes=size,
        )

    def _ensure_within_base(self, destination: Path) -> None:
        base = self.base_dir.resolve()
        if base not in destination.parents and destination != base:
            # On Windows, also guard via commonpath semantics.
            try:
                destination.relative_to(base)
            except ValueError as exc:
                raise ValueError("Недопустимый путь сохранения файла (вне базовой директории).") from exc

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        name = Path(name).name
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
        return name or "upload.bin"

    @staticmethod
    def _sanitize_user_path(path: str) -> str:
        # Normalize separators and remove leading slashes to keep path relative.
        normalized = path.replace("\\", "/").lstrip("/")
        parts = []
        for part in normalized.split("/"):
            if not part or part == ".":
                continue
            if part == "..":
                raise ValueError("Путь не должен содержать '..'.")
            parts.append(LocalFileStorage._sanitize_filename(part))
        if not parts:
            raise ValueError("Путь сохранения файла пустой после нормализации.")
        return "/".join(parts)
