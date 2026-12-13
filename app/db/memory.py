from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from app.db.contracts import (
    DescriptionCreate,
    DescriptionRecord,
    DescriptionRepository,
    ExhibitCreate,
    ExhibitRecord,
    ExhibitRepository,
    PhotoCreate,
    PhotoGroupCreate,
    PhotoGroupRecord,
    PhotoGroupRepository,
    PhotoRecord,
    PhotoRepository,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid4())


@dataclass
class InMemoryMuseumRepository(
    ExhibitRepository, PhotoGroupRepository, PhotoRepository, DescriptionRepository
):
    """Temporary in-memory implementation of DB contracts.

    Useful for API development and tests before SQLAlchemy repositories are ready.
    """

    exhibits: dict[str, ExhibitRecord] = field(default_factory=dict)
    photo_groups: dict[str, PhotoGroupRecord] = field(default_factory=dict)
    photos_by_group: dict[str, list[PhotoRecord]] = field(default_factory=dict)
    descriptions: dict[str, DescriptionRecord] = field(default_factory=dict)

    # Exhibits
    def create_exhibit(self, data: ExhibitCreate) -> ExhibitRecord:
        rec = ExhibitRecord(**asdict(data), id=_new_id(), created_at=_now())
        self.exhibits[rec.id] = rec
        return rec

    def get_exhibit(self, exhibit_id: str) -> ExhibitRecord | None:
        return self.exhibits.get(exhibit_id)

    # Photo groups
    def create_photo_group(self, data: PhotoGroupCreate) -> PhotoGroupRecord:
        rec = PhotoGroupRecord(**asdict(data), id=_new_id(), created_at=_now())
        self.photo_groups[rec.id] = rec
        return rec

    def get_photo_group(self, group_id: str) -> PhotoGroupRecord | None:
        return self.photo_groups.get(group_id)

    # Photos
    def create_photos(self, items: list[PhotoCreate]) -> list[PhotoRecord]:
        records: list[PhotoRecord] = []
        for item in items:
            rec = PhotoRecord(**asdict(item), id=_new_id(), created_at=_now())
            records.append(rec)
            self.photos_by_group.setdefault(rec.group_id, []).append(rec)
        return records

    def list_photos_by_group(self, group_id: str) -> list[PhotoRecord]:
        return list(self.photos_by_group.get(group_id, []))

    # Descriptions
    def create_description(self, data: DescriptionCreate) -> DescriptionRecord:
        rec = DescriptionRecord(**asdict(data), id=_new_id(), created_at=_now())
        self.descriptions[rec.id] = rec
        return rec

    def get_description(self, description_id: str) -> DescriptionRecord | None:
        return self.descriptions.get(description_id)

    # Protocol-compatible method names (single-method repositories)
    def create(self, data):  # type: ignore[override]
        if isinstance(data, ExhibitCreate):
            return self.create_exhibit(data)
        if isinstance(data, PhotoGroupCreate):
            return self.create_photo_group(data)
        if isinstance(data, DescriptionCreate):
            return self.create_description(data)
        raise TypeError(f"Unsupported create() payload type: {type(data)!r}")

    def get(self, entity_id: str):  # type: ignore[override]
        # Ambiguous by design for a generic dispatcher; explicit methods are preferred.
        return (
            self.get_exhibit(entity_id)
            or self.get_photo_group(entity_id)
            or self.get_description(entity_id)
        )

    def create_many(self, items: list[PhotoCreate]) -> list[PhotoRecord]:  # type: ignore[override]
        return self.create_photos(items)

    def list_by_group(self, group_id: str) -> list[PhotoRecord]:  # type: ignore[override]
        return self.list_photos_by_group(group_id)
