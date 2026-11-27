# AI-Driven Technical Interview Platform (College Edition)

An enterprise-grade, privacy-first technical interview platform engineered for universities and engineering colleges. Built strictly according to [`SPEC.md`](SPEC.md).

---

## 🌟 Key Highlights & Architectural Guarantees

1. **100% Free Tools & Free Tiers**:
   - Zero paid service required to deploy, run, and test.
   - Built-in `MOCK_PROVIDERS=true` switch enables instant offline development and testing with zero API keys or external GPU dependencies.
2. **Single Published Attempt Guaranteed at Database Level**:
   - A partial unique index (`uq_student_template_published_attempt`) on `(student_id, template_id) WHERE mode = 'published'` enforces single official attempt at the database engine level, eliminating any risk of duplicate published attempts.
3. **Strict Zero-Audio Storage Policy & Voice Cloning Consent**:
   - Raw candidate audio buffers are processed in memory and discarded immediately after speech-to-text transcription.
   - Audio files are never written to disk or database, and `voice/` is git-ignored across all environments.
   - **Voice Owner Consent**: The interviewer voice is cloned from an authorized reference recording provided by the platform owner at `voice/reference/`. The voice owner has explicitly consented to voice cloning for technical interview conduction within this college platform (documented in `docs/VOICE.md`). No student voice is ever recorded or cloned.
4. **Admin Read-Only Boundary**:
   - Admins can provision classrooms, assign faculty slots (max 2 per classroom), review pending faculty, and upload student rosters.
   - Admins have **zero mutating routes** on interview sessions, turns, submissions, templates, or scorecards.
5. **Classroom Capacity Enforced**:
   - Strict capacity limit check halts bulk CSV ingestion if enrolled students + new batch exceeds capacity limit (`enrolled + rows > capacity`), preventing silent partial imports.
6. **Authentication & Rate Limiting**:
   - Argon2id password hashing.
   - Short-lived JWT access tokens (15m) + rotating refresh tokens (7d) in `httpOnly`, `Secure`, `SameSite=Lax` cookies.
   - Double-submit CSRF tokens on all state-changing endpoints.
   - 5 consecutive failed logins trigger an automatic 15-minute account lockout.
   - One-time 8-character student activation codes (SHA-256 hashed, 14-day expiry) generated and displayed exactly once for distribution.

---

## 🛠️ Technology Stack

- **Frontend**:
  - React 19 + TypeScript + Vite 8
  - Tailwind CSS v4 (`@tailwindcss/vite`)
  - React Router 7 with role-based route guards
  - TanStack Query v5 + Lucide React
  - Vitest + React Testing Library (JSDOM)
- **Backend**:
  - Python 3.14 + FastAPI (async)
  - SQLAlchemy 2 (asyncio) + AsyncPG (PostgreSQL) / aiosqlite (test suite)
  - Alembic for database migrations
  - Argon2-cffi + PyJWT + SlowAPI rate limiting + Pillow image sanitizer
  - Pytest + Pytest-asyncio

---

## 🚀 Quick Start Guide

### Option 1: Docker Compose (Full Stack)

Ensure Docker is installed and running:

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Build and start containers
docker-compose up -d

# 3. Apply database migrations
docker-compose exec api alembic upgrade head

# 4. Provision initial administrator
docker-compose exec api python -m app.cli create-admin \
  --email admin@college.edu \
  --password "AdminPassword123!" \
  --name "Dean of Academics"
```

The web application will be accessible at `http://localhost:3000` (or `http://localhost:5173` in development mode) and API docs at `http://localhost:8000/docs`.

---

### Option 2: Local Development Setup

#### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Provision initial admin
python -m app.cli create-admin \
  --email admin@college.edu \
  --password "AdminPassword123!" \
  --name "Administrator"

# (Optional) Seed demo college environment for testing
python -m app.cli seed-demo

# Start FastAPI development server
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```

Visit `http://localhost:5173` to access the application.

---

## 🧪 Running Automated Tests

### Backend Test Suite (Pytest)

The backend test suite validates all database constraints, partial unique indexes, faculty slot caps, CSV capacity enforcement, 5-failure lockout, RBAC isolation, student privacy isolation, upload sanitization, single published attempt guarantees, LLM gateway failovers, dual-solution problem verification, and sandbox containment:

```bash
cd backend
source venv/bin/activate
pytest
```
*Result: 51 passing automated tests.*

### Frontend Test Suite (Vitest)

Validates UI rendering, role guards, input validation, navigation flows, student practice setup, consent modal, mic check, interview room live connection, and profile photo management:

```bash
cd frontend
npm test
```
*Result: 16 passing automated tests.*

### Frontend Build Verification

```bash
cd frontend
npm run build
```
*Output: Production bundle created with zero TypeScript or Vite errors in ~380ms.*

---

## 📋 Phase Roadmap

- [x] **Phase 1: Project Scaffolding & Architecture**
  - Database schema for all tables in SPEC §5 with partial unique index.
  - Docker Compose setup, Alembic migrations, logging, error handling, health checks (`/health/live`, `/health/ready`).
- [x] **Phase 2: Authentication, Authorization & Onboarding**
  - Argon2id password hashing, JWT + rotating refresh cookies, CSRF protection, 5-failure lockout.
  - Admin CLI provisioning (`create-admin`).
  - Faculty self-registration & admin approval queue.
  - Classroom cohorts with capacity enforcement, slot 1/slot 2 faculty assignment.
  - Student CSV bulk ingestion with one-time activation codes CSV download.
  - Read-only observation APIs for admins.
- [x] **Phase 3: Interview Authoring & Assessment Lifecycle**
  - Topic catalogue endpoint (SPEC §10.1: DSA & Web topics, languages, question budget 3–6).
  - Slot-scoped faculty access (Slot 1 and Slot 2 parity; unassigned faculty receive 403 Forbidden).
  - Classroom layout view with front smartboard and desk-style student face cards.
  - Detailed student progress profile with Recharts score trends over time, mode-labeled scorecards, and integrity flags breakdown.
  - Template authoring with difficulty, seniority, question budget slider, and focus notes (≤500 chars).
  - AI sample question preview modal with code starter tabs and rubrics.
  - Immutability on publish (edits rejected with 400; new version creation supported).
  - Cohort analytics with dimension averages, weakest topics, and student results table.
  - Interactive CLI seeder (`seed-demo`) provisioning 2 faculty, 1 classroom, 8 students, and scored interviews.
- [x] **Phase 4: Student Experience, Upload Safety & Session Lifecycle**
  - Student profile, Argon2id change password, scorecard history (strictly own only).
  - Secure photo upload with magic-byte content sniffing, Pillow re-encoding, EXIF stripping, 512x512 downsampling, UUID filenames, local/Supabase storage backend, and RBAC-authenticated photo serving.
  - Student classroom assessment page with published template availability windows and attempt status (strictly no peer roster or classmate data).
  - Practice setup wizard validating domain, catalogue topics, difficulty, seniority, and question budget (3–6).
  - Session creation endpoints with double-click idempotency and database-level single published attempt enforcement (`uq_student_template_published_attempt`).
  - 15-minute disconnection resume lifecycle rules.
  - Pre-interview candidate consent modal with editable disclosures ([`frontend/src/config/consent.ts`](frontend/src/config/consent.ts)).
  - Browser-native Web Audio hardware verification screen (`MicCheckModal`) with live volume levels meter, 3-second sample test utterance, and headphone recommendation banner.
- [x] **Phase 5: LLM Gateway, Multi-Language Sandbox & Problem Pipeline**
  - Multi-tier LLM gateway (fast/strong) with Gemini, Groq, OpenRouter, and Mock providers.
  - Token-bucket rate limiting, 3-state circuit breaker, exponential backoff with jitter, daily `provider_usage` telemetry.
  - Pydantic schema validation with 1 automatic repair retry; prompt size controls.
  - Prompt-injection defense: candidate speech, code, and focus notes encapsulated in `<candidate_code>`, `<candidate_speech>`, `<faculty_focus_notes>` data blocks.
  - Execution sandbox: `Judge0Provider` for C, C++, Python, and JavaScript with SPEC §11 limits, Docker Compose integration, and local subprocess fallback.
  - Verified DSA problem authoring pipeline: reference and brute-force dual-solution verification with identical output enforcement, expected outputs populated from executed reference solutions, $\ge 8$ test cases, 3 regenerations, and database pool fallback.
  - CLI `generate-problem-pool` with topic, difficulty, domain, count, progress indicator, and resume capability.
  - Web task generators (`web_html_css`, `web_js`, `web_react`, `web_node_express`, `web_mongo`) with in-process request injection and in-memory Mongo harnesses.
  - Faculty preview endpoint hooked to real problem generator with pool fallback and zero hidden-test leakage.
  - Comprehensive operations runbook ([`docs/RUNBOOK.md`](docs/RUNBOOK.md)) and architecture review ([`docs/PHASE5.md`](docs/PHASE5.md)).
- [x] **Phase 6: Audio, STT/TTS & Turn Orchestration Engine**
  - Zero-audio-storage STT pipeline with Groq Whisper, faster-whisper, domain vocabulary bias prompt, and acoustic confidence scoring.
  - Low-latency TTS voice pack manager with 22 pre-rendered WAV clips, SHA-256 synthesis caching, sentence splitter ($\le 20$ words per clause), and multilingual conversational flavour tags (`{{flavour:ack:hi}}`, etc.).
  - Language interpretation pipeline with fast LLM normalization, intent detection, and 4-tier decision policy ($\ge 0.75$, $0.45\text{--}0.75$, $<0.45$, max 2 clarifications $\to$ typed fallback with zero score penalty).
  - Bi-directional WebSocket endpoint (`/ws/interview/{session_id}`) with JWT cookie/query auth, speech barge-in interrupt cancellation, live captions, tiered hints, code runs against visible tests, and code submits against hidden tests without leakage.
  - Complete Phase 6 engineering architecture documentation in [`docs/PHASE6.md`](docs/PHASE6.md).
- [x] **Phase 7: Full Interview Conduction, Monaco Code Workspace & Live Evaluation**
  - Multi-dimensional evaluation engine (`InterviewEvaluator`) scoring 5 core dimensions: Problem Solving, Code Correctness & Quality, Communication, Concept Knowledge, and Complexity Awareness.
  - Domain-specific deterministic weighting for DSA and Web Development tracks with strict categorical recommendation bands (`Strong | Good | Borderline | Needs Improvement`).
  - Strict invariant enforcement preventing hint-dependent failing solutions from receiving `Strong`.
  - Transcript evidence quote verification ensuring all feedback quotes match candidate utterances.
  - Client-side proctoring integrity monitoring for published assessments (tab switches with duration, window focus loss, large paste heuristics) with non-intrusive notification banners.
  - Seamless end-of-interview scoring overlay and real-time scorecard delivery over WebSocket.
  - Complete architecture documentation in [`docs/PHASE7.md`](docs/PHASE7.md).
- [x] **Phase 9: Comprehensive Scorecard UI, Evaluation Logic & Admin Observation**
  - Scorecard generation with 5 dimensions, categorical recommendation bands, and override rules.
  - Interactive scorecard components reused across Student, Faculty, and Admin portals.
  - Proctoring integrity timeline (published assessments only) with plain wording.
  - Admin read-only drill-down portal with zero mutating endpoints on candidate records.
- [x] **Phase 10: Evaluation Harness, Full RBAC Matrix, Security Hardening & Conformance**
  - Golden synthetic multi-lingual evaluation benchmark (`tools/eval/`) with Hindi/Telugu/Tamil/Kannada mixed speech.
  - Monotonic scoring ordering, language invariance, prompt injection resistance, and evidence grounding tests.
  - Full RBAC matrix test covering every route x every role with build failure enforcement.
  - Complete security pass: SlowAPI rate limits, double-submit CSRF, HTTP security headers, upload fuzzing, WebSocket abuse controls, SQLi/XSS probes.
  - Load testing validating admission control and waiting room under concurrent pressure.
  - Full operations documentation, runbooks, privacy disclosures, and SPEC conformance report.

---

## 🎙️ Building the Voice Pack

To build pre-rendered voice clips without requiring a GPU at runtime:

1. Place the authorized reference sample at `voice/reference/sample.wav` (1–5 min clean mono audio, 24 kHz).
2. Run the voice pack builder:
   ```bash
   python tools/build_voice_pack.py \
     --reference voice/reference/sample.wav \
     --output voice/pack \
     --model f5-tts
   ```
3. Audit the generated clips with the visual listening sheet:
   ```bash
   open voice/pack/listening_sheet.html
   ```
4. For machines without a local GPU, run [`tools/voice_pack_builder_colab.ipynb`](tools/voice_pack_builder_colab.ipynb) on a free Google Colab T4 GPU instance and download the resulting `voice/pack/` archive.

---

## 📚 Generating the Problem Pool

Pre-generating problems avoids runtime LLM generation latency and safeguards free-tier quota limits:

```bash
cd backend
source venv/bin/activate

# Generate 10 medium DSA hashing problems with dual-solution validation
python -m app.cli generate-problem-pool \
  --domain dsa \
  --topic hashing \
  --difficulty medium \
  --count 10

# Generate web development React challenges
python -m app.cli generate-problem-pool \
  --domain web \
  --topic react \
  --difficulty medium \
  --count 5
```

---

## 🔬 Evaluation Harness & Quality Benchmarks

The evaluation harness in [`tools/eval/`](tools/eval/) validates evaluator reliability, monotonic scoring (Strong > Medium > Weak), language invariance across Indic code-mixed speech, and injection resistance:

```bash
# Run against mock LLM (CI mode)
python tools/eval/eval_harness.py

# Run against real LLM provider (requires GEMINI_API_KEY)
python tools/eval/eval_harness.py --real
```
See [`docs/EVALUATION.md`](docs/EVALUATION.md) for benchmark interpretation, threshold tuning, and prompt adjustment procedures.

---

## 🎭 End-to-End Playwright Testing

The frontend E2E test suites validate the complete candidate experience and the manual acceptance checklist (Items 1–10 from SPEC §18):

```bash
cd frontend

# Run standard end-to-end interview flow
npx playwright test e2e/interview.spec.ts

# Run manual acceptance checklist verification suite
npx playwright test e2e/manual_acceptance.spec.ts
```

---

## 🌐 Production Deployment Guide

### Deploying Frontend to Free Static Hosting (Vercel / Netlify / Cloudflare Pages)

1. Build the production bundle:
   ```bash
   cd frontend
   npm run build
   ```
2. Configure the deployment provider:
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Add a single-page application (SPA) rewrite rule:
   - For **Vercel** (`vercel.json`):
     ```json
     {
       "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
     }
     ```
   - For **Netlify** (`public/_redirects`):
     ```text
     /*    /index.html   200
     ```
4. Set environment variable on the host:
   ```text
   VITE_API_URL=https://api.yourcollege.edu
   ```

### Deploying Backend API to a College Server or Free VM (Ubuntu / Debian)

1. Install Python 3.14+, PostgreSQL 15+, and Nginx.
2. Clone repository to `/var/www/interview-platform`.
3. Set up environment:
   ```bash
   cp .env.example .env
   # Edit .env with production credentials, DATABASE_URL, and SECRET_KEY
   ```
4. Configure systemd service `/etc/systemd/system/interview-api.service`:
   ```ini
   [Unit]
   Description=Interview Platform FastAPI Service
   After=network.target

   [Service]
   User=www-data
   WorkingDirectory=/var/www/interview-platform/backend
   ExecStart=/var/www/interview-platform/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
5. Configure Nginx with WebSocket upgrade support:
   ```nginx
   server {
       server_name api.yourcollege.edu;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }

       location /ws/ {
           proxy_pass http://127.0.0.1:8000;
           proxy_http_version 1.1;
           proxy_set_header Upgrade $http_upgrade;
           proxy_set_header Connection "upgrade";
           proxy_set_header Host $host;
           proxy_read_timeout 86400;
       }
   }
   ```

---

## 💾 PostgreSQL Backup & Restore

### Backup
```bash
# Dump compressed PostgreSQL database backup
pg_dump -h localhost -U postgres -d interview_db -F c -b -v -f /backup/interview_backup_$(date +%Y%m%d).dump
```

### Restore
```bash
# Restore from backup
pg_restore -h localhost -U postgres -d interview_db -v -c /backup/interview_backup_YYYYMMDD.dump
```

---

## 🔑 Secret Key Rotation Procedure

To rotate platform secrets without downtime:

1. **JWT Secret (`SECRET_KEY`)**:
   - Generate a new 64-character secret: `openssl rand -hex 32`
   - Update `SECRET_KEY` in `.env` and restart backend workers.
   - Active student sessions will refresh automatically via their refresh tokens.
2. **Database Credentials**:
   - Update PostgreSQL user password: `ALTER USER interview_app WITH PASSWORD 'NewPassword123!';`
   - Update `DATABASE_URL` in `.env` and reload systemd service.
3. **Provider API Keys (Gemini / Groq)**:
   - Provision replacement key in provider dashboard.
   - Update `GEMINI_API_KEY` or `GROQ_API_KEY` in `.env`.
   - Reload API worker process (`sudo systemctl reload interview-api`).


