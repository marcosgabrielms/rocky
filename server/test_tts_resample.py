"""Testes determinísticos da conversão do WAV do Piper para 32 kHz."""

import struct
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from services.tts.response_speaker import SUPPORTED_SAMPLE_RATE, resample_wav


SOURCE_SAMPLE_RATE = 22050
SOURCE_FRAME_COUNT = SOURCE_SAMPLE_RATE


class TtsResampleTest(TestCase):
    def test_resample_preserves_duration_and_pcm_format(self) -> None:
        with TemporaryDirectory() as directory:
            wav_path = Path(directory) / "source.wav"
            source_samples = (index % 2000 - 1000 for index in range(SOURCE_FRAME_COUNT))
            with wave.open(str(wav_path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(SOURCE_SAMPLE_RATE)
                wav_file.writeframes(b"".join(struct.pack("<h", sample) for sample in source_samples))

            resample_wav(wav_path, SUPPORTED_SAMPLE_RATE)

            with wave.open(str(wav_path), "rb") as wav_file:
                output_frames = wav_file.getnframes()
                output_duration = output_frames / wav_file.getframerate()
                self.assertEqual(wav_file.getcomptype(), "NONE")
                self.assertEqual(wav_file.getnchannels(), 1)
                self.assertEqual(wav_file.getsampwidth(), 2)
                self.assertEqual(wav_file.getframerate(), SUPPORTED_SAMPLE_RATE)

        expected_frames = SOURCE_FRAME_COUNT * SUPPORTED_SAMPLE_RATE / SOURCE_SAMPLE_RATE
        self.assertLessEqual(abs(output_frames - expected_frames), 2)
        self.assertAlmostEqual(output_duration, 1.0, places=3)

    def test_resample_adds_no_noise_above_source_band(self) -> None:
        with TemporaryDirectory() as directory:
            wav_path = Path(directory) / "source.wav"
            tone = np.sin(2 * np.pi * 8000 * np.arange(24000) / 24000) * 16000
            with wave.open(str(wav_path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(24000)
                wav_file.writeframes(tone.astype("<i2").tobytes())

            resample_wav(wav_path, SUPPORTED_SAMPLE_RATE)

            with wave.open(str(wav_path), "rb") as wav_file:
                samples = np.frombuffer(wav_file.readframes(wav_file.getnframes()), "<i2")

        middle = samples[4000:-4000] * np.hanning(len(samples) - 8000)
        power = np.abs(np.fft.rfft(middle)) ** 2
        frequencies = np.fft.rfftfreq(len(middle), 1 / SUPPORTED_SAMPLE_RATE)
        self.assertLess(power[frequencies > 12500].sum() / power.sum(), 1e-5)


if __name__ == "__main__":
    import unittest

    unittest.main()
