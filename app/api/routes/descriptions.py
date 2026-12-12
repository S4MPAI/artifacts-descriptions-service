from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.schemas import DescriptionResponse
from app.core.config import Settings, get_settings
from app.services.description_service import DescriptionService

router = APIRouter(tags=["descriptions"])


def get_description_service(settings: Settings = Depends(get_settings)) -> DescriptionService:
    return DescriptionService(settings=settings)


@router.post("/descriptions/generate", response_model=DescriptionResponse)
async def generate_description(
    title: str = Form(..., min_length=1, max_length=200),
    material: str = Form(..., min_length=1, max_length=200),
    dimensions: str = Form(..., min_length=1, max_length=200),
    notes: str | None = Form(default=None, max_length=1000),
    exhibit_id: str | None = Form(default=None, max_length=100),
    target_paths: list[str] | None = Form(default=None),
    photos: list[UploadFile] = File(...),
    service: DescriptionService = Depends(get_description_service),
) -> DescriptionResponse:
    try:
        return await service.generate_from_uploads(
            title=title,
            material=material,
            dimensions=dimensions,
            notes=notes,
            photos=photos,
            exhibit_id=exhibit_id,
            target_paths=target_paths,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
