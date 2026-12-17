from openai import OpenAI

from app.generation.base import (
    DescriptionGenerationRequest,
    DescriptionGenerationResult,
    VisionClientSettings,
)


class OpenAIVisionClient:
    def __init__(self, vision_client_settings: VisionClientSettings):
        self.client = OpenAI(
            base_url=vision_client_settings.base_url,
            api_key=vision_client_settings.api_key,
        )
        self.model_name = vision_client_settings.model_name
        self.system_prompt = vision_client_settings.system_prompt
        self.max_tokens = vision_client_settings.max_tokens
        self.temperature = vision_client_settings.temperature

    def generate(
        self, request: DescriptionGenerationRequest
    ) -> DescriptionGenerationResult:
        user_content = [{"type": "text", "text": request.prompt}]
        for prepared_image in request.prepared_images:
            user_content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{prepared_image.mime_type};base64,{prepared_image.image_b64}",
                        "detail": "original",
                    },
                }
            )

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )

        answer_text = response.choices[0].message.content
        return DescriptionGenerationResult(
            text=answer_text or "", model_name=response.model, raw=response.model_dump()
        )
