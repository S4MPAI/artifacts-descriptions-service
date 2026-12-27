from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Museum Artifacts Description Service"
    debug: bool = False

    min_photos: int = 3
    max_photos: int = 6
    max_upload_mb: int = 10
    max_description_chars: int = 1000
    storage_base_dir: str = "data/uploads"

    # Database
    database_url: str = "sqlite:///./data/app.db"

    # External VLM settings (used later by real client)
    vlm_api_key: str = "not-needed"
    vlm_model: str = "Qwen3.5-9B"
    vlm_url: str = "http://localhost:8000/v1"
    vlm_max_tokens: int = 1024
    vlm_temperature: float = 0.2

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )
