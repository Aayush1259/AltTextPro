"""Scene context: the paper's "Summarize the context for this image." with metadata."""

from huggingface_hub import InferenceClient

from app.core.prompting import Metadata, context_prompt
from app.services.vision import TIMEOUT, ask, encode_image


class Context:
    def __init__(self, api_key: str):
        self.client = InferenceClient(api_key=api_key, timeout=TIMEOUT)

    def generate_context(self, image_bytes: bytes, meta: Metadata | None = None) -> str:
        image_b64 = encode_image(image_bytes, max_size=512, quality=75)
        try:
            return ask(self.client, context_prompt(meta), image_b64, max_tokens=500)
        except Exception as e:
            raise RuntimeError(f"Error generating context: {e}") from e
