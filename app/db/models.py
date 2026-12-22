"""SQLAlchemy 2.0 модели для сервиса описаний музейных предметов.

Схема нормализована до 3NF:
- materials — словарь материалов (устраняет дублирование строки material);
- prompt_versions — версии промтов (устраняет дублирование текста промта);
- evaluations — служебная таблица для сравнения моделей (см. docs/).

Совместимость с app/db/contracts.py:
- в контрактах id: str — в БД id: int, преобразование делает репозиторий;
- в контрактах material: str | None — в БД material_id: int | None FK -> materials.id,
  get-or-create материала делает репозиторий;
- в контрактах *_id: str — в БД *_id: int, преобразование делает репозиторий.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    """Timezone-aware UTC. datetime.utcnow() deprecated в Python 3.12+."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей. Через Base.metadata Alembic видит схему."""


# ---------------------------------------------------------------------------
# Словари
# ---------------------------------------------------------------------------

class Material(Base):
    """Справочник материалов. Хранит названия один раз, не дублирует по экспонатам."""

    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    def __repr__(self) -> str:
        return f"<Material id={self.id} name={self.name!r}>"


class PromptVersion(Base):
    """Версии промтов. Текст промта хранится один раз, в описаниях — только FK."""

    __tablename__ = "prompt_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


# ---------------------------------------------------------------------------
# Основные сущности
# ---------------------------------------------------------------------------

class Exhibit(Base):
    """Музейный предмет (экспонат)."""

    __tablename__ = "exhibits"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    material_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("materials.id", ondelete="SET NULL"), index=True
    )
    dimensions: Mapped[Optional[str]] = mapped_column(String(200))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    material: Mapped[Optional["Material"]] = relationship(lazy="joined")
    photo_groups: Mapped[list["PhotoGroup"]] = relationship(
        back_populates="exhibit", cascade="all, delete-orphan"
    )


class PhotoGroup(Base):
    """Группа фотографий одного предмета (3–6 штук с разных ракурсов)."""

    __tablename__ = "photo_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    exhibit_id: Mapped[int] = mapped_column(
        ForeignKey("exhibits.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    exhibit: Mapped["Exhibit"] = relationship(back_populates="photo_groups")
    photos: Mapped[list["Photo"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )
    descriptions: Mapped[list["Description"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class Photo(Base):
    """Одна фотография. Метаданные файла + порядок в группе."""

    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("photo_groups.id", ondelete="CASCADE"), index=True, nullable=False
    )
    file_id: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_name: Mapped[str] = mapped_column(String(300), nullable=False)
    content_type: Mapped[Optional[str]] = mapped_column(String(100))
    size_bytes: Mapped[Optional[int]] = mapped_column(Integer)
    order_index: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    group: Mapped["PhotoGroup"] = relationship(back_populates="photos")

    __table_args__ = (
        CheckConstraint(
            "size_bytes IS NULL OR size_bytes >= 0",
            name="ck_photo_size_nonneg",
        ),
    )


class Description(Base):
    """Сгенерированное описание предмета по группе фото."""

    __tablename__ = "descriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    exhibit_id: Mapped[int] = mapped_column(
        ForeignKey("exhibits.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    group_id: Mapped[int] = mapped_column(
        ForeignKey("photo_groups.id", ondelete="CASCADE"), index=True, nullable=False
    )
    prompt_version_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("prompt_versions.id", ondelete="SET NULL"), index=True
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    validation_issues: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    exhibit: Mapped["Exhibit"] = relationship()
    group: Mapped["PhotoGroup"] = relationship(back_populates="descriptions")
    prompt_version: Mapped[Optional["PromptVersion"]] = relationship()
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="description", cascade="all, delete-orphan"
    )


class Evaluation(Base):
    """Служебная таблица: оценки описаний по 6 критериям (1–5).

    В основной пайплайн генерации не входит, нужна для сравнения моделей.
    """

    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    description_id: Mapped[int] = mapped_column(
        ForeignKey("descriptions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    evaluator: Mapped[str] = mapped_column(String(100), nullable=False)
    completeness: Mapped[int] = mapped_column(Integer, nullable=False)
    non_redundancy: Mapped[int] = mapped_column(Integer, nullable=False)
    no_errors: Mapped[int] = mapped_column(Integer, nullable=False)
    specificity: Mapped[int] = mapped_column(Integer, nullable=False)
    style: Mapped[int] = mapped_column(Integer, nullable=False)
    spelling: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    description: Mapped["Description"] = relationship(back_populates="evaluations")

    __table_args__ = (
        UniqueConstraint(
            "description_id", "evaluator", name="uq_eval_per_user"
        ),
        CheckConstraint(
            "completeness BETWEEN 1 AND 5 AND "
            "non_redundancy BETWEEN 1 AND 5 AND "
            "no_errors BETWEEN 1 AND 5 AND "
            "specificity BETWEEN 1 AND 5 AND "
            "style BETWEEN 1 AND 5 AND "
            "spelling BETWEEN 1 AND 5",
            name="ck_evaluation_scores_range",
        ),
    )