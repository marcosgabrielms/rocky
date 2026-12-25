"""Uso diário do Gemini: contagem, virada do dia, correção pelo Google e pergunta por voz."""

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from services.conversation import ConversationManager, InteractionKind, InteractionMode
from services.llm import GeminiLLMClient, LLMError
from services.llm.gemini_usage import GeminiUsage, is_gemini_usage_request
from services.tts.response_speaker import get_spoken_text

MAIN, RESERVE = "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"


class QuotaError(Exception):
    code = 429

    def __init__(self, quota_id: str, value: str) -> None:
        super().__init__("429")
        violation = {"quotaId": quota_id, "quotaValue": value}
        self.details = {"error": {"code": 429, "details": [{"@type": "x"}, {"violations": [violation]}]}}


class GeminiUsageTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "local" / "usage.json"
        self.now = datetime(2026, 12, 25, 2, 0, tzinfo=timezone.utc)
        self.usage = self.open()

    def open(self) -> GeminiUsage:
        return GeminiUsage(self.path, (MAIN, RESERVE), now=lambda: self.now)

    def ask_model(self, error: Exception | None = None, model: str = MAIN) -> None:
        def generate(**_kwargs):
            if error is not None:
                raise error
            return iter(())

        client = SimpleNamespace(models=SimpleNamespace(generate_content_stream=generate))
        list(GeminiLLMClient("key", model, lambda **_kwargs: client, usage=self.usage).stream_response("oi"))

    def test_counts_and_survives_a_restart(self) -> None:
        self.assertIn("cerca de 0% hoje", self.usage.speech())
        self.ask_model()
        self.assertIn("cerca de 1% hoje, 1 de 500", self.usage.speech())
        for _ in range(59):
            self.usage.record_request(MAIN)
        self.assertEqual(self.open().speech(), "cerca de 12% hoje, 60 de 500 pedidos. Zera às 5 horas.")

    def test_failed_request_counts_but_minute_limit_does_not(self) -> None:
        with self.assertRaises(LLMError):
            self.ask_model(RuntimeError("503"))
        with self.assertRaises(LLMError):
            self.ask_model(QuotaError("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "15"))
        self.assertIn("1 de 500", self.usage.speech())

    def test_daily_limit_from_google_corrects_the_count_and_is_remembered(self) -> None:
        with self.assertRaises(LLMError):
            self.ask_model(QuotaError("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "200"))
        self.ask_model(model=RESERVE)
        self.assertIn("acabou", self.usage.speech())
        self.assertIn("reserva, com cerca de 1%", self.usage.speech())
        self.now = datetime(2026, 12, 25, 8, 0, tzinfo=timezone.utc)  # Meia-noite no Pacífico.
        self.assertIn("0 de 200", self.open().speech())

    def test_damaged_file_starts_over(self) -> None:
        self.path.parent.mkdir()
        self.path.write_text('{"day": 3, "counts": []}', encoding="utf-8")
        self.assertIn("0 de 500", self.open().speech())

    def test_voice_question_is_spoken_without_the_model(self) -> None:
        manager = ConversationManager(0, object(), gemini_usage=self.usage)
        text = "Quanto já usei do Gemini hoje?"
        decision = manager.classify(text, "rocky-01", interaction_mode=InteractionMode.COMMAND)
        self.assertIs(decision.kind, InteractionKind.DETERMINISTIC)
        self.assertIn("Uso do Gemini: cerca de 0% hoje", get_spoken_text(decision.direct_response, text))


class UsageQuestionTest(unittest.TestCase):
    def test_questions(self) -> None:
        for text in (
            "Quanto já usei do Gemini?", "quanto você já gastou do Gemini hoje", "Quanto falta do limite do Gemini?",
            "Qual a porcentagem de uso da API do Gemini?", "Qual é o uso do Gemini?", "Como está o consumo da API?",
            "quanto eu usei do genie", "quanto eu já usei do GME.", "Quanto eu já usei do GMN?", "Quanto já usei do já mini hoje?",
            "Me diz a porcentagem do Gemini", "Quantos pedidos usamos da API hoje?", "Como tá o limite do Gemini?",
        ):
            with self.subTest(text=text):
                self.assertTrue(is_gemini_usage_request(text))

    def test_other_speech(self) -> None:
        for text in (
            "", "O que é o Gemini?", "Quanto custa a API do Gemini?", "Como uso a API do Google Maps?",
            "Qual o limite de velocidade?", "Quem criou o Gemini?", "Quanto falta para o Natal?",
            "Quanto já usei do gás?", "Quanto eu gastei de gasolina?", "Quanto já usei do Google?", "Quanto usei da internet?",
            "Quanto falta para os gêmeos nascerem?", "Quanto gastei do general?",
        ):
            with self.subTest(text=text):
                self.assertFalse(is_gemini_usage_request(text))


if __name__ == "__main__":
    unittest.main()
