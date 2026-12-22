import pytest

from app.db.converters import id_to_int, id_to_str, opt_id_to_int, opt_id_to_str


@pytest.mark.parametrize("raw,expected", [
    ("1", 1),
    ("42", 42),
    (0, 0),
    (7, 7),
    ("0", 0),
])
def test_id_to_int_valid(raw, expected):
    assert id_to_int(raw) == expected


@pytest.mark.parametrize("raw", [
    "", "   ", " 42", "42 ", "abc", "1.5", "1e3", "-1", "-42",
    None, True, False, [], {}, object(),
])
def test_id_to_int_invalid(raw):
    with pytest.raises(ValueError):
        id_to_int(raw)


def test_id_to_str_valid():
    assert id_to_str(0) == "0"
    assert id_to_str(42) == "42"


@pytest.mark.parametrize("raw", [None, True, False, "42", 1.5])
def test_id_to_str_invalid(raw):
    with pytest.raises(ValueError):
        id_to_str(raw)


def test_opt_id_to_int():
    assert opt_id_to_int(None) is None
    assert opt_id_to_int("5") == 5
    with pytest.raises(ValueError):
        opt_id_to_int("bad")


def test_opt_id_to_str():
    assert opt_id_to_str(None) is None
    assert opt_id_to_str(5) == "5"
    with pytest.raises(ValueError):
        opt_id_to_str(True)