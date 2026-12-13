from __future__ import annotations

from app.generation.base import DescriptionGenerationRequest, DescriptionGenerationResult


class StubVisionClient:
    """Offline stub for local development and demos."""

    def __init__(self, model_name: str = "stub-vision"):
        self.model_name = model_name

    def generate(self, request: DescriptionGenerationRequest) -> DescriptionGenerationResult:
        # The stub intentionally uses only metadata-like phrasing; real client will use images.
        subject = request.title or "Предмет"
        material_text = request.material or "материал не указан"
        text = (
            f"{subject}. Предмет имеет цельную форму с выраженными внешними контурами и различимыми конструктивными элементами. "
            f"Поверхность окрашена неравномерно, видны участки с более светлыми и тёмными оттенками, а также декоративные линии и детали оформления. "
            f"На отдельных участках заметны следы эксплуатации и локальные повреждения поверхности. "
            f"Материал: {material_text}. "
            f"Визуально различимые признаки переданы по фотографиям без привлечения внешних сведений."
        )
        return DescriptionGenerationResult(text=text, model_name=self.model_name, raw={"provider": "stub"})
