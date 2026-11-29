import logging

from flask import Blueprint, jsonify, request

from app.core.config import Config
from app.core.security import check_image, client_id, limiter
from app.services import caption, context, enhanced_context, sentiment

log = logging.getLogger(__name__)

bp = Blueprint("api", __name__, url_prefix="/api")

# The four stages of the paper pipeline. Created lazily so the app can start
# (and be tested) without network access or API keys.
_services: dict = {}


def services() -> dict:
    if not _services:
        _services["caption"] = caption.Caption(Config.HF_TOKEN)
        _services["context"] = context.Context(Config.HF_TOKEN)
        _services["enhanced"] = enhanced_context.Enhanced_context(Config.HF_TOKEN)
        _services["sentiment"] = sentiment.Sentiment(Config.HF_TOKEN)
    return _services


@bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@bp.route("/process-image", methods=["POST"])
def process_image():
    file = request.files.get("image")
    if file is None or not file.filename:
        return jsonify({"error": "No image provided."}), 400
    if file.mimetype not in Config.ALLOWED_IMAGE_TYPES:
        return jsonify({"error": "Please upload a JPEG, PNG or WebP image."}), 400

    image_bytes = file.read()
    if not image_bytes:
        return jsonify({"error": "The image file is empty."}), 400
    # Never trust the browser's file type: read the bytes themselves.
    problem = check_image(image_bytes)
    if problem:
        return jsonify({"error": problem}), 400

    limited = limiter.check(client_id())
    if limited == "daily_limit":
        return jsonify({"error": "Today's free descriptions are used up. Please try again tomorrow."}), 429
    if limited == "rate_limited":
        return jsonify({"error": "Too many images this hour. Please wait a little and try again."}), 429

    try:
        s = services()
        caption_text = s["caption"].generate_caption(image_bytes)
        context_result = s["context"].generate_context(image_bytes)
        enhanced = s["enhanced"].generate_enhanced_context(context_result)
        sentiment_result = s["sentiment"].analyze_sentiment(enhanced)
    except ValueError:
        return jsonify({"error": "That file could not be read as an image."}), 400
    except Exception:  # noqa: BLE001 - details go to the server log, not the client
        log.exception("Image processing failed")
        return jsonify({"error": "The description service is unavailable. Please try again."}), 502

    return jsonify(
        {
            "caption": caption_text,
            "original_context": context_result,
            "enhanced_context": enhanced,
            "sentiment_analysis": sentiment_result,
        }
    )
