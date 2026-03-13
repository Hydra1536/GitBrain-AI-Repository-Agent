from django.shortcuts import render, get_object_or_404
from core.models import Repository
from core.jwt_auth import jwt_required
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


@jwt_required
def repo_status(request, repo_id):

    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    return render(
        request,
        "dashboard/repo_row.html",
        {"repo": repo}
    )


class RepoStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, repo_id):
        repo = get_object_or_404(Repository, id=repo_id, user=request.user)
        return Response(
            {
                "id": repo.id,
                "name": repo.name,
                "status": repo.status,
                "indexed": repo.indexed,
            }
        )
