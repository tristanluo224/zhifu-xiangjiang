"""Cantonese TTS wrapper with a lazy, optional edge-tts dependency.

Only the short, already-desensitized ``voice_text`` should be passed here.
The UI catches failures and keeps the text reminder visible.
"""
from __future__ import annotations

import asyncio

DEFAULT_VOICE = "zh-HK-HiuMaanNeural"
MAX_TTS_CHARS = 300
DEFAULT_TIMEOUT_SECONDS = 30.0


class TTSUnavailable(RuntimeError):
    """Raised when audio cannot be produced for any reason."""


async def _synthesize(text: str, voice: str, rate: str) -> bytes:
    try:
        import edge_tts
    except ImportError as exc:  # optional dependency
        raise TTSUnavailable("edge-tts is not installed") from exc

    communicate = edge_tts.Communicate(text, voice, rate=rate)
    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            data = chunk.get("data")
            if data:
                chunks.append(data)
    audio = b"".join(chunks)
    if not audio:
        raise TTSUnavailable("TTS returned no audio")
    return audio


def synthesize_cantonese(
    text: str,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> bytes:
    """Synthesize one short Cantonese reminder.

    Raises ValueError for empty/oversized text and TTSUnavailable for any
    dependency, network, timeout, or empty-audio failure.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Voice text must not be empty")
    if len(text) > MAX_TTS_CHARS:
        raise ValueError("Voice text is too long")
    try:
        return asyncio.run(asyncio.wait_for(_synthesize(text, voice, rate), timeout=timeout))
    except TTSUnavailable:
        raise
    except Exception as exc:  # network, service, timeout, malformed response
        raise TTSUnavailable("TTS request failed") from exc
