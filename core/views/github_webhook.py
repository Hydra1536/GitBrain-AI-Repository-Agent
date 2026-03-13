import json
import requests
from django.http import JsonResponse
from core.models import Repository
from ai.tasks import index_repo_task

def github_webhook(request):

    payload = json.loads(request.body)

    repo_url = payload["repository"]["clone_url"]
    index_repo_task.delay(repo.id)
    
    try:
        repo = Repository.objects.get(url=repo_url)

        requests.post(
            "http://localhost:8001/index-repo",
            json={"repo_id": repo.id}
        )

    except Repository.DoesNotExist:
        pass

    return JsonResponse({"status": "ok"})