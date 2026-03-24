FROM python:3.11-slim

WORKDIR /app

COPY requirements-fastapi.txt .
COPY requirements-ai.txt .
COPY requirements-django.txt .
COPY requirements-celery.txt .

RUN pip install --no-cache-dir \
    -r requirements-fastapi.txt \
    -r requirements-ai.txt \
    -r requirements-django.txt \
    -r requirements-celery.txt
COPY . .

CMD ["uvicorn","ai.main:app","--host","0.0.0.0","--port","8001"]
