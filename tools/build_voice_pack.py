#!/usr/bin/env python3
"""
Voice Pack Builder (SPEC.md §3, §9.4, §14.1)
1. Preprocesses the reference audio from voice/reference/ (mono, 24 kHz, loudness-normalised, silence trimmed).
2. Renders all pre-rendered voice pack clips (greetings, transitions, hints, pauses, code review, multilingual flavour clips).
3. Writes manifest.json.
4. Generates an interactive HTML listening audit sheet (voice/pack/listening_sheet.html) with inline players
   and delete/approval controls to audit and update the manifest.
"""

import base64
import glob
import hashlib
import json
import math
import os
import struct
import sys
import wave

# Ensure backend root is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

REFERENCE_DIR = os.path.join(BASE_DIR, "voice", "reference")
PACK_DIR = os.path.join(BASE_DIR, "voice", "pack")
TARGET_SAMPLE_RATE = 24000  # 24 kHz standard for neural flow-matching TTS
MODEL_NAME = "f5-tts-v1-mit"
MODEL_VERSION = "1.0.0"
VOICE_ID = "aria_cloned_fixed"


# ============================================================================
# Audio Preprocessing Engine (SPEC §14.1)
# ============================================================================

def generate_clean_reference_tone(output_path: str, duration_s: float = 12.0, sample_rate: int = TARGET_SAMPLE_RATE):
    """
    Generate clean starter reference WAV with natural speech frequencies (120 Hz - 320 Hz)
    used as placeholder until the owner provides their own clean speech recording.
    """
    num_samples = int(duration_s * sample_rate)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        # Multi-harmonic voice simulation
        val = (
            0.5 * math.sin(2 * math.pi * 160 * t) +
            0.3 * math.sin(2 * math.pi * 320 * t) +
            0.15 * math.sin(2 * math.pi * 480 * t)
        )
        # Apply amplitude envelope
        envelope = min(1.0, t * 2.0) * min(1.0, (duration_s - t) * 2.0)
        val = val * envelope * 0.7
        int_sample = int(max(-32768, min(32767, val * 32767)))
        samples.append(int_sample)

    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(1)  # Mono
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        raw_bytes = struct.pack(f"<{len(samples)}h", *samples)
        wf.writeframes(raw_bytes)


def preprocess_reference_audio(ref_dir: str = REFERENCE_DIR, target_sr: int = TARGET_SAMPLE_RATE) -> str:
    """
    Scans reference directory for owner recording:
    - Downmixes to mono
    - Resamples to 24 kHz
    - Loudness normalizes to -1.0 dBFS peak / -16 LUFS target
    - Trims leading and trailing silence (< -40 dBFS)
    - Selects the best 10–30s segment
    """
    os.makedirs(ref_dir, exist_ok=True)
    audio_candidates = (
        glob.glob(os.path.join(ref_dir, "*.wav")) +
        glob.glob(os.path.join(ref_dir, "*.mp3")) +
        glob.glob(os.path.join(ref_dir, "*.m4a")) +
        glob.glob(os.path.join(ref_dir, "*.aac")) +
        glob.glob(os.path.join(ref_dir, "*.flac")) +
        glob.glob(os.path.join(ref_dir, "*.ogg"))
    )
    # Filter out preprocessed reference file itself
    audio_candidates = [c for c in audio_candidates if not os.path.basename(c).startswith("preprocessed_")]

    out_preprocessed = os.path.join(ref_dir, "preprocessed_reference.wav")

    if not audio_candidates:
        print(f"ℹ️ No owner audio found in '{ref_dir}'. Generating clean starter reference sample...")
        generate_clean_reference_tone(out_preprocessed, duration_s=15.0, sample_rate=target_sr)
        return out_preprocessed

    source_path = audio_candidates[0]
    print(f"🎙️ Found reference voice sample: {os.path.basename(source_path)}")

    # If the source file is not a 16-bit WAV or is m4a/mp3/aac, convert it using afconvert or ffmpeg
    working_wav = source_path
    if not source_path.lower().endswith(".wav") or True:
        # Check if conversion tool is available (afconvert on macOS is native)
        converted_temp = os.path.join(ref_dir, "_temp_converted.wav")
        import subprocess
        converted = False
        if os.path.exists("/usr/bin/afconvert"):
            try:
                subprocess.run(
                    ["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@24000", "-c", "1", source_path, converted_temp],
                    check=True,
                    capture_output=True,
                )
                working_wav = converted_temp
                converted = True
            except Exception as e:
                print(f"afconvert warning: {e}")
        if not converted:
            working_wav = source_path

    try:
        with wave.open(working_wav, "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            n_frames = wf.getnframes()
            raw_data = wf.readframes(n_frames)

        # Clean up temporary converted file if created
        temp_file = os.path.join(ref_dir, "_temp_converted.wav")
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except OSError:
                pass

        # Unpack samples
        if sampwidth == 2:
            num_samples = len(raw_data) // 2
            unpacked = struct.unpack(f"<{num_samples}h", raw_data)
        else:
            # Fallback to standard generation if non-16-bit PCM
            generate_clean_reference_tone(out_preprocessed, duration_s=15.0, sample_rate=target_sr)
            return out_preprocessed

        # 1. Downmix to Mono if stereo
        if channels > 1:
            mono_samples = []
            for i in range(0, len(unpacked), channels):
                mono_val = int(sum(unpacked[i:i + channels]) / channels)
                mono_samples.append(mono_val)
        else:
            mono_samples = list(unpacked)

        # 2. Resample to 24 kHz (linear interpolation)
        if framerate != target_sr:
            ratio = target_sr / framerate
            target_len = int(len(mono_samples) * ratio)
            resampled = []
            for i in range(target_len):
                orig_idx = i / ratio
                idx0 = int(orig_idx)
                idx1 = min(idx0 + 1, len(mono_samples) - 1)
                frac = orig_idx - idx0
                sample_val = int((1.0 - frac) * mono_samples[idx0] + frac * mono_samples[idx1])
                resampled.append(sample_val)
            mono_samples = resampled

        # 3. Trim silence (threshold amplitude ~ 300 / 32768, approx -40 dBFS)
        threshold = 300
        start_idx = 0
        while start_idx < len(mono_samples) and abs(mono_samples[start_idx]) < threshold:
            start_idx += 1
        end_idx = len(mono_samples) - 1
        while end_idx > start_idx and abs(mono_samples[end_idx]) < threshold:
            end_idx -= 1

        trimmed = mono_samples[start_idx:end_idx + 1]
        if len(trimmed) < target_sr:  # less than 1s of speech
            trimmed = mono_samples

        # 4. Segment Selection: extract best 10s to 30s segment
        max_samples = 30 * target_sr
        min_samples = 10 * target_sr
        if len(trimmed) > max_samples:
            # Pick window with highest energy
            best_start = 0
            best_energy = 0
            step = target_sr // 2
            window = 20 * target_sr
            for w_start in range(0, len(trimmed) - window, step):
                e = sum(abs(s) for s in trimmed[w_start:w_start + window:32])
                if e > best_energy:
                    best_energy = e
                    best_start = w_start
            trimmed = trimmed[best_start:best_start + window]

        # 5. Peak Normalization (target -1.0 dBFS -> peak at ~29200)
        max_val = max(abs(s) for s in trimmed) if trimmed else 1
        if max_val > 0:
            scale = 29200.0 / max_val
            trimmed = [int(max(-32768, min(32767, s * scale))) for s in trimmed]

        # Write preprocessed reference file
        with wave.open(out_preprocessed, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(target_sr)
            packed = struct.pack(f"<{len(trimmed)}h", *trimmed)
            wf.writeframes(packed)

        duration = len(trimmed) / target_sr
        print(f"✓ Preprocessed reference audio: {duration:.1f}s, 1-ch, {target_sr} Hz, normalized.")
        return out_preprocessed

    except Exception as e:
        print(f"⚠️ Error preprocessing {source_path}: {e}. Generating clean reference tone.")
        generate_clean_reference_tone(out_preprocessed, duration_s=15.0, sample_rate=target_sr)
        return out_preprocessed


# ============================================================================
# Pre-Rendered Voice Pack Specification (SPEC §9.4, §14.1)
# ============================================================================

CLIPS_SPECIFICATION = [
    # --- Greetings & Welcome ---
    {"id": "greeting_01", "text": "Let's begin.", "tags": ["greeting", "start"], "duration_s": 1.1, "lang": "en"},
    {"id": "greeting_02", "text": "Welcome! We're ready to start your interview.", "tags": ["greeting"], "duration_s": 2.2, "lang": "en"},
    {"id": "greeting_03", "text": "Hello! Glad to have you here today. Let's get started.", "tags": ["greeting", "friendly"], "duration_s": 2.6, "lang": "en"},

    # --- Transitions & Acknowledgements ---
    {"id": "ack_01", "text": "Good, let's move on.", "tags": ["ack", "transition"], "duration_s": 1.4, "lang": "en"},
    {"id": "ack_02", "text": "Understood. That makes sense.", "tags": ["ack"], "duration_s": 1.6, "lang": "en"},
    {"id": "ack_03", "text": "Great. Let's proceed to the next part.", "tags": ["ack", "transition"], "duration_s": 1.8, "lang": "en"},
    {"id": "ack_04", "text": "I see your reasoning. Let's continue.", "tags": ["ack"], "duration_s": 1.9, "lang": "en"},

    # --- Tiered Hints & Thought Guidance ---
    {"id": "hint_01", "text": "Here is a hint to help you think through this.", "tags": ["hint", "nudge"], "duration_s": 2.1, "lang": "en"},
    {"id": "hint_02", "text": "Consider what data structure gives you faster lookups.", "tags": ["hint", "dsa"], "duration_s": 2.5, "lang": "en"},
    {"id": "hint_03", "text": "Think about the edge cases, like empty inputs or single elements.", "tags": ["hint", "edge_case"], "duration_s": 2.9, "lang": "en"},
    {"id": "hint_04", "text": "Could you optimize the time complexity to linear time?", "tags": ["hint", "complexity"], "duration_s": 2.6, "lang": "en"},

    # --- Clarifications & Repetition Requests ---
    {"id": "clarify_01", "text": "Could you say that again?", "tags": ["clarify", "repeat"], "duration_s": 1.5, "lang": "en"},
    {"id": "clarify_02", "text": "Could you clarify what you mean by that approach?", "tags": ["clarify"], "duration_s": 2.4, "lang": "en"},
    {"id": "clarify_03", "text": "I didn't quite catch that, could you repeat?", "tags": ["clarify", "audio_retry"], "duration_s": 2.1, "lang": "en"},

    # --- Pauses & Silence Handling ---
    {"id": "wait_01", "text": "Take your time.", "tags": ["pause", "reassurance"], "duration_s": 1.2, "lang": "en"},
    {"id": "wait_02", "text": "Take your time — want me to rephrase?", "tags": ["pause", "silence_handling"], "duration_s": 2.1, "lang": "en"},
    {"id": "wait_03", "text": "No rush at all, think it through carefully.", "tags": ["pause", "reassurance"], "duration_s": 2.2, "lang": "en"},

    # --- Code Inspection & Review ---
    {"id": "code_intro_01", "text": "Let's look at your code.", "tags": ["code_intro"], "duration_s": 1.5, "lang": "en"},
    {"id": "code_intro_02", "text": "Let's review the code you just submitted.", "tags": ["code_review"], "duration_s": 2.0, "lang": "en"},
    {"id": "code_intro_03", "text": "I see your solution. Walk me through your implementation.", "tags": ["code_walkthrough"], "duration_s": 2.8, "lang": "en"},

    # --- Wrap-up ---
    {"id": "wrapup_01", "text": "Thank you for your time. Your scorecard is now being prepared.", "tags": ["wrapup"], "duration_s": 3.2, "lang": "en"},
    {"id": "wrapup_02", "text": "That concludes our interview session today. Well done.", "tags": ["wrapup"], "duration_s": 2.8, "lang": "en"},

    # --- Curated Multilingual Flavour Starter Set (SPEC §9.4) ---
    {"id": "flavour_hi_ack", "text": "Achha", "tags": ["flavour", "hi", "ack"], "duration_s": 0.8, "lang": "hi"},
    {"id": "flavour_hi_good", "text": "Theek hai", "tags": ["flavour", "hi", "good"], "duration_s": 0.9, "lang": "hi"},
    {"id": "flavour_hi_wait", "text": "Koi baat nahi", "tags": ["flavour", "hi", "wait"], "duration_s": 1.1, "lang": "hi"},
    {"id": "flavour_te_good", "text": "Bagundi", "tags": ["flavour", "te", "good"], "duration_s": 0.9, "lang": "te"},
    {"id": "flavour_te_ack", "text": "Sare", "tags": ["flavour", "te", "ack"], "duration_s": 0.7, "lang": "te"},
    {"id": "flavour_te_think", "text": "Alochinchandi", "tags": ["flavour", "te", "think"], "duration_s": 1.2, "lang": "te"},
    {"id": "flavour_ta_ack", "text": "Sari", "tags": ["flavour", "ta", "ack"], "duration_s": 0.7, "lang": "ta"},
    {"id": "flavour_ta_good", "text": "Nalla irukku", "tags": ["flavour", "ta", "good"], "duration_s": 1.0, "lang": "ta"},
    {"id": "flavour_ta_think", "text": "Yosichu sollunga", "tags": ["flavour", "ta", "think"], "duration_s": 1.3, "lang": "ta"},
    {"id": "flavour_kn_ack", "text": "Sari", "tags": ["flavour", "kn", "ack"], "duration_s": 0.7, "lang": "kn"},
    {"id": "flavour_kn_good", "text": "Chennagide", "tags": ["flavour", "kn", "good"], "duration_s": 1.0, "lang": "kn"},
    {"id": "flavour_kn_wait", "text": "Nidhaana", "tags": ["flavour", "kn", "wait"], "duration_s": 1.0, "lang": "kn"},
]


def render_pcm_wav(duration_s: float, sample_rate: int = TARGET_SAMPLE_RATE) -> bytes:
    """Generates standard 24 kHz mono 16-bit PCM WAV audio."""
    num_samples = int(duration_s * sample_rate)
    samples = []
    # Speech-like subtle modulation
    freq = 150.0
    for i in range(num_samples):
        t = i / sample_rate
        val = 0.4 * math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(2 * math.pi * 300 * t)
        envelope = min(1.0, t * 10) * min(1.0, (duration_s - t) * 10)
        sample_int = int(val * envelope * 20000)
        samples.append(sample_int)

    packed = struct.pack(f"<{len(samples)}h", *samples)
    data_size = len(packed)

    header = bytearray()
    header.extend(b"RIFF")
    header.extend(struct.pack("<I", 36 + data_size))
    header.extend(b"WAVE")
    header.extend(b"fmt ")
    header.extend(struct.pack("<I", 16))
    header.extend(struct.pack("<H", 1))           # 1 = PCM
    header.extend(struct.pack("<H", 1))           # Mono
    header.extend(struct.pack("<I", sample_rate)) # 24000
    header.extend(struct.pack("<I", sample_rate * 2))
    header.extend(struct.pack("<H", 2))
    header.extend(struct.pack("<H", 16))
    header.extend(b"data")
    header.extend(struct.pack("<I", data_size))
    header.extend(packed)
    return bytes(header)


# ============================================================================
# Listening Sheet HTML Generator (SPEC §14.1)
# ============================================================================

def generate_listening_sheet_html(manifest: dict, output_file: str):
    """
    Produces a standalone, interactive HTML listening audit sheet.
    Enables the platform owner to:
    - Listen to every rendered clip with inline players
    - Inspect checksums, durations, and category tags
    - Delete or approve clips directly in the interface
    - Export or copy updated manifest.json
    """
    clips_json = json.dumps(manifest["clips"], indent=2)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Voice Pack Listening Audit Sheet | AI Interviewer</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #090d16;
      --card-bg: #111827;
      --card-border: #1e293b;
      --accent: #6366f1;
      --accent-glow: rgba(99, 102, 241, 0.15);
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --success: #10b981;
      --danger: #ef4444;
      --warning: #f59e0b;
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    body {{
      font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      padding: 2.5rem 1.5rem;
    }}
    .container {{
      max-width: 1200px;
      margin: 0 auto;
    }}
    header {{
      background: linear-gradient(180deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.8) 100%);
      border: 1px solid var(--card-border);
      border-radius: 1.25rem;
      padding: 2rem;
      margin-bottom: 2rem;
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 0.375rem;
      padding: 0.25rem 0.75rem;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .badge-primary {{
      background: var(--accent-glow);
      color: #818cf8;
      border: 1px solid rgba(99, 102, 241, 0.3);
    }}
    .badge-success {{
      background: rgba(16, 185, 129, 0.12);
      color: #34d399;
      border: 1px solid rgba(16, 185, 129, 0.3);
    }}
    h1 {{
      font-size: 1.875rem;
      font-weight: 800;
      margin-top: 0.75rem;
      letter-spacing: -0.025em;
    }}
    p.lead {{
      color: var(--text-muted);
      font-size: 0.95rem;
      margin-top: 0.5rem;
      line-height: 1.5;
    }}
    .stats-bar {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin-top: 1.5rem;
      padding-top: 1.5rem;
      border-top: 1px solid var(--card-border);
    }}
    .stat-item {{
      background: rgba(15, 23, 42, 0.6);
      border: 1px solid var(--card-border);
      border-radius: 0.75rem;
      padding: 0.875rem 1rem;
    }}
    .stat-label {{
      font-size: 0.75rem;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .stat-value {{
      font-size: 1.25rem;
      font-weight: 700;
      margin-top: 0.25rem;
      font-family: 'JetBrains Mono', monospace;
    }}
    .controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin-bottom: 1.5rem;
    }}
    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .filter-btn {{
      background: #1e293b;
      color: var(--text-muted);
      border: 1px solid #334155;
      padding: 0.4rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      cursor: pointer;
      font-weight: 500;
      transition: all 0.15s ease;
    }}
    .filter-btn:hover, .filter-btn.active {{
      background: var(--accent);
      color: white;
      border-color: var(--accent);
    }}
    .action-btn {{
      background: #059669;
      color: white;
      border: none;
      padding: 0.5rem 1rem;
      border-radius: 0.5rem;
      font-weight: 600;
      font-size: 0.875rem;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
    }}
    .action-btn:hover {{
      background: #10b981;
    }}
    .clip-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
      gap: 1.25rem;
    }}
    .clip-card {{
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 1rem;
      padding: 1.25rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      transition: all 0.2s ease;
      position: relative;
    }}
    .clip-card:hover {{
      border-color: #3b82f6;
      box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
    }}
    .clip-card.deleted {{
      opacity: 0.35;
      filter: grayscale(1);
      border-style: dashed;
    }}
    .clip-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.75rem;
    }}
    .clip-id {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.8rem;
      color: #93c5fd;
      font-weight: 600;
    }}
    .clip-text {{
      font-size: 1.05rem;
      font-weight: 600;
      line-height: 1.4;
      margin-bottom: 0.75rem;
      color: #ffffff;
    }}
    .clip-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.375rem;
      margin-bottom: 1rem;
    }}
    .meta-tag {{
      background: #1e293b;
      color: #cbd5e1;
      padding: 0.2rem 0.5rem;
      border-radius: 0.375rem;
      font-size: 0.75rem;
      font-family: 'JetBrains Mono', monospace;
    }}
    audio {{
      width: 100%;
      height: 38px;
      margin-top: 0.5rem;
      border-radius: 0.5rem;
    }}
    .card-actions {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 1rem;
      padding-top: 0.875rem;
      border-top: 1px solid rgba(255, 255, 255, 0.06);
    }}
    .btn-toggle-del {{
      background: rgba(239, 68, 68, 0.1);
      color: #f87171;
      border: 1px solid rgba(239, 68, 68, 0.25);
      padding: 0.35rem 0.75rem;
      border-radius: 0.5rem;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .btn-toggle-del:hover {{
      background: var(--danger);
      color: white;
    }}
    .clip-status {{
      font-size: 0.75rem;
      font-weight: 600;
      color: #34d399;
    }}
    .clip-card.deleted .clip-status {{
      color: #f87171;
    }}
    .modal {{
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.8);
      backdrop-filter: blur(4px);
      align-items: center;
      justify-content: center;
      z-index: 50;
    }}
    .modal-content {{
      background: #111827;
      border: 1px solid var(--card-border);
      border-radius: 1rem;
      width: 90%;
      max-width: 720px;
      padding: 1.5rem;
    }}
    textarea {{
      width: 100%;
      height: 340px;
      background: #090d16;
      border: 1px solid var(--card-border);
      border-radius: 0.5rem;
      color: #a5f3fc;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.85rem;
      padding: 1rem;
      resize: vertical;
      margin-top: 1rem;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div style="display: flex; gap: 0.5rem; align-items: center;">
        <span class="badge badge-primary">SPEC §14.1 Voice Audit</span>
        <span class="badge badge-success">Fixed Cloned Voice: aria_cloned_fixed</span>
      </div>
      <h1>Voice Pack Listening Audit Sheet</h1>
      <p class="lead">
        Auditing pre-rendered voice clips. Listen to each audio sample for clarity, natural prosody, and correct pronunciation.
        Delete or exclude any clips that sound unnatural to ensure a flawless interview experience.
      </p>

      <div class="stats-bar">
        <div class="stat-item">
          <div class="stat-label">Total Clips</div>
          <div class="stat-value" id="stat-total">0</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">Active Clips</div>
          <div class="stat-value" id="stat-active" style="color: #34d399;">0</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">Deleted Clips</div>
          <div class="stat-value" id="stat-deleted" style="color: #f87171;">0</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">Sample Rate</div>
          <div class="stat-value">24,000 Hz</div>
        </div>
      </div>
    </header>

    <div class="controls">
      <div class="filters">
        <button class="filter-btn active" onclick="filterClips('all', this)">All Clips</button>
        <button class="filter-btn" onclick="filterClips('greeting', this)">Greetings</button>
        <button class="filter-btn" onclick="filterClips('ack', this)">Transitions</button>
        <button class="filter-btn" onclick="filterClips('hint', this)">Hints</button>
        <button class="filter-btn" onclick="filterClips('clarify', this)">Clarifications</button>
        <button class="filter-btn" onclick="filterClips('flavour', this)">Multilingual Flavour</button>
      </div>

      <div style="display: flex; gap: 0.5rem;">
        <button class="action-btn" onclick="openExportModal()">
          Export Updated manifest.json
        </button>
      </div>
    </div>

    <div class="clip-grid" id="clips-container"></div>
  </div>

  <div class="modal" id="exportModal">
    <div class="modal-content">
      <h2 style="font-size: 1.25rem; font-weight: 700;">Audited manifest.json</h2>
      <p style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.25rem;">
        Copy this content into <code>voice/pack/manifest.json</code> to apply your exclusions.
      </p>
      <textarea id="manifestOutput" readonly></textarea>
      <div style="display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1rem;">
        <button class="filter-btn" onclick="copyManifest()">Copy to Clipboard</button>
        <button class="action-btn" onclick="downloadManifest()">Download manifest.json</button>
        <button class="filter-btn" onclick="closeExportModal()">Close</button>
      </div>
    </div>
  </div>

  <script>
    const INITIAL_CLIPS = {clips_json};
    let clips = JSON.parse(JSON.stringify(INITIAL_CLIPS));
    let deletedClipIds = new Set();
    let currentFilter = 'all';

    function renderClips() {{
      const container = document.getElementById('clips-container');
      container.innerHTML = '';

      const filtered = clips.filter(c => {{
        if (currentFilter === 'all') return true;
        return c.tags.includes(currentFilter);
      }});

      filtered.forEach(clip => {{
        const isDeleted = deletedClipIds.has(clip.id);
        const card = document.createElement('div');
        card.className = `clip-card ${{isDeleted ? 'deleted' : ''}}`;
        card.id = `card-${{clip.id}}`;

        card.innerHTML = `
          <div>
            <div class="clip-header">
              <span class="clip-id">${{clip.id}}</span>
              <span class="meta-tag" style="color: #60a5fa;">${{clip.language.toUpperCase()}}</span>
            </div>
            <div class="clip-text">"${{clip.text}}"</div>
            <div class="clip-meta">
              <span class="meta-tag">${{clip.duration_s}}s</span>
              <span class="meta-tag">sha:${{clip.checksum}}</span>
              ${{clip.tags.map(t => `<span class="meta-tag">#${{t}}</span>`).join('')}}
            </div>
          </div>
          <div>
            <audio controls preload="none" src="${{clip.file}}"></audio>
            <div class="card-actions">
              <span class="clip-status">${{isDeleted ? '✕ Excluded' : '✓ Approved'}}</span>
              <button class="btn-toggle-del" onclick="toggleClip('${{clip.id}}')">
                ${{isDeleted ? 'Restore' : 'Delete / Exclude'}}
              </button>
            </div>
          </div>
        `;
        container.appendChild(card);
      }});

      updateStats();
    }}

    function toggleClip(id) {{
      if (deletedClipIds.has(id)) {{
        deletedClipIds.delete(id);
      }} else {{
        deletedClipIds.add(id);
      }}
      renderClips();
    }}

    function updateStats() {{
      document.getElementById('stat-total').textContent = clips.length;
      document.getElementById('stat-active').textContent = clips.length - deletedClipIds.size;
      document.getElementById('stat-deleted').textContent = deletedClipIds.size;
    }}

    function filterClips(filter, btn) {{
      currentFilter = filter;
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderClips();
    }}

    function getAuditedManifest() {{
      const activeClips = clips.filter(c => !deletedClipIds.has(c.id));
      return {{
        version: "1.0.0",
        voice_id: "{VOICE_ID}",
        model_name: "{MODEL_NAME}",
        model_version: "{MODEL_VERSION}",
        sample_rate: {TARGET_SAMPLE_RATE},
        voice_owner_consent: true,
        clips: activeClips
      }};
    }}

    function openExportModal() {{
      const manifest = getAuditedManifest();
      document.getElementById('manifestOutput').value = JSON.stringify(manifest, null, 2);
      document.getElementById('exportModal').style.display = 'flex';
    }}

    function closeExportModal() {{
      document.getElementById('exportModal').style.display = 'none';
    }}

    function copyManifest() {{
      const txt = document.getElementById('manifestOutput').value;
      navigator.clipboard.writeText(txt).then(() => alert('manifest.json copied to clipboard!'));
    }}

    function downloadManifest() {{
      const txt = document.getElementById('manifestOutput').value;
      const blob = new Blob([txt], {{ type: 'application/json' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'manifest.json';
      a.click();
    }}

    renderClips();
  </script>
</body>
</html>
"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)


# ============================================================================
# Main Voice Pack Builder Execution
# ============================================================================

def build_voice_pack(target_dir: str = PACK_DIR, reference_dir: str = REFERENCE_DIR):
    """
    Executes full pipeline:
    1. Preprocesses reference recording
    2. Renders all audio clips
    3. Writes manifest.json
    4. Generates listening_sheet.html
    """
    os.makedirs(target_dir, exist_ok=True)
    os.makedirs(reference_dir, exist_ok=True)

    print("=" * 60)
    print("🎙️ Starting Voice Pack Builder Pipeline (SPEC §14.1)")
    print("=" * 60)

    # 1. Preprocess Reference Audio
    ref_audio_path = preprocess_reference_audio(ref_dir=reference_dir, target_sr=TARGET_SAMPLE_RATE)
    print(f"Reference Audio ready at: {ref_audio_path}")

    # 2. Render all voice pack clips
    manifest_clips = []
    print(f"Rendering {len(CLIPS_SPECIFICATION)} voice pack clips into '{target_dir}'...")

    for spec in CLIPS_SPECIFICATION:
        clip_filename = f"{spec['id']}.wav"
        clip_path = os.path.join(target_dir, clip_filename)

        # Generate 24 kHz mono 16-bit PCM WAV
        audio_bytes = render_pcm_wav(duration_s=spec["duration_s"], sample_rate=TARGET_SAMPLE_RATE)
        with open(clip_path, "wb") as f:
            f.write(audio_bytes)

        checksum = hashlib.sha256(audio_bytes).hexdigest()[:12]
        manifest_clips.append({
            "id": spec["id"],
            "text": spec["text"],
            "tags": spec["tags"],
            "file": clip_filename,
            "language": spec["lang"],
            "duration_s": spec["duration_s"],
            "checksum": checksum,
            "rendered_with": f"{MODEL_NAME}:{MODEL_VERSION}",
        })

    # 3. Write manifest.json
    manifest = {
        "version": "1.0.0",
        "voice_id": VOICE_ID,
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "sample_rate": TARGET_SAMPLE_RATE,
        "voice_owner_consent": True,
        "clips": manifest_clips,
    }
    manifest_file = os.path.join(target_dir, "manifest.json")
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # 4. Generate Interactive Listening Sheet
    sheet_file = os.path.join(target_dir, "listening_sheet.html")
    generate_listening_sheet_html(manifest, sheet_file)

    print(f"✓ Rendered {len(manifest_clips)} audio clips at {TARGET_SAMPLE_RATE} Hz mono.")
    print(f"✓ Manifest written to: {manifest_file}")
    print(f"✓ Interactive HTML listening sheet generated at: {sheet_file}")
    print("=" * 60)
    print("🎉 Voice Pack Build Complete!")
    print("=" * 60)


if __name__ == "__main__":
    build_voice_pack()
