"""Pedidos de voz para o Bloco de Notas, o único programa que o Koda pode abrir."""

import ctypes
import re
import subprocess
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


NOTES_DIRECTORY = Path.home() / "Documents" / "Notas do Koda"
WINDOW_TIMEOUT_SECONDS = 5.0
COMPOSE_INSTRUCTION = (
    "Desta vez sua resposta não será falada: será gravada em um arquivo de texto. Ignore os limites de tamanho e a "
    "proibição de listas. Escreva somente o texto pedido, completo, em texto puro, sem Markdown, sem comentários, "
    "sem dizer que escreveu e sem mencionar o Bloco de Notas."
)

_POLITE_WORDS = r"koda|por favor|voce|pode|poderia|consegue|eu|me|quero|queria|que|ai|ei|agora"
_POLITE = rf"(?:(?:{_POLITE_WORDS})\W+)*"
_NOTEPAD = (
    r"(?:(?:o|um|meu|no|num|em um)\s+)?(?:(?:[bg]loc[oa]|blogo|bloquinho)\s+de\s+(?:notas?|anotac(?:ao|oes))|notepad)\b"
    r"(?:\s+(?:do|no)\s+(?:meu\s+)?(?:pc|computador)\b)?"
)
# O Whisper já ouviu "me escreve um poema" como "me inscreve no poema" e "bloco" como "gloco".
_WRITE = r"(?:(?:e|in)screv(?:a|e|er)|anot(?:a|e|ar)|digit(?:a|e|ar)|coloc(?:a|ar)|coloque|bot(?:a|e|ar))\b"
_FILLERS = r"(?:\W+(?:ai|la|nele|(?:pra|para)\s+mim|assim|o\s+seguinte)\b)*"
_CONTENT = r"\W+(?:que\s+)?(?P<content>\w.*?)"
_REQUEST_PATTERNS = tuple(re.compile(rf"^\W*{_POLITE}{pattern}\W*$", re.DOTALL) for pattern in (
    rf"abr(?:a|e|ir)(?:\s+ai)?\W+{_NOTEPAD}"
    rf"(?:\W+(?:(?:e|depois|pra|para|{_POLITE_WORDS})\W+)*{_WRITE}{_FILLERS}(?:{_CONTENT})?)?",
    rf"{_WRITE}{_FILLERS}\W+{_NOTEPAD}{_FILLERS}(?:{_CONTENT})?",
    rf"{_WRITE}{_FILLERS}{_CONTENT}\W+{_NOTEPAD}",
))
# shortcut: só estes gêneros vão ao modelo, o resto é ditado literal; ampliar quando um pedido real escapar.
_COMPOSE_KINDS = (
    r"(?:poema|poesia|texto|textinho|lista|listinha|receita|carta|cartinha|email|e-mail|mensagem|historia|historinha|"
    r"piada|resumo|roteiro|bilhete|plano|frase|redacao|musica|convite|cronograma|explicacao)s?"
)
_COMPOSE_PATTERN = re.compile(
    rf"^(?:(?:um|uma|uns|umas)\s+(?:\w+\s+)?{_COMPOSE_KINDS}\b|(?:n[oa]|em\s+uma?)\s+{_COMPOSE_KINDS}$)"
)


@dataclass(frozen=True)
class NotepadRequest:
    """content vazio só abre o programa; compose pede que o modelo crie o texto."""

    content: str = ""
    compose: bool = False


def _fold(text: str) -> str:
    """Tira acentos sem mudar o tamanho, para recortar o texto original pela mesma posição."""
    return "".join(unicodedata.normalize("NFD", character)[0].lower()[0] for character in text)


def parse_notepad_request(text: str) -> NotepadRequest | None:
    text = unicodedata.normalize("NFC", text)
    folded = _fold(text)
    for pattern in _REQUEST_PATTERNS:
        match = pattern.match(folded)
        if match is None:
            continue
        start, end = match.span("content") if "content" in pattern.groupindex else (-1, -1)
        if start < 0:
            return NotepadRequest()
        content = text[start:end]
        return NotepadRequest(content[0].upper() + content[1:], bool(_COMPOSE_PATTERN.match(folded[start:end])))
    return None


def open_notepad(content: str = "", directory: Path | None = None) -> bool:
    """Abre o programa, com o texto já salvo se houver; True só se a janela apareceu.

    O texto vai em arquivo, nunca em teclas ou argumentos, então nada do que foi dito vira comando.
    """
    if not content:
        subprocess.Popen(["notepad.exe"])
        return _wait_for_window(("bloco de notas", "notepad"))
    directory = directory or NOTES_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{datetime.now():nota %Y-%m-%d %Hh%Mm%S}.txt"
    with path.open("x", encoding="utf-8") as note:
        note.write(content + "\n")
    subprocess.Popen(["notepad.exe", str(path)])
    return _wait_for_window((path.stem,))


def _wait_for_window(title_parts: tuple[str, ...]) -> bool:
    deadline = time.monotonic() + WINDOW_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if any(part in title.casefold() for title in _window_titles() for part in title_parts):
            return True
        time.sleep(0.1)
    return False


def _window_titles() -> list[str]:
    titles: list[str] = []
    user32 = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def collect(window: int, _: int) -> bool:
        if user32.IsWindowVisible(ctypes.c_void_p(window)):
            buffer = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(ctypes.c_void_p(window), buffer, 512)
            titles.append(buffer.value)
        return True

    user32.EnumWindows(collect, None)
    return titles
