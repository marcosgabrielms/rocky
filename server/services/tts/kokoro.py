"""Adaptador local do Kokoro TTS."""

import wave
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from kokoro_onnx import Kokoro


class KokoroTTS:
    def __init__(self, model_path: Path, voices_path: Path, voice: str) -> None:
        self._model_path = model_path
        self._voices_path = voices_path
        self._voice = voice
        self._kokoro: Kokoro | None = None
        self._lock = Lock()

    def synthesize_to_wav(self, text: str, output_path: Path) -> None:
        if not text.strip():
            raise ValueError("O texto para síntese não pode estar vazio.")

        with self._lock:
            samples, sample_rate = self._create(text)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())

    @lru_cache(maxsize=32)  # Falas fixas, como a resposta a "Koda", saem sem esperar a síntese.
    def _create(self, text: str) -> tuple[np.ndarray, int]:
        if self._kokoro is None:
            self._kokoro = Kokoro(str(self._model_path), str(self._voices_path))
        return self._kokoro.create(text, voice=self._voice, lang="pt-br")
