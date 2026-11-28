from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge

from app.core.config import Config


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = int(Config.MAX_UPLOAD_MB * 1024 * 1024)

    # Only the configured frontend origins may call the API from a browser.
    CORS(app, resources={r"/api/*": {"origins": Config.ALLOWED_ORIGINS}})

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify({"error": f"Image is larger than {Config.MAX_UPLOAD_MB:g} MB."}), 413

    from app.api.routes import bp

    app.register_blueprint(bp)
    return app
