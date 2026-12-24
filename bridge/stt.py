"""
Speech-to-Text using OpenAI Whisper (local)
"""

from __future__ import annotations
import numpy as np
from typing import Optional
import whisper
import torch


class SpeechToText:
    def __init__(
        self,
        model_name: str = "base",
        language: Optional[str] = "en",
        device: str = "cpu",
    ):
        self.language = language
        self.device = device if torch.cuda.is_available() and device == "cuda" else "cpu"
        print(f"[STT] Loading Whisper model '{model_name}' on {self.device}...")
        self.model = whisper.load_model(model_name, device=self.device)
        print("[STT] Ready.")

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """
        audio: float32 numpy array, mono, -1.0 to 1.0
        """
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Whisper expects 16 kHz
        if sample_rate != 16000:
            # simple resampling would go here; for now assume 16k
            pass

        result = self.model.transcribe(
            audio,
            language=self.language,
            fp16=(self.device == "cuda"),
            verbose=False,
        )
        text = result.get("text", "").strip()
        return text
