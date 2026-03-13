import logging
import os

from sentence_transformers import SentenceTransformer
from transformers import logging as transformers_logging

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

transformers_logging.set_verbosity_error()
transformers_logging.disable_progress_bar()
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)

MODEL_NAME = "all-MiniLM-L6-v2"


def _load_model():
    token = os.getenv("HF_TOKEN")

    # Prefer local cache to avoid startup network calls/warnings.
    if not token:
        try:
            return SentenceTransformer(MODEL_NAME, local_files_only=True)
        except Exception:
            pass

    return SentenceTransformer(MODEL_NAME, token=token)


model = _load_model()


def create_embedding(text):
    return model.encode(text).tolist()
