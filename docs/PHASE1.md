# Phase 1: Project Scaffolding & Foundational Architecture

Phase 1 established the core foundations, repository layout, configuration management, database models for all SPEC tables, database migrations, and containerization.

---

## Deliverables Completed

### 1. Repository Layout & Configuration
- Strict repository structure matching SPEC §4:
  - `backend/` (FastAPI, Alembic, tests, core services)
  - `frontend/` (Vite, React 19, TypeScript, Tailwind v4)
  - `docker-compose.yml` (api, web, postgres, optional profiles for judge0 and tts)
  - `.env.example` (All configuration parameters from SPEC §17)
  - `.gitignore` (Excludes `voice/`, `.env`, build artifacts, sqlite databases)

### 2. Configuration & Logging (`backend/app/core/`)
- `config.py`: Pydantic `BaseSettings` reading database URLs, JWT keys, CORS origins, cookie domains, rate limits, and `MOCK_PROVIDERS=true`.
- `logging.py`: Structured logging filter that automatically masks tokens, passwords, authorization headers, and transcripts.
- `database.py`: SQLAlchemy 2.0 async engine and session factory with a platform-independent `GUID` type that maps to `UUID` in PostgreSQL and `CHAR(36)` in SQLite.

### 3. Database Schema Models (`backend/app/models/`)
Implemented SQLAlchemy 2 models for **every single table** specified in SPEC §5:
- `users`: User entity with role, status, Argon2id hash, and failed login tracking.
- `classrooms`: Cohorts with strictly positive capacity and unique `(name, year, section)`.
- `classroom_faculty`: Slot 1 and Slot 2 tracking with check constraints and unique index guarantees.
- `enrollments`: Student classroom enrollment with single classroom constraint.
- `interview_templates`: Template configurations with question budget (3 to 6).
- `interview_sessions`: Single published attempt enforced via partial unique index.
- `turns`, `questions`, `problems`, `submissions`, `scorecards`, `integrity_events`, `provider_usage`, `audit_logs`.

### 4. Database Migrations (Alembic)
- Generated migration `6827779779af_initial_schema_for_all_spec_models.py` creating all tables and the partial unique index.
- Validated with upgrade and downgrade tests.

### 5. Health Checks
- `GET /health/live`: Liveness probe.
- `GET /health/ready`: Readiness probe verifying async database connectivity.

### 6. Containerization
- `backend/Dockerfile`: Multi-stage, slim Python 3.14 image.
- `frontend/Dockerfile`: Multi-stage build with Nginx Alpine serving production static assets.
- `docker-compose.yml`: Wires `api`, `web`, and `postgres` networks with health checks.
