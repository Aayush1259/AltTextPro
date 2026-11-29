"""API tests. Model calls are replaced with fakes, so no keys or network are needed."""

import io

import pytest
from PIL import Image

from app import create_app
from app.api import routes
from app.core.security import RateLimiter


class Fake:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.calls: list = []

    def generate_caption(self, _b, meta=None):
        self.calls.append(("caption", meta))
        return "A dog runs on a beach."

    def generate_context(self, _b, meta=None):
        self.calls.append(("context", meta))
        if self.fail:
            raise RuntimeError("provider said: secret-token-123 is invalid")
        return "A dog running along the shore."

    def generate_enhanced_context(self, _c):
        return "A cheerful dog sprints along the wet sand."

    def analyze_sentiment(self, _d):
        # Models often wrap JSON in prose; the API must still read it.
        return 'Here is the JSON:\n```json\n{"dominant_emotion": "joy", "sentiment_score": 0.8, "emotional_elements": ["play"]}\n```'

    def generate_story(self, _b, meta=None):
        self.calls.append(("story", meta))
        return "Once, on a bright morning, a dog raced the waves."


@pytest.fixture
def client(monkeypatch):
    def install(fail: bool = False):
        fake = Fake(fail)
        monkeypatch.setattr(
            routes, "services", lambda: {"caption": fake, "context": fake, "enhanced": fake, "sentiment": fake, "story": fake}
        )
        c.fake = fake

    monkeypatch.setattr(routes, "limiter", RateLimiter(per_hour=100, per_day_total=1000))
    app = create_app()
    app.config["TESTING"] = True
    c = app.test_client()
    c.install = install
    install()
    return c


def png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return buf.getvalue()


def upload(client, data: bytes, name="photo.png", mimetype="image/png", **fields):
    return client.post(
        "/api/process-image",
        data={"image": (io.BytesIO(data), name, mimetype), **fields},
        content_type="multipart/form-data",
    )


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
    assert set(body) == {"caption", "original_context", "enhanced_context", "sentiment_analysis", "metadata"}
    assert body["caption"] == "A dog runs on a beach."


def test_sentiment_is_parsed_even_when_wrapped_in_prose(client):
    body = upload(client, png()).get_json()
    assert body["sentiment_analysis"] == {"dominant_emotion": "joy", "sentiment_score": 0.8, "emotional_elements": ["play"]}


def test_metadata_reaches_caption_and_context(client):
    body = upload(client, png(), location="Tokyo, Japan", objects="vendor stalls, people").get_json()
    assert body["metadata"] == {"location": "Tokyo, Japan", "objects": "vendor stalls, people", "hints": ""}
    metas = {stage: meta for stage, meta in client.fake.calls}
    assert metas["caption"].location == "Tokyo, Japan"
    assert metas["context"].objects == "vendor stalls, people"


def test_story_only_when_asked(client):
    assert "story" not in upload(client, png()).get_json()
    body = upload(client, png(), story="1").get_json()
    assert body["story"].startswith("Once")


def test_metadata_that_is_too_long_is_rejected(client):
    res = upload(client, png(), hints="x" * 301)
    assert res.status_code == 400
    assert "300 characters" in res.get_json()["error"]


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


def test_a_renamed_file_is_not_accepted_as_an_image(client):
    # Browser says image/png, but the bytes are not an image: never trust the client.
    res = upload(client, b"<script>alert(1)</script>", name="evil.png", mimetype="image/png")
    assert res.status_code == 400
    assert "not a valid image" in res.get_json()["error"]


def test_gif_disguised_as_png_is_rejected(client):
    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, format="GIF")
    res = upload(client, buf.getvalue(), name="x.png", mimetype="image/png")
    assert res.status_code == 400


def test_rate_limit_per_client(client, monkeypatch):
    monkeypatch.setattr(routes, "limiter", RateLimiter(per_hour=2, per_day_total=100))
    assert upload(client, png()).status_code == 200
    assert upload(client, png()).status_code == 200
    res = upload(client, png())
    assert res.status_code == 429
    assert "Too many" in res.get_json()["error"]


def test_daily_cap_for_everyone(client, monkeypatch):
    monkeypatch.setattr(routes, "limiter", RateLimiter(per_hour=100, per_day_total=1))
    assert upload(client, png()).status_code == 200
    assert upload(client, png()).status_code == 429


def test_security_headers_on_every_response(client):
    for res in (client.get("/api/health"), client.get("/nope")):
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"
        assert "default-src 'none'" in res.headers["Content-Security-Policy"]


def test_https_is_enforced_when_configured(monkeypatch):
    from app.core.config import Config

    monkeypatch.setattr(Config, "FORCE_HTTPS", True)
    app = create_app()
    res = app.test_client().get("/api/health", base_url="http://api.example")
    assert res.status_code == 308
    assert res.headers["Location"].startswith("https://")
    secure = app.test_client().get("/api/health", base_url="https://api.example")
    assert secure.status_code == 200
    assert "max-age" in secure.headers["Strict-Transport-Security"]


def test_only_get_and_post_are_allowed(client):
    assert client.delete("/api/process-image").status_code == 405