"""Short caption (alt text) from the image, guided by any contextual metadata."""

from huggingface_hub import InferenceClient

from app.core.prompting import Metadata, caption_prompt
from app.services.vision import TIMEOUT, ask, encode_image


class Caption:
    def __init__(self, api_key: str):
        self.client = InferenceClient(api_key=api_key, timeout=TIMEOUT)

    def generate_caption(self, image_bytes: bytes, meta: Metadata | None = None) -> str:
        image_b64 = encode_image(image_bytes, max_size=1024, quality=85)
        try:
            return ask(self.client, caption_prompt(meta), image_b64, max_tokens=100)
        except Exception as e:
            raise RuntimeError(f"Error generating caption: {e}") from e
