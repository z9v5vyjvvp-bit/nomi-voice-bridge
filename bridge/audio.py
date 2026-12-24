"""
Microphone recording with simple silence detection
"""

from __future__ import annotations
import sounddevice as sd
import numpy as np
from typing import Optional, Callable
import time
import queue
import threading


class AudioRecorder:
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_duration: float = 0.5,
        silence_threshold: float = 0.01,
        silence_duration: float = 1.2,
        max_record_seconds: float = 30.0,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_samples = int(sample_rate * chunk_duration)
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.max_record_seconds = max_record_seconds

    def record_until_silence(self, on_partial: Optional[Callable[[np.ndarray], None]] = None) -> np.ndarray:
        """
        Record from default microphone until silence is detected
        or max duration is reached. Returns float32 mono audio.
        """
        print("[Audio] Listening... (speak now)")
        frames = []
        silent_chunks = 0
        required_silent = int(self.silence_duration / (self.chunk_samples / self.sample_rate))
        max_chunks = int(self.max_record_seconds / (self.chunk_samples / self.sample_rate))
        started = False

        def callback(indata, frames_count, time_info, status):
            nonlocal silent_chunks, started
            if status:
                print(f"[Audio] Status: {status}")

            audio_chunk = indata.copy().flatten()
            volume = np.sqrt(np.mean(audio_chunk**2))

            if volume > self.silence_threshold:
                started = True
                silent_chunks = 0
            elif started:
                silent_chunks += 1

            if started:
                frames.append(audio_chunk)
                if on_partial:
                    on_partial(audio_chunk)

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
            blocksize=self.chunk_samples,
            callback=callback,
        ):
            while True:
                time.sleep(0.05)
                if started and silent_chunks >= required_silent:
                    break
                if len(frames) >= max_chunks:
                    print("[Audio] Max recording length reached")
                    break

        if not frames:
            return np.array([], dtype=np.float32)

        audio = np.concatenate(frames)
        print(f"[Audio] Recorded {len(audio)/self.sample_rate:.1f}s")
        return audio

    def list_devices(self):
        print(sd.query_devices())
