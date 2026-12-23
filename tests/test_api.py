from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.deps import get_repository, get_vision_client
from app.db.memory import InMemoryMuseumRepository
from app.generation.stub import StubVisionClient
from app.main import app


@pytest.fixture()
def client():
    # Use deterministic stub model and in-memory repository for API tests.
    app.dependency_overrides[get_vision_client] = lambda: StubVisionClient(model_name="stub-vision")
    app.dependency_overrides[get_repository] = lambda: InMemoryMuseumRepository()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _make_image_bytes(color=(200, 100, 50)) -> bytes:
    img = Image.new("RGB", (64, 64), color=color)
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_generate_description_success(client):
    files = [
        ("photos", ("p1.jpg", _make_image_bytes((255, 0, 0)), "image/jpeg")),
        ("photos", ("p2.jpg", _make_image_bytes((0, 255, 0)), "image/jpeg")),
        ("photos", ("p3.jpg", _make_image_bytes((0, 0, 255)), "image/jpeg")),
    ]
    data = {
        "title": "Керамическая ваза",
        "material": "керамика, глазурь",
        "dimensions": "высота 25 см, диаметр 12 см",
        "notes": "небольшой скол у основания",
    }
    resp = client.post("/api/descriptions/generate", data=data, files=files)
    assert resp.status_code == 200
    body = resp.json()
    assert "text" in body
    assert body["char_count"] == len(body["text"])
    assert body["model_name"] == "stub-vision"
    assert body["input"]["photos_count"] == 3
    assert "validation" in body
    assert body["input"]["group_id"]
    assert body["input"]["description_id"]
    assert len(body["input"]["stored_files"]) == 3
    assert body["input"]["stored_files"][0]["file_id"]
    assert body["input"]["stored_files"][0]["storage_path"]


def test_generate_description_rejects_too_few_photos(client):
    files = [
        ("photos", ("p1.jpg", _make_image_bytes(), "image/jpeg")),
        ("photos", ("p2.jpg", _make_image_bytes(), "image/jpeg")),
    ]
    data = {
        "title": "Керамическая ваза",
        "material": "керамика, глазурь",
        "dimensions": "высота 25 см",
    }
    resp = client.post("/api/descriptions/generate", data=data, files=files)
    assert resp.status_code == 400
    assert "от 3 до 6" in resp.json()["detail"]
