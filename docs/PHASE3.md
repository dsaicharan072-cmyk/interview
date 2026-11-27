# Phase 3: Interview Authoring, Classroom Layout, Student Analytics & Lifecycle

Phase 3 implements the faculty authoring lifecycle, classroom layout visualization with desk-style face cards, student multidimensional analytics with Recharts, template immutability on publish, question preview generation, and comprehensive demo seeding CLI.

---

## 🏛️ Architectural Highlights & Compliance

### 1. Topic Catalogue (§10.1)
- **Endpoint**: `GET /api/v1/faculty/topics`
- Returns official domain topics, difficulty bands, seniorities, supported programming languages, and valid question budgets:
  - **DSA Topics**: Arrays & Two Pointers, Sliding Window, Hashing & Maps, Linked Lists, Stacks & Queues, Trees & Binary Search Trees, Graphs & BFS/DFS, Heaps & Priority Queues, Dynamic Programming, Backtracking, Greedy Algorithms, Bit Manipulation.
  - **Web Topics**: DOM & Event Loop, Async JavaScript & Promises, React & Component Architecture, State Management, REST & HTTP Protocols, Web Security (CORS, CSRF, XSS), Browser Storage & Caching, Performance & Web Vitals, CSS Layouts & Flex/Grid, TypeScript & Type Systems, WebSockets & Realtime, Authentication & Tokens.
  - **Question Budget Constraints**: Strictly validated between 3 and 6 questions per interview.

### 2. Slot-Scoped Faculty Authorization (§7.2, §10.4)
- **Classroom Isolation**:
  - `GET /api/v1/faculty/classrooms` lists only classrooms where the authenticated faculty member holds `faculty_id_1` or `faculty_id_2`.
  - Faculty members cannot view, create templates for, or access student profiles in classrooms where they hold no slot (`403 Forbidden`).
  - Both Slot 1 and Slot 2 faculty hold equal collaborative rights to manage templates and view results in their shared classroom.

### 3. Student Classroom Layout & Profile Analytics
- **Classroom Face Card Roster**:
  - `GET /api/v1/faculty/classrooms/{id}/students`
  - Returns student list with `latest_interview_status` (`not started`, `in progress`, `completed`), latest score, and recommendation badge.
- **Student Profile & Progress Analytics**:
  - `GET /api/v1/faculty/students/{id}/profile`
  - Access is guarded: requesting faculty must be assigned to the student's enrolled classroom.
  - Returns:
    - Student details (name, USN, email, avatar photo URL).
    - Dimension score trends over time (DSA, Code Quality, System Design, Communication) for Recharts visualization.
    - Full scorecard history with mode labels (`published`, `practice`).
    - Integrity flags summary count (`tab_switch`, `fullscreen_exit`, `device_change`, `face_missing`).
    - Practice attempt counts vs official published attempts.

### 4. Template CRUD & Immutability Lifecycle (§5)
- **Draft Operations**:
  - `POST /api/v1/faculty/classrooms/{id}/templates`: Create draft template.
  - `GET /api/v1/faculty/templates/{id}`: Read template details.
  - `PUT /api/v1/faculty/templates/{id}`: Update draft template.
  - `DELETE /api/v1/faculty/templates/{id}`: Delete draft template.
- **Publish Immutability**:
  - `POST /api/v1/faculty/templates/{id}/publish`
  - Once published, `status = 'published'` becomes strictly **immutable**.
  - Any subsequent `PUT` or `DELETE` requests are rejected with `400 Bad Request ("Published templates are immutable")`.
  - Faculty can create an updated version using `POST /api/v1/faculty/templates/{id}/version`, which forks the template into a new draft incremented version.
- **Archive Lifecycle**:
  - `POST /api/v1/faculty/templates/{id}/archive`: Soft-archives a published template (`status = 'archived'`).
- **AI Question Preview**:
  - `POST /api/v1/faculty/templates/preview`: Provides realistic AI-generated problem previews with problem statement, constraints, I/O examples, multi-language starter code (Python, C++, JS), and evaluation rubrics.
- **Cohort Analytics & Results Table**:
  - `GET /api/v1/faculty/templates/{id}/analytics`: Returns cohort metrics (enrolled, completed, completion rate, average score), dimension score averages, weakest topics, and student roster results table.

---

## 🖥️ Frontend Implementation

### 1. Two-Path Classroom Navigation
When a faculty member selects a classroom from the "My Classrooms" grid, they are presented with **exactly two paths**:
1. **Students (Classroom Layout)**:
   - Front smartboard / podium visualization at the front of the hall.
   - Desk-style face cards arranged in seating rows with desk numbering (`DESK #1`, `DESK #2`).
   - Cards display avatar initials / photo, full name, USN, and real-time assessment status badges (`Completed`, `In Progress`, `Not Started`).
   - Clicking any desk opens the **Student Profile Modal** with:
     - Student details and photo.
     - Recharts `LineChart` showing score progression across all 4 evaluation dimensions.
     - Integrity incident breakdown by category.
     - Expandable scorecard history with mode badges.
2. **Interviews (Customisation & Analytics)**:
   - Template authoring and catalog management.
   - **Template Editor Modal**:
     - Domain toggle (DSA vs Web Development).
     - Multi-topic selector pills populated dynamically from the topic catalogue.
     - Difficulty (`easy`, `medium`, `hard`) and seniority (`entry`, `mid`, `senior`) selectors.
     - Question budget slider (3 to 6 questions).
     - Focus notes textarea with live 500-character counter.
     - Datetime availability window picker.
     - "Preview Sample Question" button opening the **Sample Question Modal**.
   - **Publish Confirmation Dialog**:
     - Highlights the single official attempt rule and permanent immutability.
   - **Template Analytics Modal**:
     - Cohort completion metrics cards.
     - Recharts `BarChart` illustrating class performance across technical dimensions.
     - Weakest topics callout cards with struggle percentages.
     - Searchable student results table with scorecards and recommendation badges.

---

## 🛠️ Demo CLI Seeder (`seed-demo`)

A comprehensive CLI utility provisions a complete demo college environment for testing and review:

```bash
cd backend
source venv/bin/activate
python -m app.cli seed-demo
```

### Seeded Credentials & Entities:
| Entity | Credentials / Details | Role |
| :--- | :--- | :--- |
| **Faculty Slot 1** | `dr.sharma@college.edu` / `Password123!` | Department Head & Faculty Slot 1 |
| **Faculty Slot 2** | `prof.patel@college.edu` / `Password123!` | Associate Professor & Faculty Slot 2 |
| **Admin** | `admin@college.edu` / `Admin123!` | Platform Administrator |
| **Classroom** | `CSE-A-2026` (Year 3, Section A, Cap: 60) | Enrolled Cohort |
| **Students** | `1MS21CS001` through `1MS21CS008` / `Password123!` | 8 Active Enrolled Students |
| **Assessments** | Midterm Data Structures & Algorithms (Published, Version 1) | With realistic scores & integrity telemetry |
| **Draft Assessment** | Advanced Full-Stack Architecture (Draft) | Editable draft assessment |

---

## 🧪 Testing Verification

### Backend Automated Tests
```bash
cd backend
source venv/bin/activate
pytest tests/test_phase3_faculty.py
```
- Covers topic catalogue endpoint compliance.
- Enforces 403 Forbidden for faculty without a classroom slot.
- Validates question budget constraints (rejects < 3 or > 6).
- Proves publish immutability (blocks PUT/DELETE on published templates).
- Verifies sample question preview generation.
- Validates cohort analytics calculations.
- **Total Backend Suite**: **27 passing tests** (`pytest tests/`).

### Frontend Automated Tests
```bash
cd frontend
npm test
```
- Tests `ClassroomLayoutView` smartboard and desk seating layout.
- Tests `FacultyDashboard` two-path navigation.
- Tests `TemplatesPage` header and management.
- Tests `PublishConfirmDialog` immutability warnings and confirmation triggers.
- Tests `SampleQuestionModal` problem statements, constraints, and starter code tabs.
- **Total Frontend Suite**: **11 passing tests** with 0 failures.

### Frontend Production Build
```bash
cd frontend
npm run build
```
- TypeScript check (`tsc -b`) and Vite production bundling completed with 0 errors.
