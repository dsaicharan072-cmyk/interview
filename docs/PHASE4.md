# Phase 4: Student Experience, Upload Safety & Session Lifecycle

Phase 4 implements the complete student experience, secure photo upload with EXIF stripping and content sniffing, strictly isolated classroom data, practice setup validation, session creation and resume lifecycle, pre-interview consent disclosures, and browser-native audio mic check.

---

## 🏛️ Architectural Highlights & Compliance

### 1. Upload Safety & Image Sanitization (§16, §7.3)
- **Service**: [`backend/app/services/storage_service.py`](file:///Users/draksharapusaicharan/Desktop/projects/interview/backend/app/services/storage_service.py)
- **Safety Enforcement Pipeline**:
  1. **Magic-Byte Content Sniffing**: Inspects raw leading bytes to detect true MIME type (`image/jpeg`, `image/png`, `image/webp`). Rejects mismatched extensions or spoofed file payloads with `400 Bad Request`.
  2. **Size Enforcement**: Strictly enforces $\le 2\text{ MB}$ upload size limit (`413 Payload Too Large`).
  3. **Pillow Re-encode & EXIF Stripping**: Opens the image with Pillow, discards all EXIF / metadata segments (preventing geolocation/device leakage and parser exploits), converts RGBA to RGB if saving JPEG, and saves a freshly encoded binary stream.
  4. **Dimension Resizing**: Resizes images larger than $512\times 512$ using high-quality thumbnail downscaling while preserving aspect ratio.
  5. **Random UUID Filenames**: Strips user-supplied filenames entirely and generates random UUID identifiers (`{uuid4}.{ext}`) to eliminate path traversal vulnerabilities.
  6. **Storage Backends**: Pluggable storage abstraction supporting `STORAGE_BACKEND=local` (`uploads/avatars/`) and `STORAGE_BACKEND=supabase` with presigned upload URLs.
- **Authenticated Photo Route**:
  - Endpoint: `GET /api/v1/students/{student_id}/photo`
  - Access Control:
    - A student can access their own photo.
    - A student attempting to access another student's photo receives `403 Forbidden`.
    - Faculty members can access photos of students enrolled in their assigned classroom slots. Unassigned faculty receive `403 Forbidden`.
    - Emits `Cache-Control: private, max-age=3600`.

### 2. Student Endpoints & Data Isolation (§7.3)
- **Profile & Password**:
  - `GET /api/v1/students/me`: Returns student profile, USN, classroom assignment, and photo URL.
  - `POST /api/v1/students/me/photo`: Uploads and sanitizes photo.
  - `POST /api/v1/students/me/change-password`: Verifies current password and re-hashes with Argon2id.
- **Classroom Assessment View (Strict Roster Isolation)**:
  - `GET /api/v1/students/me/classroom`
  - Returns enrolled classroom metadata and published interview templates with:
    - Attempt status: `not_started`, `in_progress`, or `completed`.
    - Active availability windows (`available_from` and `available_until`).
    - Attempt metadata (`session_id`, `score`, `completed_at`).
  - **Zero Roster Leakage Guarantee**: Strictly excludes classmate lists, peer counts, or other students' performance data.
- **Scorecard History**:
  - `GET /api/v1/students/me/scorecards`: Lists scorecards belonging exclusively to the authenticated student.
  - `GET /api/v1/students/scorecards/{id}`: Detailed scorecard view with ownership validation (`403 Forbidden` if student attempts to inspect another student's scorecard).
- **Practice Setup Validation**:
  - `POST /api/v1/students/practice/validate`
  - Validates practice parameters against the official topic catalogue:
    - Domain (`dsa` or `web`).
    - Topic list (must be non-empty and valid catalogue topics).
    - Difficulty (`easy`, `medium`, `hard`) and seniority (`entry`, `mid`, `senior`).
    - Question budget strictly between 3 and 6 questions.

### 3. Session Creation & Lifecycle Endpoints (§8.1, §8.3, §21)
- **Practice Session Creation**:
  - `POST /api/v1/interviews/practice`: Creates an unconstrained practice interview session (`template_id = None`, `mode = 'practice'`).
- **Published Assessment Start & Single Attempt Guarantee**:
  - `POST /api/v1/interviews/published/{template_id}`
  - **Single Attempt Rule**:
    - Backed by the PostgreSQL / SQLite partial unique index:
      `uq_student_template_published_attempt` ON `interview_sessions (student_id, template_id) WHERE mode = 'published'`.
    - **Race Condition & Double-Click Handling**:
      - If an active session already exists in `created` or `in_progress` status (e.g. from rapid double-clicks on the "Start" button), the endpoint idempotently returns the existing session.
      - If the attempt was already `completed` or `abandoned`, subsequent attempts are blocked with `409 Conflict ("You have already completed your official attempt for this interview")`.
    - **Availability Windows**: Rejects attempts before `available_from` or after `available_until` with `403 Forbidden`.
- **Session Resumption Rules**:
  - `POST /api/v1/interviews/{session_id}/resume`
  - Enforces 15-minute disconnect resume window per SPEC §8.3:
    - If disconnected or refreshed within 15 minutes of the last turn/heartbeat, resumes session in `in_progress` status.
    - If inactive for $>15$ minutes, rejects resumption with `410 Gone ("Interview session expired due to prolonged disconnection")`.
- **Session Inspection**:
  - `GET /api/v1/interviews/{session_id}`: Strictly verifies student ownership (`403 Forbidden` if unauthorized).

---

## 🖥️ Frontend Implementation

### 1. Student Navigation & Layout
Updated student navigation bar in [`frontend/src/components/layout/AppLayout.tsx`](file:///Users/draksharapusaicharan/Desktop/projects/interview/frontend/src/components/layout/AppLayout.tsx) to provide clean access to:
- **Dashboard** (`/student/dashboard`)
- **My Classroom** (`/student/classroom`)
- **Practice** (`/student/practice`)
- **Scorecards** (`/student/scorecards`)
- **Profile** (`/student/profile`)

### 2. Student Home Dashboard (`StudentHome.tsx`)
- Displays greeting with student USN and classroom badge.
- Classroom assessment banner showing published assignments, availability windows, and status badges (`Completed`, `In Progress`, `Not Started`).
- Quick-action card to launch practice interviews.
- Recent scorecards summary card with direct link to complete history.

### 3. Classroom Assessment Page (`StudentClassroomPage.tsx`)
- Displays classroom details (Year, Section, Cohort Name) with zero peer roster data.
- Published templates with status indicators, question budgets, and countdown/window dates.
- Direct "Start Assessment" action triggering the **Consent Disclosure Modal** followed by the **Mic Check Modal**.
- Resumes in-progress sessions seamlessly.

### 4. Practice Setup Wizard (`PracticeSetupPage.tsx`)
- **Domain Selection**: Visual toggle between Data Structures & Algorithms and Web Development.
- **Topic Selection**: Interactive pill badges dynamically fetched from the topic catalogue.
- **Difficulty & Seniority**: Selectors for easy/medium/hard and entry/mid/senior.
- **Question Budget Slider**: Interactive slider constrained between 3 and 6 questions.
- **Instant Validation**: Client and server-side validation preventing invalid configurations.

### 5. Scorecard History (`StudentScorecardsPage.tsx`)
- Filterable by session mode: All, Official Published, or Practice.
- Metrics cards displaying average score and completed interviews.
- Expandable scorecard cards displaying dimension score breakdowns (DSA, Code Quality, System Design, Communication), key strengths, and tailored study suggestions.

### 6. Profile Page with Face Card Preview (`StudentProfilePage.tsx`)
- **Live Face Card Preview**: Displays an exact replica of the faculty's classroom desk card (`DESK #4 - 1MS21CS004`), showing students how their uploaded photo and avatar appear to professors.
- **Secure Photo Upload**: File dropzone accepting JPEG/PNG/WebP $\le 2\text{ MB}$, client-side type and size validation, instant image cropping preview, and upload progress indicators.
- **Password Management**: Form to change password with Argon2id re-hashing and confirmation validation.

### 7. Pre-Interview Consent Disclosure Modal (`ConsentModal.tsx`)
- Controlled disclosure modal displayed before starting an official or practice interview.
- Text defined in a single editable configuration file: [`frontend/src/config/consent.ts`](file:///Users/draksharapusaicharan/Desktop/projects/interview/frontend/src/config/consent.ts).
- Enforces SPEC §16 disclosure requirements:
  - Evaluation criteria & dimensions.
  - Transient audio processing with zero audio recording storage.
  - Proctoring & anti-cheating telemetry (fullscreen, tab switching).
  - Single official attempt warning.
- Agreement checkbox enables the "Proceed to Hardware Check" button.

### 8. Hardware & Microphone Verification Modal (`MicCheckModal.tsx`)
- Utilizes browser-native Web Audio APIs:
  - `navigator.mediaDevices.getUserMedia({ audio: true })`.
  - `AudioContext` and `AnalyserNode` for a real-time, animated 16-bar volume meter.
  - `MediaRecorder` for a 3-second sample utterance test with instant audio playback.
- **Headphone Recommendation Banner**: Prominently warns candidates to wear headphones or earphones per SPEC §8.7 to prevent microphone acoustic echo.
- "Ready to Begin" button enabled only after microphone access is verified.

---

## 🧪 Testing Verification

### Backend Pytest Suite
```bash
cd backend
source venv/bin/activate
pytest tests/test_phase4_student.py
```
**Test Coverage:**
- `test_student_cannot_read_another_student_profile`: Verifies `403 Forbidden`.
- `test_student_cannot_read_another_student_photo`: Verifies `403 Forbidden` on unauthorized photo routes.
- `test_student_cannot_read_another_student_session`: Verifies `403 Forbidden` on unauthorized session access.
- `test_student_cannot_read_another_student_scorecard`: Verifies `403 Forbidden` on unauthorized scorecard queries.
- `test_upload_rejects_non_image_files`: Uploading `.txt` or `.pdf` returns `400 Bad Request`.
- `test_upload_rejects_oversized_files`: Uploading $>2\text{ MB}$ returns `413 Payload Too Large`.
- `test_upload_strips_exif_and_resizes`: Confirms EXIF metadata is completely stripped and image is downsampled to $\le 512\times 512$.
- `test_single_published_attempt_and_double_click_safety`: Tests rapid double-click idempotency and ensures second attempt after completion returns `409 Conflict`.
- `test_student_classroom_page_has_no_roster`: Confirms zero classmate roster exposure.

**Full Backend Suite:** **35 passed in 4.59s** (`pytest tests/`).

### Frontend Vitest Suite
```bash
cd frontend
npm test
```
**Test Coverage:**
- `ConsentModal`: Renders mandatory disclosure text, checkbox, and agreement buttons.
- `MicCheckModal`: Renders live audio level meter and headphone recommendation banner.
- `PracticeSetupPage`: Domain selection, topic pills, difficulty, and question budget slider.
- `StudentProfilePage`: Face card avatar preview, photo upload dropzone, and password change form.

**Full Frontend Suite:** **15 passed in 1.20s** (`npm test`).

### Frontend Production Build
```bash
cd frontend
npm run build
```
- Bundles cleanly with zero TypeScript errors in 379ms.
