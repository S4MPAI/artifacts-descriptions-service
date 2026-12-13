from app.validation.text import run_all_checks


def test_valid_text_passes():
    text = (
        "Керамическая ваза. Предмет имеет округлую форму, расширенное тулово и узкое горло. "
        "Поверхность покрыта глазурью, виден растительный орнамент. Материал: керамика, глазурь."
    )
    issues = run_all_checks(text=text, material="керамика, глазурь", max_len=1000)
    assert issues == []


def test_too_long_and_missing_material():
    text = "A" * 1005
    issues = run_all_checks(text=text, material="бронза", max_len=1000)
    assert any("Длина" in i for i in issues)
    assert any("Материал" in i for i in issues)


def test_forbidden_patterns_detected():
    text = "Ваза из бронзы, XVIII век, стиль барокко. Принадлежал коллекционеру. Повреждений нет."
    issues = run_all_checks(text=text, material="бронза", max_len=1000)
    joined = "\n".join(issues)
    assert "датировка" in joined
    assert "стиль" in joined
    assert "история" in joined
    assert "отрицание_повреждений" in joined
