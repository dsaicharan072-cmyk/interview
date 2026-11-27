# Phase 6: Real-Time Audio, Turn-Taking, Multilingual Decision Policy & Interview Engine

This document details the architecture, implementation, security guarantees, and verification of **Phase 6** according to [`SPEC.md`](../SPEC.md) (§8, §9, §14, §16).

---

## 1. System Architecture

Phase 6 implements the real-time conversational interview engine connecting students, speech-to-text (STT), text-to-speech (TTS), LLM-based multilingual interpretation, sandbox code execution, and synchronous turn orchestration over WebSocket.

```
                    ┌────────────────────────────────────────────────────────┐
                    │            Browser Client (InterviewRoom.tsx)          │
                    │  - Microphone (Web Audio / MediaRecorder)              │
                    │  - Audio Queue Player (Sentence-by-Sentence WAV)       │
                    │  - Monaco-style Sandbox Code Editor & Test Terminal    │
                    │  - Live Captions & Persona Waveform Visualizer         │
                    └───────────────────────────┬────────────────────────────┘
                                                │
                                    Binary Audio & JSON Frames
                               /ws/interview/{session_id} (WS 1008 Auth)
                                                │
                                                ▼
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│                       FastAPI Bi-Directional WebSocket Router                              │
│                               (app/api/v1/websocket.py)                                    │
└───────────────────────────────────────┬────────────────────────────────────────────────────┘
                                        │
                         ┌──────────────┴──────────────┐
                         ▼                             ▼
        ┌────────────────────────────────┐   ┌────────────────────────────────┐
        │   InterviewOrchestrator        │   │   InterpreterService           │
        │   - Turn-taking & Barge-in     │   │   - Fast LLM normalizer        │
        │   - State machine transitions  │   │   - Code-mixed speech handling │
        │   - Tiered hint progression    │   │   - 4-tier decision policy     │
        │   - Zero-storage Turn logging  │   │   - Zero-score-penalty fallback│
        └───────┬──────────────┬─────────┘   └────────────────────────────────┘
                │              │
                ▼              ▼
┌──────────────────────┐ ┌───────────────────────────────────────────────────────────┐
│     STT Pipeline     │ │                    TTS Pipeline                           │
│ - Groq Whisper Large │ │ 1. Pre-rendered Voice Pack (`voice/pack/manifest.json`)   │
│ - Domain Vocab Bias  │ │ 2. Multilingual Flavour Tags (`{{flavour:ack:hi}}`, etc.) │
│ - Confidence Scoring │ │ 3. Dynamic Sentence Splitter (<= 20 words per clause)     │
│ - Volatile Memory    │ │ 4. Content-Hash In-Memory Audio Cache                     │
│   (Zero Disk Storage)│ │ 5. Streaming Sentence Chunks                              │
└──────────────────────┘ └───────────────────────────────────────────────────────────┘
```

---

## 2. Speech-to-Text (STT) & Zero Audio Storage Guarantee

### Zero-Audio-Storage Guarantee (SPEC.md §8.4 & §16)
- **Volatile Processing Only**: Candidate audio frames (`audio/webm`, `audio/wav`) are ingested over WebSocket directly into volatile system memory (`bytes` / `io.BytesIO`).
- **No Disk or Database Storage**: Audio streams are strictly processed for acoustic transcription and discarded immediately after transcription. No audio buffers or audio files are ever written to the `uploads/` directory, temporary file system (`/tmp`), or database columns.
- **Transcript Logging**: Only the derived textual transcription (`Turn.text`), normalized English interpretation (`Turn.normalized_text`), detected language code (`Turn.language_detected`), and confidence scores (`Turn.stt_confidence`) are persisted in the database.

### Domain Vocabulary Acoustic Biasing
To prevent speech recognition failures on technical acronyms and algorithms, all STT requests include a technical vocabulary bias prompt:
```python
DOMAIN_VOCABULARY_PROMPT = (
    "array, pointer, linked list, binary search, recursion, dynamic programming, "
    "hash map, stack, queue, tree, binary search tree, graph, BFS, DFS, time complexity, "
    "O(N), O(log N), React, useEffect, useState, props, component, Express, middleware, "
    "REST API, JWT, MongoDB, aggregation, schema, async, await, promise, JavaScript, Python, C++"
)
```

### Acoustic Confidence Computation
Segment-level log probabilities from Whisper are transformed to bounded probability metrics:
$$\text{Confidence} = \frac{1}{N} \sum_{i=1}^N \exp\left(\max(-5.0, \min(0.0, \text{avg\_logprob}_i))\right) \times (1.0 - \text{no\_speech\_prob}_i)$$

---

## 3. Text-to-Speech (TTS) & Voice Cloning

### Degradation Order Hierarchy (SPEC.md §14.2)
To achieve sub-second turn latency ($< 1.2\text{s}$ turnaround) and reduce cloud costs:
1. **Pre-rendered Voice-Pack Clips (0ms GPU)**: Static greetings, wrap-ups, pause fillers, and transitions.
2. **Multilingual Flavour Clips (0ms GPU)**: Culture-specific conversational acknowledgment tags:
   - `{{flavour:ack:hi}}` $\to$ Hindi: *"Achha"*
   - `{{flavour:good:hi}}` $\to$ Hindi: *"Theek hai"*
   - `{{flavour:ack:te}}` $\to$ Telugu: *"Sare"*
   - `{{flavour:good:te}}` $\to$ Telugu: *"Bagundi"*
   - `{{flavour:ack:ta}}` $\to$ Tamil: *"Sari"*
   - `{{flavour:good:ta}}` $\to$ Tamil: *"Nalla irukku"*
   - `{{flavour:ack:kn}}` $\to$ Kannada: *"Sari"*
   - `{{flavour:good:kn}}` $\to$ Kannada: *"Chennagide"*
3. **Content-Hash Synthesis Cache (0ms GPU)**: Repeated phrases and question statements are hashed (`SHA-256(voice_id:sentence)`). Cache hits return audio without synthesis calls.
4. **Sentence-by-Sentence Streaming Synthesis**: Long responses are split into conversational clauses $\le 20$ words using `voice_pack_manager.split_into_tts_sentences(text)`. Chunks are streamed immediately over WebSocket so playback begins while later sentences are synthesizing.

---

## 4. Multilingual Handling & Decision Policy (SPEC.md §9)

### Technical Substance Over Accent & Dialect
Candidates may speak Indian English, Hindi, Telugu, Tamil, Kannada, or code-mixed speech (Hinglish, Tenglish, Tanglish, Kanglish).
- The language interpreter normalizes the candidate's claims into standard English without altering their technical accuracy.
- Accents, grammatical phrasing, or code-mixed vocabulary **never penalize candidate scores**.

### 4-Tier Decision Policy Thresholds
```mermaid
flowchart TD
    Utterance["Candidate Utterance (STT + LLM Interpretation)"] --> Conf{"Combined Confidence Score"}
    Conf -->|">= 0.75"| Proceed["Action: PROCEED<br/>Continue substantive interview flow"]
    Conf -->|"0.45 <= c < 0.75"| CheckAmbiguity{"Ambiguity alters evaluation?"}
    CheckAmbiguity -->|"Yes"| LightConfirm["Action: LIGHT_CONFIRM<br/>'So you are saying that [X] - right?'"]
    CheckAmbiguity -->|"No"| Proceed
    Conf -->|"< 0.45"| Clarifications{"Clarifications on Question < 2?"}
    Clarifications -->|"Yes"| Clarify["Action: CLARIFY<br/>'Could you explain that part again?'"]
    Clarifications -->|"No (Limit Reached)"| TypeFallback["Action: TYPE_FALLBACK<br/>Offer typed input box<br/>ZERO score penalty"]
```

---

## 5. WebSocket Protocol (`/ws/interview/{session_id}`)

### Inbound Frames (Client $\to$ Server)
| Type | Fields | Description |
|---|---|---|
| `hello` | `resume: bool` | Handshake initialization upon connection |
| `utterance` | `audio_base64: str, mime_type: str` | Candidate spoken audio buffer |
| `typed_answer` | `text: str` | Candidate typed answer response |
| `barge_in` | *(none)* | Candidate speech interruption signal |
| `code_run` | `question_id, language, code, stdin?` | Sandbox execution against visible sample tests |
| `code_submit` | `question_id, language, code` | Official evaluation against all visible + hidden tests |
| `request` | `kind: "hint" \| "repeat" \| "rephrase"` | Candidate requests assistance |
| `end_interview` | *(none)* | Finalize interview and transition to scoring state |

### Outbound Frames (Server $\to$ Client)
| Type | Fields | Description |
|---|---|---|
| `state` | `state: str, session_id: str` | Current interview state machine state |
| `open_editor` | `question_id, prompt, starter_code, visible_tests` | Open problem statement and editor workspace |
| `caption` | `speaker: "ai" \| "candidate", text: str` | Live subtitles |
| `ai_audio` | `sentence_id: int, audio_base64: str, last: bool` | Sentence-by-sentence streaming audio chunk |
| `interpretation` | `normalized_text: str, confidence: float, languages: []` | Speech normalizer feedback |
| `hint_given` | `level: int, hint: str` | Tiered hint content |
| `clarify` | `text: str` | Spoken clarification prompt |
| `run_result` | `status, tests_passed, tests_total, stdout, stderr?` | Output from sample test run |
| `submit_result` | `status, tests_passed, tests_total, passed: bool` | Final submission result without test leakage |

---

## 6. Verification & Test Coverage

All 51 automated backend pytest tests and 16 Vitest frontend tests pass:

```bash
# Backend test execution
cd backend && ./venv/bin/pytest tests/ -v
# Output: 51 passed in 6.70s

# Frontend build & tests
cd frontend && npm test
# Output: 16 passed in 1.09s
npm run build
# Output: built in 379ms
```

### Verified Test Suite Summary:
1. `test_mock_stt_transcription`: Confirms Mock STT returns realistic transcription with confidence score $\ge 0.90$.
2. `test_groq_whisper_confidence_computation`: Validates segment log-probability to probability conversion and technical vocabulary prompt inclusion.
3. `test_stt_zero_audio_storage_guarantee`: Ensures no audio files or buffers are persisted to disk or uploads directory during speech transcription.
4. `test_voice_pack_manager_manifest_and_clips`: Verifies loading of 22 pre-rendered clips and multilingual flavour tags.
5. `test_sentence_splitter_and_synthesis_cache`: Tests Markdown stripping, clause splitting $\le 20$ words, and SHA-256 synthesis caching.
6. `test_tts_service_streaming_and_flavour_rendering`: Validates sentence chunk streaming and flavour tag extraction.
7. `test_decision_policy_thresholds`: Verifies the 4-tier decision policy and zero-score-penalty typing fallback.
8. `test_orchestrator_initialization_and_turns`: Tests session question provisioning, typed answer turns, tiered hints, code runs, and barge-in cancellation.
9. `test_websocket_unauthenticated_rejection`: Confirms unauthenticated connections are rejected with WebSocket policy violation code `1008`.
10. `test_websocket_full_interview_turn_flow`: Tests complete end-to-end bi-directional WebSocket flow: hello, open_editor, AI audio streaming, candidate typed answers, code execution, tiered hints, barge-in interrupts, and interview finalization.
