#uvicorn ai.main:app --reload --port 8001
#uvicorn config.asgi:application --reload --port 8000
#. .\venv\Scripts\Activate.ps1
#. ./venv_linux/bin/activate
#Get-ChildItem -Recurse -File | Where-Object { $_.FullName -notmatch "venv|staticfiles|repos|migrations|__pycache__" } | Format-Table FullName
#ngrok http 8001
#celery -A config worker --loglevel=info
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Body
from typing import Optional
from pydantic import BaseModel

from ai.rag.chunker import chunk_text
from ai.rag.embedder import create_embedding
from ai.rag.loader import load_repo_files
from ai.rag.prompt_builder import build_prompt
from .llm import LLMRequestError, generate_answer
from ai.service import ask_repo_core

from core.models import DocumentChunk, Repository
from fastapi.responses import StreamingResponse
from ai.ollama_service import OllamaService
from ai.cache import get_cached_answer, set_cached_answer
from ai.rag.query_engine import retrieve_context

app = FastAPI(title="GitBrain AI Service")

llm = OllamaService()


def _llm_http_exception(exc):
    return HTTPException(
        status_code=getattr(exc, "status_code", 503),
        detail=str(exc),
    )


class QueryRequest(BaseModel):
    question: str


class IndexRepoRequest(BaseModel):
    repo_id: int


class AskRepoRequest(BaseModel):
    repo_id: int
    question: str


class FilePathRequest(BaseModel):
    file_path: str


@app.get("/")
def health():
    return {"status": "AI service running"}


@app.post("/query")
def query_ai(data: QueryRequest):

    prompt = f"""
    Answer the following question clearly:

    {data.question}
    """

    try:
        answer = llm.generate(prompt)
    except LLMRequestError as exc:
        raise _llm_http_exception(exc)

    return {
        "question": data.question,
        "answer": answer
    }


@app.post("/index-repo")
@app.post("/index-repo/", include_in_schema=False)
@app.post("/ai/index-repo", include_in_schema=False)
@app.post("/ai/index-repo/", include_in_schema=False)
def index_repo(data: IndexRepoRequest):

    try:
        repo = Repository.objects.get(id=data.repo_id)
    except Repository.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Repository {data.repo_id} not found")

    if not os.path.isdir(repo.cloned_path):
        raise HTTPException(status_code=400, detail=f"Repo path not found: {repo.cloned_path}")

    documents = load_repo_files(repo.cloned_path)

    # Reindex from a clean state to avoid duplicate chunks.
    DocumentChunk.objects.filter(repository=repo).delete()

    chunk_count = 0

    for doc in documents:

        chunks = chunk_text(doc["content"])

        for chunk in chunks:
            embedding = create_embedding(chunk)

            DocumentChunk.objects.create(
                repository=repo,
                file_path=doc["path"],
                content=chunk,
                embedding=embedding
            )
            chunk_count += 1

    repo.indexed = True
    repo.save(update_fields=["indexed"])

    return {
        "status": "Repo indexed",
        "repo_id": repo.id,
        "files_indexed": len(documents),
        "chunks_created": chunk_count
    }

@app.post("/ask-repo")
@app.post("/ask-repo/", include_in_schema=False)
@app.post("/ai/ask-repo", include_in_schema=False)
@app.post("/ai/ask-repo/", include_in_schema=False)
def ask_repo(data: AskRepoRequest):
    try:
        answer, context = ask_repo_core(data.question, data.repo_id)
    except LLMRequestError as exc:
        raise _llm_http_exception(exc)

    return {
        "answer": answer,
        "context_used": context[:500]
    }


def _resolve_file_path(file_path: str) -> Path:
    path = Path(file_path)
    if path.is_absolute():
        return path

    if file_path.startswith("/"):
        return Path.cwd() / file_path.lstrip("/")

    base = Path.cwd()
    candidate = base / file_path
    if candidate.exists():
        return candidate

    repos_candidate = base / "repos" / file_path
    if repos_candidate.exists():
        return repos_candidate

    return candidate


@app.post("/explain-file")
@app.post("/ai/explain-file", include_in_schema=False)
@app.post("/ai/explain-file/", include_in_schema=False)
def explain_file(data: FilePathRequest):
    resolved_path = _resolve_file_path(data.file_path)
    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {resolved_path}")

    with resolved_path.open("r", encoding="utf-8") as f:
        code = f.read()

    prompt = f"""
You are a senior software engineer.

Explain the following code clearly.

CODE:
{code}
"""

    try:
        answer = generate_answer(prompt)
    except LLMRequestError as exc:
        raise _llm_http_exception(exc)

    return {
        "file_path": str(resolved_path),
        "explanation": answer
    }


@app.post("/repo-summary")
@app.post("/ai/repo-summary", include_in_schema=False)
@app.post("/ai/repo-summary/", include_in_schema=False)
def repo_summary(data: FilePathRequest):
    resolved_path = _resolve_file_path(data.file_path)
    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {resolved_path}")

    with resolved_path.open("r", encoding="utf-8") as f:
        code = f.read()

    prompt = f"""
You are a senior software engineer.

Summarize this file for a quick repository-level understanding:
1. Purpose in the system
2. Main classes/functions
3. Dependencies and interactions
4. Any obvious design concerns

FILE: {resolved_path}
CODE:
{code}
"""

    try:
        answer = generate_answer(prompt)
    except LLMRequestError as exc:
        raise _llm_http_exception(exc)
    return {
        "file_path": str(resolved_path),
        "summary": answer
    }


@app.post("/review-pr")
@app.post("/ai/review-pr", include_in_schema=False)
@app.post("/ai/review-pr/", include_in_schema=False)
def review_pr(data: FilePathRequest):
    resolved_path = _resolve_file_path(data.file_path)
    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {resolved_path}")

    with resolved_path.open("r", encoding="utf-8") as f:
        code = f.read()

    prompt = f"""
You are reviewing a pull request.

Review the following file and provide:
- Key changes implied by the file
- Potential bugs or risks
- Suggested improvements

FILE: {resolved_path}
CODE:
{code}
"""

    try:
        answer = generate_answer(prompt)
    except LLMRequestError as exc:
        raise _llm_http_exception(exc)
    return {
        "file_path": str(resolved_path),
        "review": answer
    }

@app.post("/ask-repo-stream")
@app.post("/ai/ask-repo-stream", include_in_schema=False)
@app.post("/ai/ask-repo-stream/", include_in_schema=False)
def ask_repo_stream(
    data: Optional[AskRepoRequest] = Body(None),
    question: Optional[str] = None,
    repo_id: Optional[int] = None,
):
    if data:
        question = data.question
        repo_id = data.repo_id

    if not question or not repo_id:
        raise HTTPException(status_code=422, detail="repo_id and question are required")

    normalized_question = " ".join(question.split()).lower()
    cache_key = f"repo:{repo_id}:q:{normalized_question}"
    cached = get_cached_answer(cache_key)
    if cached:
        answer = cached.get("answer") if isinstance(cached, dict) else cached
        return StreamingResponse(iter([answer]))

    context = retrieve_context(question, repo_id)

    prompt = build_prompt(question, context)

    def _stream():
        chunks = []
        try:
            for token in llm.stream_generate(prompt):
                chunks.append(token)
                yield token
        except LLMRequestError as exc:
            yield f"event: message\ndata: {str(exc)}\n\n"
            yield "event: close\ndata: error\n\n"
            return

        if chunks:
            set_cached_answer(
                cache_key,
                {"answer": "".join(chunks), "context": context},
            )

    return StreamingResponse(_stream())
