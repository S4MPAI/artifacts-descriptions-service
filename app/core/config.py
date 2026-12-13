from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Museum Artifacts Description Service"
    debug: bool = False

    min_photos: int = 3
    max_photos: int = 6
    max_upload_mb: int = 10
    max_description_chars: int = 1000
    storage_base_dir: str = "data/uploads"

    # External VLM settings (used later by real client)
    vlm_api_key: str | None = None
    vlm_model: str = "gpt-4o-mini"
    vlm_url: str = "https://api.openai.com/v1/chat/completions"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
