from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(slots=True)
class DescriptionGenerationRequest:
    """Provider-agnostic generation contract.

    This allows swapping API-based and local model implementations without changing
    the API/business layer.
    """

    prompt: str
    images_b64: list[str]
    title: str | None = None
    material: str | None = None
    dimensions: str | None = None
    notes: str | None = None
    extra: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class DescriptionGenerationResult:
    text: str
    model_name: str
    raw: dict | None = None


class VisionDescriptionClient(Protocol):
    """Contract for any vision-language description generator."""

    model_name: str

    def generate(self, request: DescriptionGenerationRequest) -> DescriptionGenerationResult:
        ...
