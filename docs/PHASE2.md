# Phase 2: Authentication, Authorization & Institutional Onboarding

Phase 2 implemented full authentication and authorization, the administrative CLI, faculty self-registration and approval workflows, classroom capacity management, faculty slot 1 and slot 2 assignments, student CSV ingestion with one-time activation codes, read-only administrative telemetry, and the frontend web user interface.

---

## Deliverables Completed

### 1. Authentication & Security Layer
- **Argon2id Hashing**: Password hashing with Argon2id parameters via `argon2-cffi`.
- **JWT + Rotating Refresh Tokens**:
  - Access token (15-minute expiry) in `access_token` cookie (`httpOnly`, `Secure`, `SameSite=Lax`).
  - Refresh token (7-day expiry) in `refresh_token` cookie with automatic rotation on each refresh call.
- **Double-Submit CSRF**:
  - `csrf_token` cookie set on authentication.
  - Required in `X-CSRF-Token` header for state-changing requests (`POST`, `PUT`, `DELETE`, `PATCH`).
- **5-Failure Lockout**:
  - Tracks failed attempts on the user record.
  - 5 consecutive failures triggers an immediate 15-minute lockout (`locked_until`).
  - Generic error messages protect against account enumeration.
- **Student Activation Codes**:
  - Cryptographically secure 8-character uppercase alphanumeric codes (`generate_activation_code()`).
  - Stored exclusively as SHA-256 hashes (`activation_code_hash`).
  - 14-day validity window (`activation_expires_at`).
  - Displayed and exported in CSV exactly once upon import.

### 2. Admin CLI Tooling (`backend/app/cli.py`)
- CLI command to provision initial administrator:
  ```bash
  python -m app.cli create-admin --email admin@college.edu --password "Password123!" --name "Dean"
  ```

### 3. Institutional Workflows
- **Faculty Self-Registration**:
  - Endpoint: `POST /api/v1/auth/register-faculty`
  - Creates account in `pending_approval` status.
  - Restricted to `/status` screen until approved.
- **Faculty Approval Queue**:
  - `GET /api/v1/admin/faculty/pending`
  - `POST /api/v1/admin/faculty/{id}/approve`
  - `POST /api/v1/admin/faculty/{id}/reject`
- **Classroom Cohorts & Faculty Slots**:
  - `POST /api/v1/admin/classrooms`: Creates classroom with strict capacity limit.
  - `POST /api/v1/admin/classrooms/{id}/assign-faculty`: Assigns approved faculty to Slot 1 or Slot 2. Rejects invalid slots, non-approved faculty, or assigning the same faculty to both slots.
- **Student CSV Ingestion**:
  - `POST /api/v1/admin/classrooms/{id}/students/upload`
  - Strict validation: USN regex, intra-file duplicates, database duplicates.
  - Capacity check: Aborts the entire import if `enrolled + new_rows > capacity` (never performs partial imports).
  - Returns one-time activation codes list for instant CSV download.
- **Code Re-Issue**:
  - `POST /api/v1/admin/students/{id}/reissue-code` generates a fresh 14-day activation code for locked or unactivated students.

### 4. Admin Read-Only Telemetry Boundary
- `GET /api/v1/admin/observation/classrooms/{id}/students`
- `GET /api/v1/admin/observation/sessions/{id}` (Read-only observation of turns, submissions, scorecards, and integrity events).
- `GET /api/v1/admin/health/providers`
- Admins possess zero mutating endpoints on interview data.

### 5. Frontend Pages & Components (`frontend/src/`)
- Dark-mode design system with Tailwind CSS v4 and Lucide React icons.
- `AuthContext`: Session check (`/auth/me`), login, logout, user profile state.
- `ProtectedRoute`: Role-based route guard and status screen redirect for pending/rejected accounts.
- `AppLayout`: Shell layout with role-specific navigation bars.
- Pages:
  - `LoginPage.tsx`: Dual-tab login (student USN vs faculty/admin email).
  - `ActivateStudentPage.tsx`: Account activation via 8-character code and password setup.
  - `RegisterFacultyPage.tsx`: Faculty self-registration form with department dropdown.
  - `AwaitingApprovalPage.tsx`: Dedicated status screen for pending and rejected faculty.
  - `AdminDashboard.tsx`: Metrics grid, platform health, and governance overview.
  - `FacultyApprovals.tsx`: Approval queue with one-click approve/reject actions.
  - `ClassroomsPage.tsx`: Classroom list with capacity bars, faculty slot 1/2 assignment modal, CSV upload drawer, and one-time codes CSV exporter.
  - `FacultyDashboard.tsx`: Classroom selector and student face cards with latest scores.
  - `StudentDashboard.tsx`: Profile with sanitized photo upload, enrolled classroom, published interviews, and scorecard history.

### 6. Automated Testing Verification
- **Backend Tests (Pytest)**: 21 passing tests in `backend/tests/` covering constraints, auth lockout, role-based access control, CSV capacity bounds, and health endpoints.
- **Frontend Tests (Vitest)**: 6 passing tests in `frontend/src/test/` covering UI rendering, selectors, and role dashboards.
- **Production Build**: Clean `npm run build` and TypeScript check with 0 errors.
