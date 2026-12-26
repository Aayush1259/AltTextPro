"""Starts the API: python run.py"""

from waitress import serve

from app import create_app
from app.core.config import Config

app = create_app()

SERVER = {
    "threads": Config.THREADS,
    # Refuse a huge upload while it arrives. The app itself gives the exact limit.
    "max_request_body_size": int((Config.MAX_UPLOAD_MB + 1) * 1024 * 1024),
    # Waitress removes the header with the visitor's address. Behind a trusted proxy the app needs it,
    # or all visitors would share one person's hourly limit.
    "clear_untrusted_proxy_headers": not Config.TRUST_PROXY,
}

if __name__ == "__main__":
    if Config.DEBUG:  # your own computer only
        app.run(host=Config.HOST, port=Config.PORT, debug=True)
    else:
        print(f"AltTextPro API on http://{Config.HOST}:{Config.PORT}")
        serve(app, host=Config.HOST, port=Config.PORT, **SERVER)
