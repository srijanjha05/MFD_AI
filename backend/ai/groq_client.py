import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = "llama-3.3-70b-versatile"
API_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqClient:
    def __init__(self):
        self.api_key = os.environ["GROQ_API_KEY"]

    def generate(self, prompt: str, template_name: str = None) -> str:
        start = time.monotonic()

        try:
            response = requests.post(
                API_URL,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": MODEL_NAME,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 300,
                    "temperature": 0.7,
                },
                timeout=20,
            )
            response.raise_for_status()
        except Exception as e:
            raise RuntimeError(f"Groq API call failed: {e}")

        latency_ms = (time.monotonic() - start) * 1000
        data = response.json()
        token_count = data.get("usage", {}).get("total_tokens")

        print(f"[GROQ] template={template_name} tokens={token_count} latency_ms={latency_ms:.1f}")

        return data["choices"][0]["message"]["content"]
