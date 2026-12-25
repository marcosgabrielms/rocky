"""Um unico modelo lazy e PCM16 sem estouro; sem Kokoro real."""

import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from services.tts.kokoro import KokoroTTS


class KokoroTest(unittest.TestCase):
    def test_loads_once_and_writes_clipped_pcm16(self) -> None:
        with TemporaryDirectory() as directory, patch("services.tts.kokoro.Kokoro") as kokoro_class:
            kokoro_class.return_value.create.return_value = (np.array([0.0, 1.5, -1.5], np.float32), 24000)
            client = KokoroTTS(Path("modelo.onnx"), Path("vozes.npz"), "pm_santa")
            kokoro_class.assert_not_called()
            paths = [Path(directory) / f"{index}.wav" for index in range(4)]
            with ThreadPoolExecutor(max_workers=2) as executor:
                list(executor.map(lambda path: client.synthesize_to_wav("Resposta.", path), paths))
            with wave.open(str(paths[0]), "rb") as wav_file:
                self.assertEqual(wav_file.getparams()[:4], (1, 2, 24000, 3))
                pcm = np.frombuffer(wav_file.readframes(3), "<i2")

        kokoro_class.assert_called_once()
        kokoro_class.return_value.create.assert_called_once()  # O texto repetido sai do cache.
        self.assertEqual(pcm.tolist(), [0, 32767, -32767])

    def test_app_shares_voice_between_sync_and_realtime(self) -> None:
        import app
        self.assertIs(app.response_speaker._tts_client, app.realtime_audio_service._realtime_tts._tts_client)


if __name__ == "__main__":
    unittest.main()
