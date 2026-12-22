from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.core.config import Settings
from app.db.memory import InMemoryMuseumRepository
from app.generation.base import VisionClientSettings
from app.generation.open_ai_vision_client import OpenAIVisionClient
from app.prompting.system_prompts import SYSTEM_PROMPT_V1
from app.services.description_service import DescriptionService
from app.storage import LocalFileStorage


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def _build_vision_client_settings() -> VisionClientSettings:
    settings = get_settings()  # тоже закэширован
    return VisionClientSettings(
        base_url=settings.vlm_url,
        api_key=settings.vlm_api_key or "",
        model_name=settings.vlm_model,
        system_prompt=SYSTEM_PROMPT_V1,
        max_tokens=settings.vlm_max_tokens,
        temperature=settings.vlm_temperature,
    )


def get_vision_client_settings() -> VisionClientSettings:
    return _build_vision_client_settings()


@lru_cache
def _build_vision_client() -> OpenAIVisionClient:
    return OpenAIVisionClient(get_vision_client_settings())


def get_vision_client() -> OpenAIVisionClient:
    return _build_vision_client()


# 3. Storage
def get_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LocalFileStorage:
    return LocalFileStorage(base_dir=settings.storage_base_dir)


# 4. Repository
def get_repository() -> InMemoryMuseumRepository:
    return InMemoryMuseumRepository()


# 5. DescriptionService
def get_description_service(
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[LocalFileStorage, Depends(get_storage)],
    vision_client: Annotated[OpenAIVisionClient, Depends(get_vision_client)],
    repository: Annotated[InMemoryMuseumRepository, Depends(get_repository)],
) -> DescriptionService:
    return DescriptionService(
        settings=settings,
        storage=storage,
        vision_client=vision_client,
        repository=repository,
    )
