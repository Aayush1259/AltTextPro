"""One request to Llama 3.2 11B Vision-Instruct: an image plus an instruction."""

import base64
from io import BytesIO

from huggingface_hub import InferenceClient
from PIL import Image, ImageOps

MODEL = "meta-llama/Llama-3.2-11B-Vision-Instruct"
TIMEOUT = 60  # seconds. Without this, one stuck model call would hold its place for ever


def encode_image(image_bytes: bytes, max_size: int, quality: int) -> str:
    """Shrink the image to fit max_size and return it as base64 JPEG."""
    try:
        # Phones save the picture sideways with a note to turn it, and the model does not read the note.
        image = ImageOps.exif_transpose(Image.open(BytesIO(image_bytes))).convert("RGB")
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=quality)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
    except Exception as e:
        raise ValueError(f"Error processing image: {e}") from e


def ask(client: InferenceClient, prompt: str, image_b64: str, max_tokens: int) -> str:
    """Send the instruction and the image in one user message (multimodal prompting)."""
    completion = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        max_tokens=max_tokens,
    )
    return completion.choices[0].message.content
