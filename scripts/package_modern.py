"""Cria artefato testável da UI moderna, SEM fingir ser um EXE pronto."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

root = Path("dist")
root.mkdir(exist_ok=True)
output = root / "FocusPlayer-Modern-Qt-Preview.zip"
files = (
    "focus_modern.py",
    "modern/__init__.py",
    "modern/theme.py",
    "modern/icons.py",
    "modern/widgets.py",
    "modern/windows.py",
    "modern/policy.py",
    "modern/i18n.py",
    "modern/player.py",
    "modern/app.py",
)
with ZipFile(output, "w", ZIP_DEFLATED) as bundle:
    for name in files:
        bundle.write(name, name)
    bundle.write("modern/requirements.txt", "requirements.txt")
    bundle.write("modern/Iniciar-FocusPlayer-Moderno.cmd", "Iniciar-FocusPlayer-Moderno.cmd")
    bundle.write("modern/Compilar-EXE-Moderno.cmd", "Compilar-EXE-Moderno.cmd")
    bundle.write("modern/README.md", "LEIA-ME-MODERNO.md")
    bundle.write("assets/focus-player.ico", "modern/assets/focus-player.ico")

digest = hashlib.sha256(output.read_bytes()).hexdigest()
(root / "SHA256SUMS-modern.txt").write_text(
    f"{digest}  {output.name}\n", encoding="utf-8"
)
print("Created", output, "size", output.stat().st_size)
