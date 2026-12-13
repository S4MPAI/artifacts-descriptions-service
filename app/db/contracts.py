from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(slots=True)
class ExhibitCreate:
    title: str
    category: str | None = None
    material: str | None = None
    dimensions: str | None = None
    notes: str | None = None


@dataclass(slots=True)
class ExhibitRecord(ExhibitCreate):
    id: str = ""
    created_at: datetime | None = None


@dataclass(slots=True)
class PhotoGroupCreate:
    exhibit_id: str
    source: str | None = None


@dataclass(slots=True)
class PhotoGroupRecord(PhotoGroupCreate):
    id: str = ""
    created_at: datetime | None = None


@dataclass(slots=True)
class PhotoCreate:
    group_id: str
    file_id: str  # GUID from storage
    storage_path: str  # path/key/uri from storage (also stored in DB)
    original_name: str
    content_type: str | None = None
    size_bytes: int | None = None
    order_index: int | None = None


@dataclass(slots=True)
class PhotoRecord(PhotoCreate):
    id: str = ""
    created_at: datetime | None = None


@dataclass(slots=True)
class DescriptionCreate:
    group_id: str
    prompt_version_id: str | None
    model_name: str
    text: str
    char_count: int
    validation_issues: list[str]


@dataclass(slots=True)
class DescriptionRecord(DescriptionCreate):
    id: str = ""
    created_at: datetime | None = None


class ExhibitRepository(Protocol):
    def create(self, data: ExhibitCreate) -> ExhibitRecord: ...
    def get(self, exhibit_id: str) -> ExhibitRecord | None: ...


class PhotoGroupRepository(Protocol):
    def create(self, data: PhotoGroupCreate) -> PhotoGroupRecord: ...
    def get(self, group_id: str) -> PhotoGroupRecord | None: ...


class PhotoRepository(Protocol):
    def create_many(self, items: list[PhotoCreate]) -> list[PhotoRecord]: ...
    def list_by_group(self, group_id: str) -> list[PhotoRecord]: ...


class DescriptionRepository(Protocol):
    def create(self, data: DescriptionCreate) -> DescriptionRecord: ...
    def get(self, description_id: str) -> DescriptionRecord | None: ...
