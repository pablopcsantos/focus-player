# Focus Player Modern · Prévia PySide6

Nova interface **grafite profundo**, baseada no prompt `prompt_design_moderno_python.md` fornecido pelo usuário. Reutiliza a lógica de estudo e o motor **libVLC**, mas não substitui silenciosamente o player Win32 já instalado.

## Design

- Barras de título escuras no Windows 11 pelo DWM, quando disponíveis.
- Fundo grafite `#0D0F14` com discretas manchas azul-petróleo; painéis `#151922`; cartões `#1C212B`.
- Uma cor de destaque: verde-limão suave `#D7F178` com texto escuro.
- Pílulas e cartões arredondados, fontes Segoe UI Variable/Segoe UI, ícones SVG outline consistentes.
- QSS centralizado em `modern/theme.py`. Dimensões e cores reaproveitáveis, sem widgets Win32 antiquados e sem gradientes de botão exagerados.
- Tela de preparação minimalista com vídeo, modo, duração e iniciar; Histórico/Configurações no topo. Na reprodução, vídeo predominante com linha do tempo, velocidade, áudio e legendas.
- Diálogo próprio para encerramento, exigindo reescrever a frase longa sem colagem.

## Como executar no Windows 11 Home

É necessária a instalação de **Python 3.11+ x64** e **VLC 3.x x64**. Abra `Iniciar-FocusPlayer-Moderno.cmd`: o script cria uma pasta `.venv` e instala PySide6 e python-vlc **nessa pasta**, sem alterar o player antigo. A primeira execução requer internet.

Alternativamente:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m modern.app
```

Para criar um executável independente de Python, no próprio Windows, use `Compilar-EXE-Moderno.cmd` (PyInstaller). O EXE também necessita do VLC instalado. Um pacote compilado só deve ser anunciado como validado depois que o job Windows correspondente passar.

## Regras de foco e diferenças da versão Win32

- Modo **Intenso**: tela cheia com prioridade de janela **sempre no topo**. Uma meta de tempo não encerra antecipadamente um vídeo.
- Encerramento voluntário: exige redigitar toda a frase, inclusive acentos/pontuação; comandos comuns de colar estão bloqueados. **Ctrl+Alt+Del** e recuperação do Windows permanecem.
- Em modos de foco, barra de progresso não pode saltar além do trecho já assistido.
- Controles de vídeo: selecionar arquivo, reproduzir/pausar, buscar, volume 0–200%, mudo, velocidade 0,25–4x, selecionar faixas/legendas, abrir legendas externas somente no modo Normal, mudar proporção, capturar quadro.
- Histórico separado em `%LOCALAPPDATA%\FocusPlayer\Modern\history.jsonl`; preferências via QSettings.
- **Limitação relevante:** esta prévia ainda **não integra o desktop Win32 separado nem o Job Object de processos filhos** utilizado em `FocusPlayer-Foco.exe`. **Não execute `FocusPlayer-Foco.exe` supondo que ele iniciará a interface PySide6**. A versão Win32 continua preservada como fallback para usar o isolamento dedicado. Nem a interface nova nem a antiga oferecem bloqueio inviolável de outros processos.

## Estrutura

`modern/theme.py`: tokens e estilos QSS.
`modern/icons.py`: ícones SVG sem bibliotecas extras.
`modern/widgets.py`: superfícies, botões e confirmação por frase.
`modern/policy.py`: regras puras de estudo, intervalos, busca e saída.
`modern/player.py`: adaptador python-vlc/lav.
`modern/app.py`: páginas e interações PySide6.
`focus_modern.py`: entry point para construção de EXE.

## Verificação

O GitLab CI verifica sintaxe e regras com Python e produz um ZIP portátil **de código-fonte com lançador**. Ele é diferente do executável Win32 gerado pelo job `portable-package`. Um build Windows com PyInstaller é oferecido separadamente, sujeito à disponibilidade do runner.

Informações oficiais:
- Qt for Python / Qt Widgets: https://doc.qt.io/qtforpython-6/
- python-vlc: https://python-vlc.readthedocs.io/
- GitLab Windows runners: https://docs.gitlab.com/ci/runners/hosted_runners/windows/

A licença de distribuição Qt LGPL e dos binários VLC deve ser revisada antes de distribuir um instalador com DLLs incluídas; a prévia usa bibliotecas instaladas separadamente.

## Atualização — início reduzido e frase editável

A tela de preparação do **Focus Player Modern** foi reduzida a **Vídeo**, **Modo**, **Duração**, **Iniciar**, com **Histórico** e **Configurações** discretos no topo. Não há mais textos promocionais, avisos decorativos, barras de navegação extensas nem cartões redundantes.

Em **Configurações**, escolha a frase de encerramento antecipado. Pode editá-la livremente entre **40 e 500 caracteres**, restaurar o padrão ou cancelar sem salvar. O texto é normalizado para uma linha e persistido localmente no **QSettings** (`FocusPlayer / Modern`), para as próximas execuções. Cada sessão memoriza a frase vigente quando começou, impedindo inconsistências. A janela de encerramento mostra a frase configurada e exige uma digitação exata sem colagem. Após digitá-la, é possível clicar **Encerrar sessão** ou pressionar **Enter** para confirmar.

**Correção da falha relatada:** o código tentava avaliar `QDialog.DialogCode.Accepted` sem importar `QDialog`. Isso provocava `NameError` depois que o usuário confirmava a frase e deixava a reprodução ativa. O import foi incluído, e testes reais da GUI verificam a confirmação, a parada do backend, o registro e o retorno à preparação. A falha de gravação do histórico também não deve mais interromper a finalização.

**Segurança:** a frase dificulta a saída impulsiva, mas não bloqueia Ctrl+Alt+Del nem a recuperação do Windows. A tela de Configurações não pode ser aberta com uma sessão em andamento.

