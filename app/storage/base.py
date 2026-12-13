from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import BinaryIO, Protocol


@dataclass(slots=True)
class FileMetadata:
    """Metadata for an incoming file stream."""

    original_name: str
    content_type: str | None = None
    size_bytes: int | None = None
    # Domain-specific metadata (optional)
    exhibit_id: str | None = None
    group_id: str | None = None
    kind: str = "photo"
    extra: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class StoredFile:
    """Result of saving a file in storage."""

    file_id: str  # GUID/UUID or external storage ID
    storage_path: str  # local path / object key / URI
    original_name: str
    content_type: str | None = None
    size_bytes: int | None = None


class FileStorage(Protocol):
    """Storage contract.

    Implementations may store files locally, in S3-compatible storage, etc.
    The returned file_id/storage_path should be persisted in DB.
    """

    def save(
        self,
        stream: BinaryIO,
        metadata: FileMetadata,
        *,
        target_path: str | None = None,
    ) -> StoredFile:
        """Save file stream and return storage identifiers.

        Args:
            stream: Binary file stream (must be readable).
            metadata: File metadata.
            target_path: Optional user-defined path/key. If provided, implementation
                may use it as the destination (or validate/map it).
        """
        ...
