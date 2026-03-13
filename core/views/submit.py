from django.shortcuts import render
from core.jwt_auth import jwt_required
import os
import git
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.models import Repository
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from drf_yasg.utils import swagger_auto_schema
from rest_framework import serializers
from core.serializers import RepoSubmitSerializer, RepositorySerializer
from ai.tasks import index_repo_task

@method_decorator(ratelimit(key='user', rate='100/h', block=True), name='dispatch')
class SubmitRepoView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(request_body=RepoSubmitSerializer)
    def post(self, request):
        github_url = request.data.get("github_url")

        if not github_url:
            return Response({"error": "GitHub URL required"}, status=400)

        repo_name = github_url.split("/")[-1]
        clone_path = f"repos/{repo_name}"

        os.makedirs("repos", exist_ok=True)
        if not os.path.exists(clone_path):
            git.Repo.clone_from(github_url, clone_path)
        else:
            repo = git.Repo(clone_path)
            # Optional: repo.remotes.origin.pull() to get updates

        repo = Repository.objects.create(
            user=request.user,
            name=repo_name,
            github_url=github_url,
            cloned_path=clone_path,
        )

        index_repo_task.delay(repo.id)

        return Response(RepositorySerializer(repo).data)

from django.shortcuts import render


@jwt_required
def submit_repo_page(request):
    return render(request, "dashboard/submit.html")
