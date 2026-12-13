from __future__ import annotations

from fastapi import UploadFile

from app.api.schemas import DescriptionResponse, ValidationResult
from app.core.config import Settings
from app.db.contracts import DescriptionCreate, PhotoCreate, PhotoGroupCreate
from app.db.memory import InMemoryMuseumRepository
from app.generation.base import DescriptionGenerationRequest, VisionDescriptionClient
from app.generation.stub import StubVisionClient
from app.prompting.prompt_builder import build_prompt
from app.storage.base import FileMetadata, FileStorage
from app.storage.local import LocalFileStorage
from app.validation.images import validate_images
from app.validation.text import run_all_checks
from app.vision.preprocessing import prepare_images_as_base64


class DescriptionService:
    """Orchestrates validation, storage, generation and persistence (via contracts)."""

    def __init__(
        self,
        settings: Settings,
        *,
        storage: FileStorage | None = None,
        vision_client: VisionDescriptionClient | None = None,
        repository: InMemoryMuseumRepository | None = None,
    ):
        self.settings = settings
        self.storage = storage or LocalFileStorage(base_dir=settings.storage_base_dir)
        self.vision_client = vision_client or StubVisionClient(model_name="stub-vision")
        # Temporary in-memory repo until real DB repositories are implemented.
        self.repository = repository or InMemoryMuseumRepository()

    async def generate_from_uploads(
        self,
        *,
        title: str,
        material: str,
        dimensions: str,
        notes: str | None,
        photos: list[UploadFile],
        exhibit_id: str | None = None,
        target_paths: list[str] | None = None,
    ) -> DescriptionResponse:
        validate_images(
            photos,
            min_photos=self.settings.min_photos,
            max_photos=self.settings.max_photos,
            max_upload_mb=self.settings.max_upload_mb,
        )
        if target_paths and len(target_paths) != len(photos):
            raise ValueError("Количество путей сохранения должно совпадать с количеством фотографий.")

        # 1) Read files once, save originals via storage contract, then preprocess.
        images_bytes: list[bytes] = []
        stored_files = []
        for idx, photo in enumerate(photos):
            content = await photo.read()
            images_bytes.append(content)

            metadata = FileMetadata(
                original_name=photo.filename or f"photo_{idx + 1}.jpg",
                content_type=photo.content_type,
                size_bytes=len(content),
                exhibit_id=exhibit_id,
                kind="photo",
            )
            target_path = target_paths[idx] if target_paths else None
            from io import BytesIO

            stored = self.storage.save(BytesIO(content), metadata, target_path=target_path)
            stored_files.append(stored)

        images_b64 = prepare_images_as_base64(images_bytes)

        # 3) Build prompt and generate description via model contract
        prompt = build_prompt(title=title, material=material, dimensions=dimensions, notes=notes)
        generation = self.vision_client.generate(
            DescriptionGenerationRequest(
                prompt=prompt,
                images_b64=images_b64,
                title=title,
                material=material,
                dimensions=dimensions,
                notes=notes,
            )
        )

        issues = run_all_checks(text=generation.text, material=material, max_len=self.settings.max_description_chars)

        # 4) Persist metadata through DB contracts (in-memory implementation for now)
        group = self.repository.create_photo_group(
            PhotoGroupCreate(exhibit_id=exhibit_id or "unassigned", source="api-upload")
        )
        photo_records = self.repository.create_photos(
            [
                PhotoCreate(
                    group_id=group.id,
                    file_id=sf.file_id,
                    storage_path=sf.storage_path,
                    original_name=sf.original_name,
                    content_type=sf.content_type,
                    size_bytes=sf.size_bytes,
                    order_index=i,
                )
                for i, sf in enumerate(stored_files)
            ]
        )
        description = self.repository.create_description(
            DescriptionCreate(
                group_id=group.id,
                prompt_version_id="v1",
                model_name=generation.model_name,
                text=generation.text,
                char_count=len(generation.text),
                validation_issues=issues,
            )
        )

        return DescriptionResponse(
            text=generation.text,
            char_count=len(generation.text),
            model_name=generation.model_name,
            prompt_version="v1",
            validation=ValidationResult(is_valid=len(issues) == 0, issues=issues),
            input={
                "title": title,
                "material": material,
                "dimensions": dimensions,
                "notes": notes,
                "photos_count": len(photos),
                "exhibit_id": exhibit_id,
                "group_id": group.id,
                "description_id": description.id,
                "stored_files": [
                    {
                        "file_id": p.file_id,
                        "storage_path": p.storage_path,
                        "original_name": p.original_name,
                        "photo_record_id": r.id,
                    }
                    for p, r in zip(stored_files, photo_records, strict=False)
                ],
            },
        )
