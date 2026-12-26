"""Request protections: rate limits, real image checks and security headers."""

from __future__ import annotations

import io
import threading
import time
from datetime import date

from flask import Flask, Response, request
from PIL import Image, UnidentifiedImageError

from app.core.config import Config

# Formats we accept, decided by reading the file itself (never the browser's claim).
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 25_000_000  # 25 megapixels


class RateLimiter:
    """Per-client hourly limit plus a global daily cap, kept in memory.

    Protects the paid model calls from abuse. In-memory state is per process, which
    is enough for a single small instance; use a shared store if you scale out.
    """

    def __init__(self, per_hour: int, per_day_total: int):
        self.per_hour = per_hour
        self.per_day_total = per_day_total
        self._hits: dict[str, list[float]] = {}
        self._day = date.today()
        self._day_count = 0
        self._lock = threading.Lock()

    def check(self, client: str) -> str | None:
        """Record a request; return None if allowed, or "rate_limited" / "daily_limit"."""
        now = time.time()
        with self._lock:
            if date.today() != self._day:
                self._day, self._day_count = date.today(), 0
            if self._day_count >= self.per_day_total:
                return "daily_limit"
            recent = [t for t in self._hits.get(client, []) if t > now - 3600]
            if len(recent) >= self.per_hour:
                self._hits[client] = recent
                return "rate_limited"
            recent.append(now)
            self._hits[client] = recent
            self._day_count += 1
            if len(self._hits) > 10_000:  # forget only visitors whose hour is over
                self._hits = {who: times for who, times in self._hits.items() if times[-1] > now - 3600}
            return None


limiter = RateLimiter(Config.RATE_LIMIT_PER_HOUR, Config.DAILY_REQUEST_CAP)


def client_id() -> str:
    # With TRUST_PROXY on, ProxyFix has already put the real client address here.
    return request.remote_addr or "unknown"


def check_image(data: bytes) -> str | None:
    """Return None if the bytes are a real JPEG/PNG/WebP image of sane size, else a message."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            width, height = img.size
            img.verify()  # detects truncated or corrupt files
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        return "That file is not a valid image."
    if fmt not in ALLOWED_FORMATS:
        return "Please upload a JPEG, PNG or WebP image."
    if width * height > MAX_PIXELS:
        return "That image is too large (over 25 megapixels)."
    return None


def add_security_headers(app: Flask) -> None:
    @app.after_request
    def _headers(resp: Response) -> Response:
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        # The API only returns JSON: nothing may be loaded or framed from it.
        resp.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        resp.headers.setdefault("Cache-Control", "no-store")
        if request.is_secure:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return resp
