"""
Voice Pack Manager (SPEC.md §3, §9.4, §14.1, §14.2)
Manages pre-rendered voice-pack audio clips and provides matching for fixed lines
and multilingual flavour tags to guarantee 0ms latency.
"""

import json
import logging
import os
import re
from typing import Dict, List, Optional
from app.core.config import settings
from app.services.tts.cache import tts_cache
from app.services.tts.interface import VoiceClip
from app.services.tts.mock_tts import generate_mock_wav

logger = logging.getLogger(__name__)


class VoicePackManager:
    """
    Manages pre-rendered voice-pack clips (SPEC.md §14).
    Enables instant playback (0ms GPU latency) for fixed lines and multilingual flavour tags.
    """

    def __init__(self, pack_dir: Optional[str] = None):
        configured_dir = pack_dir or settings.VOICE_PACK_DIR
        if not os.path.exists(configured_dir):
            parent_rel = os.path.join("..", configured_dir)
            if os.path.exists(parent_rel):
                configured_dir = os.path.abspath(parent_rel)
        self.pack_dir = configured_dir
        self.manifest_path = os.path.join(self.pack_dir, "manifest.json")
        self.clips_by_id: Dict[str, VoiceClip] = {}
        self.clips_by_tag: Dict[str, List[VoiceClip]] = {}
        self.clips_by_text: Dict[str, VoiceClip] = {}
        self._load_manifest()

    def _load_manifest(self):
        if not os.path.exists(self.manifest_path):
            logger.info(f"No voice pack manifest found at {self.manifest_path}. Initializing default clip catalogue.")
            self._init_default_clips()
            return

        try:
            with open(self.manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            for item in data.get("clips", []):
                file_rel = item.get("file", f"{item['id']}.wav")
                file_path = os.path.join(self.pack_dir, file_rel)
                clip = VoiceClip(
                    id=item["id"],
                    text=item["text"],
                    tags=item.get("tags", []),
                    file_path=file_path,
                    language=item.get("language", "en"),
                    duration_s=float(item.get("duration_s", 1.0)),
                )
                self.clips_by_id[clip.id] = clip
                norm_text = self._normalize_text(clip.text)
                self.clips_by_text[norm_text] = clip
                for tag in clip.tags:
                    self.clips_by_tag.setdefault(tag.lower(), []).append(clip)
            logger.info(f"Loaded {len(self.clips_by_id)} pre-rendered voice pack clips from {self.manifest_path}.")
        except Exception as e:
            logger.warning(f"Error loading voice pack manifest: {e}. Using default clip catalogue.")
            self._init_default_clips()

    def _init_default_clips(self):
        default_items = [
            ("greeting_01", "Let's begin.", ["greeting", "start"]),
            ("greeting_02", "Welcome! We're ready to start your interview.", ["greeting"]),
            ("ack_01", "Good, let's move on.", ["ack", "transition"]),
            ("ack_02", "Understood. That makes sense.", ["ack"]),
            ("clarify_01", "Could you say that again?", ["clarify"]),
            ("clarify_02", "Could you clarify what you mean by that approach?", ["clarify"]),
            ("wait_01", "Take your time.", ["pause", "reassurance"]),
            ("wait_02", "Take your time — want me to rephrase?", ["pause", "silence_handling"]),
            ("code_intro_01", "Let's look at your code.", ["code_intro"]),
            ("wrapup_01", "Thank you for your time. Your scorecard is now being prepared.", ["wrapup"]),
            ("flavour_hi_ack", "Achha", ["flavour", "hi", "ack"]),
            ("flavour_hi_good", "Theek hai", ["flavour", "hi", "good"]),
            ("flavour_hi_wait", "Koi baat nahi", ["flavour", "hi", "wait"]),
            ("flavour_te_good", "Bagundi", ["flavour", "te", "good"]),
            ("flavour_te_ack", "Sare", ["flavour", "te", "ack"]),
            ("flavour_te_think", "Alochinchandi", ["flavour", "te", "think"]),
            ("flavour_ta_ack", "Sari", ["flavour", "ta", "ack"]),
            ("flavour_ta_good", "Nalla irukku", ["flavour", "ta", "good"]),
            ("flavour_ta_think", "Yosichu sollunga", ["flavour", "ta", "think"]),
            ("flavour_kn_ack", "Sari", ["flavour", "kn", "ack"]),
            ("flavour_kn_good", "Chennagide", ["flavour", "kn", "good"]),
            ("flavour_kn_wait", "Nidhaana", ["flavour", "kn", "wait"]),
        ]
        for cid, text, tags in default_items:
            lang = "hi" if "hi" in tags else ("te" if "te" in tags else ("ta" if "ta" in tags else ("kn" if "kn" in tags else "en")))
            clip = VoiceClip(
                id=cid,
                text=text,
                tags=tags,
                file_path=os.path.join(self.pack_dir, f"{cid}.wav"),
                language=lang,
                duration_s=1.2,
            )
            self.clips_by_id[cid] = clip
            self.clips_by_text[self._normalize_text(text)] = clip
            for tag in tags:
                self.clips_by_tag.setdefault(tag.lower(), []).append(clip)

    @staticmethod
    def _normalize_text(text: str) -> str:
        t = re.sub(r"[^\w\s]", "", text.strip().lower())
        return " ".join(t.split())

    def get_clip_by_tag(self, tag: str) -> Optional[VoiceClip]:
        tag_lower = tag.lower()
        if tag_lower in self.clips_by_id:
            return self.clips_by_id[tag_lower]
        matches = self.clips_by_tag.get(tag_lower, [])
        return matches[0] if matches else None

    def get_clip_by_text(self, text: str) -> Optional[VoiceClip]:
        norm = self._normalize_text(text)
        return self.clips_by_text.get(norm)

    def get_clip_by_id(self, clip_id: str) -> Optional[VoiceClip]:
        return self.clips_by_id.get(clip_id)

    def get_clip_audio(self, clip: VoiceClip) -> bytes:
        """
        Retrieve audio bytes for a clip from disk if present, else return valid 16-bit PCM WAV.
        """
        if os.path.exists(clip.file_path):
            try:
                with open(clip.file_path, "rb") as f:
                    return f.read()
            except Exception as e:
                logger.debug(f"Could not read audio file {clip.file_path}: {e}")
        return generate_mock_wav(duration_s=clip.duration_s)

    def compute_cache_key(self, text: str, voice_id: str) -> str:
        return tts_cache.compute_cache_key(text, voice_id, settings.TTS_MODEL_VERSION)

    def get_cached_audio(self, text: str, voice_id: str) -> Optional[bytes]:
        return tts_cache.get(text, voice_id, settings.TTS_MODEL_VERSION)

    def set_cached_audio(self, text: str, voice_id: str, audio_bytes: bytes):
        tts_cache.set(text, voice_id, audio_bytes, settings.TTS_MODEL_VERSION)

    def split_into_tts_sentences(self, text: str) -> List[str]:
        """
        Split interviewer text into short, natural spoken sentences (<= 20 words)
        per SPEC.md §14.2. Strips markdown, emojis, code fences, and lists.
        """
        cleaned = re.sub(r"```[\s\S]*?```", "", text)
        cleaned = re.sub(r"[*_`#~]", "", cleaned)
        cleaned = re.sub(r"[\U00010000-\U0010ffff]", "", cleaned)  # emojis
        cleaned = cleaned.strip()

        raw_sentences = re.split(r"(?<=[.!?])\s+", cleaned)
        result = []
        for s in raw_sentences:
            s_clean = s.strip()
            if not s_clean:
                continue

            words = s_clean.split()
            if len(words) <= 22:
                result.append(s_clean)
            else:
                chunk = []
                for w in words:
                    chunk.append(w)
                    if len(chunk) >= 18 and (w.endswith(",") or w.endswith(";") or w in ("and", "but", "so", "because")):
                        result.append(" ".join(chunk))
                        chunk = []
                if chunk:
                    result.append(" ".join(chunk))

        return result if result else [text]


voice_pack_manager = VoicePackManager()
