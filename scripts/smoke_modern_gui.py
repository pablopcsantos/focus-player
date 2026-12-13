"""Renderização inicial de widgets PySide6 sem abrir vídeo ou libVLC.

Uso: QT_QPA_PLATFORM=offscreen python scripts/smoke_modern_gui.py
Em runner Windows, salva PNG em dist para validar geometria/tema.
"""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton
from modern.app import FocusWindow
from modern.policy import EXIT_PHRASE
from modern.theme import T, qss
from modern.widgets import ConfirmExitDialog


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(qss())
    w = FocusWindow()
    w.show()
    app.processEvents()
    assert w.home.isVisible(), "A página inicial não aparece"
    assert w.selected_mode == "Intenso", "Modo Intenso não carregou"
    assert not w.start_button.isEnabled(), "Não pode iniciar sem escolher vídeo"
    assert len(w.mode_buttons) == 4
    assert w.sidebar.width() >= 220
    assert w.width() >= 1060
    assert T.bg.startswith("#0D")
    buttons = w.findChildren(QPushButton)
    assert len(buttons) >= 12, "Controles modernos ausentes"
    dlg = ConfirmExitDialog(w)
    dlg.typed.setPlainText("incompleto")
    assert not dlg.confirm.isEnabled()
    dlg.typed.setPlainText(EXIT_PHRASE)
    assert dlg.confirm.isEnabled()
    dlg.reject()
    Path("dist").mkdir(exist_ok=True)
    img = Path("dist/FocusPlayer-Modern-Preview.png")
    assert w.grab().save(str(img)), "Não foi possível renderizar screenshot"
    w.close()
    app.quit()
    print("GUI smoke passed; preview saved:", img, img.stat().st_size)


if __name__ == "__main__":
    main()
