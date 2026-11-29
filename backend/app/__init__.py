from flask import Flask, jsonify, redirect, request
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from app.core.config import Config
from app.core.security import add_security_headers


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = int(Config.MAX_UPLOAD_MB * 1024 * 1024)
    app.config["DEBUG"] = Config.DEBUG

    if Config.TRUST_PROXY:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Only the configured frontend origins may call the API from a browser.
    CORS(app, resources={r"/api/*": {"origins": Config.ALLOWED_ORIGINS}}, methods=["GET", "POST"])
    add_security_headers(app)

    if Config.FORCE_HTTPS:

        @app.before_request
        def _https_only():
            if not request.is_secure:
                return redirect(request.url.replace("http://", "https://", 1), code=308)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify({"error": f"Image is larger than {Config.MAX_UPLOAD_MB:g} MB."}), 413

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(405)
    def wrong_method(_error):
        return jsonify({"error": "Method not allowed."}), 405

    from app.api.routes import bp

    app.register_blueprint(bp)
    return app
