import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from ai.cache import get_cached_answer, set_cached_answer
from ai.llm import generate_answer
from ai.rag.prompt_builder import build_prompt
from ai.rag.query_engine import retrieve_context


def ask_repo_core(question, repo_id):
    normalized_question = " ".join(question.split()).lower()
    cache_key = f"repo:{repo_id}:q:{normalized_question}"

    cached = get_cached_answer(cache_key)

    if cached:
        if isinstance(cached, dict):
            return cached.get("answer"), cached.get("context", "")
        return cached, ""

    context = retrieve_context(question, repo_id)

    prompt = build_prompt(question, context)

    answer = generate_answer(prompt)

    set_cached_answer(cache_key, {"answer": answer, "context": context})

    return answer, context
