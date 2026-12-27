from __future__ import annotations

from app.generation.base import DescriptionGenerationRequest, DescriptionGenerationResult


class StubVisionClient:
    """Offline stub for local development and demos."""

    def __init__(self, model_name: str = "stub-vision"):
        self.model_name = model_name

    def generate(self, request: DescriptionGenerationRequest) -> DescriptionGenerationResult:
        # Stub does not use images; it returns a deterministic museum-style draft.
        _ = request.prepared_images

        title = "Предмет музейного назначения"
        material_text = "материал не указан"
        for line in request.prompt.splitlines():
            if line.startswith("- Название/категория:"):
                value = line.split(":", 1)[1].strip()
                if value:
                    title = value
            if line.startswith("- Материал:"):
                value = line.split(":", 1)[1].strip()
                if value:
                    material_text = value

        text = (
            f"{title}. Предмет имеет цельную форму с выраженными внешними контурами и различимыми конструктивными элементами. "
            f"Поверхность окрашена неравномерно, видны участки с более светлыми и тёмными оттенками, а также декоративные линии и детали оформления. "
            f"На отдельных участках заметны следы эксплуатации и локальные повреждения поверхности. "
            f"Материал: {material_text}. "
            f"Визуально различимые признаки переданы по фотографиям без привлечения внешних сведений."
        )
        return DescriptionGenerationResult(text=text, model_name=self.model_name, raw={"provider": "stub"})
