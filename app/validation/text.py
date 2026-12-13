import re

FORBIDDEN_PATTERNS = {
    "датировка": re.compile(
        r"\b(\d{1,2}\s*век|X{0,3}(IX|IV|V?I{0,3})\s*век|\d{3,4}\s*(год|г\.))\b",
        re.IGNORECASE,
    ),
    "стиль": re.compile(r"\b(модерн|барокко|классицизм|ар-нуво|ампир|рококо)\b", re.IGNORECASE),
    "история": re.compile(r"\b(принадлежал|был найден|использовался|происходит из)\b", re.IGNORECASE),
    "отрицание_повреждений": re.compile(r"повреждени[йя]\s+(нет|не обнаружено)", re.IGNORECASE),
    "отрицание_клейм": re.compile(r"клейм[ао]?\s+(нет|не обнаружено|отсутствуют)", re.IGNORECASE),
}


def run_all_checks(text: str, material: str, max_len: int = 1000) -> list[str]:
    issues: list[str] = []
    if len(text) > max_len:
        issues.append(f"Длина {len(text)} > {max_len}")

    material_hint = material.split(",")[0].strip().lower() if material else ""
    if material_hint and material_hint not in text.lower():
        issues.append("Материал из вводных данных не упомянут в тексте")

    for name, pattern in FORBIDDEN_PATTERNS.items():
        if pattern.search(text):
            issues.append(f"Нарушение: {name}")
    return issues
