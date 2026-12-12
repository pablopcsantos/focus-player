from pathlib import Path
import hashlib
import zipfile

root = Path("dist")
root.mkdir(exist_ok=True)
exe = Path("build/FocusPlayer.exe")
assert exe.is_file() and exe.stat().st_size > 0
readme = """FOCUS PLAYER - WINDOWS x64 - VERSAO DE DESENVOLVIMENTO

Este programa e independente da Microsoft Store.
Para executar, instale o VLC 3.x de 64 bits (libVLC).
Extraia o ZIP e abra FocusPlayer.exe.

IMPORTANTE: O modo foco atual NAO bloqueia o uso de outros programas,
pastas, Explorador de Arquivos ou atalhos do Windows. Para isolamento
real e necessario configurar uma sessao de quiosque/restrita do Windows
por um administrador, com recuperacao e saida de emergencia.

Este pacote NAO inclui libVLC nem plugins VLC.
Nao e um instalador nem uma versao de bloqueio garantido.
"""
archive = root / "FocusPlayer-Windows-x64.zip"
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(exe, "FocusPlayer.exe")
    z.writestr("LEIA-ME.txt", readme)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(root / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n")
print(f"Created {archive}: {archive.stat().st_size} bytes")
