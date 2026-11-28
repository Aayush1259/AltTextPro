"""API tests. Model calls are replaced with fakes, so no keys or network are needed."""

import io

import pytest
from PIL import Image

from app import create_app
from app.api import routes


class Fake:
    def __init__(self, fail: bool = False):
        self.fail = fail

    def generate_caption(self, _b):
        return "A dog runs on a beach."

    def generate_context(self, _b):
        if self.fail:
            raise RuntimeError("provider said: secret-token-123 is invalid")
        return "A dog running along the shore."

    def generate_enhanced_context(self, _c):
        return "A cheerful dog sprints along the wet sand."

    def analyze_sentiment(self, _d):
        return '{"dominant_emotion": "joy", "sentiment_score": 0.8, "emotional_elements": ["play"]}'


@pytest.fixture
def client(monkeypatch):
    def install(fail: bool = False):
        fake = Fake(fail)
        monkeypatch.setattr(routes, "services", lambda: {"caption": fake, "context": fake, "enhanced": fake, "sentiment": fake})

    install()
    app = create_app()
    app.config["TESTING"] = True
    c = app.test_client()
    c.install = install
    return c


def png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return buf.getvalue()


def upload(client, data: bytes, name="photo.png", mimetype="image/png"):
    return client.post("/api/process-image", data={"image": (io.BytesIO(data), name, mimetype)}, content_type="multipart/form-data")


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_missing_image(client):
    res = client.post("/api/process-image", data={}, content_type="multipart/form-data")
    assert res.status_code == 400


def test_rejects_non_images(client):
    res = upload(client, b"%PDF-1.4", name="doc.pdf", mimetype="application/pdf")
    assert res.status_code == 400
    assert "JPEG, PNG or WebP" in res.get_json()["error"]


def test_rejects_large_uploads(client):
    res = upload(client, b"0" * (6 * 1024 * 1024))
    assert res.status_code == 413


def test_returns_all_four_stages(client):
    body = upload(client, png()).get_json()
    assert set(body) == {"caption", "original_context", "enhanced_context", "sentiment_analysis"}
    assert body["caption"] == "A dog runs on a beach."


def test_provider_errors_are_not_leaked(client):
    client.install(fail=True)
    res = upload(client, png())
    assert res.status_code == 502
    assert "secret-token-123" not in res.get_data(as_text=True)


def test_cors_only_allows_configured_origin(client):
    allowed = client.get("/api/health", headers={"Origin": "http://localhost:3000"})
    other = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"
    assert other.headers.get("Access-Control-Allow-Origin") is None


def test_debug_is_off_by_default():
    from app.core.config import Config

    assert Config.DEBUG is False
    assert Config.HOST == "127.0.0.1"
