from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.memory import InMemoryMuseumRepository
from app.db.session import create_db_engine, create_session_factory, get_db_session as _get_db_session
from app.db.sqlalchemy_repo import SQLAlchemyMuseumRepository
from app.generation.base import VisionClientSettings, VisionDescriptionClient
from app.generation.stub import StubVisionClient
from app.prompting.system_prompts import SYSTEM_PROMPT_V1
from app.services.description_service import DescriptionService
from app.storage import LocalFileStorage


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def _build_vision_client_settings() -> VisionClientSettings:
    settings = get_settings()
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
def _build_vision_client() -> VisionDescriptionClient:
    # Lazy import to avoid requiring optional heavy deps during tests that override this dependency.
    from app.generation.open_ai_vision_client import OpenAIVisionClient

    return OpenAIVisionClient(get_vision_client_settings())


def get_vision_client() -> VisionDescriptionClient:
    # Default for app runtime; tests should override this dependency with StubVisionClient.
    return _build_vision_client()


@lru_cache
def _build_stub_vision_client() -> StubVisionClient:
    return StubVisionClient(model_name="stub-vision")


def get_stub_vision_client() -> StubVisionClient:
    return _build_stub_vision_client()


# 3. Storage
def get_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LocalFileStorage:
    return LocalFileStorage(base_dir=settings.storage_base_dir)


# 4. Repository (SQLAlchemy by default)
@lru_cache
def _get_session_factory():
    settings = get_settings()
    engine = create_db_engine(settings)
    return create_session_factory(engine)


def get_db_session() -> Generator[Session, None, None]:
    session_factory = _get_session_factory()
    yield from _get_db_session(session_factory)


def get_repository(
    db: Annotated[Session, Depends(get_db_session)],
) -> SQLAlchemyMuseumRepository:
    return SQLAlchemyMuseumRepository(db)


def get_memory_repository() -> InMemoryMuseumRepository:
    # Kept as an explicit fallback for local experiments/tests.
    return InMemoryMuseumRepository()


# 5. DescriptionService
def get_description_service(
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[LocalFileStorage, Depends(get_storage)],
    vision_client: Annotated[VisionDescriptionClient, Depends(get_vision_client)],
    repository: Annotated[SQLAlchemyMuseumRepository, Depends(get_repository)],
) -> DescriptionService:
    return DescriptionService(
        settings=settings,
        storage=storage,
        vision_client=vision_client,
        repository=repository,
    )
