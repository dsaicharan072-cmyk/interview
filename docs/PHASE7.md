# Phase 7: Full Interview Conduction, Multi-Dimensional Evaluation, Scorecards & Integrity Monitoring

This document details the architecture, evaluation rules, evidence verification, proctoring telemetry, and test results for **Phase 7** according to [`SPEC.md`](../SPEC.md) (§8, §12, §13).

---

## 1. System Architecture

Phase 7 connects the live interactive interview session lifecycle to multi-dimensional automated evaluation, deterministic score aggregation, transcript quote verification, and scorecard generation:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Interview Client (InterviewRoom.tsx)                 │
│  - Interactive Turn Exchanges & Monaco Code Workspace                  │
│  - Client-Side Proctoring Listeners (tab switch, blur, large paste)    │
│  - "End Interview" Trigger -> Live "Evaluating Interview..." Overlay    │
│  - "Scorecard Ready!" Modal with Direct Navigation to Scorecards       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                         WebSocket (end_interview)
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     FastAPI WebSocket Router                           │
│                     (app/api/v1/websocket.py)                          │
│  1. Transitions Session to 'SCORING' & Emits State Frame              │
│  2. Calls Orchestrator.evaluate_and_complete_session()                 │
│  3. Emits 'COMPLETED' State Frame & 'scorecard_ready' Frame            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        InterviewEvaluator                              │
│                    (app/services/interview/evaluator.py)              │
│  - Deterministic Metrics (test pass rate, hint count, clarifications)  │
│  - 5-Dimension Scoring (Problem Solving, Code Quality, Communication,  │
│    Concept Knowledge, Complexity Awareness)                           │
│  - Domain-Specific Weighting (DSA vs Web Development)                 │
│  - Invariant Enforcement (Hint-dependent failing solution != Strong)   │
│  - Transcript Evidence Substring Verification                          │
│  - LLM Feedback Synthesis with Failover to Deterministic Rules         │
│  - Proctoring Aggregation into Integrity Summary                       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        Database Persistence                            │
│  - Scorecard (scorecards table) with 5 dimensions, bands, & narrative  │
│  - Session Status updated to 'completed' with finished timestamps      │
│  - Read-Only Observation by Faculty & Admin / Own-Only by Students    │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Multi-Dimensional Evaluation Rubrics (SPEC.md §12.1)

Every interview produces scores across **5 core dimensions** (0.0 to 10.0 scale):

| Dimension | Description | Evaluation Basis |
|---|---|---|
| **Problem Solving** | Approach, problem decomposition, handling of hints, and corner case reasoning. | Submissions, code structure, hint penalty deductions ($-0.75\text{ pts}$ per hint). |
| **Code Correctness & Quality** | Deterministic correctness against visible and hidden test suites; code organization. | $\text{Pass Rate} \times 10.0$; deterministic from sandbox execution results. |
| **Communication** | Clarity of reasoning and structure of technical explanations. | Transcript substance. **Strictly invariant to accent, grammar, code-mixing, or regional phrasing.** |
| **Concept Knowledge** | Accuracy and depth against question topic rubrics. | Technical claims and terminology verification against problem concepts. |
| **Complexity Awareness** | Time and space complexity analysis and trade-offs. | Algorithmic efficiency analysis and asymptotic bounds verification. |

### Domain Weighting Hierarchy
Because technical expectations differ between algorithms and web engineering, dimension weights are tailored per domain:

- **DSA Weighting**:
  $$\text{Score}_{\text{DSA}} = 0.35 \times \text{Code Quality} + 0.30 \times \text{Problem Solving} + 0.15 \times \text{Complexity} + 0.10 \times \text{Communication} + 0.10 \times \text{Concept}$$
- **Web Development Weighting**:
  $$\text{Score}_{\text{Web}} = 0.30 \times \text{Concept} + 0.30 \times \text{Code Quality} + 0.20 \times \text{Communication} + 0.10 \times \text{Problem Solving} + 0.10 \times \text{Complexity}$$

### Recommendation Bands (SPEC §12.1)
The final recommendation is a categorical band, not a simple average:
- **`Strong`**: Overall weighted score $\ge 8.0$.
- **`Good`**: Overall weighted score $\ge 6.5$.
- **`Borderline`**: Overall weighted score $\ge 5.0$.
- **`Needs Improvement`**: Overall weighted score $< 5.0$.

### SPEC Invariant Rule
> *"A hint-dependent solution with failing hidden tests cannot be Strong."*

Enforced deterministically in `InterviewEvaluator`:
```python
if total_hints >= 2 and test_pass_rate < 1.0 and overall_rec == "Strong":
    overall_rec = "Good"
```

---

## 3. Transcript Evidence Verification (SPEC.md §12.2)

To prevent hallucinated feedback in scorecards, evidence quotes extracted by the LLM are validated against the actual conversation transcript corpus:
- The evaluator extracts candidate utterances and normalized English interpretations into a normalized search corpus.
- Substring and token matches verify the existence of candidate claims.
- **Unsupported evidence quotes are discarded** before persisting the scorecard.

---

## 4. Proctoring & Integrity Monitoring (SPEC.md §13)

For **published** college interviews (disabled in practice mode), client-side browser telemetry records compliance events without recording video, audio, or invading privacy:

| Event Type | Trigger | Telemetry Captured |
|---|---|---|
| `tab_hidden` | `document.visibilitychange` | `duration` (seconds away from interview tab) |
| `window_blur` | Window `blur` event | Focus loss timestamp |
| `large_paste` | Code editor `paste` | `pasted_length` ($\ge 150\text{ characters}$) |
| `fullscreen_exit` | Fullscreen change | Fullscreen exit timestamp |

### Student Feedback & Non-Punitive Philosophy
- When an event occurs, the student receives a calm, non-intrusive notification banner: *"Proctoring Notice: Tab switch recorded."*
- **Integrity events never auto-fail or penalize scores directly** (to account for legitimate window switches or OS popups).
- Events are aggregated into an plain-language **Integrity Summary** on the scorecard visible to faculty and administrators:
  ```json
  {
    "total_events": 2,
    "tab_switches": 1,
    "large_pastes": 1,
    "total_hidden_duration_s": 14.2,
    "wording": "1 tab switch(es) recorded; 1 large paste(s)."
  }
  ```

---

## 5. Verification & Test Suite

All 60 backend automated pytest tests and 16 Vitest frontend tests pass cleanly:

```bash
# Backend test execution
cd backend && ./venv/bin/pytest tests/ -v
# Output: 60 passed, 1 warning in 9.33s

# Frontend build & unit tests
cd frontend && npm test
# Output: 16 passed in 479ms
npm run build
# Output: built in 391ms with zero errors
```

### Phase 7 Test Coverage Highlights:
1. `test_verify_evidence_quote`: Confirms valid quotes from transcripts pass, while unsupported or fabricated quotes are rejected.
2. `test_domain_weighting_dsa_vs_web`: Validates that DSA prioritizes code quality and problem solving while Web prioritizes concept knowledge and communication.
3. `test_evaluator_generates_five_dimensions_and_recommendation`: Confirms all 5 dimension scores, strengths, improvement areas, and study recommendations are generated and persisted.
4. `test_hint_dependent_failing_solution_cannot_be_strong`: Validates the SPEC §12.1 invariant that solutions with $\ge 2$ hints and failing tests are never assigned a `Strong` recommendation.
5. `test_integrity_summary_in_published_mode`: Validates that proctoring events are aggregated into structured summaries for published sessions.
6. `test_websocket_end_interview_triggers_scoring_and_scorecard`: Verifies end-to-end WebSocket protocol: `end_interview` $\to$ `SCORING` state $\to$ evaluation pipeline $\to$ `COMPLETED` state $\to$ `scorecard_ready` frame.
