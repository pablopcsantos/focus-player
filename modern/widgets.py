"""Componentes reutilizáveis para a interface Qt escura."""
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
    QTabWidget, QComboBox, QSpinBox, QCheckBox, QMessageBox,
)
from PySide6.QtGui import QKeySequence

from .icons import icon
from .policy import (
    EXIT_PHRASE, MIN_EXIT_PHRASE_LENGTH, MAX_EXIT_PHRASE_LENGTH,
    normalize_exit_phrase, valid_exit_phrase,
)
from .theme import T
from .windows import dark_titlebar, startup_state
from .i18n import (
    LANGUAGES, normalized_language, translate,
    default_exit_phrase, is_default_exit_phrase,
)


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
    """Exige transcrição exata para uma saída deliberada, em qualquer idioma."""
    def __init__(self, parent=None, phrase: str = EXIT_PHRASE, language: str = "pt-BR") -> None:
        super().__init__(parent)
        if not valid_exit_phrase(phrase):
            raise ValueError("Invalid exit phrase")
        self.language = normalized_language(language)
        t = lambda key, **kw: translate(self.language, key, **kw)
        self.phrase = phrase
        self.setWindowTitle(t("dialog_exit_title"))
        self.setModal(True)
        self.setMinimumSize(590, 412)
        self.setObjectName("ExitDialog")
        self.setStyleSheet("QDialog#ExitDialog {background: #141821; border: 1px solid #333B49;}")
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 28)
        root.setSpacing(16)
        eyebrow = QLabel(t("exit_heading"))
        eyebrow.setObjectName("Eyebrow")
        root.addWidget(eyebrow)
        title = QLabel(t("exit_question"))
        title.setObjectName("Title")
        root.addWidget(title)
        explain = QLabel(t("exit_explain"))
        explain.setObjectName("Muted")
        explain.setWordWrap(True)
        root.addWidget(explain)

        phrase_label = QLabel(self.phrase)
        phrase_label.setWordWrap(True)
        phrase_label.setStyleSheet(
            f"background:{T.card_raised}; border:1px solid {T.stroke}; "
            f"border-radius:14px; padding:16px; font-size:14px;"
        )
        root.addWidget(phrase_label)
        self.typed = ManualTextEdit()
        self.typed.setPlaceholderText(t("exit_placeholder"))
        self.typed.setFixedHeight(88)
        self.typed.textChanged.connect(self._validate)
        self.typed.submit_requested.connect(self._accept_validated)
        root.addWidget(self.typed)
        self.status = QLabel(t("exit_instruction"))
        self.status.setObjectName("Tiny")
        root.addWidget(self.status)

        actions = QHBoxLayout()
        actions.addStretch()
        back = PillButton(t("back_to_video"))
        back.clicked.connect(self.reject)
        actions.addWidget(back)
        self.confirm = PillButton(t("confirm_end"), glyph="exit", kind="danger")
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
        self.status.setText(translate(self.language, "exit_valid" if correct else "exit_invalid"))

    def _accept_validated(self) -> None:
        if self.typed.toPlainText() == self.phrase:
            self.accept()


class SettingsDialog(QDialog):
    """Idioma e frase persistidos apenas após Salvar."""
    def __init__(self, parent=None, phrase: str = EXIT_PHRASE, language: str = "pt-BR"):
        super().__init__(parent)
        self.language = normalized_language(language)
        self.saved_phrase = None
        self.saved_language = None
        self.setObjectName("ExitDialog")
        self.setMinimumSize(620, 430)
        self.resize(670, 470)
        self.setStyleSheet("QDialog#ExitDialog {background: #141821; border: 1px solid #333B49;}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 22, 25, 22)
        layout.setSpacing(12)
        self.heading = QLabel()
        self.heading.setObjectName("Title")
        layout.addWidget(self.heading)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("SettingsTabs")
        layout.addWidget(self.tabs, 1)
        general = QWidget()
        form = QVBoxLayout(general)
        form.setContentsMargins(17, 16, 17, 16)
        form.setSpacing(10)
        self.language_title = QLabel()
        self.language_title.setObjectName("Section")
        form.addWidget(self.language_title)
        self.language_combo = QComboBox()
        self.language_combo.setFixedHeight(45)
        for key, display in LANGUAGES.items():
            self.language_combo.addItem(display, key)
        index = self.language_combo.findData(self.language)
        self.language_combo.setCurrentIndex(index)
        form.addWidget(self.language_combo)
        self.phrase_title = QLabel()
        self.phrase_title.setObjectName("Section")
        form.addWidget(self.phrase_title)
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(phrase)
        self.editor.textChanged.connect(self._validate)
        self.editor.setMinimumHeight(125)
        form.addWidget(self.editor, 1)
        self.counter = QLabel()
        self.counter.setObjectName("Tiny")
        form.addWidget(self.counter)
        self.rule = QLabel()
        self.rule.setWordWrap(True)
        self.rule.setObjectName("Muted")
        form.addWidget(self.rule)
        self.tabs.addTab(general, "")

        playback = QWidget()
        controls = QVBoxLayout(playback)
        controls.setContentsMargins(17, 20, 17, 16)
        controls.setSpacing(16)
        row = QHBoxLayout()
        self.rewind_title = QLabel()
        self.rewind_seconds = QSpinBox()
        self.rewind_seconds.setRange(1, 3600)
        self.rewind_seconds.setValue(10)
        self.rewind_title.setBuddy(self.rewind_seconds)
        row.addWidget(self.rewind_title)
        row.addStretch()
        row.addWidget(self.rewind_seconds)
        controls.addLayout(row)
        self.startup = QCheckBox()
        self.initial_startup, editable = startup_state()
        self.startup.setChecked(self.initial_startup)
        self.startup.setEnabled(editable)
        controls.addWidget(self.startup)
        self.startup_hint = QLabel()
        self.startup_hint.setWordWrap(True)
        self.startup_hint.setObjectName("Muted")
        self.startup_hint.setVisible(not editable)
        controls.addWidget(self.startup_hint)
        controls.addStretch()
        self.tabs.addTab(playback, "")

        about = QWidget()
        about_layout = QVBoxLayout(about)
        about_layout.setContentsMargins(17, 15, 17, 15)
        about_layout.setSpacing(12)
        self.focus_title = QLabel()
        self.focus_title.setObjectName("Section")
        about_layout.addWidget(self.focus_title)
        self.focus_detail = QLabel()
        self.focus_detail.setObjectName("Muted")
        self.focus_detail.setWordWrap(True)
        about_layout.addWidget(self.focus_detail)
        self.duration_title = QLabel()
        self.duration_title.setObjectName("Section")
        about_layout.addWidget(self.duration_title)
        self.duration_detail = QLabel()
        self.duration_detail.setObjectName("Muted")
        self.duration_detail.setWordWrap(True)
        about_layout.addWidget(self.duration_detail)
        self.safety_detail = QLabel()
        self.safety_detail.setObjectName("Tiny")
        self.safety_detail.setWordWrap(True)
        about_layout.addWidget(self.safety_detail)
        about_layout.addStretch()
        self.tabs.addTab(about, "")

        actions = QHBoxLayout()
        self.restore_button = PillButton()
        self.restore_button.clicked.connect(self._restore_default)
        actions.addWidget(self.restore_button)
        actions.addStretch()
        self.cancel_button = PillButton()
        self.cancel_button.clicked.connect(self.reject)
        actions.addWidget(self.cancel_button)
        self.save_button = PillButton(kind="primary")
        self.save_button.clicked.connect(self._save)
        actions.addWidget(self.save_button)
        layout.addLayout(actions)
        self.language_combo.currentIndexChanged.connect(self._language_changed)
        self._retranslate()

    def _t(self, key: str, **kw) -> str:
        return translate(self.language, key, **kw)

    def _restore_default(self) -> None:
        self.editor.setPlainText(default_exit_phrase(self.language))

    def _language_changed(self, index: int) -> None:
        new_lang = normalized_language(self.language_combo.itemData(index))
        if new_lang == self.language:
            return
        current = normalize_exit_phrase(self.editor.toPlainText())
        if is_default_exit_phrase(current):
            self.editor.setPlainText(default_exit_phrase(new_lang))
        self.language = new_lang
        self._retranslate()

    def _retranslate(self) -> None:
        self.setWindowTitle(self._t("settings_title"))
        self.heading.setText(self._t("settings"))
        self.tabs.setTabText(0, self._t("general"))
        self.tabs.setTabText(1, self._t("playback"))
        self.tabs.setTabText(2, self._t("about"))
        self.rewind_title.setText(self._t("rewind_seconds"))
        self.startup.setText(self._t("startup"))
        self.startup_hint.setText(self._t("startup_help"))
        self.language_title.setText(self._t("language"))
        self.phrase_title.setText(self._t("exit_phrase_label"))
        self.editor.setPlaceholderText(self._t("phrase_placeholder"))
        self.rule.setText(self._t("phrase_rule", min=MIN_EXIT_PHRASE_LENGTH, max=MAX_EXIT_PHRASE_LENGTH))
        self.focus_title.setText(self._t("focus_explanation_title"))
        self.focus_detail.setText(self._t("focus_explanation"))
        self.duration_title.setText(self._t("duration_explanation_title"))
        self.duration_detail.setText(self._t("duration_explanation"))
        self.safety_detail.setText(self._t("safety_explanation"))
        self.restore_button.setText(self._t("restore_phrase"))
        self.cancel_button.setText(self._t("cancel"))
        self.save_button.setText(self._t("save"))
        self._validate()

    def _candidate(self) -> str:
        return normalize_exit_phrase(self.editor.toPlainText())

    def _validate(self) -> None:
        candidate = self._candidate()
        valid = valid_exit_phrase(candidate)
        self.counter.setText(self._t(
            "phrase_ready" if valid else "phrase_length",
            count=len(candidate), min=MIN_EXIT_PHRASE_LENGTH, max=MAX_EXIT_PHRASE_LENGTH
        ))
        self.save_button.setEnabled(valid)

    def _save(self) -> None:
        candidate = self._candidate()
        if valid_exit_phrase(candidate):
            requested = self.startup.isChecked()
            if requested != self.initial_startup:
                enabled, editable = startup_state(requested)
                if not editable or enabled != requested:
                    self.startup.setChecked(enabled)
                    self.initial_startup = enabled
                    self.startup.setEnabled(editable)
                    self.startup_hint.show()
                    QMessageBox.warning(self, "FocusPlayer", self._t("startup_help"))
                    return
            self.saved_phrase = candidate
            self.saved_language = self.language
            self.accept()

    def showEvent(self, event):
        super().showEvent(event)
        dark_titlebar(self)
