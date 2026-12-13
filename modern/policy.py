"""Regras da única sessão do Focus Player (sem modos alternativos)."""
from dataclasses import dataclass
from time import monotonic

from .i18n import default_exit_phrase

EXIT_PHRASE = default_exit_phrase("pt-BR")
MIN_EXIT_PHRASE_LENGTH = 40
MAX_EXIT_PHRASE_LENGTH = 500


def normalize_exit_phrase(text: str) -> str:
    return " ".join(text.split())


def valid_exit_phrase(text: str) -> bool:
    return MIN_EXIT_PHRASE_LENGTH <= len(text) <= MAX_EXIT_PHRASE_LENGTH


@dataclass
class FocusSession:
    goal_minutes: int = 25
    exit_phrase: str = EXIT_PHRASE
    watched_seconds: float = 0.0
    max_seen_ms: int = 0
    interruptions: int = 0
    completed: bool = False
    _last_sample: float | None = None

    def __post_init__(self):
        if not 0 <= self.goal_minutes <= 240:
            raise ValueError("Duration outside 0–240 minutes")
        if not valid_exit_phrase(self.exit_phrase) or normalize_exit_phrase(self.exit_phrase) != self.exit_phrase:
            raise ValueError("Invalid exit phrase")

    @property
    def reached_goal(self) -> bool:
        return bool(self.goal_minutes) and self.watched_seconds >= self.goal_minutes * 60

    def record(self, pos_ms: int, is_playing: bool, now: float | None = None) -> None:
        now = monotonic() if now is None else now
        if self._last_sample is not None and is_playing:
            # Cap background delays to avoid crediting long sleep / app suspension.
            self.watched_seconds += min(max(now - self._last_sample, 0.0), 2.0)
        self._last_sample = now
        if is_playing and pos_ms > self.max_seen_ms:
            self.max_seen_ms = pos_ms

    def permitted_seek(self, destination_ms: int) -> int:
        """Review previously watched content, never jump into unwatched video."""
        return min(max(0, destination_ms), self.max_seen_ms)

    def mark_completed(self) -> None:
        self.completed = True

    def early_exit(self, text: str) -> bool:
        if self.completed:
            return True
        if text != self.exit_phrase:
            return False
        self.interruptions += 1
        return True
