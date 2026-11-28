"""Local development server. Production runs behind a WSGI server, never this."""

from app import create_app
from app.core.config import Config

app = create_app()

if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
