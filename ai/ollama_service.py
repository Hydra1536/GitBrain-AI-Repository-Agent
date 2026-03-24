import json
import os
import requests

class OllamaService:

    def __init__(self, model="tinyllama"):
        self.url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
        self.model = os.getenv("OLLAMA_MODEL", model)

    def generate(self, prompt):
        response = requests.post(
            self.url,
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )

        if response.status_code != 200:
            raise Exception(f"Ollama Error: {response.text}")

        return response.json()["response"]
    
    def stream_generate(self, prompt, model=None):
        # Use the provided model or fallback to the default self.model
        target_model = model or self.model

        response = requests.post(
            self.url, # Changed OLLAMA_URL to self.url
            json={
                "model": target_model,
                "prompt": prompt,
                "stream": True
            },
            stream=True,
            timeout=60
        )

        if response.status_code != 200:
            raise Exception(f"Ollama Error: {response.text}")

        for line in response.iter_lines():
            if not line:
                continue
            try:
                payload = json.loads(line.decode("utf-8"))
            except json.JSONDecodeError:
                continue

            chunk = payload.get("response")
            if chunk:
                yield chunk
