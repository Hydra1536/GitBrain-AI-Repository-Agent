import asyncio
import httpx
import os
from asgiref.sync import sync_to_async
from django.http import StreamingHttpResponse
from django.core.cache import cache
from core.models import ChatSession, Message
from core.jwt_auth import get_user_from_access_cookie_async


async def chat_stream(request, stream_id):

    user = await get_user_from_access_cookie_async(request)
    if not user:
        return StreamingHttpResponse(
            "retry: 0\n\nevent: close\ndata: unauthorized\n\n",
            content_type="text/event-stream",
        )

    async def _get_streams():
        return await sync_to_async(request.session.get)("streams", {})

    async def _set_streams(streams):
        def _save():
            request.session["streams"] = streams
            request.session.modified = True
        return await sync_to_async(_save)()

    stream_id = str(stream_id)
    lock_key = f"stream_lock:{stream_id}"
    if not cache.add(lock_key, "1", timeout=120):
        return StreamingHttpResponse(
            "retry: 0\n\nevent: close\ndata: stream-locked\n\n",
            content_type="text/event-stream",
        )

    streams = await _get_streams()
    stream = streams.get(stream_id)

    if not stream:
        cache.delete(lock_key)
        return StreamingHttpResponse(
            "retry: 0\n\nevent: close\ndata: stream-missing\n\n",
            content_type="text/event-stream",
        )
    if stream.get("claimed"):
        cache.delete(lock_key)
        return StreamingHttpResponse(
            "retry: 0\n\nevent: close\ndata: stream-claimed\n\n",
            content_type="text/event-stream",
        )

    stream["claimed"] = True
    streams[stream_id] = stream
    await _set_streams(streams)

    question = stream.get("question")
    repo_id = stream.get("repo_id")
    session_id = stream.get("session_id")
    fastapi_url = os.getenv("FASTAPI_URL", "http://127.0.0.1:8001").rstrip("/")

    async def event_stream():
        full_answer = []

        try:
            yield "retry: 0\n\n"
            timeout = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                queue = asyncio.Queue()
                done = asyncio.Event()

                async def pump_stream():
                    try:
                        async with client.stream(
                            "POST",
                            f"{fastapi_url}/ask-repo-stream",
                            json={
                                "repo_id": repo_id,
                                "question": question
                            },
                        ) as response:
                            if response.status_code != 200:
                                await queue.put(("error", "AI service error"))
                                return

                            async for chunk in response.aiter_bytes():
                                if not chunk:
                                    continue
                                token = chunk.decode("utf-8").rstrip("\n")
                                if not token:
                                    continue
                                await queue.put(("data", token))
                    except httpx.RequestError:
                        await queue.put(("error", "AI service unavailable"))
                    finally:
                        await queue.put(("done", None))

                async def heartbeat():
                    while not done.is_set():
                        await asyncio.sleep(15)
                        await queue.put(("heartbeat", None))

                stream_task = asyncio.create_task(pump_stream())
                heartbeat_task = asyncio.create_task(heartbeat())

                try:
                    while True:
                        kind, payload = await queue.get()
                        if kind == "data":
                            full_answer.append(payload)
                        elif kind == "heartbeat":
                            yield ": keep-alive\n\n"
                        elif kind == "error":
                            yield f"event: message\ndata: {payload}\n\n"
                            break
                        elif kind == "done":
                            break
                    if full_answer:
                        if session_id:
                            try:
                                session = await sync_to_async(ChatSession.objects.get)(id=session_id)
                                await sync_to_async(Message.objects.create)(
                                    session=session,
                                    role="assistant",
                                    content="".join(full_answer),
                                )
                            except ChatSession.DoesNotExist:
                                pass
                        yield f"event: message\ndata: {''.join(full_answer)}\n\n"
                    else:
                        yield "event: message\ndata: No response generated.\n\n"
                    yield "event: close\ndata: done\n\n"
                    return
                finally:
                    done.set()
                    stream_task.cancel()
                    heartbeat_task.cancel()

        finally:
            streams = await _get_streams()
            streams.pop(stream_id, None)
            await _set_streams(streams)
            cache.delete(lock_key)

    response = StreamingHttpResponse(
        event_stream(),
        content_type="text/event-stream"
    )
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    response["Connection"] = "keep-alive"
    return response
