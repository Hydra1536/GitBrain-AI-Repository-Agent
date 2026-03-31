# GitBrain

GitBrain is an AI-powered GitHub repository analyzer. It clones public repositories, indexes their code, and lets you chat with the project using a retrieval-augmented generation (RAG) pipeline powered by local Ollama.

Use cases:
- Explain how a function or module works
- Summarize a repository
- Review code for bugs or risks
- Ask questions about indexed source code

## Features
- Repo cloning and indexing
- RAG-based chat over repository code
- Streaming AI responses
- File explanation and repository summary tools
- Django web UI with HTMX-style interactions
- FastAPI AI service with interactive API docs
- Docker-based local and production-friendly setup
- Authentication with email/password and Google OAuth
- GitHub webhook support for repository updates

## Tech Stack

| Stack | Contribution |
|---|---|
| Django | Main web application, authentication, dashboard, repo management, and template-driven UI |
| Django REST Framework | REST endpoints for repository submission, chat flows, and status APIs |
| SimpleJWT | Token-based API authentication |
| drf-yasg | Swagger documentation for Django APIs |
| FastAPI | AI service layer for repo Q&A, file explanation, summaries, and streaming responses |
| PostgreSQL + pgvector | Stores repository data, chat data, and vector embeddings for semantic retrieval |
| Celery | Handles background jobs such as repository indexing and embedding generation |
| RabbitMQ | Celery broker for asynchronous task delivery |
| Redis | Caching layer for AI responses and fast repeated queries |
| Ollama | Local LLM runtime used to generate answers and explanations |
| Nginx | Reverse proxy for routing requests between Django and FastAPI |
| Docker / Docker Compose | Local development and deployment orchestration |
| HTMX / Custom CSS | Dynamic UI updates and styling for the dashboard and chat views |

## System Workflow

```mermaid
flowchart TD
    U[User Browser] --> N[Nginx Reverse Proxy]
    N --> D[Django App :8000]
    N --> F[FastAPI AI Service :8001]

    D --> P[(PostgreSQL + pgvector)]
    D --> R[RabbitMQ]
    D --> C[Redis]

    R --> W[Celery Worker]
    W --> AI[Index Repository Files]
    AI --> P

    F --> P
    F --> C
    F --> O[Ollama LLM]

    U -->|Submit repo / ask question| D
    D -->|Trigger indexing| R
    D -->|Chat / summary / explain| F
    F -->|Retrieve context| P
    F -->|Generate answer| O
    F -->|Cache response| C
```

### Workflow Summary
1. The user submits a GitHub repository or asks a question from the web UI.
2. Django receives the request and stores or updates repository records.
3. Celery processes cloning, chunking, and embedding in the background.
4. PostgreSQL stores repository metadata and vectorized code chunks.
5. FastAPI retrieves relevant chunks, builds the prompt, and sends it to Ollama.
6. Redis caches repeated AI responses for faster follow-up queries.
7. The final answer is streamed back to the browser.

### Retrieval Flow

```
[Repo Code]
   ↓
Chunking
   ↓
Embedding (Sentence Transformer)
   ↓
Store in pgvector
   ↓

[User Question]

   ↓
Embedding (same model)
   ↓
Cosine similarity search
   ↓
Top 5 chunks
   ↓
Context building
   ↓
LLM answer
```

The question follows the same transformer path as the repo chunks: it is embedded with `all-MiniLM-L6-v2`, compared to stored vectors with cosine distance, and the closest five chunks become the context that is sent to Ollama.

## API Design

This project exposes two internal API surfaces: Django (app + REST) and FastAPI (AI service). They communicate over HTTP using `FASTAPI_URL`.

| Layer | Base URL | Purpose | Example Routes |
|---|---|---|---|
| Django REST | `http://localhost:8000` | Auth, repo management, chat sessions, and status APIs | `POST /api/token/`, `POST /api/submit-repo/`, `POST /api/chat/query/`, `GET /api/repo/{id}/status/` |
| FastAPI AI | `http://localhost:8001` | AI inference, repo indexing, and streaming answers | `POST /ask-repo`, `POST /ask-repo-stream`, `POST /index-repo`, `POST /explain-file`, `POST /repo-summary` |

## API Workflow

```mermaid
sequenceDiagram
    participant U as User/Browser
    participant DJ as Django (REST + UI)
    participant CE as Celery Worker
    participant FA as FastAPI AI
    participant DB as Postgres + pgvector
    participant RD as Redis
    participant OL as Ollama API

    U->>DJ: Submit repo URL
    DJ->>DB: Save repo metadata
    DJ->>CE: Enqueue indexing task
    CE->>FA: POST /index-repo
    FA->>DB: Store chunks + embeddings

    U->>DJ: Ask question
    DJ->>FA: POST /ask-repo or /ask-repo-stream
    FA->>DB: Retrieve relevant chunks
    FA->>OL: Generate answer
    FA->>RD: Cache response
    FA-->>DJ: Stream answer
    DJ-->>U: Send response
```

## External APIs And Integrations

External services are called by Django or FastAPI and then surfaced through internal endpoints or background tasks.

| External API | Where It Is Used | Integration Path |
|---|---|---|
| GitHub Webhook | Repo updates | GitHub -> Django webhook -> Celery/FastAPI reindex |
| GitHub Clone | Repo ingestion | Django/Celery clones to `./repos/` |
| Google OAuth | User login | Browser -> Django OAuth endpoints -> JWT/session |
| Ollama HTTP API | LLM inference | FastAPI -> `OLLAMA_URL` |

## API Documentation

- Django Swagger UI: `http://localhost/swagger/`
- FastAPI docs: `http://localhost:8001/docs/`

## Quick Start

### Docker
```bash
docker compose up --build -d
```

If you use Ollama on the host machine, start it separately:
```bash
ollama serve
ollama pull tinyllama
```

### Access URLs

| URL | Description |
|---|---|
| `http://localhost` | Main application |
| `http://localhost/swagger/` | Django API docs |
| `http://localhost:8001/docs/` | FastAPI documentation |
| `http://localhost/14m9n/` | Django admin |

## Local Development

### 1. Start supporting services
```bash
docker compose up postgres redis rabbitmq -d
```

### 2. Run Django
```bash
cd d:/gitbrain
# Windows:
venv\Scripts\activate
# Linux/macOS:
# source venv_linux/bin/activate

uv pip install -r requirements-django.txt
python manage.py migrate
python manage.py createsuperuser
uvicorn config.asgi:application --reload --port 8000
```

### 3. Run FastAPI
```bash
uv pip install -r requirements-fastapi.txt
uvicorn ai.main:app --reload --port 8001
```

### 4. Run Celery
```bash
celery -A config worker --loglevel=info
```

### 5. Run Ollama
```bash
ollama serve
ollama pull tinyllama
```

## Project Structure

```text
d:/gitbrain/
|-- .github/               # GitHub workflows and repository automation
|-- .env                   # Local environment configuration
|-- .env.example           # Example environment configuration
|-- ai/                    # FastAPI service, RAG pipeline, cache, and Ollama integration
|   `-- rag/               # Chunking, embedding, retrieval, prompt building, and loading
|-- config/                # Django and Celery configuration
|-- core/                  # Models, serializers, auth, views, tests, and migrations
|   `-- views/             # Dashboard, chat, repo, auth, and webhook views
|-- docker/                # Dockerfiles and Nginx configuration
|-- repos/                 # Cloned repositories and indexed source code
|-- static/                # Project CSS and frontend assets
|-- staticfiles/           # Collected static assets
|-- templates/             # Django templates for auth, dashboard, and chat UI
|-- docker-compose.yml     # Local multi-service setup
|-- docker-compose.prod.yml # Production-oriented compose file
|-- manage.py              # Django management entry point
|-- api.txt                 # API and system reference notes
|-- requirements-*.txt      # Dependency groups by service
`-- README.md               # Project overview and setup guide
```

## Configuration Notes

- `.env` contains secrets and service configuration.
- `config/settings.py` controls Django, JWT, Celery, Redis, and database settings.
- `docker/nginx/nginx.conf` defines reverse proxy routing.
- The repository clones are stored in `./repos/`.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Run the relevant tests
4. Submit a pull request

## Notes

- Ollama must be reachable from the app runtime.
- PostgreSQL uses the `pgvector` extension for embeddings.
- `staticfiles/` is generated output from static collection.
- Large cloned repositories will grow the `repos/` directory over time.

## Limitations

- Chunking slices code into fixed 500-character pieces, so a function or class may run across multiple chunks and lose surrounding context.
- Only `.py`, `.md`, `.txt`, `.js`, `.html`, and `.css` files are indexed, so other languages or binaries are ignored.
- Retrieval always returns the top five chunks per repo, which can miss multi-file explanations or instructions that span more than five segments.
- Embeddings rely on the local `all-MiniLM-L6-v2` model; if it cannot load, the fallback hash-based embedding is significantly less semantic, and downloading the model needs internet access.
- There is no chat-level memory in the vector search, so follow-up questions lean solely on the newly indexed code chunks and the latest question.
