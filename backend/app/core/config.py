"""Settings read from the environment (see backend/.env.example)."""

import os

from dotenv import load_dotenv

load_dotenv()


def _flag(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # Hugging Face token used for Llama 3.2 Vision (caption, context, enhanced context)
    HF_TOKEN = os.getenv("HF_TOKEN") or os.getenv("API_KEY")

    # Comma-separated list of origins allowed to call the API from a browser
    ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()]

    # Uploads larger than this are rejected before any model call
    MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "5"))
    ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

    # Abuse and cost limits for the model calls
    RATE_LIMIT_PER_HOUR = int(os.getenv("RATE_LIMIT_PER_HOUR", "10"))
    DAILY_REQUEST_CAP = int(os.getenv("DAILY_REQUEST_CAP", "200"))

    # Behind a hosting proxy (Hugging Face, Render...): trust one X-Forwarded-* hop so
    # client addresses and https are detected correctly; redirect http to https.
    TRUST_PROXY = _flag("TRUST_PROXY")
    FORCE_HTTPS = _flag("FORCE_HTTPS")

    # Local development only. Never enable on a server reachable from the internet.
    DEBUG = _flag("FLASK_DEBUG")
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "8000"))
    # How many images are worked on at once. The others wait in line.
    THREADS = int(os.getenv("THREADS", "8"))
