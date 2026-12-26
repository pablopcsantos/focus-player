"""End-to-end Qt UI smoke without a VLC decoder, rendered offscreen.

Tests selecting a file, locale switching, config persistence, topmost request,
typed exit confirmation, and a natural end. Generates a compact launcher PNG.
Run: QT_QPA_PLATFORM=offscreen python -m scripts.smoke_modern_gui
"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton
from modern.app import FocusWindow
from modern.i18n import default_exit_phrase, translate
from modern.policy import FocusSession
from modern.theme import T, qss
from modern.widgets import ConfirmExitDialog, SettingsDialog


CUSTOM = (
    "This deliberate exit confirmation is a long phrase typed by the "
    "student to end video playback before the content is complete."
)


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(qss())
    with TemporaryDirectory() as temp:
        w = FocusWindow()
        w.settings = QSettings(str(Path(temp) / "settings.ini"), QSettings.Format.IniFormat)
        w.language = "pt-BR"
        w.exit_phrase = default_exit_phrase("pt-BR")
        w._retranslate_ui()
        w.show()
        app.processEvents()
        assert w.windowTitle() == "FocusPlayer"
        for locale in ("pt-BR", "es", "en"):
            for key in ("settings_title", "dialog_exit_title"):
                assert translate(locale, key).endswith("FocusPlayer")
        assert w.pages.currentWidget() is w.home
        assert 505 <= w.width() <= 690, w.width()
        assert 245 <= w.height() <= 390, w.height()
        assert not w.isMaximized() and not w.isFullScreen()
        assert w.tracks.text() == "Faixas de áudio"
        assert w.timeline.minimumHeight() >= 26
        assert w.settings_button.toolTip() == "Configurações"
        assert not w.start_button.isEnabled()
        assert not hasattr(w, "mode_buttons")
        assert not hasattr(w, "history")
        assert T.bg == "#0D0F14"
        assert len(w.findChildren(QPushButton)) >= 8

        from unittest.mock import patch
        with patch("modern.widgets.startup_state", return_value=(False, True)) as state:
            settings = SettingsDialog(w)
            settings.startup.setChecked(True)
            settings.reject()
            state.assert_called_once_with()
            settings = SettingsDialog(w)
            settings.startup.setChecked(True)
            state.return_value = (True, True)
            settings.save_button.click()
            state.assert_called_with(True)

        def change_to_es():
            dlg = QApplication.activeModalWidget()
            assert isinstance(dlg, SettingsDialog)
            assert dlg.tabs.count() == 3
            dlg.rewind_seconds.setValue(30)
            dlg.language_combo.setCurrentIndex(dlg.language_combo.findData("es"))
            assert dlg.heading.text() == "Configuración"
            assert dlg.editor.toPlainText() == default_exit_phrase("es")
            dlg.save_button.click()

        QTimer.singleShot(0, change_to_es)
        w.settings_button.click()
        assert w.language == "es"
        assert int(w.settings.value("rewind_seconds")) == 30
        assert "30" in w.rewind.toolTip()
        assert w.settings.value("language") == "es"
        assert w.choose_button.text() == "Abrir vídeo"
        assert w.exit_phrase == default_exit_phrase("es")

        def change_to_en():
            dlg = QApplication.activeModalWidget()
            assert isinstance(dlg, SettingsDialog)
            dlg.language_combo.setCurrentIndex(dlg.language_combo.findData("en"))
            assert dlg.heading.text() == "Settings"
            assert dlg.editor.toPlainText() == default_exit_phrase("en")
            dlg.editor.setPlainText("short")
            assert not dlg.save_button.isEnabled()
            dlg.editor.setPlainText(CUSTOM)
            assert dlg.save_button.isEnabled()
            dlg.save_button.click()

        QTimer.singleShot(0, change_to_en)
        w.settings_button.click()
        assert w.language == "en"
        assert w.exit_phrase == CUSTOM
        assert w.settings.value("exit_phrase") == CUSTOM
        assert w.start_button.text() == "Start"

        dialog = ConfirmExitDialog(w, phrase=CUSTOM, language="en")
        dialog.typed.paste()
        assert dialog.typed.toPlainText() == ""
        dialog.typed.setPlainText("not right")
        assert not dialog.confirm.isEnabled()
        dialog.typed.setPlainText(CUSTOM)
        assert dialog.confirm.isEnabled()
        assert dialog.confirm.text() == translate("en", "confirm_end")
        dialog.reject()

        # The only mode always requests fullscreen topmost playback.
        test_file = Path(temp) / "video.mp4"
        test_file.write_bytes(b"dummy-test-media")
        w._selected_file(str(test_file))
        events=[]
        w.backend.open = lambda path, surface: events.append(("open", path))
        w.backend.end = lambda: events.append(("stop", None))
        w._set_topmost = lambda enabled: events.append(("topmost", enabled))
        w.start_button.click()
        assert w.session is not None
        assert w.session.goal_minutes == 25
        assert w.session.exit_phrase == CUSTOM
        assert ("topmost", True) in events
        assert ("open", str(test_file)) in events
        assert w.pages.currentWidget() is w.player_page

        from unittest.mock import Mock
        w.backend.player = Mock()
        w.backend.player.get_time.return_value = 45000
        w.backend.player.set_rate.return_value = 0
        w.session.max_seen_ms = 45000
        w.rewind.click()
        w.backend.player.set_time.assert_called_with(15000)
        w.faster.click()
        w.backend.player.set_rate.assert_called_with(1.05)
        w.slower.click()
        assert w.speed_label.text() == "1.00×"
        for limit, button in ((25, w.slower), (400, w.faster)):
            w.speed.setValue(limit)
            button.click()
            assert w.speed.value() == limit
        w.speed.setValue(100)
        w.backend.player = None
        w.session.watched_seconds = 1600  # Goal reached: still playing.
        w._progress(5000, 7000000, True)
        assert w.session is not None

        # Wrong phrase keeps video active, Cancel also keeps video active.
        QTimer.singleShot(0, lambda: w._exit_dialog.reject())
        w.leave_button.click()
        assert w.session is not None

        def typed_exit():
            dlg = w._exit_dialog
            assert isinstance(dlg, ConfirmExitDialog)
            assert dlg.language == "en"
            dlg.typed.setPlainText(CUSTOM)
            dlg.confirm.click()

        QTimer.singleShot(0, typed_exit)
        w.leave_button.click()
        assert w.session is None
        assert w.pages.currentWidget() is w.home
        assert ("stop", None) in events
        assert ("topmost", False) in events
        assert w.width() <= 690 and w.height() <= 390, (w.width(), w.height())

        # Natural completion never asks for a phrase.
        w.session = FocusSession(0, CUSTOM)
        w.pages.setCurrentWidget(w.player_page)
        w._completed()
        assert w.session is None

        Path("dist").mkdir(exist_ok=True)
        target = Path("dist/FocusPlayer-Modern-Preview.png")
        assert w.grab().save(str(target))
        w.close()
        app.quit()
        print("GUI SMOKE PASS: compact startup, locales, phrase, topmost, goal, exit")
        print(target, target.stat().st_size)


if __name__ == "__main__":
    main()
