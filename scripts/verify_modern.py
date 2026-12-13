"""Valida integridade do ZIP moderno com os componentes mínimos."""
from pathlib import Path
from zipfile import ZipFile
import hashlib

name = "FocusPlayer-Modern-Qt-Preview.zip"
archive = Path("dist") / name
assert archive.is_file() and archive.stat().st_size > 1000
with ZipFile(archive) as bundle:
    assert bundle.testzip() is None
    contents = set(bundle.namelist())
    required = {
        "focus_modern.py", "modern/app.py", "modern/theme.py", "modern/icons.py",
        "modern/player.py", "modern/policy.py", "modern/i18n.py", "modern/widgets.py", "modern/windows.py",
        "modern/assets/focus-player.ico",
        "Iniciar-FocusPlayer-Moderno.cmd", "Compilar-EXE-Moderno.cmd",
        "requirements.txt", "LEIA-ME-MODERNO.md",
    }
    assert required.issubset(contents), required - contents
    readme = bundle.read("LEIA-ME-MODERNO.md").decode("utf-8")
    assert "única implementação mantida" in readme
    assert "Português (Brasil), Español ou English" in readme
    assert "não é bloqueio global" in readme
    assert "Python 3.11+" in readme
    assert b"PySide6" in bundle.read("requirements.txt")
    icon_bytes = bundle.read("modern/assets/focus-player.ico")
    assert icon_bytes[:4] == b"\x00\x00\x01\x00", "Invalid Windows icon header"
    assert int.from_bytes(icon_bytes[4:6], "little") == 7, "Expected 7 icon sizes"
    assert b"\x89PNG\r\n\x1a\n" in icon_bytes, "Icon PNG frames absent"

checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
assert (Path("dist") / "SHA256SUMS-modern.txt").read_text(encoding="utf-8").strip() == f"{checksum}  {name}"
print("Verified", name, checksum)
