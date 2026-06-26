# AI Job Intelligence Bot - Setup Guide

## Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose
- PostgreSQL 16+ (or use Docker)
- Redis 7+ (or use Docker)

## Quick Start (Docker)

1. **Clone and configure:**
   ```bash
   cd job-intelligence-bot
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Start all services:**
   ```bash
   docker-compose up -d
   ```

3. **Verify health:**
   ```bash
   curl http://localhost:8000/api/health
   ```

4. **Access:**
   - Frontend: http://localhost:80
   - API Docs: http://localhost:8000/docs
   - Flower (Celery Monitor): http://localhost:5555

## Local Development

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Celery Worker

```bash
cd backend
celery -A app.celery_app.celery worker --loglevel=info
```

### Celery Beat (Scheduler)

```bash
cd backend
celery -A app.celery_app.celery beat --loglevel=info
```

## Environment Variables

See `.env.example` for a complete list of configuration variables.

### Required API Keys

| Service | Variable | How to Obtain |
|---------|----------|---------------|
| OpenAI | `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com) |
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | [developer.adzuna.com](https://developer.adzuna.com) |
| JSearch | `JSEARCH_API_KEY` | [rapidapi.com](https://rapidapi.com) |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | [developer.usajobs.gov](https://developer.usajobs.gov) |

## Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1
```
