from pydantic import BaseModel, Field


class ValidationResult(BaseModel):
    is_valid: bool
    issues: list[str] = Field(default_factory=list)


class DescriptionResponse(BaseModel):
    text: str
    char_count: int
    model_name: str
    prompt_version: str
    validation: ValidationResult
    input: dict


class HealthResponse(BaseModel):
    status: str
    service: str
