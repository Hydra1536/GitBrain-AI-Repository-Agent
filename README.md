# GitBrain 🧠💻

[![Docker](https://img.shields.io/badge/Docker-Compose-blue)](https://docs.docker.com/compose/)
[![Django](https://img.shields.io/badge/Django-5.x-green)](https://www.djangoproject.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-yellow)](https://fastapi.tiangolo.com/)
[![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-orange)](https://ollama.com/)

**GitBrain** is an AI-powered GitHub repository analyzer. Clone any public GitHub repo, chat with it using RAG (Retrieval-Augmented Generation) powered by local Ollama LLM, get code explanations, summaries, PR reviews, and more – all in a sleek web UI.

Anyone can paste a GitHub URL and ask questions like:
- \"Explain how authentication works in this repo\"
- \"What does main.py do?\"
- \"Review this PR for bugs\"
- \"Summarize the entire project\"

![Screenshot Placeholder](screenshots/dashboard.png) *(Add your screenshots here)*

## ✨ Features
- **Repo Cloning & Indexing**: Git clone + async chunk/embed (Celery + pgvector)
- **AI Chat**: Streaming responses via Ollama (tinyllama) + RAG pipeline
- **Code Tools**: Explain files, repo summaries, PR reviews
- **Full-Stack UI**: HTMX/Tailwind + Django templates (real-time chat streaming)
- **APIs**: DRF (Django) + FastAPI (AI service) + Swagger docs
- **Production-Ready**: Docker Compose (nginx, postgres, redis, rabbitmq)
- **Auth**: Email/password + Google OAuth + JWT
- **GitHub Webhook**: Auto-reindex on repo updates

## 🚀 Quick Start (Docker - 2 minutes)

1. **Prerequisites**:
   ```
   docker compose up --build -d
   ```
   *Run Ollama on host*: `ollama serve && ollama pull tinyllama`

2. **Access**:
   | URL | Description |
   |-----|-------------|
   | http://localhost | Dashboard/Login |
   | http://localhost/swagger/ | API Docs |
   | http://localhost/14m9n/ | Django Admin |

3. **Usage**:
   - Register/Login
   - Submit GitHub repo URL → Auto-index
   - Chat! `/repo/1/chat/`

## 🛠️ Local Development

### 1. Database & Services
```bash
# Docker (optional, for DB/Redis/RabbitMQ)
docker compose up postgres redis rabbitmq -d
```

### 2. Django Backend
```bash
cd d:/gitbrain
# Linux/Mac: source venv_linux/bin/activate
# Windows: venv\Scripts\activate
uv pip install -r requirements-django.txt
python manage.py migrate
python manage.py createsuperuser
uvicorn config.asgi:application --reload --port 8000
```

### 3. FastAPI AI
```bash
uv pip install -r requirements-fastapi.txt
uvicorn ai.main:app --reload --port 8001
```

### 4. Celery Worker
```bash
celery -A config worker --loglevel=info
```

### 5. Ollama (Local LLM)
```bash
ollama serve
ollama pull tinyllama  # Or llama3.2, etc.
```

## 🏗️ Architecture

```
User (Browser) --> nginx:80
                  ├── /api/ --> django:8000 (DRF + HTMX UI)
                  └── /ai/  --> fastapi:8001 (RAG/LLM)

Django <--> Postgres (pgvector embeddings dim=384)
      <--> Celery (RabbitMQ broker)
           --> ai/tasks.py (indexing)

FastAPI <--> Postgres (query chunks)
        <--> Redis (answer cache)
        <--> Ollama:11434 (tinyllama streaming)
```

**Data Flow** (RAG):
```
GitHub URL → Clone (repos/) → Celery chunk/embed → pgvector
Question → Retrieve top-k chunks → Ollama prompt → Stream answer
```

## 📚 API Documentation
See detailed [api.txt](./api.txt) for:
- Full endpoint lists (Django HTML/DRF + FastAPI)
- DB schema (Repository, DocumentChunk, ChatSession)
- Deployment guide

**Swagger**: http://localhost/swagger/

## 🔧 Configuration
- `.env` for secrets (POSTGRES_*, GOOGLE_*, OLLAMA_*)
- `config/settings.py`: DEBUG, JWT, Celery, Redis
- Nginx: [docker/nginx/nginx.conf](./docker/nginx/nginx.conf)

## 📁 Project Structure
```
d:/gitbrain/
├── api.txt          # API docs ← Updated!
├── README.md        # This file
├── docker-compose.yml
├── docker/          # Dockerfiles
├── ai/              # FastAPI + RAG
├── config/          # Django settings
├── core/            # Models, views, serializers
├── templates/       # HTMX UI
├── static/          # CSS/JS (Tailwind)
└── requirements-*.txt
```

## 🤝 Contributing
1. Fork & PR
2. `pre-commit install` (if setup)
3. Test: `python manage.py test`
4. Docker build/test

## ⚠️ Notes
- **Ollama Required**: Host machine (host.docker.internal:11434)
- **pgvector**: Postgres extension for embeddings
- **Repos Storage**: `./repos/` – grows with cloned projects
- **Windows**: Use WSL2 for Docker/Linux venvs

---

**Built with ❤️ for developers who love AI + Code**

