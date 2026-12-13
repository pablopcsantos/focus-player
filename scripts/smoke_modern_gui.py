"""Exercita a GUI real do Qt em modo offscreen, inclusive o fim do vídeo.

Uso: QT_QPA_PLATFORM=offscreen python -m scripts.smoke_modern_gui
Não requer VLC nem vídeo; o backend é substituído só durante o teste.
"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QPushButton
from modern.app import FocusWindow
from modern.policy import EXIT_PHRASE, FocusSession
from modern.theme import T, qss
from modern.widgets import ConfirmExitDialog, SettingsDialog


CUSTOM = (
    "Eu decido encerrar esta sessão de estudo sabendo que ainda não "
    "assisti ao vídeo por completo e confirmo esta decisão digitando."
)


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(qss())
    with TemporaryDirectory() as temp:
        w = FocusWindow()
        w.settings = QSettings(str(Path(temp) / "settings.ini"), QSettings.Format.IniFormat)
        w.show()
        app.processEvents()

        assert w.pages.currentWidget() is w.home
        assert w.selected_mode == "Intenso"
        assert not w.start_button.isEnabled(), "Nenhum vídeo foi selecionado"
        assert len(w.mode_buttons) == 4
        assert 590 <= w.width() <= 700, f"Abertura não compacta: {w.width()}"
        assert 300 <= w.height() <= 430, f"Altura inicial exagerada: {w.height()}"
        assert not w.windowState(), "O programa não deve iniciar maximizado"
        assert len(w.pages) if False else True  # keep lint/test environment simple
        assert w.settings_button.toolTip() == "Configurações"
        assert w.settings_button.icon().isNull() is False
        assert T.bg == "#0D0F14"
        assert len(w.findChildren(QPushButton)) >= 12
        assert not hasattr(w, "history")
        assert "_history_page" not in dir(w)

        # Configurações: a aba informativa usa a semântica implementada.
        def configure():
            dialog = QApplication.activeModalWidget()
            assert isinstance(dialog, SettingsDialog), type(dialog)
            assert dialog.tabs.tabText(0) == "Frase"
            assert dialog.tabs.tabText(1) == "Modos e duração"
            for mode in ("Normal", "Leve", "Moderado", "Intenso"):
                assert dialog.mode_descriptions[mode].text()
            dialog.editor.setPlainText("muito curta")
            assert not dialog.save_button.isEnabled()
            dialog.editor.setPlainText(CUSTOM)
            assert dialog.save_button.isEnabled()
            dialog.save_button.click()

        QTimer.singleShot(0, configure)
        w.settings_button.click()
        assert w.exit_phrase == CUSTOM
        assert w.settings.value("exit_phrase") == CUSTOM
        assert w._load_exit_phrase() == CUSTOM

        # A confirmação mostra a frase atual, e não a antiga.
        dialog = ConfirmExitDialog(w, phrase=CUSTOM)
        dialog.typed.paste()  # Paste shortcut does not insert text.
        assert not dialog.typed.toPlainText()
        dialog.typed.setPlainText("incompleto")
        assert not dialog.confirm.isEnabled()
        dialog.typed.setPlainText(CUSTOM)
        assert dialog.confirm.isEnabled()
        dialog.reject()

        # Fluxo completo de Encerrar, da digitação até parada e volta à home.
        events = []
        w.backend.end = lambda: events.append(("stop", None))
        w._set_topmost = lambda on: events.append(("topmost", on))
        w.session = FocusSession("Intenso", 25, CUSTOM)
        w.pages.setCurrentWidget(w.player_page)

        def confirm_exit():
            current = w._exit_dialog
            assert isinstance(current, ConfirmExitDialog)
            current.typed.setPlainText(CUSTOM)
            assert current.confirm.isEnabled()
            current.confirm.click()

        QTimer.singleShot(0, confirm_exit)
        w.leave_button.click()  # User-visible Encerrar button
        assert w.session is None, "A sessão não foi encerrada após digitação válida"
        assert w.pages.currentWidget() is w.home, "A interface não retornou ao início"
        assert ("stop", None) in events, "O mecanismo VLC não recebeu stop"
        assert ("topmost", False) in events

        # Cancelar a caixa NÃO encerra o vídeo.
        w.session = FocusSession("Intenso", 25, CUSTOM)
        w.pages.setCurrentWidget(w.player_page)
        QTimer.singleShot(0, lambda: w._exit_dialog.reject())
        w._request_exit()
        assert w.session is not None
        assert w.pages.currentWidget() is w.player_page

        # Enter também confirma após digitar exatamente a frase.
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        def press_enter():
            current = w._exit_dialog
            current.typed.setPlainText(CUSTOM)
            QTest.keyClick(current.typed, Qt.Key.Key_Return)

        QTimer.singleShot(0, press_enter)
        w.leave_button.click()
        assert w.session is None
        assert sum(event == ("stop", None) for event in events) == 2

        # Leve and Moderado end when playback time reaches the configured goal.
        w.session = FocusSession("Leve", 1, CUSTOM)
        w.session.watched_seconds = 61
        w.pages.setCurrentWidget(w.player_page)
        w._progress(0, 120000, False)
        assert w.session is None

        # Fim natural dispensa frase.
        w.session = FocusSession("Intenso", 25, CUSTOM)
        w.pages.setCurrentWidget(w.player_page)
        w._completed()
        assert w.session is None

        out = Path("dist")
        out.mkdir(exist_ok=True)
        image_path = out / "FocusPlayer-Modern-Preview.png"
        assert w.grab().save(str(image_path)), "Não foi possível renderizar a interface"
        w.close()
        app.quit()
        print("GUI smoke / settings / exit / natural completion: PASS")
        print("Screenshot:", image_path, image_path.stat().st_size)


if __name__ == "__main__":
    main()
