"""Adaptador mínimo e testável da libVLC 3.x para os controles Qt."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from .i18n import translate


class VLCBackend(QObject):
    progressed = Signal(int, int, bool)
    ended = Signal()
    error = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.language = "pt-BR"
        self.instance = None
        self.player = None
        self._vlc = None
        self._dll_handles = []
        self._ended = False
        self._timer = QTimer(self)
        self._timer.setInterval(240)
        self._timer.timeout.connect(self._poll)

    def _t(self, key: str, **params) -> str:
        return translate(self.language, key, **params)

    @property
    def is_playing(self) -> bool:
        try:
            return self.player is not None and bool(self.player.is_playing())
        except Exception:
            return False

    def ensure(self) -> None:
        if self.player is not None:
            return
        try:
            # Store package: use a *bundled* libVLC, never a network installer.
            # In PyInstaller onedir it is next to FocusPlayer.exe under VLC/.
            # In development use the local VideoLAN installation as fallback.
            directories = [Path(sys.executable).resolve().parent / "VLC"]
            if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                directories.append(Path(sys._MEIPASS) / "VLC")
            for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
                if base:
                    directories.append(Path(base) / "VideoLAN" / "VLC")
            runtime = next((d for d in directories
                            if (d / "libvlc.dll").is_file() and
                               (d / "libvlccore.dll").is_file()), None)
            if runtime is not None:
                if os.name == "nt" and hasattr(os, "add_dll_directory"):
                    self._dll_handles.append(os.add_dll_directory(str(runtime)))
                # python-vlc needs this before import: ctypes loads libvlc.
                os.environ["PYTHON_VLC_LIB_PATH"] = str(runtime / "libvlc.dll")
                os.environ["PYTHON_VLC_MODULE_PATH"] = str(runtime)
                plugins = runtime / "plugins"
                if plugins.is_dir():
                    os.environ["VLC_PLUGIN_PATH"] = str(plugins)
            import vlc
            self._vlc = vlc
            self.instance = vlc.Instance("--no-video-title-show", "--quiet")
            if self.instance is None:
                raise RuntimeError(self._t("vlc_init"))
            self.player = self.instance.media_player_new()
            if self.player is None:
                raise RuntimeError(self._t("vlc_create"))
        except Exception as exc:
            raise RuntimeError(
                self._t("vlc_missing", details=exc)
            ) from exc

    def open(self, filename: str, surface) -> None:
        self.ensure()
        path = Path(filename)
        if not path.is_file():
            raise FileNotFoundError(filename)
        media = self.instance.media_new_path(str(path.resolve()))
        self.player.set_media(media)
        self.player.set_hwnd(int(surface.winId()))  # Windows video surface
        try:
            self.player.video_set_key_input(False)
            self.player.video_set_mouse_input(False)
        except Exception:
            pass
        self._ended = False
        result = self.player.play()
        if result == -1:
            raise RuntimeError(self._t("vlc_play"))
        self._timer.start()

    def _poll(self) -> None:
        if not self.player or self._ended:
            return
        try:
            state = self.player.get_state()
            if state == self._vlc.State.Ended:
                self._ended = True
                self._timer.stop()
                self.ended.emit()
                return
            if state == self._vlc.State.Error:
                self._ended = True
                self._timer.stop()
                self.error.emit(self._t("vlc_error"))
                return
            current = max(0, int(self.player.get_time()))
            length = max(0, int(self.player.get_length()))
            self.progressed.emit(current, length, self.is_playing)
        except Exception as exc:
            self._ended = True
            self._timer.stop()
            self.error.emit(self._t("vlc_engine_error", details=exc))

    def toggle_pause(self) -> None:
        if self.player:
            self.player.pause()

    def seek(self, target_ms: int) -> None:
        if self.player and self.player.is_seekable():
            self.player.set_time(max(0, target_ms))

    def rate(self, value: float) -> bool:
        return bool(self.player and self.player.set_rate(value) == 0)

    def volume(self, value: int) -> None:
        if self.player:
            self.player.audio_set_volume(max(0, min(200, value)))

    def current_volume(self) -> int:
        return int(self.player.audio_get_volume()) if self.player else 80

    def toggle_mute(self) -> bool:
        if not self.player:
            return False
        value = not bool(self.player.audio_get_mute())
        self.player.audio_set_mute(value)
        return value

    def audio_tracks(self) -> list[tuple[int, str]]:
        if not self.player:
            return []
        return self._tracks(self.player.audio_get_track_description())

    def subtitle_tracks(self) -> list[tuple[int, str]]:
        if not self.player:
            return []
        return self._tracks(self.player.video_get_spu_description())

    @staticmethod
    def _tracks(raw) -> list[tuple[int, str]]:
        entries = []
        for item in raw or []:
            try:
                ident, name = item[0], item[1]
                entries.append((int(ident), name.decode("utf-8", "replace")
                                if isinstance(name, bytes) else str(name)))
            except (TypeError, ValueError, IndexError):
                continue
        return entries

    def select_audio(self, ident: int) -> None:
        if self.player:
            self.player.audio_set_track(ident)

    def select_subtitle(self, ident: int) -> None:
        if self.player:
            self.player.video_set_spu(ident)

    def external_subtitle(self, path: str) -> None:
        if self.player:
            self.player.video_set_subtitle_file(path)

    def aspect(self, ratio: str | None) -> None:
        if self.player:
            self.player.video_set_aspect_ratio(ratio)

    def snapshot(self, path: str) -> bool:
        return bool(self.player and self.player.video_take_snapshot(0, path, 0, 0) == 0)

    def end(self) -> None:
        self._timer.stop()
        self._ended = True
        if self.player:
            try:
                self.player.stop()
                self.player.release()
            except Exception:
                pass
        self.player = None
        self.instance = None
        self._vlc = None
