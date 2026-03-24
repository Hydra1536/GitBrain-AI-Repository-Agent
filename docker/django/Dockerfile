FROM python:3.11-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-django.txt .
COPY requirements-celery.txt .
COPY requirements-asgi.txt .
COPY requirements-ai.txt .
COPY requirements-fastapi.txt .

RUN pip install --no-cache-dir \
    -r requirements-django.txt \
    -r requirements-celery.txt \
    -r requirements-asgi.txt \
    -r requirements-ai.txt \
    -r requirements-fastapi.txt

COPY . .

CMD ["uvicorn","config.asgi:application","--host","0.0.0.0","--port","8000"]
