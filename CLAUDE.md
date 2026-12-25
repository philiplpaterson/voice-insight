# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

VoiceInsight extracts insights from voice audio using transcription (AssemblyAI) and LLM analysis (OpenAI). It's a FastAPI backend with PostgreSQL storage and Redis job queue.

## Development Commands

```bash
# Start development environment with hot reload
docker compose watch

# Start without watch mode
docker compose up

# Stop all services
docker compose down

# View backend logs
docker compose logs -f backend

# View worker logs
docker compose logs -f worker

# Database shell
docker compose exec postgres psql -U voice -d voiceinsight

# Add Python dependencies (uses uv package manager)
cd backend && uv add <package_name>
```

## Architecture

### Service Stack
- **Backend**: FastAPI (Python 3.11) on port 8000
- **Worker**: ARQ worker for background job processing
- **Database**: PostgreSQL 17 on port 5432
- **Queue**: Redis 7 on port 6379

### Code Structure
```
backend/app/
├── api/routes/     # HTTP endpoints (calls.py, insights.py)
├── api/deps.py     # Dependency injection (DB sessions)
├── core/config.py  # Environment-driven settings
├── core/db.py      # Async SQLAlchemy engine
├── core/redis.py   # Redis connection and job enqueueing
├── services/       # Business logic services
│   ├── transcription.py  # AssemblyAI transcription with speaker diarization
│   └── analysis.py       # LiteLLM insight extraction
├── models.py       # SQLModel entities + Pydantic schemas
├── crud.py         # Database operations (singleton instances)
├── worker.py       # ARQ worker for background jobs
└── main.py         # App initialization, CORS, lifespan
```

### Data Flow
1. Audio uploaded → Call record created (status: UPLOADED)
2. Redis job queued → Transcription with speaker diarization via AssemblyAI (status: TRANSCRIBING → TRANSCRIBED)
3. LLM analysis → Insights extracted (status: ANALYZING → COMPLETED)

### Entity Relationships
- **Call**: Parent entity with audio metadata and processing status
- **Transcript**: Utterances with speaker labels and timing (many-to-one with Call)
- **Insight**: Extracted findings with type and confidence (many-to-one with Call)

### Key Patterns
- Async-first: AsyncSession, asyncpg driver, async CRUD methods
- Type-safe: Pydantic models for validation, SQLModel for ORM
- Dependency injection via FastAPI's `Depends()` in `api/deps.py`
- Environment config via pydantic-settings in `core/config.py`

## API Endpoints

- `POST /api/v1/calls/` - Upload audio file
- `GET /api/v1/calls/` - List calls with pagination
- `GET /api/v1/calls/{id}` - Get call details
- `GET /api/v1/calls/{id}/insights` - Get insights for a call
- `GET /api/v1/insights/` - List all insights
- `/api/v1/docs` - Swagger UI documentation

## Environment Variables

Key variables in `.env` (see `.env.example` for full list):
- `POSTGRES_*` - Database connection
- `ASSEMBLYAI_API_KEY` - Transcription service
- `OPENAI_API_KEY` - LLM for insight extraction
- `REDIS_URL` - Job queue connection
- `MAX_UPLOAD_SIZE` - Audio file limit (default 100MB)
