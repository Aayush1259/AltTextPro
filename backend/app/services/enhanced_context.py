from huggingface_hub import InferenceClient

from app.services.vision import TIMEOUT

class Enhanced_context:
    def __init__(self, api_key: str):
        self.client = InferenceClient(api_key=api_key, timeout=TIMEOUT)

    def generate_enhanced_context(self, context: str) -> str:
        if not context:
            raise RuntimeError("The model returned no context to work from.")

        try:
            messages = [
                {
                    "role": "system",
                    "content": [
                        {"type": "text", "text": "Rewrite the scene summary below as one richer description of 175 to 200 words, without headings. Add nothing that the summary does not say."},
                        {"type": "text", "text": context}
                    ],
                }
            ]

            completion = self.client.chat.completions.create(
                model="meta-llama/Llama-3.2-11B-Vision-Instruct",
                messages=messages,
                max_tokens=500
            )
            return completion.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Error generating context: {str(e)}")