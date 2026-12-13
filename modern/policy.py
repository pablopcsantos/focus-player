"""Regras puras da sessão: independentes de PySide6 e VLC."""
from dataclasses import dataclass
from time import monotonic


EXIT_PHRASE = (
    "Eu escolho encerrar este vídeo antes do fim e reconheço que estou "
    "interrompendo conscientemente meu compromisso de concentração e estudo."
)
MODES = ("Normal", "Leve", "Moderado", "Intenso")


@dataclass
class FocusSession:
    mode: str = "Intenso"
    goal_minutes: int = 25
    watched_seconds: float = 0.0
    max_seen_ms: int = 0
    interruptions: int = 0
    completed: bool = False
    _last_sample: float | None = None

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError("Modo de concentração inválido")
        if not 0 <= self.goal_minutes <= 240:
            raise ValueError("Duração fora do intervalo permitido")

    @property
    def is_focus(self) -> bool:
        return self.mode != "Normal"

    @property
    def always_on_top(self) -> bool:
        return self.mode == "Intenso"

    @property
    def reached_goal(self) -> bool:
        return bool(self.goal_minutes) and self.watched_seconds >= self.goal_minutes * 60

    @property
    def can_end_without_phrase(self) -> bool:
        return self.completed

    def record(self, pos_ms: int, is_playing: bool, now: float | None = None) -> None:
        now = monotonic() if now is None else now
        if self._last_sample is not None and is_playing:
            self.watched_seconds += min(max(now - self._last_sample, 0.0), 2.0)
        self._last_sample = now
        if is_playing and pos_ms > self.max_seen_ms:
            self.max_seen_ms = pos_ms

    def permitted_seek(self, destination_ms: int) -> int:
        destination_ms = max(0, destination_ms)
        return min(destination_ms, self.max_seen_ms) if self.is_focus else destination_ms

    def may_advance_chapter(self) -> bool:
        return not self.is_focus

    def mark_completed(self) -> None:
        self.completed = True

    def early_exit(self, text: str) -> bool:
        if self.completed:
            return True
        if text != EXIT_PHRASE:
            return False
        self.interruptions += 1
        return True
