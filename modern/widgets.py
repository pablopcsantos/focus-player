"""Componentes reutilizáveis para a interface Qt escura."""
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
    QTabWidget, QGridLayout, QGroupBox,
)
from PySide6.QtGui import QKeySequence

from .icons import icon
from .policy import (
    EXIT_PHRASE, MIN_EXIT_PHRASE_LENGTH, MAX_EXIT_PHRASE_LENGTH,
    normalize_exit_phrase, valid_exit_phrase,
)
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
    submit_requested = Signal()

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
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.submit_requested.emit()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Paste):
            event.accept()
            return
        if (event.key() == Qt.Key.Key_Insert and
                event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            event.accept()
            return
        super().keyPressEvent(event)


class ConfirmExitDialog(QDialog):
    def __init__(self, parent=None, phrase: str = EXIT_PHRASE) -> None:
        super().__init__(parent)
        if not valid_exit_phrase(phrase):
            raise ValueError("Frase de saída inválida")
        self.phrase = phrase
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

        phrase = QLabel(self.phrase)
        phrase.setWordWrap(True)
        phrase.setStyleSheet(
            f"background:{T.card_raised}; border:1px solid {T.stroke}; "
            f"border-radius:14px; padding:16px; font-size:14px;"
        )
        root.addWidget(phrase)

        self.typed = ManualTextEdit()
        self.typed.setFixedHeight(88)
        self.typed.textChanged.connect(self._validate)
        self.typed.submit_requested.connect(self._accept_validated)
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
        correct = self.typed.toPlainText() == self.phrase
        self.confirm.setEnabled(correct)
        self.status.setText(
            "Frase correta. O encerramento está liberado."
            if correct else "A frase precisa corresponder exatamente ao texto acima."
        )

    def _accept_validated(self) -> None:
        if self.typed.toPlainText() == self.phrase:
            self.accept()


class SettingsDialog(QDialog):
    """Frase editável e ajuda concisa sobre os modos do player Qt."""
    def __init__(self, parent=None, phrase: str = EXIT_PHRASE):
        super().__init__(parent)
        self.setWindowTitle("Configurações · Focus Player")
        self.setObjectName("ExitDialog")
        self.setMinimumSize(670, 480)
        self.resize(720, 530)
        self.setStyleSheet(
            "QDialog#ExitDialog {background: #141821; border: 1px solid #333B49;}"
        )
        self.saved_phrase = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 22, 25, 22)
        layout.setSpacing(14)
        heading = QLabel("Configurações")
        heading.setObjectName("Title")
        layout.addWidget(heading)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("SettingsTabs")
        layout.addWidget(self.tabs, 1)

        phrase_tab = QWidget()
        edit_layout = QVBoxLayout(phrase_tab)
        edit_layout.setContentsMargins(17, 18, 17, 16)
        edit_layout.setSpacing(11)
        title = QLabel("Frase de encerramento antecipado")
        title.setObjectName("Section")
        edit_layout.addWidget(title)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Texto que deverá ser digitado para encerrar…")
        self.editor.setPlainText(phrase)
        self.editor.textChanged.connect(self._validate)
        self.editor.setMinimumHeight(130)
        edit_layout.addWidget(self.editor, 1)
        self.counter = QLabel("")
        self.counter.setObjectName("Tiny")
        edit_layout.addWidget(self.counter)
        rule = QLabel(
            f"Entre {MIN_EXIT_PHRASE_LENGTH} e {MAX_EXIT_PHRASE_LENGTH} caracteres. "
            "Espaços repetidos e quebras de linha serão convertidos em espaços simples."
        )
        rule.setWordWrap(True)
        rule.setObjectName("Muted")
        edit_layout.addWidget(rule)
        self.tabs.addTab(phrase_tab, "Frase")

        explanations = QWidget()
        help_layout = QVBoxLayout(explanations)
        help_layout.setContentsMargins(17, 14, 17, 14)
        help_layout.setSpacing(14)
        modes = QGroupBox("Modos de concentração")
        rows = QGridLayout(modes)
        rows.setContentsMargins(15, 24, 15, 14)
        rows.setVerticalSpacing(11)
        rows.setHorizontalSpacing(14)
        details = (
            ("Normal", "Reprodução livre: pode avançar no vídeo, pausar e voltar. "
                       "Sem tela sempre no topo. A duração não interrompe o vídeo."),
            ("Leve", "Não permite pular partes ainda não assistidas. Pausa livre; "
                     "sem sobreposição. A sessão termina ao completar a duração."),
            ("Moderado", "Como o Leve, mas pede confirmação para pausar. "
                         "Termina ao completar a duração configurada."),
            ("Intenso", "Como o Moderado, em tela cheia sempre no topo. "
                       "Permanece até o vídeo terminar, mesmo após a meta."),
        )
        self.mode_descriptions = {}
        for row, (name, explanation) in enumerate(details):
            badge = QLabel(name)
            badge.setStyleSheet(
                f"color: {T.accent}; font-size: 13px; font-weight: 700;"
            )
            badge.setMinimumWidth(82)
            description = QLabel(explanation)
            description.setObjectName("Muted")
            description.setWordWrap(True)
            rows.addWidget(badge, row, 0, Qt.AlignmentFlag.AlignTop)
            rows.addWidget(description, row, 1)
            self.mode_descriptions[name] = description
        help_layout.addWidget(modes)

        goal = QGroupBox("Como funciona a Duração")
        goal_layout = QVBoxLayout(goal)
        goal_layout.setContentsMargins(15, 24, 15, 14)
        help_text = QLabel(
            "Conta apenas os minutos de reprodução efetiva; o tempo em pausa "
            "não é contabilizado. Nos modos Leve e Moderado, o programa encerra "
            "a sessão quando esse tempo é atingido. No modo Intenso, é apenas "
            "uma meta: o vídeo continua até o final. No modo Normal, o valor "
            "não limita a reprodução. Com 0 minuto, não há limite de tempo."
        )
        help_text.setObjectName("Muted")
        help_text.setWordWrap(True)
        goal_layout.addWidget(help_text)
        help_layout.addWidget(goal)
        help_layout.addStretch()
        self.tabs.addTab(explanations, "Modos e duração")

        controls = QHBoxLayout()
        reset = PillButton("Restaurar frase padrão")
        reset.clicked.connect(lambda: self.editor.setPlainText(EXIT_PHRASE))
        controls.addWidget(reset)
        controls.addStretch()
        cancel = PillButton("Cancelar")
        cancel.clicked.connect(self.reject)
        controls.addWidget(cancel)
        self.save_button = PillButton("Salvar frase", kind="primary")
        self.save_button.clicked.connect(self._save)
        controls.addWidget(self.save_button)
        layout.addLayout(controls)
        self._validate()

    def _candidate(self) -> str:
        return normalize_exit_phrase(self.editor.toPlainText())

    def _validate(self) -> None:
        phrase = self._candidate()
        valid = valid_exit_phrase(phrase)
        self.counter.setText(
            f"{len(phrase)} caracteres · " +
            ("Pronta para salvar" if valid else
             f"Use de {MIN_EXIT_PHRASE_LENGTH} a {MAX_EXIT_PHRASE_LENGTH} caracteres")
        )
        self.save_button.setEnabled(valid)

    def _save(self) -> None:
        candidate = self._candidate()
        if valid_exit_phrase(candidate):
            self.saved_phrase = candidate
            self.accept()

    def showEvent(self, event):
        super().showEvent(event)
        dark_titlebar(self)
