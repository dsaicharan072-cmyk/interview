import struct
from typing import AsyncGenerator
from app.services.tts.interface import TTSAudioChunk, TTSProvider


def generate_mock_wav(duration_s: float = 0.5, sample_rate: int = 16000) -> bytes:
    """Generate minimal valid 16-bit mono PCM WAV audio bytes for testing and mock mode."""
    num_samples = int(duration_s * sample_rate)
    data_size = num_samples * 2  # 16-bit = 2 bytes per sample

    header = bytearray()
    header.extend(b"RIFF")
    header.extend(struct.pack("<I", 36 + data_size))
    header.extend(b"WAVE")
    header.extend(b"fmt ")
    header.extend(struct.pack("<I", 16))          # Subchunk1Size
    header.extend(struct.pack("<H", 1))           # AudioFormat (PCM)
    header.extend(struct.pack("<H", 1))           # NumChannels (Mono)
    header.extend(struct.pack("<I", sample_rate)) # SampleRate
    header.extend(struct.pack("<I", sample_rate * 2))  # ByteRate
    header.extend(struct.pack("<H", 2))           # BlockAlign
    header.extend(struct.pack("<H", 16))          # BitsPerSample
    header.extend(b"data")
    header.extend(struct.pack("<I", data_size))

    # Silence PCM payload
    pcm_data = b"\x00" * data_size
    return bytes(header + pcm_data)


class MockTTSProvider(TTSProvider):
    """
    Mock TTS Provider generating valid audio chunks for offline dev, CI, and MOCK_PROVIDERS=true.
    """

    name = "mock"

    async def synthesize_sentence(
        self,
        sentence: str,
        voice_id: str = "aria_fixed",
        language: str = "en",
    ) -> bytes:
        return generate_mock_wav(duration_s=0.8)

    async def stream_sentences(
        self,
        text: str,
        voice_id: str = "aria_fixed",
    ) -> AsyncGenerator[TTSAudioChunk, None]:
        from app.services.tts.voice_pack import voice_pack_manager

        sentences = voice_pack_manager.split_into_tts_sentences(text)
        for idx, sentence in enumerate(sentences):
            audio = await self.synthesize_sentence(sentence, voice_id)
            is_last = idx == len(sentences) - 1
            yield TTSAudioChunk(
                sentence_id=idx + 1,
                text=sentence,
                audio_bytes=audio,
                mime_type="audio/wav",
                duration_s=0.8,
                is_last=is_last,
            )
