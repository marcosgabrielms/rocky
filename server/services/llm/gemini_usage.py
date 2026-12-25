"""Estimativa local do uso diário do Gemini: a API não informa quanto da cota já foi gasto."""

import json
import re
from collections.abc import Callable, Sequence
from datetime import datetime, time, timedelta
from pathlib import Path
from threading import Lock
from typing import Any
from zoneinfo import ZoneInfo

from services.commands import normalize_device_state_text
from services.runtime_log import technical


# A cota diária do Google zera à meia-noite do Pacífico.
QUOTA_TIMEZONE = ZoneInfo("America/Los_Angeles")
SPEECH_TIMEZONE = ZoneInfo("America/Sao_Paulo")
# Pedidos por dia no plano gratuito, conferidos em 24/12/2026 (o 3.5 no AI Studio do projeto).
# Se o Google mudar, a resposta de cota esgotada traz o valor novo e ele passa a valer.
DAILY_LIMITS = {"gemini-3.5-flash-lite": 500, "gemini-3.1-flash-lite": 500, "gemma-4-31b-it": 14_400}

_GEMINI = r"\b(?:gemini|gemine|geminis|jemini|api)\b"
# O Whisper já ouviu "Gemini" como "genie", "GME" e "GMN"; nomes parecidos só valem nesta frase inteira.
_MISHEARD_GEMINI = r"(?:[gj][ei]?[mn][aeimnoy]*s?|[gj][aei]?\s+mini)"
_USAGE_PATTERNS = tuple(re.compile(pattern) for pattern in (
    rf"\bquant[oa]s?\b.*\b(?:us(?:ei|ou|amos|ado|o)|gast(?:ei|ou|amos|o)|consumi(?:u|mos|do)?|consumo|falta|sobr(?:a|ou)|resta)\b"
    rf".*{_GEMINI}",
    rf"^(?:koda\s+)?quanto\s+(?:(?:que|eu|voce|a\s+gente|ja|hoje)\s+)*(?:us|gast)(?:ei|ou|amos)\s+(?:hoje\s+)?"
    rf"d[aeo]\s+{_MISHEARD_GEMINI}(?:\s+(?:hoje|ja|ate\s+agora))*$",
    rf"\b(?:porcentagem|percentual)\b.*{_GEMINI}",
    rf"\b(?:qual|como|quanto)\s+(?:e|esta|ta|anda|vai)?\s*(?:o|a)?\s*(?:meu|minha|seu|sua)?\s*"
    rf"(?:uso|consumo|gasto|limite|cota)\s+(?:d[aeo]\s+)*{_GEMINI}",
))


def is_gemini_usage_request(text: str) -> bool:
    normalized = normalize_device_state_text(text)
    return any(pattern.search(normalized) for pattern in _USAGE_PATTERNS)


class GeminiUsage:
    """Conta os pedidos deste servidor, por modelo; não enxerga outros usos do mesmo projeto Google."""

    def __init__(
        self, path: str | Path, models: Sequence[str], now: Callable[[], datetime] | None = None,
    ) -> None:
        self._path = Path(path)
        self._models = tuple(models)
        self._now = now or (lambda: datetime.now(QUOTA_TIMEZONE))
        self._lock = Lock()
        self._day = ""
        self._counts: dict[str, int] = {}
        self._limits = dict(DAILY_LIMITS)
        self._load()

    def record_request(self, model: str) -> None:
        with self._lock:
            self._roll_day()
            self._counts[model] = self._counts.get(model, 0) + 1
            self._save()

    def record_quota_error(self, model: str, details: Any) -> None:
        """O 429 não gasta cota; quando é o limite do dia, corrige a contagem e o limite."""
        daily_limit = _exhausted_daily_limit(details)
        with self._lock:
            self._roll_day()
            if daily_limit is None:
                self._counts[model] = max(0, self._counts.get(model, 0) - 1)
            else:
                self._limits[model] = self._counts[model] = daily_limit
            self._save()

    def speech(self) -> str:
        with self._lock:
            self._roll_day()
            primary, *reserves = self._models
            used, limit = self._counts.get(primary, 0), self._limits.get(primary)
            reserve = next((model for model in reserves if self._counts.get(model)), None)
            reserve_used = self._counts.get(reserve, 0)
            reserve_limit = self._limits.get(reserve)
            reset = self._reset_time()
        if limit is None:
            return f"contei {used} pedidos hoje, mas não sei o limite deste modelo."
        if used < limit:
            return f"cerca de {_percent(used, limit)}% hoje, {used} de {limit} pedidos. Zera às {reset}."
        text = f"a cota principal de hoje acabou. Volta às {reset}."
        if reserve_limit:
            text += f" Estou no modelo reserva, com cerca de {_percent(reserve_used, reserve_limit)}% usado."
        return text

    def _reset_time(self) -> str:
        now = self._now().astimezone(QUOTA_TIMEZONE)
        midnight = datetime.combine(now.date() + timedelta(days=1), time(), QUOTA_TIMEZONE)
        return f"{midnight.astimezone(SPEECH_TIMEZONE).hour} horas"

    def _roll_day(self) -> None:
        today = self._now().astimezone(QUOTA_TIMEZONE).date().isoformat()
        if today != self._day:
            self._day, self._counts = today, {}

    def _load(self) -> None:
        try:
            saved = json.loads(self._path.read_text(encoding="utf-8"))
            day = str(saved["day"])
            counts = {str(model): int(count) for model, count in saved["counts"].items()}
            limits = {str(model): int(limit) for model, limit in saved["limits"].items()}
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            technical(f"[USAGE] load error={type(error).__name__}")
            return
        self._day, self._counts = day, counts
        self._limits.update(limits)

    def _save(self) -> None:
        """Falha ao gravar a contagem nunca pode impedir o Koda de responder."""
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            learned = {model: limit for model, limit in self._limits.items() if DAILY_LIMITS.get(model) != limit}
            temporary = self._path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps({"day": self._day, "counts": self._counts, "limits": learned}), encoding="utf-8",
            )
            temporary.replace(self._path)
        except OSError as error:
            technical(f"[USAGE] save error={type(error).__name__}")


def _percent(used: int, limit: int) -> int:
    """Nunca diz 0% depois do primeiro pedido nem 100% antes do último."""
    return min(99 if used < limit else 100, max(1 if used else 0, round(100 * used / limit)))


def _exhausted_daily_limit(details: Any) -> int | None:
    error = details.get("error", details) if isinstance(details, dict) else {}
    items = error.get("details") if isinstance(error, dict) else None
    for item in items if isinstance(items, list) else ():
        for violation in (item.get("violations") or ()) if isinstance(item, dict) else ():
            if "RequestsPerDay" in str(violation.get("quotaId", "")):
                value = str(violation.get("quotaValue", ""))
                return int(value) if value.isdecimal() and int(value) > 0 else None
    return None
