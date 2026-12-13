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

VELOCIDADE ESTILO VLC: arraste o slider de 0,25x a 4,00x;
1,00x fica no centro. Clique no indicador numerico para menu de taxas.
Os botoes -/+ fazem ajustes finos de 0,10x, com Shift de 0,25x.
Atalho '=' restaura 1x. O programa lembra a velocidade selecionada.
FocusPlayer.ico: icone personalizado que tambem esta embutido nos EXEs.

SAIDA ANTECIPADA: clicar em ENCERRAR, pressionar Esc ou fechar a
janela exige DIGITAR POR INTEIRO uma frase longa, sem colar texto.
A frase e exibida na janela de confirmacao. Quando o video termina
naturalmente, nenhuma frase e necessaria. Ctrl+Alt+Del continua
disponivel para recuperacao do Windows.

FUNCOES VLC: linha do tempo com posicao e duracao real, reproduzir,
pausar, retroceder, volume 0-200%, mute, faixas de audio, legendas
embutidas, legendas externas (*.srt/*.ass) no modo nao intenso,
captura de imagem (F12) em Imagens/FocusPlayer, proporcao 16:9/4:3,
atraso de legenda +/- 0,1s, navegacao de
capitulos (Page Up/Down) e tela cheia (F11) no modo normal.
Durante foco, seek apenas permite voltar ou ir ate o ponto ja
assistido. Avanco por capitulo tambem fica restrito no modo foco.

NOVA INTERFACE: modos apresentados em cartões e durações rápidas
de 15, 25, 45 e 60 minutos, com edição manual disponível.
JOB OBJECT: o launcher limita processos filhos do player, mas programas
iniciados pelo Windows fora desse processo não são bloqueados.
Ferramentas/: diagnóstico Windows somente leitura e gerador de proposta
AppLocker em AUDITORIA. Nenhum script implanta bloqueios por padrão.
Ferramentas/ traz uma proposta mais restritiva por usuário (AUDITORIA):
New-FocusStrictAuditPolicy.ps1 e AppLocker-FocusAudit.template.xml.
Consulte Ferramentas/ETAPA-2-BLOQUEIO-APPS.md e rode o diagnóstico.
NENHUM script aplica ou ativa políticas. O desktop separado NÃO é
um bloqueio de execução global. Nao aplique a proposta AppLocker sem
ensaios, auditoria e conta administrativa de recuperacao.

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
    z.write("docs/TESTES-WINDOWS-HOME.md","TESTES-WINDOWS-HOME.md")
    z.write("scripts/Diagnostico-ControleApps.ps1","Ferramentas/Diagnostico-ControleApps.ps1")
    z.write("scripts/Diagnosticar-FocusPlayer.cmd","Diagnosticar-FocusPlayer.cmd")
    z.write("scripts/Verificar-Politicas-Windows.ps1","Ferramentas/Verificar-Politicas-Windows.ps1")
    z.write("docs/DIAGNOSTICO-WINDOWS-11-HOME.md","Ferramentas/DIAGNOSTICO-WINDOWS-11-HOME.md")
    z.write("scripts/New-FocusAuditPolicy.ps1","Ferramentas/New-FocusAuditPolicy.ps1")
    z.write("scripts/Test-FocusAuditPolicy.ps1","Ferramentas/Test-FocusAuditPolicy.ps1")
    z.write("scripts/New-FocusStrictAuditPolicy.ps1","Ferramentas/New-FocusStrictAuditPolicy.ps1")
    z.write("scripts/Get-FocusAppLockerEvents.ps1","Ferramentas/Get-FocusAppLockerEvents.ps1")
    z.write("security/AppLocker-FocusAudit.template.xml","Ferramentas/AppLocker-FocusAudit.template.xml")
    z.write("docs/ETAPA-2-BLOQUEIO-APPS.md","Ferramentas/ETAPA-2-BLOQUEIO-APPS.md")
    z.write("docs/APPLOCKER-AUDITORIA.md","Ferramentas/APPLOCKER-AUDITORIA.md")
    z.writestr("LEIA-ME.txt",readme)
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
(root/"SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n")
print(f"Created {archive}: {archive.stat().st_size} bytes")
