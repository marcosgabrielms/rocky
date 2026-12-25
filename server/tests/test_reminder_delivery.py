"""Testes da entrega falada de lembretes pelo robô."""

from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

import app
from services.reminders import REMINDER_SPEECHES, ReminderService, build_reminder_speech


class ReminderDeliveryTest(TestCase):
    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.service = ReminderService(Path(directory.name) / "reminders.sqlite3")
        self.addCleanup(self.service.close)
        self.audio = Mock()
        self.audio.queue_direct_response.return_value = 0
        for name, value in (
            ("runtime", SimpleNamespace(reminder_service=self.service)),
            ("realtime_audio_service", self.audio),
            ("offered_reminders", {}),
        ):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(app.app)  # Sem lifespan: o scheduler não participa.
        self.now = time.time()

    def _next(self) -> dict[str, object]:
        return self.client.get("/reminders/next").json()

    def _acknowledge(self) -> None:
        self.assertEqual(self.client.post("/realtime/audio/0/0/consumed").status_code, 200)

    def test_due_reminder_is_delivered_only_after_the_robot_confirms(self) -> None:
        self.service.create("local-user", "beber água", self.now - 1)

        self.assertEqual(self._next(), {"available": True, "interaction_id": 0})
        self.assertIn("beber água", self.audio.queue_direct_response.call_args.args[0]["text"])
        self.assertTrue(self._next()["available"])

        self._acknowledge()
        self.assertEqual(self._next(), {"available": False})
        self.assertEqual(len(self.service.find_delivered_for_snooze("local-user")), 1)

    def test_speech_is_prepared_once_before_the_time_and_offered_on_time(self) -> None:
        self.service.create("local-user", "beber água", self.now + 5)

        self.assertEqual(self._next(), {"available": False})
        with patch.object(app.time, "time", return_value=self.now + 5):
            self.assertEqual(self._next(), {"available": True, "interaction_id": 0})

        self.audio.queue_direct_response.assert_called_once()

    def test_expired_audio_is_generated_again(self) -> None:
        self.service.create("local-user", "beber água", self.now - 1)
        self._next()
        self.audio.audio_queue.has_interaction.return_value = False
        self.audio.queue_direct_response.return_value = 1

        self.assertEqual(self._next(), {"available": True, "interaction_id": 1})

    def test_future_reminder_or_failed_speech_offers_nothing(self) -> None:
        self.service.create("local-user", "depois", self.now + 600)
        self.assertEqual(self._next(), {"available": False})

        self.service.create("local-user", "agora", self.now - 1)
        self.audio.queue_direct_response.return_value = None
        self.assertEqual(self._next(), {"available": False})
        self.assertEqual(len(self.service.get_due(self.now)), 1)

    def test_snooze_after_the_offer_is_not_overwritten_by_the_confirmation(self) -> None:
        reminder = self.service.create("local-user", "beber água", self.now - 1)
        self._next()
        self.service.snooze("local-user", reminder.id, 600.0)

        self._acknowledge()

        self.assertEqual(len(self.service.list_pending("local-user")), 1)

    def test_speech_starts_playful_and_admits_delay(self) -> None:
        reminder = self.service.create("local-user", "beber água", 1000.0)

        self.assertIn(
            build_reminder_speech(reminder, now=1000.0),
            [speech.format(text="beber água") for speech in REMINDER_SPEECHES],
        )
        self.assertTrue(build_reminder_speech(reminder, now=2000.0).startswith("Lembrete atrasado: beber água."))
