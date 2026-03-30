import requests
from django.http import JsonResponse
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from ai.llm import LLMRequestError

def chat(request):

    question = request.POST["question"]
    repo_id = request.POST["repo_id"]

    try:
        response = requests.post(
            "http://localhost:8001/ask-repo",
            json={
                "question": question,
                "repo_id": repo_id
            },
            timeout=120,
        )
        response.raise_for_status()
    except requests.Timeout:
        return JsonResponse({"error": "AI service timed out."}, status=504)
    except requests.RequestException:
        return JsonResponse({"error": "AI service unavailable."}, status=503)

    return JsonResponse(response.json())

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.models import ChatSession, Message
from core.serializers import ChatSessionSerializer


class CreateChatSession(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        repo_id = request.data.get("repo_id")

        session = ChatSession.objects.create(
            user=request.user,
            repository_id=repo_id
        )

        serializer = ChatSessionSerializer(session)

        return Response(serializer.data)
    
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated


from core.models import ChatSession, Message
@method_decorator(ratelimit(key='user', rate='100/h', method='POST'), name='dispatch')
class ChatQueryView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from ai.service import ask_repo_core

        session_id = request.data.get("session_id")
        question = request.data.get("question")

        session = ChatSession.objects.get(id=session_id)

        # Save user message
        Message.objects.create(
            session=session,
            role="user",
            content=question
        )

        # Run AI query
        try:
            answer, _context = ask_repo_core(question, session.repository_id)
        except LLMRequestError as exc:
            return Response(
                {"error": str(exc)},
                status=getattr(exc, "status_code", 503),
            )

        # Save assistant message
        Message.objects.create(
            session=session,
            role="assistant",
            content=answer
        )

        return Response({
            "answer": answer
        })
