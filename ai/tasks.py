from celery import shared_task
import requests


from core.models import Repository

@shared_task
def index_repo_task(repo_id):

    repo = Repository.objects.get(id=repo_id)

    repo.status = "indexing"
    repo.save()

    try:
        response = requests.post(
            "http://127.0.0.1:8001/ai/index-repo",
            json={"repo_id": repo_id},
            timeout=300
        )
        response.raise_for_status()
        repo.status = "ready"
    except Exception:
        repo.status = "failed"

    repo.save()
