"""Синхронная SQLAlchemy-реализация репозиториев из app/db/contracts.py.

Закрывает замечания ревью:
1. Маппинг ID str <-> int на границе репозитория (converters.py).
2. get-or-create для Material внутри create_exhibit.
3. Резолв prompt_version_id ("v1" -> int id) внутри create_description.
4. Обязательный exhibit_id (int FK) с проверкой существования в create_photo_group.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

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
from app.db.converters import id_to_int, id_to_str, opt_id_to_str
from app.db.models import (
    Description,
    Exhibit,
    Material,
    Photo,
    PhotoGroup,
    PromptVersion,
)


class SQLAlchemyMuseumRepository(
    ExhibitRepository,
    PhotoGroupRepository,
    PhotoRepository,
    DescriptionRepository,
):
    """Репозиторий на SQLAlchemy Session (sync), совместимый с memory.py."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # ------------------------------------------------------------------
    # Внутренние хелперы
    # ------------------------------------------------------------------

    def _get_or_create_material(self, name: str) -> int:
        """Возвращает int id материала, создавая запись при отсутствии."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Название материала не может быть пустым")

        normalized = name.strip()
        stmt = select(Material).where(Material.name == normalized)
        material = self.session.execute(stmt).scalar_one_or_none()

        if material is not None:
            return material.id

        material = Material(name=normalized)
        self.session.add(material)
        try:
            self.session.flush()
        except IntegrityError:
            # Конкурентная вставка: кто-то успел создать раньше
            self.session.rollback()
            material = self.session.execute(stmt).scalar_one()

        return material.id

    def _resolve_prompt_version_id(self, version: str | None) -> int | None:
        """Резолвит строковую версию промпта ('v1') в int id из prompt_versions."""
        if version is None:
            return None

        if not isinstance(version, str) or not version.strip():
            raise ValueError("Версия промпта не может быть пустой")

        normalized = version.strip()
        stmt = select(PromptVersion).where(PromptVersion.version == normalized)
        prompt_version = self.session.execute(stmt).scalar_one_or_none()

        if prompt_version is None:
            raise ValueError(f"Версия промпта {normalized!r} не найдена")

        return prompt_version.id

    # ------------------------------------------------------------------
    # Мапперы ORM -> Record (int -> str)
    # ------------------------------------------------------------------

    @staticmethod
    def _to_exhibit_record(row: Exhibit) -> ExhibitRecord:
        return ExhibitRecord(
            id=id_to_str(row.id),
            title=row.title,
            category=row.category,
            material=row.material.name if row.material is not None else None,
            dimensions=row.dimensions,
            notes=row.notes,
            created_at=row.created_at,
        )

    @staticmethod
    def _to_photo_group_record(row: PhotoGroup) -> PhotoGroupRecord:
        return PhotoGroupRecord(
            id=id_to_str(row.id),
            exhibit_id=id_to_str(row.exhibit_id),
            source=row.source,
            created_at=row.created_at,
        )

    @staticmethod
    def _to_photo_record(row: Photo) -> PhotoRecord:
        return PhotoRecord(
            id=id_to_str(row.id),
            group_id=id_to_str(row.group_id),
            file_id=row.file_id,
            storage_path=row.storage_path,
            original_name=row.original_name,
            content_type=row.content_type,
            size_bytes=row.size_bytes,
            order_index=row.order_index,
            created_at=row.created_at,
        )

    @staticmethod
    def _to_description_record(row: Description) -> DescriptionRecord:
        return DescriptionRecord(
            id=id_to_str(row.id),
            group_id=id_to_str(row.group_id),
            prompt_version_id=opt_id_to_str(row.prompt_version_id),
            model_name=row.model_name,
            text=row.text,
            char_count=row.char_count,
            validation_issues=list(row.validation_issues or []),
            created_at=row.created_at,
        )

    # ------------------------------------------------------------------
    # Exhibits
    # ------------------------------------------------------------------

    def create_exhibit(self, data: ExhibitCreate) -> ExhibitRecord:
        material_id: int | None = None
        if data.material is not None:
            material_id = self._get_or_create_material(data.material)

        exhibit = Exhibit(
            title=data.title,
            category=data.category,
            material_id=material_id,
            dimensions=data.dimensions,
            notes=data.notes,
        )
        self.session.add(exhibit)
        self.session.flush()

        return self._to_exhibit_record(exhibit)

    def get_exhibit(self, exhibit_id: str) -> ExhibitRecord | None:
        pk = id_to_int(exhibit_id)
        row = self.session.get(Exhibit, pk)
        return self._to_exhibit_record(row) if row is not None else None

    # ------------------------------------------------------------------
    # Photo groups (обязательный exhibit_id + проверка FK)
    # ------------------------------------------------------------------

    def create_photo_group(self, data: PhotoGroupCreate) -> PhotoGroupRecord:
        exhibit_pk = id_to_int(data.exhibit_id)
        exhibit = self.session.get(Exhibit, exhibit_pk)
        if exhibit is None:
            raise ValueError(f"Экспонат id={data.exhibit_id} не найден")

        group = PhotoGroup(
            exhibit_id=exhibit_pk,
            source=data.source,
        )
        self.session.add(group)
        self.session.flush()

        return self._to_photo_group_record(group)

    def get_photo_group(self, group_id: str) -> PhotoGroupRecord | None:
        pk = id_to_int(group_id)
        row = self.session.get(PhotoGroup, pk)
        return self._to_photo_group_record(row) if row is not None else None

    # ------------------------------------------------------------------
    # Photos
    # ------------------------------------------------------------------

    def create_photos(self, items: list[PhotoCreate]) -> list[PhotoRecord]:
        orm_rows: list[Photo] = []

        for item in items:
            group_pk = id_to_int(item.group_id)
            if self.session.get(PhotoGroup, group_pk) is None:
                raise ValueError(f"PhotoGroup id={item.group_id} не найден")

            photo = Photo(
                group_id=group_pk,
                file_id=item.file_id,
                storage_path=item.storage_path,
                original_name=item.original_name,
                content_type=item.content_type,
                size_bytes=item.size_bytes,
                order_index=item.order_index,
            )
            self.session.add(photo)
            orm_rows.append(photo)

        self.session.flush()
        return [self._to_photo_record(row) for row in orm_rows]

    def list_photos_by_group(self, group_id: str) -> list[PhotoRecord]:
        group_pk = id_to_int(group_id)
        stmt = (
            select(Photo)
            .where(Photo.group_id == group_pk)
            .order_by(Photo.order_index, Photo.id)
        )
        rows = self.session.execute(stmt).scalars().all()
        return [self._to_photo_record(row) for row in rows]

    # ------------------------------------------------------------------
    # Descriptions (резолв prompt_version_id + проверка group_id)
    # ------------------------------------------------------------------

    def create_description(self, data: DescriptionCreate) -> DescriptionRecord:
        group_pk = id_to_int(data.group_id)
        group = self.session.get(PhotoGroup, group_pk)
        if group is None:
            raise ValueError(f"PhotoGroup id={data.group_id} не найден")

        prompt_pk = self._resolve_prompt_version_id(data.prompt_version_id)

        description = Description(
            exhibit_id=group.exhibit_id,
            group_id=group_pk,
            prompt_version_id=prompt_pk,
            model_name=data.model_name,
            text=data.text,
            char_count=data.char_count,
            validation_issues=list(data.validation_issues),
        )
        self.session.add(description)
        self.session.flush()

        return self._to_description_record(description)

        

    def get_description(self, description_id: str) -> DescriptionRecord | None:
        pk = id_to_int(description_id)
        row = self.session.get(Description, pk)
        return self._to_description_record(row) if row is not None else None

    # ------------------------------------------------------------------
    # Protocol-compatible dispatcher (как в memory.py)
    # ------------------------------------------------------------------

    def create(self, data):  # type: ignore[override]
        if isinstance(data, ExhibitCreate):
            return self.create_exhibit(data)
        if isinstance(data, PhotoGroupCreate):
            return self.create_photo_group(data)
        if isinstance(data, DescriptionCreate):
            return self.create_description(data)
        raise TypeError(f"Unsupported create() payload type: {type(data)!r}")

    def get(self, entity_id: str):  # type: ignore[override]
        return (
            self.get_exhibit(entity_id)
            or self.get_photo_group(entity_id)
            or self.get_description(entity_id)
        )

    def create_many(self, items: list[PhotoCreate]) -> list[PhotoRecord]:  # type: ignore[override]
        return self.create_photos(items)

    def list_by_group(self, group_id: str) -> list[PhotoRecord]:  # type: ignore[override]
        return self.list_photos_by_group(group_id)