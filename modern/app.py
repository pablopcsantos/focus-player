"""Focus Player Modern — Qt/PySide6, interface de estudo em grafite profundo.

Módulo separado do binário Win32 legado até a validação de paridade no Windows.
"""
from __future__ import annotations

import math
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QUrl, QSize
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
    QMainWindow, QMenu, QScrollArea, QSlider, QSpinBox, QStackedWidget,
    QVBoxLayout, QWidget, QSizePolicy,
)

from .icons import icon
from .player import VLCBackend
from .policy import FocusSession, valid_exit_phrase
from .i18n import (
    DEFAULT_LANGUAGE, normalized_language, translate,
    default_exit_phrase, is_default_exit_phrase,
)
from .theme import T, qss
from .widgets import ConfirmExitDialog, SettingsDialog, GradientBackground, PillButton, Surface
from .windows import dark_titlebar


def mmss(ms: int) -> str:
    seconds = max(0, ms // 1000)
    if seconds >= 3600:
        return f"{seconds // 3600:02}:{(seconds // 60) % 60:02}:{seconds % 60:02}"
    return f"{seconds // 60:02}:{seconds % 60:02}"


def label(text: str, role: str = "Muted", wrap: bool = False) -> QLabel:
    item = QLabel(text)
    item.setObjectName(role)
    item.setWordWrap(wrap)
    return item


def flex(spacing: int = 12) -> QHBoxLayout:
    layout = QHBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    return layout


def stack(spacing: int = 12) -> QVBoxLayout:
    layout = QVBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    return layout


class VideoDrop(Surface):
    """Área de seleção que aceita arrastar e soltar somente vídeos locais."""
    ACCEPTED = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".wmv", ".ts", ".mpg"}
    def __init__(self, selected, parent=None):
        super().__init__("Surface", parent=parent)
        self._selected = selected
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.lower() in self.ACCEPTED:
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            self._selected(urls[0].toLocalFile())
            event.acceptProposedAction()


class FocusWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("FocusPlayer", "Modern")
        self.backend = VLCBackend(self)
        self.backend.progressed.connect(self._progress)
        self.backend.ended.connect(self._completed)
        self.backend.error.connect(self._failed)
        self.session: FocusSession | None = None
        self.selected_file: Path | None = None
        self._exit_dialog: ConfirmExitDialog | None = None
        self._force_close = False
        self._seek_dragged = False
        self._top = False

        self.setWindowTitle("Focus Player")
        self.language = normalized_language(self.settings.value("language", DEFAULT_LANGUAGE))
        self.exit_phrase = self._load_exit_phrase()
        self.backend.language = self.language
        # The launcher is a small utility, not the large video window.
        self.setMinimumSize(505, 245)
        self.resize(535, 255)
        self._launcher_geometry = self.geometry()

        root = GradientBackground()
        root.setObjectName("AppRoot")
        self.setCentralWidget(root)
        whole = QVBoxLayout(root)
        whole.setContentsMargins(13, 12, 13, 12)
        whole.setSpacing(0)
        self.pages = QStackedWidget()
        # QStackedWidget normally reserves the largest page's size, including
        # the player. Ignore that hint until playback starts.
        self.pages.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        whole.addWidget(self.pages, 1)
        self.home = self._home()
        self.player_page = self._player_page()
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.player_page)

        self.minutes.setValue(int(self.settings.value("minutes", 25)))
        self._nav_home()
        self._shortcuts()
        self._retranslate_ui()

        asset = Path(__file__).resolve().parent / "assets" / "focus-player.ico"
        if not asset.is_file():
            # Source checkout: use the same graphically branded SVG as the EXE's ICO.
            asset = Path(__file__).resolve().parent.parent / "assets" / "focus-player.svg"
        if asset.is_file():
            self.setWindowIcon(QIcon(str(asset)))

    def _home(self) -> QWidget:
        """Single compact launch card; explanations live in Configurações."""
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(5, 4, 5, 4)
        outer.setSpacing(6)

        top = flex(0)
        top.addStretch(1)
        self.settings_button = PillButton("", glyph="sliders")
        self.settings_button.setObjectName("Secondary")
        self.settings_button.setFixedSize(42, 42)
        self.settings_button.setStyleSheet("QPushButton {padding: 5px;}")
        self.settings_button.setToolTip("")
        self.settings_button.setAccessibleName("")
        self.settings_button.clicked.connect(self._open_settings)
        top.addWidget(self.settings_button)
        outer.addLayout(top)

        card = Surface("SessionCard")
        form = QVBoxLayout(card)
        form.setContentsMargins(18, 14, 18, 16)
        form.setSpacing(12)

        video = VideoDrop(self._selected_file)
        video.setObjectName("ToolbarSurface")
        video.setMinimumHeight(62)
        file_row = QHBoxLayout(video)
        file_row.setContentsMargins(14, 8, 9, 8)
        file_row.setSpacing(10)
        self.file_name = label("", "Muted", True)
        self.file_name.setMaximumHeight(44)
        file_row.addWidget(self.file_name, 1)
        self.choose_button = PillButton("", glyph="folder")
        self.choose_button.setMinimumHeight(39)
        self.choose_button.clicked.connect(self._choose_file)
        file_row.addWidget(self.choose_button)
        form.addWidget(video)

        footer = flex(12)
        self.duration_label = label("", "Muted")
        footer.addWidget(self.duration_label)
        self.minutes = QSpinBox()
        self.minutes.setRange(0, 240)
        self.minutes.setSingleStep(5)
        self.minutes.setSuffix(" min")
        self.minutes.setFixedWidth(120)
        self.minutes.setFixedHeight(44)
        self.minutes.valueChanged.connect(
            lambda amount: self.settings.setValue("minutes", amount)
        )
        footer.addWidget(self.minutes)
        footer.addStretch(1)
        self.start_button = PillButton("", glyph="play", kind="primary")
        self.start_button.setFixedHeight(45)
        self.start_button.setMinimumWidth(147)
        self.start_button.clicked.connect(self._start)
        self.start_button.setEnabled(False)
        footer.addWidget(self.start_button)
        form.addLayout(footer)

        outer.addWidget(card)
        outer.addStretch(1)
        return page

    def _t(self, key: str, **params) -> str:
        return translate(self.language, key, **params)

    def _load_exit_phrase(self) -> str:
        stored = self.settings.value("exit_phrase", "")
        if isinstance(stored, str) and valid_exit_phrase(stored) and not is_default_exit_phrase(stored):
            return stored
        return default_exit_phrase(self.language)

    def _open_settings(self):
        """Idioma e frase só mudam fora da reprodução e após Salvar."""
        if self.session:
            return
        dialog = SettingsDialog(self, phrase=self.exit_phrase, language=self.language)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if dialog.saved_phrase is None or dialog.saved_language is None:
            return
        self.settings.setValue("language", dialog.saved_language)
        if is_default_exit_phrase(dialog.saved_phrase):
            self.settings.remove("exit_phrase")
        else:
            self.settings.setValue("exit_phrase", dialog.saved_phrase)
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            self.statusBar().showMessage(self._t("settings_error"), 8500)
            return
        self.language = dialog.saved_language
        self.exit_phrase = self._load_exit_phrase()
        self.backend.language = self.language
        self._retranslate_ui()
        self.statusBar().showMessage(self._t("settings_saved"), 4500)

    def _retranslate_ui(self):
        t = self._t
        self.settings_button.setToolTip(t("settings"))
        self.settings_button.setAccessibleName(t("settings"))
        self.choose_button.setText(t("open_video"))
        self.file_name.setText(self.selected_file.name if self.selected_file else t("no_video"))
        self.duration_label.setText(t("duration"))
        self.minutes.setSuffix(t("minutes"))
        self.start_button.setText(t("start"))
        self.session_caption.setText(t("in_session"))
        if not self.selected_file:
            self.playing_title.setText(t("video_title"))
        self.focus_status.setText(t("focus_active"))
        self.leave_button.setText(t("end"))
        self.rewind.setToolTip(t("rewind_tip"))
        self.forward.setToolTip(t("forward_tip"))
        self.speed.setToolTip(t("speed_tip"))
        self.mute.setToolTip(t("mute_tip"))
        self.tracks.setText(t("tracks"))
        self.subs.setText(t("subs"))
        self.options.setToolTip(t("options_tip"))
        self.shortcut_label.setText(t("shortcut_hint"))
        self.session_info.setText(t("time_studied", time="00:00"))
        self.pause.setText(t("pause"))


    def _player_page(self) -> QWidget:
        page = QWidget()
        layout = stack(16)
        page.setLayout(layout)

        head = flex(12)
        heading = stack(4)
        heading.addWidget(label("FOCUS / EM SESSÃO", "Eyebrow"))
        self.playing_title = label("Seu vídeo", "Section")
        heading.addWidget(self.playing_title)
        head.addLayout(heading, 1)
        self.focus_status = label("●  EM CONCENTRAÇÃO", "StatusPill")
        head.addWidget(self.focus_status, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.leave_button = PillButton("Encerrar", glyph="exit", kind="danger")
        self.leave_button.clicked.connect(self._request_exit)
        head.addWidget(self.leave_button)
        layout.addLayout(head)

        visual = Surface("VideoFrame")
        frame_layout = QVBoxLayout(visual)
        frame_layout.setContentsMargins(9, 9, 9, 9)
        self.video_surface = QWidget()
        self.video_surface.setStyleSheet("background: #000000; border: none;")
        self.video_surface.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        self.video_surface.setMinimumHeight(280)
        frame_layout.addWidget(self.video_surface)
        layout.addWidget(visual, 1)

        transport = Surface("Transport", shadow=True)
        bar = QVBoxLayout(transport)
        bar.setContentsMargins(24, 20, 24, 22)
        bar.setSpacing(17)

        top = flex(16)
        self.timeline = QSlider(Qt.Orientation.Horizontal)
        self.timeline.setRange(0, 10000)
        self.timeline.setEnabled(False)
        self.timeline.sliderPressed.connect(self._timeline_start)
        self.timeline.sliderReleased.connect(self._timeline_release)
        top.addWidget(self.timeline, 1)
        self.timestamp = label("00:00 / 00:00", "TimeCode")
        self.timestamp.setMinimumWidth(112)
        top.addWidget(self.timestamp)
        bar.addLayout(top)

        bottom = flex(12)
        self.rewind = PillButton("", glyph="skipback")
        self.rewind.setToolTip("Retroceder 10 segundos")
        self.rewind.clicked.connect(lambda: self._seek_relative(-10000))
        bottom.addWidget(self.rewind)
        self.pause = PillButton("Pausar", glyph="pause", kind="primary")
        self.pause.clicked.connect(self._pause)
        self.pause.setMinimumWidth(120)
        bottom.addWidget(self.pause)
        self.forward = PillButton("", glyph="forward")
        self.forward.setToolTip("Avançar 10 segundos no modo Normal")
        self.forward.clicked.connect(lambda: self._seek_relative(10000))
        bottom.addWidget(self.forward)
        bottom.addSpacing(9)

        self.speed_label = PillButton("1,00×")
        self.speed_label.clicked.connect(self._speed_menu)
        bottom.addWidget(self.speed_label)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setRange(0, 100)
        self.speed.setFixedWidth(118)
        self.speed.setValue(50)
        self.speed.setToolTip("Velocidade · centro = 1×")
        self.speed.valueChanged.connect(self._speed_changed)
        bottom.addWidget(self.speed)
        bottom.addSpacing(9)

        self.mute = PillButton("", glyph="volume")
        self.mute.setToolTip("Silenciar / restaurar áudio")
        self.mute.clicked.connect(self._mute)
        bottom.addWidget(self.mute)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 200)
        self.volume.setValue(80)
        self.volume.setFixedWidth(95)
        self.volume.valueChanged.connect(self.backend.volume)
        bottom.addWidget(self.volume)
        bottom.addStretch(1)

        self.tracks = PillButton("Faixas", glyph="tracks")
        self.tracks.clicked.connect(self._track_menu)
        bottom.addWidget(self.tracks)
        self.subs = PillButton("Legendas", glyph="captions")
        self.subs.clicked.connect(self._subtitle_menu)
        bottom.addWidget(self.subs)
        self.options = PillButton("", glyph="more")
        self.options.setToolTip("Proporção, captura de tela e opções")
        self.options.clicked.connect(self._options_menu)
        bottom.addWidget(self.options)
        bar.addLayout(bottom)

        details = flex(8)
        self.session_info = label("Tempo de estudo · 00:00", "Tiny")
        details.addWidget(self.session_info)
        details.addStretch()
        details.addWidget(label("Espaço: pausar   •   Esc: encerramento consciente", "Tiny"))
        bar.addLayout(details)
        layout.addWidget(transport)
        return page

    def _set_mode(self, mode: str):
        if mode not in MODES:
            mode = "Intenso"
        self.selected_mode = mode
        for name, btn in self.mode_buttons.items():
            btn.setObjectName("ModeActive" if name == mode else "ModeOption")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.settings.setValue("mode", mode)

    def _selected_file(self, value: str):
        path = Path(value)
        if not path.is_file():
            return
        self.selected_file = path
        self.file_name.setText(path.name)
        self.start_button.setEnabled(True)

    def _choose_file(self):
        file, _ = QFileDialog.getOpenFileName(
            self, "Selecionar vídeo", str(self.settings.value("last_dir", "")),
            "Vídeos (*.mp4 *.mkv *.avi *.mov *.webm *.wmv *.m4v *.ts *.mpg);;Todos os arquivos (*.*)"
        )
        if file:
            self._selected_file(file)
            self.settings.setValue("last_dir", str(Path(file).parent))

    def _nav_home(self):
        if self.session:
            return
        self.pages.setCurrentWidget(self.home)

    def _start(self):
        if not self.selected_file or not self.selected_file.is_file():
            return
        # Retain the compact geometry before expanding for the player.
        self._launcher_geometry = self.geometry()
        self.setMinimumSize(1030, 650)
        self.session = FocusSession(self.selected_mode, self.minutes.value(), self.exit_phrase)
        self.playing_title.setText(self.selected_file.name)
        self.focus_status.setText(
            "●  MODO INTENSO" if self.session.always_on_top else f"●  MODO {self.session.mode.upper()}"
        )
        self.forward.setEnabled(not self.session.is_focus)
        self.pages.setCurrentWidget(self.player_page)
        self._set_topmost(self.session.always_on_top)
        self.volume.blockSignals(True)
        self.volume.setValue(80)
        self.volume.blockSignals(False)
        try:
            self.backend.open(str(self.selected_file), self.video_surface)
            self.backend.volume(80)
            self.speed.setValue(50)
        except Exception as exc:
            self._failed(str(exc))

    def _set_topmost(self, enabled: bool):
        self._top = enabled
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        if enabled:
            self.showFullScreen()
        elif self.session:
            self.showMaximized()
        else:
            self.showNormal()

    def _progress(self, current_ms: int, length_ms: int, playing: bool):
        if not self.session:
            return
        self.session.record(current_ms, playing)
        if not self._seek_dragged:
            self.timeline.blockSignals(True)
            self.timeline.setValue(
                max(0, min(10000, int(current_ms * 10000 / length_ms)))
                if length_ms else 0
            )
            self.timeline.blockSignals(False)
        self.timeline.setEnabled(length_ms > 0)
        self.timestamp.setText(f"{mmss(current_ms)} / {mmss(length_ms)}")
        elapsed = int(self.session.watched_seconds * 1000)
        if self.session.mode == "Normal":
            self.session_info.setText(f"Reprodução livre · {mmss(elapsed)}")
        else:
            self.session_info.setText(
                f"Meta atingida · {mmss(elapsed)}" if self.session.reached_goal
                else f"Tempo estudado · {mmss(elapsed)}"
            )
        if self.session.ends_at_goal and self.session.reached_goal:
            self._end_session("Meta de duração concluída")
            return
        self.pause.setText("Pausar" if playing else "Continuar")
        self.pause.setIcon(icon("pause" if playing else "play", T.accent_text))

    def _timeline_start(self):
        self._seek_dragged = True

    def _timeline_release(self):
        self._seek_dragged = False
        if not self.session or not self.backend.player:
            return
        duration = int(self.backend.player.get_length())
        if duration <= 0:
            return
        target = duration * self.timeline.value() // 10000
        allowed = self.session.permitted_seek(target)
        self.backend.seek(allowed)
        self.timeline.setValue(allowed * 10000 // duration)

    def _seek_relative(self, ms: int):
        if not self.session or not self.backend.player:
            return
        now = max(0, int(self.backend.player.get_time()))
        self.backend.seek(self.session.permitted_seek(now + ms))

    def _pause(self):
        if not self.session:
            return
        if self.session.requires_pause_confirmation and self.backend.is_playing:
            answer = QMessageBox.question(
                self, "Pausar a sessão?",
                "Deseja pausar a reprodução durante a concentração?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.backend.toggle_pause()

    def _speed_changed(self, value: int):
        if not self.session or not self.backend.player:
            return
        factor = 4 ** ((value - 50) / 50)
        factor = max(0.25, min(4.0, factor))
        if self.backend.rate(factor):
            self.speed_label.setText(f"{factor:.2f}×".replace(".", ","))
        else:
            self.speed.setValue(50)

    def _speed_menu(self):
        menu = QMenu(self)
        for rate in (0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4):
            action = menu.addAction(f"{rate:.2f}×".replace(".", ","))
            action.triggered.connect(
                lambda checked=False, rate=rate: self.speed.setValue(
                    int(50 + 50 * math.log(rate) / math.log(4))
                )
            )
        menu.exec(self.speed_label.mapToGlobal(self.speed_label.rect().bottomLeft()))

    def _mute(self):
        muted = self.backend.toggle_mute()
        self.mute.setIcon(icon("mute" if muted else "volume"))

    def _track_menu(self):
        menu = QMenu(self)
        for ident, name in self.backend.audio_tracks():
            action = menu.addAction(name)
            action.triggered.connect(
                lambda checked=False, ident=ident: self.backend.select_audio(ident)
            )
        if not menu.actions():
            menu.addAction("Nenhuma faixa adicional").setEnabled(False)
        menu.exec(self.tracks.mapToGlobal(self.tracks.rect().bottomLeft()))

    def _subtitle_menu(self):
        menu = QMenu(self)
        for ident, name in self.backend.subtitle_tracks():
            action = menu.addAction(name)
            action.triggered.connect(
                lambda checked=False, ident=ident: self.backend.select_subtitle(ident)
            )
        if self.session and not self.session.is_focus:
            menu.addSeparator()
            menu.addAction("Carregar legenda externa…", self._add_subtitle)
        if not menu.actions():
            menu.addAction("Nenhuma legenda disponível").setEnabled(False)
        menu.exec(self.subs.mapToGlobal(self.subs.rect().bottomLeft()))

    def _add_subtitle(self):
        if self.session and self.session.is_focus:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir legendas", "", "Legendas (*.srt *.ass *.ssa *.vtt)"
        )
        if path:
            self.backend.external_subtitle(path)

    def _options_menu(self):
        menu = QMenu(self)
        for desc, ratio in (
            ("Proporção original", None), ("16:9", "16:9"),
            ("4:3", "4:3"), ("21:9", "21:9")
        ):
            action = menu.addAction(desc)
            action.triggered.connect(lambda checked=False, ratio=ratio: self.backend.aspect(ratio))
        menu.addSeparator()
        menu.addAction("Capturar quadro", self._snapshot)
        menu.exec(self.options.mapToGlobal(self.options.rect().bottomLeft()))

    def _snapshot(self):
        if not self.backend.player:
            return
        folder = Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.PicturesLocation)) / "FocusPlayer"
        folder.mkdir(parents=True, exist_ok=True)
        filename = folder / ("captura-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".png")
        if not self.backend.snapshot(str(filename)):
            self.statusBar().showMessage("A captura não foi suportada por esta mídia.", 4500)
        else:
            self.statusBar().showMessage(f"Captura salva em {folder}", 4500)

    def _request_exit(self):
        if not self.session:
            self._force_close = True
            self.close()
            return
        if self._exit_dialog is not None:
            return
        current_session = self.session
        dialog = ConfirmExitDialog(self, phrase=current_session.exit_phrase)
        self._exit_dialog = dialog
        try:
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
            typed_phrase = dialog.typed.toPlainText()
        finally:
            if self._exit_dialog is dialog:
                self._exit_dialog = None
        if accepted and self.session is current_session:
            if current_session.early_exit(typed_phrase):
                self._end_session("Encerrada antecipadamente")

    def _completed(self):
        if self.session:
            self.session.mark_completed()
            self._end_session("Vídeo concluído")

    def _failed(self, message: str):
        self._end_session("Falha de reprodução")
        self.statusBar().showMessage(message, 10000)

    def _end_session(self, result: str):
        if not self.session:
            return
        if self._exit_dialog is not None:
            self._exit_dialog.reject()
            self._exit_dialog = None
        self.backend.end()
        self.session = None
        self.setMinimumSize(590, 300)
        self._nav_home()
        self._set_topmost(False)
        self.setGeometry(self._launcher_geometry)
        self.statusBar().showMessage(result, 6000)

    def _shortcuts(self):
        for seq, callback in (
            ("Escape", self._request_exit),
            ("Space", self._pause),
            ("Left", lambda: self._seek_relative(-10000)),
            ("Right", lambda: self._seek_relative(10000)),
            ("Up", lambda: self.volume.setValue(min(200, self.volume.value() + 5))),
            ("Down", lambda: self.volume.setValue(max(0, self.volume.value() - 5))),
            ("=", lambda: self.speed.setValue(50)),
        ):
            shortcut = QShortcut(QKeySequence(seq), self)
            shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
            shortcut.activated.connect(lambda callback=callback: callback() if self.session else None)

    def showEvent(self, event):
        super().showEvent(event)
        dark_titlebar(self)

    def closeEvent(self, event):
        if self.session and not self._force_close:
            event.ignore()
            self._request_exit()
            return
        if self.backend.player:
            self.backend.end()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Focus Player Modern")
    app.setOrganizationName("FocusPlayer")
    app.setStyle("Fusion")
    app.setStyleSheet(qss())
    font = QFont("Segoe UI Variable", 10)
    app.setFont(font)
    window = FocusWindow()
    window.show()
    # Do not maximize the launcher: it starts at the smallest practical size.
    screen = window.screen() or app.primaryScreen()
    if screen:
        rect = screen.availableGeometry()
        window.move(rect.center().x() - window.width() // 2,
                    rect.center().y() - window.height() // 2)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
