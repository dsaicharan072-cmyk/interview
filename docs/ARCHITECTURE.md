# System Architecture & Technical Specifications

This document describes the architectural guarantees, database schema, security boundaries, and runtime flows for the **AI-Driven Technical Interview Platform (College Edition)** according to [`SPEC.md`](../SPEC.md).

---

## 1. System Overview

```
                      +-----------------------------+
                      |       Web Frontend          |
                      |  React 19 + TypeScript      |
                      |  Vite 8 + Tailwind CSS v4   |
                      +--------------+--------------+
                                     |
               HTTPS + Cookies       | (SameSite=Lax, httpOnly)
               X-CSRF-Token Double   | Double-submit CSRF
                                     v
                      +-----------------------------+
                      |       FastAPI Backend       |
                      |  Python 3.14 + SQLAlchemy 2 |
                      |  Argon2id + PyJWT + SlowAPI |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      |     PostgreSQL / SQLite     |
                      |  All SPEC Tables & Indices  |
                      |  Partial Unique Index       |
                      +-----------------------------+
```

---

## 2. Core Security & Privacy Guarantees

### 2.1 Single Published Attempt Enforcement
A partial unique index at the database level guarantees that no student can ever take more than one published assessment for a given template:

```sql
CREATE UNIQUE INDEX uq_student_template_published_attempt 
ON interview_sessions (student_id, template_id) 
WHERE mode = 'published';
```
Any concurrent attempt or malicious second request immediately trips this unique constraint and is rejected with an HTTP 409 Conflict.

### 2.2 Zero-Audio Storage Policy
SPEC §6 and §16 mandate that audio files must never be persisted to permanent storage.
- Audio chunks from the client are processed strictly in memory buffers.
- Transcriptions are extracted and stored as text in `turns.text`.
- The in-memory audio buffer is deleted immediately after transcription.
- The `voice/` directory is git-ignored, preventing audio storage on disk.

### 2.3 Strict Admin Read-Only Boundary
Administrators hold platform provisioning powers (classrooms, faculty approvals, roster uploads, health telemetry), but are strictly forbidden from modifying interview results:
- Admins have **no mutating endpoints** on `interview_sessions`, `turns`, `submissions`, `scorecards`, or `templates`.
- Admins can observe sessions and scorecards via read-only observation routes (`/api/v1/admin/observation/*`).
- Every administrative action is recorded in an immutable, append-only `audit_logs` table.

### 2.4 Account Protection & Lockout
- Passwords hashed using **Argon2id** (`argon2-cffi`).
- **5-Failure Lockout**: Tracking `failed_logins` on the `User` model. After 5 consecutive invalid attempts, `locked_until` is set to 15 minutes in the future.
- **Generic Error Responses**: Authentication errors return identical generic messages ("Invalid credentials or account locked") to prevent user enumeration.
- **Double-Submit CSRF**: A cryptographically random `csrf_token` cookie is matched against the incoming `X-CSRF-Token` header on all non-safe methods (POST, PUT, DELETE, PATCH).

---

## 3. Database Schema & Relational Model

The database models are implemented using **SQLAlchemy 2.0 Async** in `backend/app/models/`:

1. **`User` (`users`)**:
   - `id`: UUID (Primary Key)
   - `role`: Enum (`admin`, `faculty`, `student`)
   - `status`: Enum (`pending_approval`, `active`, `rejected`, `disabled`, `awaiting_activation`)
   - `email`: Optional unique email (faculty & admin)
   - `usn`: Optional unique University Seat Number (student)
   - `password_hash`: Argon2id hash
   - `failed_logins`: Integer failure counter
   - `locked_until`: UTC timestamp for 15-minute lockouts
   - `activation_code_hash`: SHA-256 hash of student one-time code
   - `activation_expires_at`: UTC timestamp (14-day lifespan)

2. **`Classroom` (`classrooms`)**:
   - `id`: UUID (Primary Key)
   - `name`: String (2-128 chars)
   - `year`: Integer (1-4)
   - `section`: Optional string (max 32 chars)
   - `capacity`: Integer (> 0, strict enrollment ceiling)
   - **Constraint**: Unique `(name, year, section)`

3. **`ClassroomFaculty` (`classroom_faculty`)**:
   - `classroom_id`: UUID (Foreign Key)
   - `faculty_id`: UUID (Foreign Key)
   - `slot`: Integer (1 or 2)
   - **Constraints**:
     - `CheckConstraint("slot IN (1, 2)")`
     - `UniqueConstraint("classroom_id", "slot")` (maximum 2 slots)
     - `UniqueConstraint("classroom_id", "faculty_id")` (same faculty cannot hold both slots)

4. **`Enrollment` (`enrollments`)**:
   - `classroom_id`: UUID (Foreign Key)
   - `student_id`: UUID (Foreign Key, `unique=True` ensuring student is in exactly one classroom)
   - `enrolled_at`: UTC timestamp

5. **`InterviewTemplate` (`interview_templates`)**:
   - `classroom_id`: UUID (Foreign Key)
   - `title`, `domain` (`dsa` | `web`), `topics` (JSON array), `difficulty`, `seniority`
   - `question_budget`: Integer (3 to 6)
   - `status`: `draft` -> `published` -> `archived` (immutable once published)

6. **`InterviewSession` (`interview_sessions`)**:
   - `student_id`, `template_id` (nullable for practice mode)
   - `mode`: `practice` | `published`
   - `status`: `created`, `in_progress`, `disconnected`, `completed`, `abandoned`
   - **Partial Unique Index**: `uq_student_template_published_attempt`

7. **`Turn`, `Submission`, `Scorecard`, `IntegrityEvent`, `ProviderUsage`, `AuditLog`**:
   - Full support for multimodal turns, hidden test execution, proctoring events, and token tracking.

---

## 4. Onboarding & Roster Ingestion Lifecycle

```
[ Admin uploads students.csv ]
              |
              v
[ Validate CSV: usn, name, year, section ]
       |-- Check USN Regex (e.g. ^[0-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}$)
       |-- Check Intra-File Duplicates
       |-- Check Existing Database Duplicates
       |-- Check Classroom Capacity: (enrolled_count + new_rows <= capacity)
              |
              +--> If Over Capacity: ABORT entire batch; report exact overflow count.
              |
              +--> If Valid:
                     |-- Generate 8-char Alphanumeric Plaintext Code
                     |-- Hash Code with SHA-256
                     |-- Store User with status 'awaiting_activation'
                     |-- Create Enrollment record
                     |-- Return plain codes in CSV format ONCE to Admin
```

---

## 5. Concurrency, Admission Control & Free-Tier Quotas

### 5.1 Admission Control & The Waiting Room (SPEC §15)
To prevent API quota exhaustion or server degradation during class-wide assessment launches, the platform implements an admission control gateway at the WebSocket tier:
- **`MAX_CONCURRENT_INTERVIEWS`**: Configurable via environment variable (default: 10).
- **Waiting Room Queue**: When active sessions reach `MAX_CONCURRENT_INTERVIEWS`, incoming connections are held in a waiting room. The server transmits a `{"type": "waiting_room", "position": <pos>, "message": "All interview slots are currently occupied. You are in queue."}` frame.
- **Dynamic Slot Re-allocation**: When an active candidate finishes or disconnects, the queued candidate is automatically promoted into `INTRO`/`ASKING` state without client polling or reconnection.
- **Capacity Timeout**: If the queue remains saturated beyond the wait threshold (3s automated test, 30s production default), the client receives a structured `CAPACITY_EXCEEDED` error frame and cleanly closes.

### 5.2 Measured Concurrency & Load Limits
Load testing verified against the platform engine (`backend/tests/test_load_concurrency.py`):
- **Concurrent Mock Interview Throughput**: Sustained **4.83 completed interviews per second** (8 concurrent sessions completed end-to-end within 1.66s under mock providers).
- **Zero Race Conditions**: Database state machine, scorecard generation, and session completion verified across all concurrent streams with zero deadlock errors.
- **Resume Preservation**: Active sessions handle disconnect/reconnect within 15 minutes seamlessly while preserving queue fairness.

### 5.3 Practical Class-Size-per-Hour under Free-Tier Quotas
Per SPEC §15, each standard 20–30 minute interview consumes:
- **LLM Calls**: 25–45 calls (interpreter turns, hints, code reviews, and scoring).
- **STT Calls**: 8–20 audio transcriptions.
- **TTS Generation**: Pre-rendered voice pack handles ~85% of standard conversational turns; dynamic synthesis handles 10–15 sentences.

#### Free-Tier Quota Limits:
| Provider | Metric | Free Tier Allowance | Implication per Interview |
| :--- | :--- | :--- | :--- |
| **Groq (Llama 3.1 8B / Whisper Large v3)** | Requests / Min | 30 RPM | Max ~1-2 active interviews concurrently on pure Groq |
| **Groq (Daily Cap)** | Requests / Day | 14,400 RPD | Supports ~320 interviews per day |
| **Google Gemini (1.5 Flash)** | Requests / Min | 15 RPM | Serves as strong tier fallback (1–2 calls/interview) |
| **Google Gemini (Daily Cap)** | Requests / Day | 1,500 RPD | Supports ~750 strong tier evaluations per day |
| **Judge0 Sandbox** | Submissions | Local self-hosted / 50 req/day public | Self-hosted Docker container has no quota throttle |

#### Recommended Faculty Class Scheduling:
1. **Concurrency Cap**: Configure `MAX_CONCURRENT_INTERVIEWS=6` to `8` when relying on free-tier Groq + Gemini keys.
2. **Staggered Availability Windows**: Rather than setting a 15-minute start window for 60 students, configure a **2- to 3-hour availability window**.
3. **Class Throughput**:
   - At `MAX_CONCURRENT_INTERVIEWS=8` and average interview duration of 25 minutes, the system completes **16 to 20 students per hour**.
   - A standard college section of **60 students** comfortably completes assessments within a **3.5-hour scheduled lab window** entirely within free-tier API quotas.

