import requests
from django.shortcuts import render, get_object_or_404
from core.models import Repository, ChatSession, Message
from core.jwt_auth import jwt_required


@jwt_required
def chat_query(request):

    repo_id = request.POST.get("repo_id")
    question = request.POST.get("question")

    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    session, _created = ChatSession.objects.get_or_create(
        user=request.user,
        repository=repo,
    )

    # Save user message
    user_msg = Message.objects.create(
        session=session,
        role="user",
        content=question
    )

    # Ask FastAPI AI service
    response = requests.post(
        "http://127.0.0.1:8001/ask-repo",
        json={
            "repo_id": repo_id,
            "question": question
        }
    )

    if response.status_code != 200:
        return render(
            request,
            "chat/messages_pair.html",
            {"messages": [user_msg]},
        )

    answer = response.json()["answer"]

    ai_msg = Message.objects.create(
        session=session,
        role="assistant",
        content=answer
    )

    messages = [user_msg, ai_msg]

    return render(
        request,
        "chat/messages_pair.html",
        {"messages": messages}
    )
