"""Componentes reutilizáveis para a interface Qt escura."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)
from PySide6.QtGui import QKeySequence

from .icons import icon
from .policy import EXIT_PHRASE
from .theme import T
from .windows import dark_titlebar


class GradientBackground(QWidget):
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        base = QLinearGradient(0, 0, rect.width(), rect.height())
        base.setColorAt(0, QColor(T.bg))
        base.setColorAt(0.58, QColor(T.bg_lower))
        base.setColorAt(1, QColor(T.bg))
        painter.fillRect(rect, base)
        for x, y, radius, tint in (
            (rect.width() * 0.85, rect.height() * 0.15, rect.width() * 0.55, QColor(17, 52, 51, 95)),
            (rect.width() * 0.35, rect.height() * 1.02, rect.width() * 0.7, QColor(36, 39, 74, 65)),
        ):
            blob = QRadialGradient(x, y, max(radius, 1))
            blob.setColorAt(0, tint)
            blob.setColorAt(1, QColor(0, 0, 0, 0))
            painter.fillRect(rect, blob)
        painter.end()


class PillButton(QPushButton):
    def __init__(self, text: str = "", glyph: str | None = None,
                 kind: str = "secondary", parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName({"primary": "Primary", "danger": "Danger",
                            "nav": "NavItem"}.get(kind, "Secondary"))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(44)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if glyph:
            self.setIcon(icon(glyph, T.accent_text if kind == "primary" else T.text))
            self.setIconSize(QSize(19, 19))


class Surface(QFrame):
    def __init__(self, name: str = "Surface", shadow: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName(name)
        if shadow:
            effect = QGraphicsDropShadowEffect(self)
            effect.setBlurRadius(34)
            effect.setOffset(0, 12)
            effect.setColor(QColor(0, 0, 0, 48))
            self.setGraphicsEffect(effect)


class ManualTextEdit(QPlainTextEdit):
    """Permite entrada manual, mas rejeita paste/drop/clipboard comuns."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(False)
        self.setPlaceholderText("Digite a frase completa aqui...")
        self.setTabChangesFocus(True)

    def insertFromMimeData(self, source) -> None:
        return

    def canInsertFromMimeData(self, source) -> bool:
        return False

    def keyPressEvent(self, event) -> None:
        if event.matches(QKeySequence.StandardKey.Paste):
            event.accept()
            return
        if (event.key() == Qt.Key.Key_Insert and
                event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            event.accept()
            return
        super().keyPressEvent(event)


class ConfirmExitDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Encerrar antecipadamente · Focus Player")
        self.setModal(True)
        self.setMinimumSize(590, 412)
        self.setObjectName("ExitDialog")
        self.setStyleSheet("QDialog#ExitDialog {background: #141821; border: 1px solid #333B49;}")
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 28)
        root.setSpacing(16)

        eyebrow = QLabel("ENCERRAMENTO CONSCIENTE")
        eyebrow.setObjectName("Eyebrow")
        root.addWidget(eyebrow)
        title = QLabel("Deseja realmente interromper?")
        title.setObjectName("Title")
        root.addWidget(title)
        explain = QLabel(
            "Para sair antes do fim, digite integralmente a frase abaixo. "
            "Copiar e colar não é permitido."
        )
        explain.setObjectName("Muted")
        explain.setWordWrap(True)
        root.addWidget(explain)

        phrase = QLabel(EXIT_PHRASE)
        phrase.setWordWrap(True)
        phrase.setStyleSheet(
            f"background:{T.card_raised}; border:1px solid {T.stroke}; "
            f"border-radius:14px; padding:16px; font-size:14px;"
        )
        root.addWidget(phrase)

        self.typed = ManualTextEdit()
        self.typed.setFixedHeight(88)
        self.typed.textChanged.connect(self._validate)
        root.addWidget(self.typed)
        self.status = QLabel("Digite a frase exatamente, incluindo acentos e pontuação.")
        self.status.setObjectName("Tiny")
        root.addWidget(self.status)

        actions = QHBoxLayout()
        actions.addStretch()
        back = PillButton("Voltar ao vídeo", kind="secondary")
        back.clicked.connect(self.reject)
        actions.addWidget(back)
        self.confirm = PillButton("Encerrar sessão", glyph="exit", kind="danger")
        self.confirm.setEnabled(False)
        self.confirm.clicked.connect(self._accept_validated)
        actions.addWidget(self.confirm)
        root.addLayout(actions)

    def showEvent(self, event):
        super().showEvent(event)
        dark_titlebar(self)

    def _validate(self) -> None:
        correct = self.typed.toPlainText() == EXIT_PHRASE
        self.confirm.setEnabled(correct)
        self.status.setText(
            "Frase correta. O encerramento está liberado."
            if correct else "A frase precisa corresponder exatamente ao texto acima."
        )

    def _accept_validated(self) -> None:
        if self.typed.toPlainText() == EXIT_PHRASE:
            self.accept()
