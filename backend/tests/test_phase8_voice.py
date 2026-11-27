"""
Phase 8 Automated Tests (SPEC.md §3, §9.4, §14, §16)
Validates:
1. Provider fallback degradation order (cloned -> stock_fallback -> text_only)
2. Content-hash audio cache hit, miss, and LRU eviction
3. Voice pack manifest integrity, checksums, and audio WAV formats
4. Strict privacy guarantee: reference voice audio is gitignored and never exposed in API responses
"""

import json
import os
import subprocess
import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch

from app.core.config import settings
from app.main import app
from app.services.tts.cache import TTSCacheManager
from app.services.tts.cloned_tts import ClonedTTSProvider, TTSLatencyBudgetExceededError, TTSProviderError
from app.services.tts.off_tts import OffTTSProvider
from app.services.tts.stock_tts import StockTTSProvider
from app.services.tts.tts_service import TTSService
from app.services.tts.voice_pack import VoicePackManager


# ============================================================================
# 1. Provider Fallback Order Tests (SPEC §14.2)
# ============================================================================

@pytest.mark.asyncio
async def test_tts_provider_fallback_on_latency_breach():
    """
    Test that when ClonedTTSProvider synthesis breaches the latency budget (> 1500ms),
    the TTSService automatically falls back to Stock TTS and updates active_mode to 'stock_fallback'.
    """
    service = TTSService()
    settings.MOCK_PROVIDERS = False
    settings.TTS_PROVIDER = "cloned"

    # Mock cloned provider to raise TTSLatencyBudgetExceededError
    with patch.object(
        service.cloned_provider,
        "synthesize_sentence",
        side_effect=TTSLatencyBudgetExceededError(latency_ms=1850.0, budget_ms=1500),
    ):
        with patch.object(
            service.stock_provider,
            "synthesize_sentence",
            new_callable=AsyncMock,
            return_value=b"RIFF_STOCK_AUDIO_WAV",
        ) as mock_stock:
            chunks = []
            # Dynamic sentence not in pre-rendered pack
            async for chunk in service.stream_spoken_text("Could you explain how quicksort partitions elements?"):
                chunks.append(chunk)

            assert len(chunks) > 0
            assert service.get_active_mode() == "stock_fallback"
            assert service._degradation_count >= 1
            assert mock_stock.called
            assert chunks[0].audio_bytes == b"RIFF_STOCK_AUDIO_WAV"


@pytest.mark.asyncio
async def test_tts_provider_fallback_to_text_only_on_total_failure():
    """
    Test that when both Cloned TTS and Stock TTS fail, the service degrades to text_only
    with captions preserved and empty audio bytes, without raising an exception.
    """
    service = TTSService()
    settings.MOCK_PROVIDERS = False
    settings.TTS_PROVIDER = "cloned"

    with patch.object(
        service.cloned_provider,
        "synthesize_sentence",
        side_effect=TTSProviderError("Cloned TTS container unreachable"),
    ):
        with patch.object(
            service.stock_provider,
            "synthesize_sentence",
            side_effect=Exception("Stock TTS engine error"),
        ):
            chunks = []
            async for chunk in service.stream_spoken_text("Explain the space complexity of merge sort."):
                chunks.append(chunk)

            assert len(chunks) > 0
            assert service.get_active_mode() == "text_only"
            # Captions are preserved, audio bytes are empty
            assert chunks[0].text == "Explain the space complexity of merge sort."
            assert chunks[0].audio_bytes == b""


@pytest.mark.asyncio
async def test_tts_off_provider_direct_mode():
    """Test that configuring TTS_PROVIDER='off' streams text-only captions with zero audio."""
    service = TTSService()
    settings.TTS_PROVIDER = "off"

    chunks = []
    async for chunk in service.stream_spoken_text("Let us examine the binary search tree properties."):
        chunks.append(chunk)

    assert len(chunks) > 0
    assert service.get_active_mode() == "text_only"
    assert chunks[0].audio_bytes == b""


# ============================================================================
# 2. Content-Hash Audio Cache Tests (SPEC §14.2)
# ============================================================================

def test_content_hash_cache_hit_miss_and_eviction():
    """Test content-hash audio caching, key determinism, hits/misses, and LRU eviction."""
    cache = TTSCacheManager(max_items=3)

    text_a = "Let us begin your interview."
    voice_id = "aria_fixed"
    version = "1.0.0"

    # 1. Cache Miss
    assert cache.get(text_a, voice_id, version) is None
    stats = cache.get_stats()
    assert stats["misses"] == 1
    assert stats["hits"] == 0

    # 2. Cache Set & Hit
    audio_sample_a = b"AUDIO_SAMPLE_BYTES_A"
    key_a = cache.set(text_a, voice_id, audio_sample_a, version)
    assert len(key_a) == 64  # SHA-256 hex digest

    cached = cache.get(text_a, voice_id, version)
    assert cached == audio_sample_a
    stats = cache.get_stats()
    assert stats["hits"] == 1
    assert stats["item_count"] == 1

    # 3. Test LRU Eviction with capacity = 3
    cache.set("Sentence 2", voice_id, b"AUDIO_2", version)
    cache.set("Sentence 3", voice_id, b"AUDIO_3", version)
    assert cache.get_stats()["item_count"] == 3

    # Adding a 4th sentence should evict the least recently used
    # Touch text_a to make it recently used
    _ = cache.get(text_a, voice_id, version)

    # Insert sentence 4 -> sentence 2 should be evicted (as text_a was touched)
    cache.set("Sentence 4", voice_id, b"AUDIO_4", version)
    assert cache.get_stats()["item_count"] == 3
    assert cache.get(text_a, voice_id, version) is not None
    assert cache.get("Sentence 2", voice_id, version) is None  # Evicted


# ============================================================================
# 3. Voice Pack Manifest Integrity Tests (SPEC §9.4, §14.1)
# ============================================================================

def test_voice_pack_manifest_and_clips_integrity():
    """
    Verify voice/pack/manifest.json exists, contains valid metadata,
    all clips exist on disk as valid WAV files, and multilingual flavour tags exist.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    pack_dir = os.path.join(project_root, "voice", "pack")
    manifest_file = os.path.join(pack_dir, "manifest.json")

    assert os.path.exists(manifest_file), f"manifest.json missing at {manifest_file}"

    with open(manifest_file, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert manifest["version"] == "1.0.0"
    assert manifest["voice_id"] == "aria_cloned_fixed"
    assert manifest["voice_owner_consent"] is True
    assert manifest["sample_rate"] == 24000
    assert len(manifest["clips"]) >= 22

    # Check that required multilingual flavour tags exist per SPEC §9.4
    clip_ids = {c["id"] for c in manifest["clips"]}
    required_flavour_tags = [
        "flavour_hi_ack", "flavour_hi_good", "flavour_hi_wait",
        "flavour_te_good", "flavour_te_ack", "flavour_te_think",
        "flavour_ta_ack", "flavour_ta_good", "flavour_ta_think",
        "flavour_kn_ack", "flavour_kn_good", "flavour_kn_wait",
    ]
    for tag in required_flavour_tags:
        assert tag in clip_ids, f"Required multilingual flavour tag '{tag}' missing from manifest"

    # Verify that every clip file exists on disk and is a valid WAV
    for clip in manifest["clips"]:
        clip_path = os.path.join(pack_dir, clip["file"])
        assert os.path.exists(clip_path), f"Audio clip file {clip['file']} does not exist on disk"
        with open(clip_path, "rb") as f:
            header = f.read(12)
            assert header[:4] == b"RIFF", f"Invalid WAV header in {clip['file']}"
            assert header[8:12] == b"WAVE", f"Invalid WAVE format in {clip['file']}"


# ============================================================================
# 4. Strict Privacy & Gitignore Security Tests (SPEC §14.1, §16)
# ============================================================================

def test_reference_audio_gitignored():
    """Verify that voice/reference/ and any audio files inside are gitignored."""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    test_paths = [
        "voice/reference/sample.wav",
        "voice/reference/recording.mp3",
        "voice/reference/preprocessed_reference.wav",
        "voice/pack/greeting_01.wav",
    ]

    for rel_path in test_paths:
        res = subprocess.run(
            ["git", "check-ignore", rel_path],
            cwd=project_root,
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"Path '{rel_path}' is NOT gitignored! Security violation."
        assert rel_path in res.stdout


@pytest.mark.asyncio
async def test_reference_voice_never_leaked_in_api_responses():
    """
    Verify that public and admin API responses never include the private reference audio path
    or file system reference audio paths.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Check readiness probe
        resp_ready = await client.get("/health/ready")
        assert resp_ready.status_code == 200
        text_ready = resp_ready.text
        assert "voice/reference" not in text_ready
        assert "preprocessed_reference" not in text_ready

        # Check liveness probe
        resp_live = await client.get("/health/live")
        assert resp_live.status_code == 200
        assert "voice/reference" not in resp_live.text
