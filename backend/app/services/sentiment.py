"""Mood reading for a description, using the same Hugging Face model as the other steps.

The paper version (tag v0-paper) used OpenAI GPT-3.5-turbo for this step. Using one
provider means one key and one bill. The prompt is unchanged.
"""

from huggingface_hub import InferenceClient

from app.services.vision import TIMEOUT

PROMPT = (
    "Analyze the emotional content and sentiment of this image description. Return a JSON with: "
    "dominant_emotion, sentiment_score (-1 to 1), and emotional_elements list."
)


class Sentiment:
    def __init__(self, api_key: str, model: str = "meta-llama/Llama-3.2-11B-Vision-Instruct"):
        self.client = InferenceClient(api_key=api_key, timeout=TIMEOUT)
        self.model = model

    def analyze_sentiment(self, description: str) -> str:
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": description},
                ],
                max_tokens=300,
            )
            return completion.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Sentiment analysis failed: {e}") from e
