"""Many people at once, and attacks, against a private copy of the API: python stress.py

A stand-in takes the place of the model, so nothing is sent out and nothing is paid. It does the real
image work, then waits half a second. The numbers describe one computer, not a live site.
"""

import io
import logging
import os
import threading
import time
import urllib.error
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

os.environ.update(TRUST_PROXY="true", FORCE_HTTPS="false", HF_TOKEN="not-a-real-token")

from PIL import Image
from waitress import create_server
from werkzeug.datastructures import FileStorage
from werkzeug.test import encode_multipart

from app.api import routes
from app.core.security import RateLimiter
from app.services.vision import encode_image
from run import SERVER, app  # the same settings as the real start

calls = {"now": 0, "most": 0, "total": 0}
lock = threading.Lock()
results = []


class StandIn:
    """Counts every call that would have cost money."""

    def _call(self, image=None):
        with lock:
            calls["now"] += 1
            calls["total"] += 1
            calls["most"] = max(calls["most"], calls["now"])
        try:
            if image:
                encode_image(image, 1024, 85)
            time.sleep(0.5)
        finally:
            with lock:
                calls["now"] -= 1
        return "stand-in text"

    def generate_caption(self, image, meta=None):
        return self._call(image)

    generate_context = generate_story = generate_caption

    def generate_enhanced_context(self, _text):
        return self._call()

    analyze_sentiment = generate_enhanced_context


def check(name, ok, detail):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


def picture(width, height, kind="JPEG"):
    out = io.BytesIO()
    Image.effect_noise((width // 8, height // 8), 60).resize((width, height)).convert("RGB").save(out, kind, quality=60)
    return out.getvalue()


def huge_picture(side):
    """A small PNG file that opens into side x side dots."""

    def chunk(kind, data):
        return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")

    head = side.to_bytes(4, "big") * 2 + bytes([8, 0, 0, 0, 0])
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(bytes((side + 1) * side))) + chunk(b"IEND", b"")


def main():
    logging.getLogger("waitress.queue").setLevel(logging.ERROR)
    routes._services.update(dict.fromkeys(("caption", "context", "enhanced", "sentiment", "story"), StandIn()))
    server = create_server(app, host="127.0.0.1", port=0, **SERVER)
    threading.Thread(target=server.run, daemon=True).start()
    base = f"http://127.0.0.1:{server.effective_port}/api"

    def send(data, who="1.1.1.1", name="photo.jpg", kind="image/jpeg", **form):
        started = time.perf_counter()
        edge, body = encode_multipart({**form, "image": FileStorage(io.BytesIO(data), name, content_type=kind)})
        ask = urllib.request.Request(f"{base}/process-image", body, {
            "X-Forwarded-For": who, "Content-Type": f"multipart/form-data; boundary={edge}"})
        try:
            with urllib.request.urlopen(ask, timeout=60) as reply:
                status, text = reply.status, reply.read().decode()
        except urllib.error.HTTPError as refused:
            status, text = refused.code, refused.read().decode()
        return status, time.perf_counter() - started, text

    # 1. More people than today's limit, all at the same moment
    photo = picture(4000, 3000)
    routes.limiter = RateLimiter(per_hour=10, per_day_total=25)
    with ThreadPoolExecutor(40) as pool:
        replies = list(pool.map(lambda i: send(photo, f"10.0.0.{i}"), range(40)))
    served = sum(r[0] == 200 for r in replies)
    slowest = max(r[1] for r in replies)
    check("the daily limit holds when 40 people send at once", served == 25 and calls["total"] == 100,
          f"{served} answered, {sum(r[0] == 429 for r in replies)} refused, {calls['total']} model calls (25 x 4), "
          f"never more than {calls['most']} at a time, slowest answer {slowest:.1f} s")

    # 2. One person, many requests at once, pretending to be others
    routes.limiter = RateLimiter(per_hour=10, per_day_total=1000)
    with ThreadPoolExecutor(20) as pool:
        replies = list(pool.map(lambda i: send(photo, f"9.9.9.{i}, 2.2.2.2"), range(20)))
    served = sum(r[0] == 200 for r in replies)
    check("one person gets 10 an hour, even with a made-up address in front", served == 10, f"{served} of 20 answered")

    # 3. Files that are not what they claim
    before = calls["total"]
    bad = {
        "web page": (b"<script>alert(1)</script>", "a.jpg", "image/jpeg"),
        "drawing with a script": (b"<svg onload='alert(1)'/>", "a.png", "image/png"),
        "cut-off photo": (picture(800, 600, "PNG")[:5000], "a.png", "image/png"),
        "empty file": (b"", "a.png", "image/png"),
        "GIF renamed": (b"GIF89a" + bytes(200), "a.png", "image/png"),
        "small file, 16,000 x 16,000 dots": (huge_picture(16_000), "a.png", "image/png"),
        "over 5 MB": (bytes(int(5.5 * 1024 * 1024)), "a.png", "image/png"),
        "far over 5 MB": (bytes(30 * 1024 * 1024), "a.png", "image/png"),
    }
    wrong, answers = [], []
    for name, (data, file, kind) in bad.items():
        try:
            status = send(data, "3.3.3.3", file, kind)[0]
        except OSError:
            status = "closed"  # the server hung up while the file was still arriving
        if status not in (400, 413, "closed"):
            wrong.append(f"{name}: {status}")
        answers.append(status)
    check("bad files are refused before any paid call", not wrong and calls["total"] == before, ", ".join(wrong) or f"{len(bad)} kinds, answers {answers}, 0 model calls")

    # 4. Typed text that tries to act as code
    odd = "'; DROP TABLE users; -- <img src=x onerror=alert(1)> {{7*7}} ../../etc/passwd"
    status, _, text = send(photo, "4.4.4.4", hints=odd)
    too_long = send(photo, "4.4.4.4", hints="x" * 301)[0]
    check("typed code comes back as plain text", status == 200 and "{{7*7}}" in text and too_long == 400, f"answer {status}, too long {too_long}")
    check("the server is still running", urllib.request.urlopen(f"{base}/health", timeout=10).status == 200, "after everything")

    server.close()
    print(f"\n{sum(results)} of {len(results)} checks passed")
    raise SystemExit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
