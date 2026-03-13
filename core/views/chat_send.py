import uuid
from django.shortcuts import render, get_object_or_404
from core.models import Repository, ChatSession, Message
from core.jwt_auth import jwt_required


@jwt_required
def chat_send(request):

    repo_id = request.POST.get("repo_id")
    question = request.POST.get("question")

    repo = get_object_or_404(Repository, id=repo_id, user=request.user)

    session, _created = ChatSession.objects.get_or_create(
        user=request.user,
        repository=repo,
    )

    user_msg = Message.objects.create(
        session=session,
        role="user",
        content=question
    )

    stream_id = str(uuid.uuid4())

    streams = request.session.get("streams", {})
    streams[stream_id] = {
        "question": question,
        "repo_id": repo_id,
        "session_id": session.id,
    }
    request.session["streams"] = streams
    request.session.modified = True

    return render(
        request,
        "chat/message_stream_pair.html",
        {
            "message": user_msg,
            "stream_id": stream_id
        }
    )
