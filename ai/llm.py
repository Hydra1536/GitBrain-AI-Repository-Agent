import os
import requests


class LLMRequestError(RuntimeError):
    def __init__(self, message, status_code=503):
        super().__init__(message)
        self.status_code = status_code


def _ollama_timeout():
    raw_timeout = os.getenv("OLLAMA_TIMEOUT", "180")
    try:
        return float(raw_timeout)
    except ValueError:
        return 180.0


def generate_answer(prompt):
    url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
    model = os.getenv("OLLAMA_MODEL", "tinyllama")
    timeout = _ollama_timeout()

    try:
        response = requests.post(
            url,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        raise LLMRequestError(
            f"Ollama timed out after {timeout:g} seconds. Please try again.",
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
