import os
import time

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# gemini-2.0-flash-exp / gemini-2.0-flash have zero free-tier quota as of 2026.
# gemini-2.5-flash-lite is the current free-tier equivalent.
MODEL_NAME = "gemini-2.5-flash-lite"


class GeminiClient:
    def __init__(self):
        api_key = os.environ["GEMINI_API_KEY"]
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(MODEL_NAME)

    def generate(self, prompt: str, template_name: str = None) -> str:
        start = time.monotonic()

        try:
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=300,
                    temperature=0.7,
                ),
            )
        except Exception as e:
            raise RuntimeError(f"Gemini API call failed: {e}")

        latency_ms = (time.monotonic() - start) * 1000

        try:
            token_count = response.usage_metadata.total_token_count
        except AttributeError:
            token_count = None

        print(f"[GEMINI] template={template_name} tokens={token_count} latency_ms={latency_ms:.1f}")

        return response.text
