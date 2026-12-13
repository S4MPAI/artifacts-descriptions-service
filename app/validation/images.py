from pathlib import Path

from fastapi import UploadFile

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def validate_images(
    photos: list[UploadFile],
    *,
    min_photos: int,
    max_photos: int,
    max_upload_mb: int,
) -> None:
    if len(photos) < min_photos or len(photos) > max_photos:
        raise ValueError(f"Нужно загрузить от {min_photos} до {max_photos} фотографий.")

    max_bytes = max_upload_mb * 1024 * 1024
    for photo in photos:
        filename = photo.filename or ""
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Файл '{filename}': неподдерживаемый формат. Разрешены: JPG, PNG, WEBP."
            )

        if photo.content_type and photo.content_type.lower() not in ALLOWED_CONTENT_TYPES:
            raise ValueError(f"Файл '{filename}': неподдерживаемый content-type '{photo.content_type}'.")

        # UploadFile does not always expose size; enforce after reading in service if needed.
        # This check handles SpooledTemporaryFile-backed uploads when size is available.
        file_obj = photo.file
        try:
            current = file_obj.tell()
            file_obj.seek(0, 2)
            size = file_obj.tell()
            file_obj.seek(current)
        except Exception:
            size = None

        if size is not None and size > max_bytes:
            raise ValueError(f"Файл '{filename}': размер превышает {max_upload_mb} МБ.")
