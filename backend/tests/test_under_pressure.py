"""What happens when many people arrive at once, or the model misbehaves. No real model is called."""

import base64
import io
import threading
import time

from PIL import Image

from app.api import routes
from app.core.security import RateLimiter
from app.services import vision
from tests.test_api import Fake, client, png  # noqa: F401


def test_first_visitors_at_the_same_moment_all_get_an_answer(monkeypatch):
    monkeypatch.setattr(routes, "_services", {})

    def slow_start(_token):
        time.sleep(0.02)
        return Fake()

    for module, name in ((routes.caption, "Caption"), (routes.context, "Context"), (routes.enhanced_context, "Enhanced_context"),
                         (routes.sentiment, "Sentiment"), (routes.story, "Story")):
        monkeypatch.setattr(module, name, slow_start)
    found = []

    def visit(wait):
        time.sleep(wait)
        found.append(len(routes.services()))

    visitors = [threading.Thread(target=visit, args=(i * 0.01,)) for i in range(10)]
    [v.start() for v in visitors]
    [v.join() for v in visitors]
    assert found == [5] * 10


def test_many_clients_do_not_reset_somebody_elses_limit():
    limiter = RateLimiter(per_hour=2, per_day_total=1_000_000)
    assert [limiter.check("greedy") for _ in range(3)] == [None, None, "rate_limited"]
    for i in range(10_001):
        limiter.check(f"visitor {i}")
    assert limiter.check("greedy") == "rate_limited"


def test_an_empty_model_reply_does_not_blame_the_image(client):  # noqa: F811
    client.fake.generate_context = lambda _b, meta=None: ""
    client.fake.generate_enhanced_context = routes.enhanced_context.Enhanced_context("no-key").generate_enhanced_context
    reply = client.post("/api/process-image", data={"image": (io.BytesIO(png()), "a.png", "image/png")})
    assert reply.status_code == 502
    assert "image" not in reply.get_json()["error"]


def test_a_photo_taken_sideways_is_turned_the_right_way():
    photo, out = Image.new("RGB", (40, 20), "white"), io.BytesIO()
    exif = photo.getexif()
    exif[0x0112] = 6  # the camera was turned a quarter
    photo.save(out, format="JPEG", exif=exif)
    sent = Image.open(io.BytesIO(base64.b64decode(vision.encode_image(out.getvalue(), 1024, 85))))
    assert sent.size == (20, 40)
    assert not sent.getexif()  # place and camera details are not passed on
