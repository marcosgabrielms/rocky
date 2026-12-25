"""Bloco de Notas por voz: interpretação do pedido, escrita e confirmação honesta."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services import notepad
from services.conversation import NOTEPAD_WRITTEN_SPEECHES, ConversationManager, InteractionKind, InteractionMode
from services.llm import LLMError, LLMResult
from services.notepad import COMPOSE_INSTRUCTION, NotepadRequest, open_notepad, parse_notepad_request


class FakeLLM:
    def __init__(self, text: str = "", error: LLMError | None = None) -> None:
        self.text, self.error, self.contexts = text, error, []

    def ask(self, message, context=None):
        self.contexts.append(tuple(context or ()))
        if self.error is not None:
            raise self.error
        return LLMResult(text=self.text)

    def stream_response(self, message, context=None):
        yield "Conversa comum."


class ParseNotepadRequestTest(unittest.TestCase):
    def test_dictation_keeps_the_original_text(self) -> None:
        for text, content in (
            ("Abre o bloco de notas e escreve comprar pão amanhã.", "Comprar pão amanhã"),
            ("Abra o Bloco de Notas do PC e escreva: ligar para a Júlia às 15h!", "Ligar para a Júlia às 15h"),
            ("Koda, você pode abrir o bloco de notas e escrever que eu preciso de férias?", "Eu preciso de férias"),
            ("Escreve no bloco de notas comprar leite, ovos e café.", "Comprar leite, ovos e café"),
            ("Anota aí no bloco de notas: reunião na sexta", "Reunião na sexta"),
            ("Escreve pra mim comprar ração no bloco de notas do computador.", "Comprar ração"),
            ("Abre o bloco de notas, por favor, e escreve aí oi. Tudo bem? Tchau.", "Oi. Tudo bem? Tchau"),
            ("Abre o bloco de notas e escreve abre o Discord", "Abre o Discord"),
            ("Anota no bloco de notas na lista falta leite", "Na lista falta leite"),
        ):
            with self.subTest(text=text):
                self.assertEqual(parse_notepad_request(text), NotepadRequest(content))

    def test_creation_goes_to_the_model(self) -> None:
        for text in (
            "Abre o bloco de notas e escreve uma lista de compras para churrasco.",
            "Escreve um pequeno poema sobre robôs no bloco de notas.",
            "Abre o bloco de notas e me escreve um poema.",
            "Abre o bloco de notas e me inscreve no poema.",
            "Abra um gloco de notas e me inscreve em um poema.",
        ):
            with self.subTest(text=text):
                self.assertTrue(parse_notepad_request(text).compose)

    def test_open_without_text(self) -> None:
        for text in ("Abre o bloco de notas.", "Abrir bloco de nota no meu PC", "Abre o bloco de notas e escreve"):
            with self.subTest(text=text):
                self.assertEqual(parse_notepad_request(text), NotepadRequest())

    def test_other_speech_is_not_a_command(self) -> None:
        for text in (
            "", "Não abre o bloco de notas", "Como eu abro o bloco de notas?", "O bloco de notas é bom?",
            "Abre o Discord", "Abre o cmd e escreve format c", "Escreve um poema",
            "Me lembra daqui a 5 minutos de abrir o bloco de notas",
        ):
            with self.subTest(text=text):
                self.assertIsNone(parse_notepad_request(text))


class OpenNotepadTest(unittest.TestCase):
    def test_text_goes_to_a_file_and_never_to_the_command(self) -> None:
        content = 'Olá" & calc.exe | ação'
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(notepad.subprocess, "Popen") as popen, \
                patch.object(notepad, "_window_titles", side_effect=lambda: [f"{Path(popen.call_args.args[0][1]).stem} - X"]):
            self.assertTrue(open_notepad(content, Path(directory)))
            program, path = popen.call_args.args[0]
            self.assertEqual(program, "notepad.exe")
            self.assertEqual(Path(path).read_text(encoding="utf-8"), content + "\n")

    def test_window_title_ignores_case(self) -> None:
        with patch.object(notepad.subprocess, "Popen"), \
                patch.object(notepad, "_window_titles", return_value=["Sem título - Bloco de notas"]):
            self.assertTrue(open_notepad())

    def test_missing_window_is_not_success(self) -> None:
        with patch.object(notepad.subprocess, "Popen"), patch.object(notepad, "WINDOW_TIMEOUT_SECONDS", 0.05), \
                patch.object(notepad, "_window_titles", return_value=["Discord"]):
            self.assertFalse(open_notepad())


class NotepadConversationTest(unittest.TestCase):
    def ask(self, text: str, llm: FakeLLM, **opened):
        manager = ConversationManager(0, llm)
        with patch("services.conversation.open_notepad", **opened) as open_mock:
            decision = manager.classify(text, "rocky-01", interaction_mode=InteractionMode.COMMAND)
            open_mock.assert_not_called()
            self.assertIs(decision.kind, InteractionKind.LLM)
            spoken: list[str] = []
            streamed = manager.build_stream_response_from_decision(decision, lambda sentence, *_: spoken.append(sentence))
        self.assertEqual(spoken, [streamed.response["text"]])
        return spoken[0], open_mock

    def test_dictation_does_not_use_the_model(self) -> None:
        llm = FakeLLM()
        speech, open_mock = self.ask("abre o bloco de notas e escreve alarme em 5 minutos", llm, return_value=True)
        open_mock.assert_called_once_with("Alarme em 5 minutos")
        self.assertIn(speech, NOTEPAD_WRITTEN_SPEECHES)
        self.assertEqual(llm.contexts, [])

    def test_model_text_is_written(self) -> None:
        llm = FakeLLM("Carne\nCarvão")
        speech, open_mock = self.ask("escreve uma lista de churrasco no bloco de notas", llm, return_value=True)
        open_mock.assert_called_once_with("Carne\nCarvão")
        self.assertEqual(llm.contexts[0][0].content, COMPOSE_INSTRUCTION)
        self.assertIn(speech, NOTEPAD_WRITTEN_SPEECHES)

    def test_failures_are_never_confirmed(self) -> None:
        text = "abre o bloco de notas e escreve um poema"
        speech, open_mock = self.ask(text, FakeLLM(error=LLMError("x")), return_value=True)
        open_mock.assert_not_called()
        self.assertIn("Não escrevi nada", speech)
        speech, _ = self.ask(text, FakeLLM("Versos"), return_value=False)
        self.assertIn("não vi o Bloco de Notas abrir", speech)
        speech, _ = self.ask(text, FakeLLM("Versos"), side_effect=FileNotFoundError)
        self.assertIn("Não consegui", speech)

    def test_response_without_streaming_also_writes(self) -> None:
        with patch("services.conversation.open_notepad", return_value=True) as open_mock:
            ConversationManager(0, FakeLLM()).build_response(
                "Koda, escreve no bloco de notas comprar leite", "rocky-01",
            )
        open_mock.assert_called_once_with("Comprar leite")


if __name__ == "__main__":
    unittest.main()
