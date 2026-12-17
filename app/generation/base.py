from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(slots=True)
class VisionClientSettings:
    base_url: str
    api_key: str
    model_name: str
    system_prompt: str
    max_tokens: int
    temperature: float


@dataclass(slots=True)
class PreparedImage:
    mime_type: str
    image_b64: str


@dataclass(slots=True)
class DescriptionGenerationRequest:
    """Provider-agnostic generation contract.

    This allows swapping API-based and local model implementations without changing
    the API/business layer.
    """

    prompt: str
    prepared_images: list[PreparedImage]
    extra: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class DescriptionGenerationResult:
    text: str
    model_name: str
    raw: dict | None = None


class VisionDescriptionClient(Protocol):
    """Contract for any vision-language description generator."""

    model_name: str

    def generate(
        self, request: DescriptionGenerationRequest
    ) -> DescriptionGenerationResult: ...
