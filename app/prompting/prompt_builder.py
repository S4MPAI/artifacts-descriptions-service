from app.prompting.user_prompts import USER_PROMPT_V1


def build_prompt(
    *, title: str, material: str, dimensions: str, notes: str | None = None
) -> str:
    return USER_PROMPT_V1.format(
        title=title.strip(),
        material=material.strip(),
        dimensions=dimensions.strip(),
        notes=(notes or "не указаны").strip(),
    )
