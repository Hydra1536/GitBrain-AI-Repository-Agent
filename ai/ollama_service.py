import json
import os
import requests
from ai.llm import LLMRequestError


def _ollama_timeout():
    raw_timeout = os.getenv("OLLAMA_TIMEOUT", "180")
    try:
        return float(raw_timeout)
    except ValueError:
        return 180.0


class OllamaService:

    def __init__(self, model="tinyllama"):
        self.url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
        self.model = os.getenv("OLLAMA_MODEL", model)
        self.timeout = _ollama_timeout()

    def generate(self, prompt):
        try:
            response = requests.post(
                self.url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.Timeout as exc:
            raise LLMRequestError(
                f"Ollama timed out after {self.timeout:g} seconds. Please try again.",
                status_code=504,
            ) from exc
        except requests.RequestException as exc:
            raise LLMRequestError(
                "Ollama is unavailable right now. Please try again.",
                status_code=503,
            ) from exc
        except ValueError as exc:
            raise LLMRequestError(
                "Ollama returned an invalid response.",
                status_code=502,
            ) from exc

        answer = payload.get("response")
        if not answer:
            raise LLMRequestError(
                "Ollama returned an empty response.",
                status_code=502,
            )

        return answer

    def stream_generate(self, prompt, model=None):
        # Use the provided model or fallback to the default self.model
        target_model = model or self.model

        try:
            response = requests.post(
                self.url,
                json={
                    "model": target_model,
                    "prompt": prompt,
                    "stream": True,
                },
                stream=True,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise LLMRequestError(
                f"Ollama timed out after {self.timeout:g} seconds. Please try again.",
                status_code=504,
            ) from exc
        except requests.RequestException as exc:
            raise LLMRequestError(
                "Ollama is unavailable right now. Please try again.",
                status_code=503,
            ) from exc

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
