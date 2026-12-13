"""Focus Player Modern — Qt/PySide6, interface de estudo em grafite profundo.

Módulo separado do binário Win32 legado até a validação de paridade no Windows.
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QUrl, QSize
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QMenu, QScrollArea, QSlider, QSpinBox, QStackedWidget,
    QVBoxLayout, QWidget,
)

from .icons import icon
from .player import VLCBackend
from .policy import FocusSession, MODES, EXIT_PHRASE
from .theme import T, qss
from .widgets import ConfirmExitDialog, GradientBackground, PillButton, Surface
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

        self.setWindowTitle("Focus Player — seu espaço de concentração")
        self.setMinimumSize(1060, 700)
        self.resize(1400, 860)

        root = GradientBackground()
        root.setObjectName("AppRoot")
        self.setCentralWidget(root)
        whole = QHBoxLayout(root)
        whole.setContentsMargins(20, 20, 20, 20)
        whole.setSpacing(18)

        self.sidebar = self._sidebar()
        whole.addWidget(self.sidebar)
        self.pages = QStackedWidget()
        whole.addWidget(self.pages, 1)
        home_content = self._home()
        self.home = QScrollArea()
        self.home.setObjectName("HomeScroll")
        self.home.setFrameShape(QFrame.Shape.NoFrame)
        self.home.setWidgetResizable(True)
        self.home.setWidget(home_content)
        self.home.viewport().setStyleSheet("background: transparent;")
        self.player_page = self._player_page()
        self.history = self._history_page()
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.player_page)
        self.pages.addWidget(self.history)

        self._set_mode(self.settings.value("mode", "Intenso"))
        self.minutes.setValue(int(self.settings.value("minutes", 25)))
        self._nav_home()
        self._shortcuts()

        asset = Path(__file__).resolve().parent / "assets" / "focus-player.ico"
        if asset.is_file():
            self.setWindowIcon(QIcon(str(asset)))

    def _sidebar(self) -> QWidget:
        sidebar = Surface("Sidebar", shadow=True)
        sidebar.setFixedWidth(224)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 24, 18, 22)
        layout.setSpacing(12)

        brand = flex(12)
        glyph = QLabel()
        glyph.setFixedWidth(36)
        glyph.setPixmap(icon("spark", T.accent, 30).pixmap(30, 30))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.addWidget(glyph)
        brand_text = stack(2)
        brand_text.addWidget(label("Focus Player", "Section"))
        brand_text.addWidget(label("ESTÚDIO DE FOCO", "Tiny"))
        brand.addLayout(brand_text)
        layout.addLayout(brand)
        layout.addSpacing(36)
        layout.addWidget(label("ESPAÇO DE ESTUDO", "Eyebrow"))
        layout.addSpacing(8)
        self.nav_home = PillButton("  Início", glyph="play", kind="nav")
        self.nav_history = PillButton("  Histórico", glyph="clock", kind="nav")
        self.nav_home.clicked.connect(self._nav_home)
        self.nav_history.clicked.connect(self._nav_history)
        layout.addWidget(self.nav_home)
        layout.addWidget(self.nav_history)
        layout.addStretch()

        badge = Surface("ToolbarSurface")
        badge_layout = QVBoxLayout(badge)
        badge_layout.setContentsMargins(12, 16, 12, 16)
        badge_layout.setSpacing(9)
        badge_layout.addWidget(label("MODO DE CONCENTRAÇÃO", "Eyebrow"))
        badge_layout.addWidget(label("Tela em primeiro plano no modo Intenso.", "Muted", True))
        badge_layout.addWidget(label("Não bloqueia outros processos do Windows.", "Tiny", True))
        layout.addWidget(badge)
        layout.addSpacing(16)
        layout.addWidget(label("vNext · interface Qt", "Tiny"))
        return sidebar

    def _home(self) -> QWidget:
        page = QWidget()
        outer = stack(18)
        page.setLayout(outer)

        header = flex()
        intro = stack(9)
        intro.addWidget(label("FOCUS / SEU ESPAÇO", "Eyebrow"))
        intro.addWidget(label("Estudar com menos distrações.", "Heading"))
        intro.addWidget(label("Prepare a sessão. O resto fica em segundo plano.", "Muted"))
        header.addLayout(intro, 1)
        ready = label("●  Pronto para começar", "StatusPill")
        header.addWidget(ready, alignment=Qt.AlignmentFlag.AlignTop)
        outer.addLayout(header)
        outer.addSpacing(10)

        body = flex(18)
        left = stack(18)
        left_card = Surface("Surface", shadow=True)
        main_layout = QVBoxLayout(left_card)
        main_layout.setContentsMargins(28, 30, 28, 28)
        main_layout.setSpacing(18)
        main_layout.addWidget(label("01  ·  O QUE VAMOS ASSISTIR?", "Eyebrow"))
        main_layout.addWidget(label("Escolha seu conteúdo.", "Title"))
        main_layout.addWidget(label(
            "Abra um arquivo do seu computador ou arraste um vídeo para esta área.",
            "Muted", True
        ))
        main_layout.addSpacing(16)
        empty = VideoDrop(self._selected_file)
        empty.setObjectName("ToolbarSurface")
        empty.setMinimumHeight(220)
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(30, 30, 30, 30)
        empty_layout.setSpacing(14)
        large = QLabel()
        large.setPixmap(icon("play", T.accent, 54).pixmap(54, 54))
        large.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(large, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.file_name = label("Nenhum vídeo selecionado", "Section", True)
        self.file_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.file_name)
        empty_layout.addWidget(label("MP4, MKV, AVI, MOV, WEBM e outros", "Tiny"), alignment=Qt.AlignmentFlag.AlignHCenter)
        choose = PillButton("Escolher vídeo", glyph="folder", kind="primary")
        choose.clicked.connect(self._choose_file)
        empty_layout.addWidget(choose, alignment=Qt.AlignmentFlag.AlignHCenter)
        main_layout.addWidget(empty)
        left.addWidget(left_card, 3)

        note = Surface("ToolbarSurface")
        note_row = flex(12)
        note.setLayout(note_row)
        note_row.setContentsMargins(22, 19, 22, 19)
        note_icon = QLabel()
        note_icon.setPixmap(icon("shield", T.accent, 28).pixmap(28, 28))
        note_row.addWidget(note_icon)
        text = stack(4)
        text.addWidget(label("Foco sem abrir mão da segurança", "Section"))
        text.addWidget(label(
            "O modo Intenso mantém a janela em primeiro plano. A recuperação do Windows permanece disponível.",
            "Muted", True
        ))
        note_row.addLayout(text, 1)
        left.addWidget(note)
        body.addLayout(left, 3)

        controls = Surface("SessionCard", shadow=True)
        controls.setMinimumWidth(320)
        controls.setMaximumWidth(385)
        settings = QVBoxLayout(controls)
        settings.setContentsMargins(24, 28, 24, 26)
        settings.setSpacing(15)
        settings.addWidget(label("02  ·  CONFIGURE SUA SESSÃO", "Eyebrow"))
        settings.addWidget(label("Seu ritmo. Suas regras.", "Section"))
        settings.addWidget(label("Selecione a intensidade da concentração.", "Muted", True))
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        self.mode_buttons = {}
        for index, mode in enumerate(MODES):
            btn = PillButton(mode, kind="secondary")
            btn.setObjectName("ModeOption")
            btn.setMinimumHeight(64)
            btn.clicked.connect(lambda _checked=False, mode=mode: self._set_mode(mode))
            grid.addWidget(btn, index // 2, index % 2)
            self.mode_buttons[mode] = btn
        settings.addLayout(grid)
        self.mode_explain = label("", "Muted", True)
        self.mode_explain.setMinimumHeight(48)
        settings.addWidget(self.mode_explain)
        settings.addSpacing(10)
        settings.addWidget(label("META DE TEMPO", "Eyebrow"))
        meta = flex(8)
        self.minutes = QSpinBox()
        self.minutes.setRange(0, 240)
        self.minutes.setSingleStep(5)
        self.minutes.setSuffix(" min")
        self.minutes.setFixedHeight(50)
        self.minutes.setMinimumWidth(165)
        self.minutes.valueChanged.connect(lambda value: self.settings.setValue("minutes", value))
        meta.addWidget(self.minutes)
        meta.addWidget(label("0 = até o fim", "Tiny"), alignment=Qt.AlignmentFlag.AlignVCenter)
        settings.addLayout(meta)
        settings.addWidget(label(
            "No modo Intenso, a meta não encerra o vídeo: a sessão segue até o conteúdo terminar.",
            "Tiny", True
        ))
        settings.addStretch()
        self.start_button = PillButton("Iniciar concentração", glyph="play", kind="primary")
        self.start_button.setMinimumHeight(58)
        self.start_button.clicked.connect(self._start)
        self.start_button.setEnabled(False)
        settings.addWidget(self.start_button)
        body.addWidget(controls, 2)
        outer.addLayout(body, 1)
        return page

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
        self.options = PillButton("", glyph="settings")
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

    def _history_page(self) -> QWidget:
        page = QWidget()
        layout = stack(16)
        page.setLayout(layout)
        layout.addWidget(label("FOCUS / HISTÓRICO", "Eyebrow"))
        layout.addWidget(label("Sessões anteriores", "Heading"))
        layout.addWidget(label("Registros armazenados apenas neste computador.", "Muted"))
        card = Surface("Surface")
        body = QVBoxLayout(card)
        body.setContentsMargins(24, 24, 24, 24)
        self.history_text = label("Nenhuma sessão registrada nesta versão.", "Muted", True)
        self.history_text.setAlignment(Qt.AlignmentFlag.AlignTop)
        body.addWidget(self.history_text)
        layout.addWidget(card, 1)
        return page

    def _set_mode(self, mode: str):
        if mode not in MODES:
            mode = "Intenso"
        self.selected_mode = mode
        meanings = {
            "Normal": "Reprodução livre, inclusive avanço pela linha do tempo.",
            "Leve": "Sessão acompanhada com revisões livres para trás.",
            "Moderado": "Limite de avanço e encerramento com confirmação.",
            "Intenso": "Tela cheia sempre no topo até o vídeo terminar.",
        }
        for name, btn in self.mode_buttons.items():
            btn.setObjectName("ModeActive" if name == mode else "ModeOption")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.mode_explain.setText(meanings[mode])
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
        self._mark_nav(self.nav_home)

    def _nav_history(self):
        if self.session:
            return
        self._refresh_history()
        self.pages.setCurrentWidget(self.history)
        self._mark_nav(self.nav_history)

    def _mark_nav(self, selected):
        for btn in (self.nav_home, self.nav_history):
            btn.setObjectName("NavSelected" if btn is selected else "NavItem")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _start(self):
        if not self.selected_file or not self.selected_file.is_file():
            return
        self.session = FocusSession(self.selected_mode, self.minutes.value())
        self.playing_title.setText(self.selected_file.name)
        self.focus_status.setText(
            "●  MODO INTENSO" if self.session.always_on_top else f"●  MODO {self.session.mode.upper()}"
        )
        self.forward.setEnabled(not self.session.is_focus)
        self.pages.setCurrentWidget(self.player_page)
        self.sidebar.setVisible(False)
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
        self.session_info.setText(
            f"Meta atingida · {mmss(elapsed)}" if self.session.reached_goal
            else f"Tempo estudado · {mmss(elapsed)}"
        )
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
        dialog = ConfirmExitDialog(self)
        self._exit_dialog = dialog
        result = dialog.exec()
        self._exit_dialog = None
        if result == QDialog.DialogCode.Accepted and self.session:
            if self.session.early_exit(dialog.typed.toPlainText()):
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
        self._save_history(result)
        self.backend.end()
        self.session = None
        self._set_topmost(False)
        self.sidebar.setVisible(True)
        self._nav_home()
        self.statusBar().showMessage(result, 6000)

    def _save_history(self, result: str):
        if not self.session:
            return
        target = self._history_file()
        target.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "date": datetime.now().isoformat(timespec="seconds"),
            "video": self.selected_file.name if self.selected_file else "",
            "mode": self.session.mode,
            "minutes": round(self.session.watched_seconds / 60, 1),
            "interruptions": self.session.interruptions,
            "result": result,
        }
        try:
            with target.open("a", encoding="utf-8") as output:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _history_file(self) -> Path:
        base = Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation))
        return base / "history.jsonl"

    def _refresh_history(self):
        try:
            rows = self._history_file().read_text(encoding="utf-8").splitlines()[-20:]
        except OSError:
            rows = []
        entries = []
        for raw in reversed(rows):
            try:
                item = json.loads(raw)
                entries.append(
                    f"{item['date'][:16].replace('T', ' ')}    {item.get('video', 'Vídeo')}\n"
                    f"    {item.get('mode', '')}  ·  {item.get('minutes', 0)} min  ·  {item.get('result', '')}"
                )
            except (ValueError, KeyError):
                continue
        self.history_text.setText("\n\n".join(entries) if entries else "Nenhuma sessão registrada.")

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
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
