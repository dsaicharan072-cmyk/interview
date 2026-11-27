# Voice Cloning, Synthesis & Speech Operations Guide

This document details the voice cloning architecture, open-source model research, licensing analysis, zero-shot synthesis strategies, latency degradation hierarchies, and the curated multilingual flavour starter set per **SPEC.md §3, §9.4, §14, §16**.

---

## 🎙️ 1. Voice Owner Consent Record (§14.1, §16)

The interviewer voice for this college technical interview platform is a fixed neural voice clone conditioned on an authorized reference audio sample provided by the platform owner.

- **Explicit Consent**: The voice owner has provided explicit written consent for their voice to be cloned and deployed across this college technical interview platform for student assessment and practice interviews.
- **Reference Audio Location**: The owner places the raw reference sample at `voice/reference/` (e.g. `voice/reference/reference.wav`). This path and the entire `voice/` directory are strictly git-ignored.
- **Source Control & Publication Guarantee**: Reference audio files and individual raw voice samples are **never** committed to version control, published to public registries, or sent to unauthorized third-party commercial APIs.
- **Candidate Privacy & Zero-Audio Storage**: Candidate speech is received via WebSocket, transcribed in volatile memory by the STT pipeline, and discarded immediately. No candidate audio is ever written to disk or database.

---

## 🔬 2. Open-Source Voice Cloning Models: Research & Evaluation (§3, §14.1)

Per **SPEC.md §3**, we evaluated the candidate open-source zero-shot voice-cloning text-to-speech models across four key dimensions:
1. **Licence & Commercial Restrictions** (strictly read from upstream repositories; non-commercial constraints clearly flagged)
2. **English Quality & Prosody** (naturalness, conversational rhythm, technical term pronunciation)
3. **Synthesis Latency** (CPU vs. consumer/free GPU, such as NVIDIA T4 on Google Colab or RTX 3060)
4. **Conditioning on Short Reference** (ability to clone accurately with 5–30 seconds of clean speech)

### Detailed Comparison Matrix

| Candidate Model | Upstream Licence | Commercial Restrictions | English Quality & Prosody | Latency (CPU) | Latency (Consumer / Free GPU) | Short Reference Conditioning (5–30s) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **F5-TTS** *(SWivid/F5-TTS)* | **MIT** | **None** (Fully Permissive) | **Outstanding**. Non-autoregressive Flow Matching with Diffusion Transformer (DiT). Highly natural conversational rhythm, realistic breathing, smooth cadence. | High (3.0s – 6.5s per sentence). Impractical for real-time CPU streaming. | **Low (300ms – 550ms)** on T4/RTX 3060 using 16–32 ODE Euler steps. RTF ~0.25–0.4. | **Exceptional**. Clones timbre, room acoustics, and speaking rate with 5–15s clean speech and text prompt. |
| **Chatterbox** *(Resemble AI / Open)* | **MIT** | **None** (Fully Permissive) | **Good**. Lightweight neural architecture designed for English speech with fast inference. Clear technical speech articulation. | Moderate (800ms – 1.4s per short sentence on 4+ core CPU). | **Very Low (150ms – 300ms)** on T4 GPU. RTF < 0.2. | **Very Good**. Requires 8–20s clean reference recording. |
| **XTTS-v2** *(Coqui AI)* | **Coqui Public Model License (CPML)** | ⚠️ **STRICTLY NON-COMMERCIAL**. Commercial deployment requires a paid commercial license. | **Very High**. Deep expressive prosody and multilingual support (English, Hindi, Spanish, French, etc.). Native token streaming. | Moderate–High (1.8s – 3.5s per sentence). | **Low (250ms – 480ms)** on T4 GPU with sub-200ms time-to-first-chunk via streaming. | **Excellent**. High fidelity with 6–12s clean audio clip. |
| **OpenVoice v2** *(MyShell)* | **MIT** | **None** (Fully Permissive; v2 re-licensed under MIT) | **Good**. Decouples base speaker TTS from tone-color converter. Accurate speaker timbre transfer; slightly less expressive prosody than flow-matching models. | Low–Moderate (400ms – 850ms per sentence). | **Very Low (100ms – 220ms)** on T4 GPU. RTF < 0.15. | **Good**. Extracts speaker embedding from 3–10s audio clip. |
| **Piper TTS** *(rhasspy/piper)* *(Stock Voice Baseline)* | **MIT** | **None** (Fully Permissive) | **Good Standard Stock Voice**. Clean, intelligible, fast ONNX-based VITS model. Not a voice-cloning model (uses fixed pretrained voices like `en_US-lessac-medium`). | **Ultra-Low (<60ms)** on standard CPU. | **Ultra-Low (<25ms)** on GPU. | N/A (Pretrained stock voice; used as fast local fallback). |

---

## ⚖️ 3. Licensing Analysis & Platform Decision

### Critical Licence Finding on XTTS-v2
> [!WARNING]
> **XTTS-v2 is licensed under the Coqui Public Model License (CPML)**.
> CPML explicitly grants rights solely for **non-commercial research, academic, and evaluation use**. Any deployment involving paid access, commercial institutional contracts, or revenue generation requires a separate commercial license from the rights holder.
> While our current deployment is an educational institution installation, **we reject XTTS-v2 as the default engine** to prevent any future legal encumbrances for the college.

### Architectural Decision
1. **Primary Cloned Voice Recommendation: F5-TTS / Chatterbox (MIT Licence)**:
   - 100% permissive MIT licensing allows unrestricted use by the college.
   - Flow matching (F5-TTS) provides state-of-the-art prosody without the robotic cadence of older concatenative or basic VITS synthesizers.
   - Conditions reliably on a single 10–30s reference sample placed at `voice/reference/`.
2. **Local Stock Voice Fallback: Piper TTS (MIT Licence)**:
   - Runs locally in <60ms on CPU.
   - Serves as the immediate fallback when the GPU-based cloned synthesis container is offline, overloaded, or exceeds the latency budget.
3. **Text-Only Fallback (`off`)**:
   - Zero-latency fallback streaming live captions over WebSocket if all TTS services are offline.

---

## ⚡ 4. Runtime TTS Strategy & Latency Degradation Hierarchy (§14.2)

To satisfy the low-latency interactive interview requirement on free or resource-constrained college infrastructure:

```mermaid
graph TD
    A["Interviewer Speaks Sentence"] --> B{"Matches Pre-Rendered Voice Pack?"}
    B -- "Yes (Greeting / Hint / Flavour)" --> C["Play Voice Pack Clip (0ms GPU Latency)"]
    B -- "No" --> D{"In Content-Hash Cache?"}
    D -- "Yes (sha256 Hit)" --> E["Return Cached Audio (0ms Latency)"]
    D -- "No" --> F["Request Cloned TTS Container (POST /synthesize)"]
    F --> G{"Latency <= Budget (1500ms)?"}
    G -- "Yes" --> H["Stream Cloned Audio + Cache Result"]
    G -- "No / Error" --> I["Stock Voice Fallback (Piper TTS)"]
    I --> J{"Stock TTS Available?"}
    J -- "Yes" --> K["Stream Stock Audio + Flag Admin Health Panel"]
    J -- "No" --> L["Text-Only Mode (Captions Streamed, Zero Audio)"]
```

### Hierarchy Breakdown:
1. **Pre-Rendered Voice-Pack Clips (0 ms GPU latency)**:
   - Fixed greetings, common interview transitions, hints, pause fillers, and multilingual flavour tags are pre-rendered into `voice/pack/*.wav` and played instantly without invoking any TTS engine.
2. **Content-Hash Audio Cache (`cache.py`)**:
   - Dynamic sentences are keyed by `sha256(text + ":" + voice_id + ":" + model_version)`.
   - Bounded in-memory LRU cache (`TTS_CACHE_MAX_ITEMS = 1000`) prevents repeated computation for standard follow-ups or common interview questions.
3. **Dynamic Cloned TTS Service (`cloned_tts.py`)**:
   - Connects to the standalone TTS service container (`POST /synthesize`) running the GPU profile.
   - Streams audio sentence-by-sentence (sentences constrained to $\le 20$ words per SPEC.md §14.2).
   - Enforces `TTS_LATENCY_BUDGET_MS = 1500`. If inference exceeds this budget, the system logs a degradation event and falls back.
4. **Stock Voice Fallback (Piper TTS)**:
   - Instantly synthesizes the line using a fast local stock voice on CPU.
   - Reports `active_mode = "stock_fallback"` to the admin health panel.
5. **Text-Only Captions Fallback**:
   - If audio synthesis fails entirely, the interview continues without delay via synchronized text captions.

---

## 🌐 5. Curated Multilingual Flavour Starter Set (§9.4)

When a candidate uses language $X$ meaningfully ($\ge 2$ turns), the interviewer persona may add at most one short acknowledgement tag per 2–3 turns. These are **pre-rendered clips** triggered strictly by system tags, never generated as unverified free text.

| Language | Tag | Phrase | Intended Context / English Meaning |
| :--- | :--- | :--- | :--- |
| **Hindi** | `{{flavour:ack:hi}}` | "Achha" | "Alright / I understand" |
| **Hindi** | `{{flavour:good:hi}}` | "Theek hai" | "That's fine / Good" |
| **Hindi** | `{{flavour:wait:hi}}` | "Koi baat nahi" | "No problem / Take your time" |
| **Telugu** | `{{flavour:good:te}}` | "Bagundi" | "Looks good / Nice" |
| **Telugu** | `{{flavour:ack:te}}` | "Sare" | "Alright / Okay" |
| **Telugu** | `{{flavour:think:te}}` | "Alochinchandi" | "Think it through / Take a moment" |
| **Tamil** | `{{flavour:ack:ta}}` | "Sari" | "Okay / Right" |
| **Tamil** | `{{flavour:good:ta}}` | "Nalla irukku" | "That's good" |
| **Tamil** | `{{flavour:think:ta}}` | "Yosichu sollunga" | "Think about it and tell me" |
| **Kannada** | `{{flavour:ack:kn}}` | "Sari" | "Okay / Understood" |
| **Kannada** | `{{flavour:good:kn}}` | "Chennagide" | "That is good" |
| **Kannada** | `{{flavour:wait:kn}}` | "Nidhaana" | "Slowly / No rush" |

---

## 🛠️ 6. Preprocessing & Voice Pack Builder (`tools/build_voice_pack.py`)

Per **SPEC.md §14.1**, the reference sample must be preprocessed prior to rendering:
1. **Mono Channel**: Downmixed to 1-channel mono.
2. **24 kHz Sampling Rate**: Resampled to 24,000 Hz.
3. **Loudness Normalization**: Normalized to target -16 LUFS (or -1.0 dBFS peak).
4. **Silence Trimming**: Leading and trailing silence (< -40 dBFS) trimmed.
5. **Segment Selection**: Extracts the cleanest continuous 10–30s speech segment.

The builder renders all clips, writes `voice/pack/manifest.json`, and generates an interactive HTML listening audit sheet at `voice/pack/listening_sheet.html`.

---

## ☁️ 7. Free GPU Rendering via Colab Notebook (`tools/voice_pack_builder_colab.ipynb`)

For platform owners without a local GPU:
- A standalone Jupyter notebook is provided at [`tools/voice_pack_builder_colab.ipynb`](../tools/voice_pack_builder_colab.ipynb).
- **Privacy Assurance**: The reference audio is uploaded only to the owner's private Google Colab session storage (`/content/voice/reference/`). It is never uploaded to any cloud bucket or third-party service.
- The notebook executes audio preprocessing, runs F5-TTS or Chatterbox, generates all clips and the manifest, and provides a zip archive download back to the user's local server.
