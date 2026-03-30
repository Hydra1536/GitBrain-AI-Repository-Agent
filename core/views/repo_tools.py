from pathlib import Path

from django.shortcuts import render, get_object_or_404

from core.jwt_auth import jwt_required
from core.models import Repository
from ai.llm import LLMRequestError, generate_answer


@jwt_required
def repo_summary(request, repo_id):
    from ai.service import ask_repo_core
    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    try:
        summary, _context = ask_repo_core(
            "Provide a concise repository summary with key components and data flow.",
            repo.id,
        )
    except LLMRequestError as exc:
        return render(
            request,
            "chat/repo_summary_result.html",
            {"error": str(exc)},
        )

    return render(
        request,
        "chat/repo_summary_result.html",
        {"summary": summary},
    )


@jwt_required
def explain_file(request, repo_id):
    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    file_path = request.POST.get("file_path", "").strip()
    if not file_path:
        return render(
            request,
            "chat/explain_result.html",
            {"error": "File path is required."},
        )

    repo_root = Path(repo.cloned_path).resolve()
    raw_path = file_path.strip().strip('"').strip("'").replace("\\", "/")
    candidate = None

    input_path = Path(raw_path)
    if input_path.is_absolute():
        candidate = input_path.resolve()
    elif raw_path.startswith("/"):
        candidate = (repo_root / raw_path.lstrip("/")).resolve()
    elif raw_path.startswith(f"{repo.name}/"):
        candidate = (repo_root / raw_path[len(repo.name) + 1:]).resolve()
    elif raw_path.startswith(f"repos/{repo.name}/"):
        candidate = (repo_root / raw_path[len(f'repos/{repo.name}/'):]).resolve()
    else:
        candidate = (repo_root / raw_path).resolve()

    if candidate and repo_root not in candidate.parents and candidate != repo_root:
        return render(
            request,
            "chat/explain_result.html",
            {"error": "Invalid file path."},
        )

    if not candidate or not candidate.is_file():
        matches = []
        if raw_path and ("/" not in raw_path and "\\" not in raw_path):
            matches = [
                path for path in repo_root.rglob(raw_path)
                if path.is_file()
            ]

        if len(matches) == 1:
            candidate = matches[0].resolve()
        elif len(matches) > 1:
            suggestions = [str(path.relative_to(repo_root)) for path in matches[:8]]
            return render(
                request,
                "chat/explain_result.html",
                {
                    "error": "Multiple files matched. Please use one of these paths:",
                    "suggestions": suggestions,
                },
            )
        else:
            return render(
                request,
                "chat/explain_result.html",
                {
                    "error": "File not found. Try a path relative to the repo root, "
                             "an absolute path inside the repo, or just a filename.",
                },
            )

    try:
        code = candidate.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return render(
            request,
            "chat/explain_result.html",
            {"error": "File is not valid UTF-8 text."},
        )

    prompt = f"""
You are a senior software engineer.

Explain the following code clearly.

CODE:
{code}
"""

    try:
        explanation = generate_answer(prompt)
    except LLMRequestError as exc:
        return render(
            request,
            "chat/explain_result.html",
            {"error": str(exc)},
        )

    return render(
        request,
        "chat/explain_result.html",
        {"explanation": explanation},
    )
