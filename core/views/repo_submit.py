import requests
from django.shortcuts import render
from core.models import Repository
from core.jwt_auth import jwt_required


@jwt_required
def submit_repo(request):

    github_url = request.POST.get("github_url")
    if not github_url:
        return render(
            request,
            "dashboard/repo_row.html",
            {"error": "GitHub URL is required."},
        )

    response = requests.post(
        request.build_absolute_uri("/api/submit-repo/"),
        json={"github_url": github_url},
        headers={
            "Authorization": f"Bearer {request.COOKIES.get('access_token')}"
        }
    )

    if response.status_code == 401:
        return render(
            request,
            "dashboard/repo_row.html",
            {"error": "Session expired. Please log in again."},
        )

    if response.status_code != 200:
        return render(
            request,
            "dashboard/repo_row.html",
            {"repo": None, "error": "Failed to submit repository."},
        )

    try:
        data = response.json()
        repo_id = data.get("id")
    except ValueError:
        repo_id = None

    if not repo_id:
        return render(
            request,
            "dashboard/repo_row.html",
            {"error": "Unexpected response from server."},
        )

    repo = Repository.objects.get(id=repo_id)

    return render(
        request,
        "dashboard/repo_row.html",
        {"repo": repo}
    )
