"""Gera as falas gravadas no robô para antes de ele achar a API.

Rodar em server/ e gravar o firmware de novo:
    .\\.venv\\Scripts\\python.exe tools\\gerar_falas_inicio.py
"""

import sys
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))

from services.tts import KokoroTTS  # noqa: E402
from services.tts.response_speaker import SUPPORTED_SAMPLE_RATE, resample_wav  # noqa: E402

# Nomes e quantidades precisam bater com platformio.ini e src/audio/BootSpeech.h.
FALAS = {
    "procurando_1": "Estou ligando o meu cérebro, que deixei cair em algum lugar.",
    "procurando_2": "Calma. Eu já acordei, mas o meu cérebro ainda não.",
    "procurando_3": "Um momento. O meu cérebro estava aqui agora há pouco.",
    "pronto_1": "Achei meu cérebro. Estou pronto.",
    "pronto_2": "Cérebro no lugar. Estou pronto.",
    "pronto_3": "Estou pronto. E dessa vez, com cérebro.",
}

voices = SERVER / "local" / "tts" / "voices"
tts = KokoroTTS(voices / "kokoro-v1.0.onnx", voices / "kokoro-voices.npz", "pm_santa")
for name, text in FALAS.items():
    path = SERVER.parent / "assets" / "falas" / f"{name}.wav"
    tts.synthesize_to_wav(text, path)
    resample_wav(path, SUPPORTED_SAMPLE_RATE)
    print(f"{path.name}: {text}")
