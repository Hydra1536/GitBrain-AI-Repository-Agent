from django.shortcuts import render
from core.models import ChatSession
from core.jwt_auth import jwt_required


@jwt_required
def chat_list(request):
    sessions = ChatSession.objects.filter(user=request.user).order_by("-created_at")
    return render(
        request,
        "chat/chat_list.html",
        {"sessions": sessions},
    )
