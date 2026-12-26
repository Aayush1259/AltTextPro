"""Image-based storytelling (paper, Section III "Additional features")."""

from huggingface_hub import InferenceClient

from app.core.prompting import Metadata, story_prompt
from app.services.vision import TIMEOUT, ask, encode_image


class Story:
    def __init__(self, api_key: str):
        self.client = InferenceClient(api_key=api_key, timeout=TIMEOUT)

    def generate_story(self, image_bytes: bytes, meta: Metadata | None = None) -> str:
        image_b64 = encode_image(image_bytes, max_size=512, quality=75)
        try:
            return ask(self.client, story_prompt(meta), image_b64, max_tokens=400)
        except Exception as e:
            raise RuntimeError(f"Error generating story: {e}") from e
