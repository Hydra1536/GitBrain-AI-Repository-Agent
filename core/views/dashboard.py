from django.shortcuts import render
from core.models import Repository
from core.jwt_auth import jwt_required


@jwt_required
def dashboard(request):

    repos = Repository.objects.filter(user=request.user)

    return render(
        request,
        "dashboard/dashboard.html",
        {"repos": repos}
    )
