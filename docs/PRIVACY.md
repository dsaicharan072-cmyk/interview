# Data Privacy, Retention & Third-Party Disclosures

This document outlines the data governance, privacy protections, zero-audio retention policy, third-party provider usage, and administrative data management tools per **SPEC.md §16, §20, §21**.

---

## 🔒 1. Data Minimization & Storage Architecture

The platform follows a strict privacy-by-design policy tailored for educational institutions:

| Data Type | Storage Status | Retention Location | Details |
| :--- | :--- | :--- | :--- |
| **Candidate Audio (Microphone)** | ❌ **Never Stored** | In-Memory Buffer Only | Audio chunks are processed in volatile memory for VAD (Voice Activity Detection) and streaming STT transcription, then immediately wiped. Zero raw audio is ever written to disk or database. |
| **Interviewer Audio (TTS)** | ⚠️ **Cache Only** | Local Cache / Volatile | Standard fixed phrases are cached by SHA-256 hash. No personalized audio recordings are persisted to candidate records. |
| **Voice Cloning Reference** | 🔒 **Private & Isolated** | `voice/reference/` (Gitignored) | Reference samples for fixed interviewer voice cloning remain strictly on the server, are never sent to third-party APIs, and are not tracked in git. |
| **Transcripts & Turns** | ✅ **Persisted** | PostgreSQL `turns` Table | Spoken text, normalized transcript, detected language tag, and acoustic STT confidence are stored for candidate and faculty review. |
| **Candidate Code & Submissions** | ✅ **Persisted** | PostgreSQL `submissions` Table | Source code, execution results, test pass counts, and LLM code review feedback are stored. |
| **Scorecards & Analytics** | ✅ **Persisted** | PostgreSQL `scorecards` Table | 5 dimension scores (0–10), category recommendation band, evidence quotes, and constructive study topics. |
| **Integrity Events** | ✅ **Published Only** | PostgreSQL `integrity_events` Table | In published assessments, timestamps and durations of tab switches or window blurs and paste event sizes (hash + character count) are logged. **No camera, no screen recording, and no clipboard text contents are recorded.** |
| **Application Logs** | 🔒 **Sanitized** | Local Log Files / Stdout | PII, passwords, raw speech text, and tokens are sanitized from server logs. |

---

## 🌐 2. Third-Party Provider Disclosures & Free-Tier Reality

### Important Institutional Notice
Transcripts and short streaming audio clips are processed by third-party AI providers to operate on free and affordable infrastructure:
- **Speech-to-Text (STT)**: Groq (Whisper-large-v3) or local `faster-whisper`.
- **Large Language Model (LLM)**: Google DeepMind Gemini API, Groq, or OpenRouter.
- **Execution Sandbox**: Judge0 CE or local process isolation.

> [!WARNING]
> Under free-tier terms of third-party API providers (such as Google and Groq), submitted prompts, transcripts, and audio clips may be retained or utilized by providers to improve their models under their respective terms of service. Universities and educational institutions should review these terms prior to production rollout with live students.

### Student Consent Screen
Before launching their first interview session, students are presented with an explicit, non-dismissible consent modal summarizing:
1. Micro-utterance processing for speech transcription.
2. In-browser integrity monitoring for published exam modes (tab switches and paste lengths).
3. Third-party cloud AI processing disclosures.

---

## ⏱️ 3. Retention Policies

The platform supports an automated retention cutoff via the environment variable:

```bash
# Set transcript retention duration in days (default: 0 / disabled)
TRANSCRIPT_RETENTION_DAYS=90
```

- When set to `0` or left empty, transcripts are retained indefinitely until manually exported or purged.
- When set to a positive integer (e.g., `90`), institutional policies may automatically purge turns older than 90 days.

---

## 🛠️ 4. Admin Offline Export & Purge CLI

Administrators have access to offline CLI utilities via the backend container:

### 1. Export All Transcripts & Scorecards
To back up or archive interview transcripts and scorecards to an encrypted JSONL archive:

```bash
# Run from backend environment
python -m app.cli export-transcripts --output /secure/path/transcripts_backup.jsonl
```

Each JSON line contains:
- `session_id`, `student_id`, `mode`, `status`, `started_at`, `ended_at`
- Ordered `turns` with speaker, text, normalized text, language tag, and timestamp
- Scored `scorecard` with dimension breakdown, recommendation, and feedback

### 2. Purge Raw Transcripts
To comply with data minimization and institutional retention cutoffs, administrators can purge raw transcript turns older than $N$ days:

```bash
# Permanently delete candidate turns older than 90 days
python -m app.cli purge-transcripts --days 90
```

> [!NOTE]
> Purging raw turns deletes the spoken dialogue records while keeping high-level numerical scorecards, pass/fail recommendations, and classroom analytics intact.

---

## 👤 5. Student Access Rights (GDPR / Privacy Principles)

- **Strict Student Isolation**: Students can access **only their own** profile, scorecards, and practice histories. Attempting to view another student's session ID or scorecard yields an HTTP `403 Forbidden` response.
- **No Classmate Roster Leakage**: In the student classroom portal, students can view active published assessments and their own attempt status, but can never view classmate enrollments or peer scores.
- **Password Ownership**: Students can update their passwords securely at any time with Argon2id re-hashing.
- **Profile Photo Ownership**: Students can replace their own photo (sanitized via Pillow, EXIF stripped, resized to 512x512). Admins and faculty hold read-only visibility for identity verification.
