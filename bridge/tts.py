"""
Text-to-Speech using Microsoft Edge TTS (free, high quality)
"""

from __future__ import annotations
import asyncio
import edge_tts
import tempfile
import os
from typing import Optional
from pydub import AudioSegment
from pydub.playback import play
import io


class TextToSpeech:
    def __init__(
        self,
        voice: str = "en-US-AriaNeural",
        rate: str = "+0%",
        volume: str = "+0%",
    ):
        self.voice = voice
        self.rate = rate
        self.volume = volume

    async def synthesize(self, text: str) -> bytes:
        """Return raw audio bytes (mp3)."""
        communicate = edge_tts.Communicate(
            text,
            voice=self.voice,
            rate=self.rate,
            volume=self.volume,
        )
        audio_data = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        return audio_data

    def speak(self, text: str) -> None:
        """Synthesize and play the text immediately."""
        if not text.strip():
            return

        audio_bytes = asyncio.run(self.synthesize(text))

        # Play with pydub
        audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format="mp3")
        play(audio)

    async def speak_async(self, text: str) -> None:
        audio_bytes = await self.synthesize(text)
        audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format="mp3")
        # pydub play is blocking; for true async you'd use a different player
        play(audio)

    def save(self, text: str, path: str) -> None:
        audio_bytes = asyncio.run(self.synthesize(text))
        with open(path, "wb") as f:
            f.write(audio_bytes)
