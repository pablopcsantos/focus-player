from pathlib import Path
import hashlib
import zipfile

root=Path("dist")
root.mkdir(exist_ok=True)
files=[Path("build/FocusPlayer.exe"),Path("build/FocusPlayer-Foco.exe")]
for f in files:
    assert f.is_file() and f.stat().st_size>0, f"Arquivo ausente: {f}"
readme="""FOCUS PLAYER - WINDOWS x64 - PREVIA TECNICA

Requer VLC 3.x de 64 bits instalado (libVLC).
Extraia ambos os EXEs para a mesma pasta.

FocusPlayer.exe: modo comum.
FocusPlayer-Foco.exe: escolhe o video no desktop normal, cria outro desktop e inicia o player nele.
O Explorador e as janelas normais ficam no desktop original.

VELOCIDADE: controles na barra inferior de 0,25x a 4x. Clique no valor
para restaurar 1x. O programa lembra a ultima velocidade selecionada.
FocusPlayer.ico: icone personalizado que tambem esta embutido nos EXEs.

IMPORTANTE:
- O modo desktop separado nao e uma politica de controle de aplicativos.
- Nao garante bloqueio absoluto; Ctrl+Alt+Del e mecanismos de recuperacao
  do Windows permanecem disponiveis.
- Se houver problemas, use Ctrl+Alt+Del para acessar as opcoes do Windows
  (incluindo sair da conta). Ao fechar o player, o launcher tenta restaurar
  o desktop original.
- Teste primeiro em uma conta de usuario separada e salve seu trabalho.
- O player permite selecionar arquivos; nao execute programas desconhecidos.
- Nao requer direitos administrativos nem altera o shell do Windows.
- O launcher ainda nao foi validado em um computador Windows real.
"""
archive=root/"FocusPlayer-Windows-x64.zip"
with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(f,f.name)
    z.write("assets/focus-player.ico","FocusPlayer.ico")
    z.writestr("LEIA-ME.txt",readme)
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
(root/"SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n")
print(f"Created {archive}: {archive.stat().st_size} bytes")
