FROM python:3.11-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-django.txt .
COPY requirements-celery.txt .

RUN pip install --no-cache-dir \
    -r requirements-django.txt \
    -r requirements-celery.txt
COPY . .

CMD ["celery","-A","config","worker","-l","info"]
