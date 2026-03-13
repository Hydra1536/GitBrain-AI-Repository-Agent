from django.shortcuts import render, get_object_or_404
from core.models import Repository, Message, ChatSession
from core.jwt_auth import jwt_required


@jwt_required
def chat_page(request, repo_id):

    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    session, created = ChatSession.objects.get_or_create(
        user=request.user,
        repository=repo
    )

    messages = Message.objects.filter(session=session).order_by("created_at")

    return render(
        request,
        "chat/chat_page.html",
        {
            "repo": repo,
            "messages": messages,
            "session": session
        }
    )
