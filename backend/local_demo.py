"""Try the web page without a model or a key: python local_demo.py

Every reply is fixed practice text that says so. It never looks at the image, so it
says nothing about how good the real descriptions are.
"""

import json
import time

from app import create_app
from app.api import routes
from app.core.config import Config

LABEL = "[Practice text, not a real description]"


class Practice:
    def generate_caption(self, _image, meta=None):
        time.sleep(1)
        return f"{LABEL} The caption for your image appears here, in 15 to 25 words."

    def generate_context(self, _image, meta=None):
        told = meta.as_text() if meta and not meta.is_empty() else "nothing"
        return f"{LABEL} The scene is summarised here. You told the model: {told}."

    def generate_enhanced_context(self, _context):
        return f"{LABEL} A fuller description of the scene appears here."

    def analyze_sentiment(self, _description):
        return json.dumps({"dominant_emotion": "practice", "sentiment_score": 0, "emotional_elements": ["practice text"]})

    def generate_story(self, _image, meta=None):
        return f"{LABEL} A short story based on the scene appears here."


if __name__ == "__main__":
    routes._services.update(dict.fromkeys(("caption", "context", "enhanced", "sentiment", "story"), Practice()))
    print("Practice mode: replies are fixed text, no model is called.")
    create_app().run(host="127.0.0.1", port=Config.PORT)
