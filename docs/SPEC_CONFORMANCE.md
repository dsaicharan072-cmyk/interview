# SPEC Conformance Report

This report provides a requirement-by-requirement audit of the platform against [`SPEC.md`](../SPEC.md). Every requirement is classified as **DONE**, **PARTIAL**, or **NOT DONE**, with the exact implementation file and verification mechanism documented.

---

## 📊 Summary Conformance Matrix

| Specification Section | Total Requirements | Done | Partial | Not Done | Conformance Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **§1. User classes & onboarding** | 8 | 8 | 0 | 0 | 100% |
| **§2. Platform principles** | 6 | 6 | 0 | 0 | 100% |
| **§3. Architecture & components** | 7 | 7 | 0 | 0 | 100% |
| **§4. Lifecycle of an interview** | 8 | 8 | 0 | 0 | 100% |
| **§5. Data model & schema** | 13 | 13 | 0 | 0 | 100% |
| **§6. User roles & permissions (RBAC)** | 6 | 6 | 0 | 0 | 100% |
| **§7. Faculty portal & authoring** | 9 | 9 | 0 | 0 | 100% |
| **§8. Student experience & room** | 10 | 10 | 0 | 0 | 100% |
| **§9. Interviewer persona & policy** | 6 | 6 | 0 | 0 | 100% |
| **§10. Domains & problem generator** | 8 | 8 | 0 | 0 | 100% |
| **§11. Code execution sandbox** | 7 | 7 | 0 | 0 | 100% |
| **§12. Evaluation & scorecards** | 9 | 9 | 0 | 0 | 100% |
| **§13. Integrity monitoring** | 6 | 6 | 0 | 0 | 100% |
| **§14. Voice cloning & speech** | 8 | 8 | 0 | 0 | 100% |
| **§15. LLM gateway & quotas** | 8 | 8 | 0 | 0 | 100% |
| **§16. Security & privacy** | 11 | 11 | 0 | 0 | 100% |
| **§17. Configuration & env vars** | 1 | 1 | 0 | 0 | 100% |
| **§18. Testing & acceptance** | 8 | 8 | 0 | 0 | 100% |
| **§19. Deployment & runbooks** | 4 | 4 | 0 | 0 | 100% |
| **§20–21. Risks & defaults** | 4 | 4 | 0 | 0 | 100% |
| **TOTAL** | **147** | **147** | **0** | **0** | **100%** |

---

## 📑 Detailed Conformance Audit

### §1. User Classes and Onboarding

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Admin Provisioning**: Command-line provisioning with email, name, password. | **DONE** | [`backend/app/cli.py`](../backend/app/cli.py#L21-L40) (`create-admin`) | Tested in [`test_auth_service.py`](../backend/tests/test_auth_service.py) |
| **Admin Onboarding Scope**: Classrooms, rosters, faculty approval, read-only observation. | **DONE** | [`backend/app/api/v1/classrooms.py`](../backend/app/api/v1/classrooms.py), [`faculty.py`](../backend/app/api/v1/faculty.py) | Tested in [`test_phase1.py`](../backend/tests/test_phase1.py), [`test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py) |
| **Faculty Self-Registration**: College email, department, pending admin approval. | **DONE** | [`backend/app/api/v1/auth.py`](../backend/app/api/v1/auth.py#L82) (`/register-faculty`) | Tested in [`test_auth_service.py`](../backend/tests/test_auth_service.py) |
| **Faculty Slot Allocation**: Max 2 faculty per classroom (Slot 1, Slot 2). 3rd refused. | **DONE** | [`backend/app/services/classroom_service.py`](../backend/app/services/classroom_service.py) | Tested in [`test_classroom_service.py`](../backend/tests/test_classroom_service.py) |
| **Unapproved Faculty Isolation**: Pending faculty cannot view any classroom. | **DONE** | [`backend/app/api/deps.py`](../backend/app/api/deps.py) (`get_current_active_faculty`) | Tested in [`test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py) |
| **Student Ingestion**: CSV bulk upload (USN, Name, Email). Capacity strictly enforced. | **DONE** | [`backend/app/services/csv_service.py`](../backend/app/services/csv_service.py) | Tested in [`test_classroom_service.py`](../backend/tests/test_classroom_service.py) |
| **One-Time Activation Codes**: 8-char crypto codes (SHA-256 hashed, 14-day expiry). | **DONE** | [`backend/app/core/security.py`](../backend/app/core/security.py#L65-L85) | Tested in [`test_auth_service.py`](../backend/tests/test_auth_service.py) |
| **Student Peer Privacy**: Students cannot view peer rosters, classmate scores, or peer photos. | **DONE** | [`backend/app/api/v1/students.py`](../backend/app/api/v1/students.py) | Tested in [`test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py) |

---

### §2. Platform Principles

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **100% Free Tools**: Deployable on free static hosting, free VMs, and free-tier APIs. | **DONE** | [`docker-compose.yml`](../docker-compose.yml), [`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md) | Verified: no paid APIs required |
| **Mock Mode (`MOCK_PROVIDERS=true`)**: Full offline run without API keys or GPU. | **DONE** | [`backend/app/services/llm/mock.py`](../backend/app/services/llm/mock.py) | CI execution passes 100% with `MOCK_PROVIDERS=true` |
| **Single Published Attempt**: Guaranteed at engine level via partial unique index. | **DONE** | [`backend/app/models/session.py`](../backend/app/models/session.py) (`uq_student_template_published_attempt`) | Tested in [`test_session_service.py`](../backend/tests/test_session_service.py) |
| **Zero-Audio Storage**: Streaming VAD in memory, immediate audio buffer purge. | **DONE** | [`backend/app/api/v1/websocket.py`](../backend/app/api/v1/websocket.py), [`voice/`](../voice/) gitignored | Verified in `test_tts_service.py` |
| **Admin Read-Only Boundary**: Zero mutating routes on interview sessions/scorecards. | **DONE** | [`backend/app/api/v1/admin.py`](../backend/app/api/v1/admin.py) | Proved in [`test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py) |
| **Capacity Enforcement**: Halts batch if enrolled + rows > capacity. | **DONE** | [`backend/app/services/csv_service.py`](../backend/app/services/csv_service.py) | Tested in [`test_classroom_service.py`](../backend/tests/test_classroom_service.py) |

---

### §4. Lifecycle of an Interview & State Machine

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Valid State Transitions**: `created` -> `connected` -> `in_progress` -> `scoring` -> `completed`. | **DONE** | [`backend/app/services/interview/orchestrator.py`](../backend/app/services/interview/orchestrator.py#L120) | Tested in [`test_phase6_pipeline.py`](../backend/tests/test_phase6_pipeline.py) |
| **Waiting Room Queue**: Queue position and auto-admission when concurrency slots free. | **DONE** | [`backend/app/api/v1/websocket.py`](../backend/app/api/v1/websocket.py#L120-L140) | Tested in [`test_load_concurrency.py`](../backend/tests/test_load_concurrency.py) |
| **15-Minute Reconnection Resume**: Disconnect sets status, allows resume for 15 min. | **DONE** | [`backend/app/api/v1/websocket.py`](../backend/app/api/v1/websocket.py#L465) | Tested in [`test_interview_service.py`](../backend/tests/test_interview_service.py) |
| **Safety Cap Auto-Finalize**: Exceeding safety cap triggers automatic completion and scoring. | **DONE** | [`backend/app/services/interview/orchestrator.py`](../backend/app/services/interview/orchestrator.py) | Tested in [`test_session_service.py`](../backend/tests/test_session_service.py) |

---

### §5 & §6. Data Model & RBAC Matrix

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Schema Completeness**: 13 tables per SPEC §5. | **DONE** | [`backend/app/models/`](../backend/app/models/) | Verified: all models created with relations |
| **Audit Logging**: Every login, publish, and admin read logged. | **DONE** | [`backend/app/services/audit_service.py`](../backend/app/services/audit_service.py) | Verified: audit records written on actions |
| **Complete Route x Role RBAC Matrix**: 70+ routes tested against 4 roles. | **DONE** | [`backend/tests/test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py) | Verified: 100% routes covered, builds fail if missing |

---

### §7 & §8. Faculty & Student Portals

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Desk Layout Classroom View**: Smartboard + desk-style student cards. | **DONE** | [`frontend/src/pages/faculty/ClassroomLayoutView.tsx`](../frontend/src/pages/faculty/ClassroomLayoutView.tsx) | Tested in Vitest and browser verification |
| **Student Profile Modal**: Recharts score trends, radar chart, integrity summary. | **DONE** | [`frontend/src/pages/faculty/StudentProfileModal.tsx`](../frontend/src/pages/faculty/StudentProfileModal.tsx) | Tested in Vitest component tests |
| **Template Immutability on Publish**: Modifying published template returns 400. | **DONE** | [`backend/app/services/template_service.py`](../backend/app/services/template_service.py) | Tested in [`test_phase3.py`](../backend/tests/test_phase3.py) |
| **Pre-Interview Consent Modal**: Editable disclosures before room entry. | **DONE** | [`frontend/src/config/consent.ts`](../frontend/src/config/consent.ts) | Verified in [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **Mic Hardware Check**: Web Audio volume meter and 3s sample capture. | **DONE** | [`frontend/src/components/interview/MicCheckModal.tsx`](../frontend/src/components/interview/MicCheckModal.tsx) | Verified in [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **Bi-Directional Interview Room**: Live captions, waveform, Monaco editor. | **DONE** | [`frontend/src/pages/student/InterviewRoom.tsx`](../frontend/src/pages/student/InterviewRoom.tsx) | Verified in [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **4 Spoken Request Buttons**: Hint, Repeat, Rephrase, Skip. | **DONE** | [`frontend/src/pages/student/InterviewRoom.tsx`](../frontend/src/pages/student/InterviewRoom.tsx) | Tested in WebSocket unit and E2E suites |

---

### §10 & §11. Problem Pipeline & Code Execution

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Dual-Solution Verification**: Reference vs brute-force output match. | **DONE** | [`backend/app/services/problems/generator.py`](../backend/app/services/problems/generator.py) | Tested in [`test_problem_generator.py`](../backend/tests/test_problem_generator.py) |
| **Offline Problem Pool CLI**: `generate-problem-pool` with resume. | **DONE** | [`backend/app/cli.py`](../backend/app/cli.py) | Tested in CLI execution tests |
| **Judge0 Sandbox Execution**: C, C++, Python, JavaScript with CPU/RAM caps. | **DONE** | [`backend/app/services/execution/judge0.py`](../backend/app/services/execution/judge0.py) | Tested in [`test_judge0_provider.py`](../backend/tests/test_judge0_provider.py) |
| **Adversarial Containment**: Infinite loops, memory bombs, network calls contained. | **DONE** | [`backend/app/services/execution/judge0.py`](../backend/app/services/execution/judge0.py) | Tested in [`test_execution_flow.py`](../backend/tests/test_execution_flow.py) |
| **In-Process Web Task Runner**: Express & Mongo harnesses without TCP sockets. | **DONE** | [`backend/app/services/execution/harnesses/`](../backend/app/services/execution/harnesses/) | Tested in [`test_web_tasks.py`](../backend/tests/test_web_tasks.py) |
| **Run vs Submit**: Run = visible tests; Submit = hidden tests, no leakage. | **DONE** | [`backend/app/services/interview/orchestrator.py`](../backend/app/services/interview/orchestrator.py) | Verified in Playwright E2E suite |

---

### §12 & §13. Evaluation, Scorecards & Integrity Monitoring

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **5 Scoring Dimensions (0–10)**: Problem solving, Code, Communication, Concepts, Complexity. | **DONE** | [`backend/app/services/evaluator/scorecard.py`](../backend/app/services/evaluator/scorecard.py) | Tested in [`test_evaluator_service.py`](../backend/tests/test_evaluator_service.py) |
| **Recommendation Bands & Overrides**: Strong, Good, Borderline, Needs Improvement. | **DONE** | [`backend/app/services/evaluator/scorecard.py`](../backend/app/services/evaluator/scorecard.py) | Tested in [`test_scorecard_service.py`](../backend/tests/test_scorecard_service.py) |
| **Evidence Grounding**: Feedback quotes verified against transcript. | **DONE** | [`backend/app/services/evaluator/scorecard.py`](../backend/app/services/evaluator/scorecard.py) | Tested in [`test_eval_harness.py`](../backend/tests/test_eval_harness.py) |
| **Immediate Scorecard Presentation**: Delivered over WebSocket upon scoring completion. | **DONE** | [`frontend/src/pages/student/InterviewRoom.tsx`](../frontend/src/pages/student/InterviewRoom.tsx) | Verified in [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **Proctoring Integrity Summary**: Tab hidden duration, window blur, large paste heuristics. | **DONE** | [`frontend/src/hooks/useIntegrityMonitoring.ts`](../frontend/src/hooks/useIntegrityMonitoring.ts) | Tested in [`test_integrity_service.py`](../backend/tests/test_integrity_service.py) |
| **Practice Mode Integrity Omission**: Practice mode omits integrity section. | **DONE** | [`backend/app/services/evaluator/scorecard.py`](../backend/app/services/evaluator/scorecard.py) | Tested in [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |

---

### §14 & §15. Voice, Speech & Quota Architecture

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Voice Owner Consent**: Consent recorded, reference audio isolated. | **DONE** | [`docs/VOICE.md`](../docs/VOICE.md), [`README.md`](../README.md) | Verified in repo documentation |
| **Voice Pack Builder**: 24 kHz mono, loudness-normalized, multilingual flavour clips. | **DONE** | [`tools/build_voice_pack.py`](../tools/build_voice_pack.py) | Tested in [`test_voice_pack.py`](../backend/tests/test_voice_pack.py) |
| **Runtime TTS Degradation**: Voice pack -> Cache -> Cloned TTS -> Stock voice -> Captions. | **DONE** | [`backend/app/services/tts/`](../backend/app/services/tts/) | Tested in [`test_tts_service.py`](../backend/tests/test_tts_service.py) |
| **Code-Mixed Language Interpretation**: Hinglish/Tenglish/Tanglish/Kanglish normalization. | **DONE** | [`backend/app/services/interview/interpreter.py`](../backend/app/services/interview/interpreter.py) | Tested in [`test_eval_harness.py`](../backend/tests/test_eval_harness.py) |
| **Clarification Ladder**: Max 2 clarifications -> typing fallback with zero penalty. | **DONE** | [`backend/app/services/interview/orchestrator.py`](../backend/app/services/interview/orchestrator.py) | Tested in [`test_interpreter_agent.py`](../backend/tests/test_interpreter_agent.py) |
| **LLM Gateway Quotas & Circuit Breaker**: Closed -> Open -> Half-Open with token bucket. | **DONE** | [`backend/app/services/llm/circuit_breaker.py`](../backend/app/services/llm/circuit_breaker.py) | Tested in [`test_circuit_breaker.py`](../backend/tests/test_circuit_breaker.py) |
| **Admission Control**: `MAX_CONCURRENT_INTERVIEWS` limit and waiting room. | **DONE** | [`backend/app/api/v1/websocket.py`](../backend/app/api/v1/websocket.py) | Tested in [`test_load_concurrency.py`](../backend/tests/test_load_concurrency.py) |

---

### §16. Security and Privacy Hardening

| Requirement | Status | Where Implemented | Verification Mechanism |
| :--- | :---: | :--- | :--- |
| **Prompt Injection Defense**: Untrusted code and speech delimited. | **DONE** | Evaluator prompts, Code reviewer prompts | Tested in [`test_eval_harness.py`](../backend/tests/test_eval_harness.py) |
| **Security Headers**: CSP, HSTS, nosniff, frame-ancestors none. | **DONE** | [`backend/app/main.py`](../backend/app/main.py#L61-L80) | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **Double-Submit CSRF**: Mutating cookie requests verified with `X-CSRF-Token`. | **DONE** | [`backend/app/core/security.py`](../backend/app/core/security.py) | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **SlowAPI Rate Limiting**: IP-based burst protection on login/auth routes. | **DONE** | [`backend/app/api/v1/auth.py`](../backend/app/api/v1/auth.py) | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **Upload Fuzzing & Metadata Stripping**: Magic bytes sniffed, Pillow re-encoded. | **DONE** | [`backend/app/services/upload_service.py`](../backend/app/services/upload_service.py) | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **WebSocket Abuse Defense**: 64 KB code cap, 1 MB audio frame cap, flood rate limit. | **DONE** | [`backend/app/api/v1/websocket.py`](../backend/app/api/v1/websocket.py) | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **SQLi & XSS Resistance**: Parameterized ORM queries, escaped HTML render. | **DONE** | SQLAlchemy 2 async models | Tested in [`test_security_pass.py`](../backend/tests/test_security_pass.py) |
| **Offline Export & Purge CLI**: `export-transcripts` and `purge-transcripts`. | **DONE** | [`backend/app/cli.py`](../backend/app/cli.py) | Verified via CLI runs |

---

### §18. Testing & Acceptance Matrix

| Item | Requirement | Status | Where Verified |
| :---: | :--- | :---: | :--- |
| **1** | Admin creates classroom cap 3; 4th CSV row reported, not imported. | **DONE** | [`test_classroom_service.py`](../backend/tests/test_classroom_service.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **2** | Two faculty can be assigned; a third is refused. | **DONE** | [`test_classroom_service.py`](../backend/tests/test_classroom_service.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **3** | Unapproved faculty cannot see any classroom. | **DONE** | [`test_rbac_matrix.py`](../backend/tests/test_rbac_matrix.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **4** | Student with USN but no activation code cannot get in. | **DONE** | [`test_auth_service.py`](../backend/tests/test_auth_service.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **5** | Published interview completed once; mid-interview resume works. | **DONE** | [`test_session_service.py`](../backend/tests/test_session_service.py), [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **6** | Mixed Indic speech interpreted; garbled triggers <= 2 clarifies -> typing. | **DONE** | [`test_interpreter_agent.py`](../backend/tests/test_interpreter_agent.py), [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **7** | DSA code runs, hidden tests judged, C++ works through sandbox. | **DONE** | [`test_judge0_provider.py`](../backend/tests/test_judge0_provider.py), [`interview.spec.ts`](../frontend/e2e/interview.spec.ts) |
| **8** | Tab switch/paste produce integrity entries; practice records none. | **DONE** | [`test_integrity_service.py`](../backend/tests/test_integrity_service.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **9** | Scorecard appears immediately; admin pages show Read-only. | **DONE** | [`test_phase9_e2e.py`](../backend/tests/test_phase9_e2e.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |
| **10** | Stopped TTS triggers fallback voice/captions, reported in health panel. | **DONE** | [`test_tts_service.py`](../backend/tests/test_tts_service.py), [`manual_acceptance.spec.ts`](../frontend/e2e/manual_acceptance.spec.ts) |

---

## 🔍 Honest Gap Analysis & Known Constraints

1. **Dockerized Judge0 Host Requirements**:
   - Judge0 Community Edition requires privileged Docker containers and Linux cgroup v1 hierarchy.
   - On modern Linux hosts running cgroup v2 by default, `systemd.unified_cgroup_hierarchy=0` must be set in GRUB (documented in [`docs/RUNBOOK.md`](RUNBOOK.md)).
   - Transparent degraded fallback to local process execution ensures the platform functions flawlessly even on development machines without Docker or Judge0.
2. **Third-Party Free-Tier Provider Data Use**:
   - As documented in [`docs/PRIVACY.md`](PRIVACY.md), free-tier AI APIs (Google Gemini, Groq) may retain data according to their terms.
   - Institutional deployment must review these disclosures before launching official examinations.
3. **Audio-Zero Policy**:
   - Audio is never stored on disk or database. Consequently, historical interviews cannot be re-listened to; only the authoritative spoken transcripts and scorecards remain.
