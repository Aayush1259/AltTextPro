import logging
import threading

from flask import Blueprint, jsonify, request

from app.core.config import Config
from app.core.prompting import Metadata, MetadataError, parse_sentiment
from app.core.security import check_image, client_id, limiter
from app.services import caption, context, enhanced_context, sentiment, story

log = logging.getLogger(__name__)

bp = Blueprint("api", __name__, url_prefix="/api")

# The stages of the paper pipeline. Created lazily so the app can start
# (and be tested) without network access or API keys.
_services: dict = {}
_starting = threading.Lock()


def services() -> dict:
    # The first visitors may arrive together: one of them loads all five, the others wait.
    with _starting:
        if not _services:
            _services.update(
                caption=caption.Caption(Config.HF_TOKEN),
                context=context.Context(Config.HF_TOKEN),
                enhanced=enhanced_context.Enhanced_context(Config.HF_TOKEN),
                sentiment=sentiment.Sentiment(Config.HF_TOKEN),
                story=story.Story(Config.HF_TOKEN),
            )
    return _services


def _wants(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "on", "yes"}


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

    # Optional contextual metadata (the paper's structured multimodal prompting).
    try:
        meta = Metadata.from_form(request.form)
    except MetadataError as e:
        return jsonify({"error": str(e)}), 400
    want_story = _wants(request.form.get("story"))

    limited = limiter.check(client_id())
    if limited == "daily_limit":
        return jsonify({"error": "Today's free descriptions are used up. Please try again tomorrow."}), 429
    if limited == "rate_limited":
        return jsonify({"error": "Too many images this hour. Please wait a little and try again."}), 429

    try:
        s = services()
        caption_text = s["caption"].generate_caption(image_bytes, meta)
        context_result = s["context"].generate_context(image_bytes, meta)
        enhanced = s["enhanced"].generate_enhanced_context(context_result)
        sentiment_result = parse_sentiment(s["sentiment"].analyze_sentiment(enhanced))
        story_text = s["story"].generate_story(image_bytes, meta) if want_story else None
    except ValueError:
        return jsonify({"error": "That file could not be read as an image."}), 400
    except Exception:  # noqa: BLE001 - details go to the server log, not the client
        log.exception("Image processing failed")
        return jsonify({"error": "The description service is unavailable. Please try again."}), 502

    body = {
        "caption": caption_text,
        "original_context": context_result,
        "enhanced_context": enhanced,
        # Parsed on the server: {dominant_emotion, sentiment_score, emotional_elements} or null.
        "sentiment_analysis": sentiment_result,
        "metadata": meta.as_dict(),
    }
    if want_story:
        body["story"] = story_text
    return jsonify(body)
