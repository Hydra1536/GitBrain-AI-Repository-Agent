from celery import shared_task
import os
import requests

from core.models import Repository

@shared_task
def index_repo_task(repo_id):

    repo = Repository.objects.get(id=repo_id)

    repo.status = "indexing"
    repo.save()

    try:
        fastapi_url = os.getenv("FASTAPI_URL", "http://fastapi:8001")
        response = requests.post(
            f"{fastapi_url}/ai/index-repo",
            json={"repo_id": repo_id},
            timeout=300
        )
        response.raise_for_status()
        repo.status = "ready"
    except Exception:
        repo.status = "failed"

    repo.save()
