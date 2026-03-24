import hashlib
import logging
import math
import os
import re

from sentence_transformers import SentenceTransformer
from transformers import logging as transformers_logging

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

transformers_logging.set_verbosity_error()
transformers_logging.disable_progress_bar()
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)

MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "384"))
_TOKEN_RE = re.compile(r"\w+")

_model = None
_load_error = None


def _load_model():
    token = os.getenv("HF_TOKEN")

    # Prefer local cache to avoid startup network calls/warnings.
    try:
        return SentenceTransformer(MODEL_NAME, local_files_only=True)
    except Exception as exc:
        logging.warning("Local model load failed, falling back to download: %s", exc)

    return SentenceTransformer(MODEL_NAME, token=token)


def _get_model():
    global _model, _load_error
    if _model is not None:
        return _model
    if _load_error is not None:
        raise _load_error

    try:
        _model = _load_model()
        return _model
    except Exception as exc:
        _load_error = exc
        raise


def _fallback_embedding(text: str):
    if not text:
        return [0.0] * EMBEDDING_DIM

    vec = [0.0] * EMBEDDING_DIM
    for token in _TOKEN_RE.findall(text.lower()):
        h = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % EMBEDDING_DIM
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm:
        vec = [v / norm for v in vec]
    return vec


def create_embedding(text):
    try:
        model = _get_model()
        return model.encode(text).tolist()
    except Exception as exc:
        logging.warning("Embedding model unavailable; using fallback: %s", exc)
        return _fallback_embedding(text)
