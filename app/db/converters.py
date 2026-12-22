# app/db/converters.py
"""Преобразование ID между строковым контрактом API и целочисленной БД.

В контрактах (app/db/contracts.py) все id — str, в SQLAlchemy-моделях — int.
Конвертация происходит на границе репозитория: наружу всегда отдаём str,
внутрь всегда принимаем int.
"""

from __future__ import annotations

__all__ = ["id_to_int", "id_to_str", "opt_id_to_int", "opt_id_to_str"]


def id_to_int(raw: str | int) -> int:
    """Преобразует строковый (или уже целочисленный) ID в int.

    Принимает:
        - int (>= 0) — возвращает как есть;
        - str с целым неотрицательным числом — конвертирует.

    Отклоняет:
        - bool (в Python bool — подкласс int, но это не ID);
        - None, пустые строки, пробельные строки;
        - отрицательные числа;
        - нечисловые строки ("abc", "1.5", "1e3");
        - строки с ведущими/хвостовыми пробелами (" 42").
    """
    if isinstance(raw, bool):
        raise ValueError(f"ID не может быть bool: {raw!r}")

    if isinstance(raw, int):
        if raw < 0:
            raise ValueError(f"ID не может быть отрицательным: {raw}")
        return raw

    if not isinstance(raw, str):
        raise ValueError(f"ID должен быть str или int, получено {type(raw).__name__}")

    if raw != raw.strip():
        raise ValueError(f"ID содержит пробелы по краям: {raw!r}")

    if not raw:
        raise ValueError("ID не может быть пустой строкой")

    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"Некорректный ID: {raw!r}") from exc

    if value < 0:
        raise ValueError(f"ID не может быть отрицательным: {raw!r}")

    return value


def id_to_str(pk: int) -> str:
    """Преобразует целочисленный PK из БД в строку для контракта."""
    if isinstance(pk, bool) or not isinstance(pk, int):
        raise ValueError(f"Ожидался int, получено {type(pk).__name__}: {pk!r}")
    return str(pk)


def opt_id_to_int(raw: str | int | None) -> int | None:
    """Как id_to_int, но пропускает None (для необязательных FK)."""
    return None if raw is None else id_to_int(raw)


def opt_id_to_str(pk: int | None) -> str | None:
    """Как id_to_str, но пропускает None."""
    return None if pk is None else id_to_str(pk)