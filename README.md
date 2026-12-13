# Focus Player

## Nova interface escura: Focus Player Modern (prévia Qt)

Foi criada uma **nova interface PySide6/Qt**, baseada nas diretrizes do prompt de design enviado pelo usuário. O objetivo é abandonar os controles rudimentares Win32, com tema grafite profundo, superfícies em camadas, ícones SVG outline, QSS e componentes reutilizáveis. Não é uma simples alteração de cores no EXE anterior.

O job `modern-package` produz `FocusPlayer-Modern-Qt-Preview.zip`, com código e lançador `Iniciar-FocusPlayer-Moderno.cmd`; requer Python 3.11+ e VLC 3.x x64. O job **manual** `modern-windows-exe` oferece a tentativa de empacotamento PyInstaller em um runner Windows (beta); só considere o EXE validado quando o job terminar com sucesso. A versão Win32 existente continua distribuída no job `portable-package`.

A prévia Qt reproduz vídeo com libVLC, oferece linha do tempo, velocidade/volume, faixas e legendas, histórico e modo Intenso topmost com digitação de frase longa para encerrar. **Ela ainda não possui o desktop Win32 separado nem o Job Object do antigo `FocusPlayer-Foco.exe`**. Não afirmar que a proteção é equivalente. Veja `modern/README.md` e `docs/GUI-FOCUS-DARK.md`.

---


Reprodutor de vídeos para **Windows 11/10 x64** com uma experiência de concentração e modo opcional de **desktop Win32 separado**, desenvolvido em C (Win32 + libVLC 3.x). Distribuição independente da Microsoft Store, por artefatos do GitLab.

> **Prévia técnica**: o modo dedicado isola a interface de reprodução das janelas normais do Windows, mas **não constitui bloqueio absoluto de aplicativos**. Os recursos de segurança e recuperação do Windows permanecem acessíveis.

## Baixar e executar

1. Na última pipeline aprovada da branch `main`, entre no job `portable-package` e baixe os artefatos.
2. Extraia o `dist/FocusPlayer-Windows-x64.zip`. Os executáveis e o ícone estarão no pacote.
3. Instale o **VLC 3.x de 64 bits** no Windows (ainda é necessário para carregar libVLC).
4. Execute `FocusPlayer.exe` para uso convencional; ou `FocusPlayer-Foco.exe` para abrir o seletor de vídeo na área de trabalho original e iniciar o player em desktop separado.
5. Salve seu trabalho antes de testar o modo dedicado. Se não conseguir restaurar a área de trabalho, utilize **Ctrl+Alt+Del** para sair da conta.

Os executáveis são compilados para x64 pelo GitLab CI usando MinGW-w64. O arquivo SHA256SUMS.txt permite conferir a integridade do ZIP.

## Experiência

- Painel de preparação redesenhado com cartões para os quatro níveis, seleção visual, durações rápidas de 15/25/45/60 minutos e entrada manual.
- Interface escura com identidade visual e ícone próprio (ICO multirresolução embutido no EXE e arquivo SVG de referência).
- Sessões de 0 (até o fim do vídeo) a 240 minutos; configuração lembrada por usuário.
- Quatro modos: Normal, Leve, Moderado e **Intenso (tela cheia sempre no topo)**. No desktop dedicado, o modo Intenso é utilizado por padrão e a opção de trocar fica desabilitada. No modo Intenso, o vídeo continua até terminar; a duração em minutos funciona como **meta**, não como encerramento antecipado.
- Botões visíveis para pausar/retomar, diminuir/aumentar a velocidade e restaurar 1x.
- Velocidades 0,25x, 0,50x, 0,75x, 1,00x, 1,25x, 1,50x, 1,75x, 2,00x, 2,50x, 3,00x e 4,00x, conforme suporte da mídia e libVLC.
- Atalhos: Espaço pausa, `+`/`-` alteram velocidade, setas ↑/↓ volume, ←/→ saltam 10s (avanço limitado conforme modo), Esc exige digitação da frase de encerramento.
- Barra de progresso e contagem local de interrupções.
- Histórico local de sessões em `%LOCALAPPDATA%\FocusPlayer\sessions.tsv`, sem envio a servidores.

## Desktop dedicado no Windows Home

O launcher utiliza `CreateDesktopW` e `SwitchDesktop`, sem exigir Windows Pro, Enterprise, permissões de administrador ou modificar o shell. Um Job Object limita a execução de processos **filhos do player**, mas não restringe aplicativos iniciados por outros processos do Windows. O vídeo é selecionado **antes** de entrar no ambiente dedicado, evitando o seletor de arquivos durante o foco. O launcher restaura o desktop original quando o player termina.

As janelas preexistentes do Explorador e de outros programas não aparecem no novo desktop. Porém, outros processos continuam ativos; esse recurso não substitui controle de execução, Assigned Access, AppLocker, políticas administrativas ou um ambiente de quiosque completo.

## Caminho para bloqueio de programas (AppLocker)

A partir de KB5024351, Windows 11 Home pode aplicar políticas AppLocker. Ainda não confirmamos a disponibilidade da administração das políticas no computador de destino nem a confiabilidade de reversão.

O ZIP inclui as ferramentas **sem aplicação de restrições** em `Ferramentas/`: `Diagnostico-ControleApps.ps1` (leitura) e `New-FocusAuditPolicy.ps1` (gera XML com `EnforcementMode="AuditOnly"`, sem instalar). Use-as apenas se optar por realizar os testes com uma conta Windows padrão de estudos separada de uma conta administrativa. As regras candidatas **ainda permitem Explorer na conta dedicada**, por necessidade de estudar a inicialização do shell. **Não são uma solução de bloqueio pronta.**

Veja `docs/APPLOCKER-AUDITORIA.md` no repositório e documentação oficial Microsoft.

## Compilação

Requisitos: CMake 3.21+, compilador C com suporte Windows x64 e compilador de recursos Windows (RC/windres). Exemplo com MinGW-w64:

```bash
cmake -S . -B build -G Ninja -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_BUILD_TYPE=Release
cmake --build build
```

Recursos e ícones embutidos em `assets/focus-player.ico` e `src/focus_player.rc.in`. O pipeline ainda não empacota as DLLs e plugins do VLC.

## Estado e próximos testes

**Compilação cruzada não substitui testes funcionais no Windows real.** Ainda precisam ser validados: controle de velocidade nos codecs usados, entrada/saída do desktop separado, recuperação após falhas, comportamento com múltiplos monitores, DPI, acessibilidade e mecanismos de troca de sessão do Windows.

Consulte `docs/REPRODUCAO-E-FOCO-HOME.md`, `docs/VALIDACAO-FOCO-WINDOWS-HOME.md` e `docs/SESSAO-RESTRITA.md` para o planejamento e as limitações. A integração com Shell Launcher é opcional e incompatível com Windows Home.

## Licenças

O código fonte do player é separado do runtime libVLC. A inclusão futura de DLLs e plugins exige auditoria das licenças de cada componente efetivamente distribuído.

## Próxima etapa: bloqueio real na conta dedicada (ainda não ativado)

Foi desenvolvido um **modelo AppLocker de auditoria restritiva** que simula, para uma **conta local padrão separada**, bloquear executáveis que não sejam o Focus Player ou componentes essenciais do logon. Todas as outras contas possuem regra `Allow *` no modelo; a conta de estudos tem uma regra `Deny *` com exceções explícitas. Ele **não é aplicado automaticamente e não constitui bloqueio funcional validado**. O Explorador de Arquivos continua como exceção necessária ao estudo do logon, e EXE não cobre scripts, DLLs ou apps empacotados.

O pacote ZIP inclui `Ferramentas/New-FocusStrictAuditPolicy.ps1` e o XML correspondente, o simulador `Test-FocusAuditPolicy.ps1`, o coletor local `Get-FocusAppLockerEvents.ps1` e orientações detalhadas em `Ferramentas/ETAPA-2-BLOQUEIO-APPS.md`. Nenhuma dessas ferramentas ativa regras, modifica serviços ou altera a conta do Windows. O recurso deve ser avaliado em conta de estudos, com administrador de recuperação e testes da configuração no Windows 11 Home antes de qualquer imposição.

### Diagnóstico simples de compatibilidade

No ZIP, clique duas vezes em `Diagnosticar-FocusPlayer.cmd` **fora da sessão dedicada**. Ele executa apenas o diagnóstico de leitura, mostra o resultado e salva um relatório em `%TEMP%\FocusPlayer-Diagnostico.txt`. Não requer instalar política AppLocker nem altera a configuração do Windows. A conta de estudos, o teste de restrição e a política de auditoria continuam como funcionalidades experimentais separadas.

## Versão nova — botões e velocidade semelhante ao VLC

Os controles são botões com gradientes, cantos arredondados, realce ao passar o mouse e indicação de foco de teclado. O painel utiliza os controles comuns v6 do Windows, e o reprodutor inclui **slider de velocidade** de 0,25x a 4,00x (posição central = 1x), **menu de velocidades predefinidas** ao clicar no indicador numérico e botões **−/+** para ajustes finos de 0,10x (Shift aumenta o passo para 0,25x). A tecla **=** restaura 1x; as preferências são persistentes. A libVLC pode não aplicar a velocidade solicitada para todos os formatos.

### Restrições no Windows 11 Home — resultado do diagnóstico

O relatório recebido confirmou **Windows CoreSingleLanguage 26H2, AppIDSvc parado (início manual), cmdlets AppLocker indisponíveis, CiTool presente e logs AppLocker habilitados**. Isso **não confirma capacidade de aplicar/reverter regras por usuário**, por isso o player não ativa políticas automaticamente. No pacote estão o diagnóstico e uma nova verificação **somente leitura** das políticas existentes. Consulte `Ferramentas/DIAGNOSTICO-WINDOWS-11-HOME.md`. A restrição efetiva de todos os aplicativos permanece **pendente de um mecanismo gerenciado e testado em conta dedicada**.

## Sobreposição sempre visível — Windows Home

No modo **Intenso** (também ativado automaticamente pelo `FocusPlayer-Foco.exe`), a janela de reprodução cobre toda a área virtual de monitores, sem bordas e com prioridade `WS_EX_TOPMOST`. O `SetWindowPos(HWND_TOPMOST)` confirma a prioridade. A janela pode permanecer acima de **aplicativos comuns**, mesmo quando eles recebem foco. A aplicação acompanha uma mudança de resolução/displays e remove `HWND_TOPMOST` ao terminar ou encerrar o vídeo.

O vídeo segue até seu fim normal, independentemente de atingir a meta de minutos configurada. **Esc**, fechar a janela e o botão **Encerrar** abrem o diálogo que exige digitação manual da frase longa. Em emergência, o Windows mantém **Ctrl+Alt+Del** e outros mecanismos de recuperação do sistema. Falha de reprodução ou espera superior a 30 segundos também encerra a janela. O Windows conserva mecanismos como **Ctrl+Alt+Del**, e outras janelas topmost podem aparecer acima. Isso **não** é controle de execução de processos, bloqueio inviolável, nem alteração de políticas do Windows.

A implementação exige validação manual no Windows 11 Home, especialmente com Alt+Tab, teclas Win, gerenciador de tarefas, múltiplos monitores, suspensão/retorno e encerramento do player.

## Encerramento consciente e funcionalidades VLC

Ao clicar **Encerrar**, pressionar **Esc** ou fechar a janela, o aplicativo apresenta a frase:

> Eu escolho encerrar este vídeo antes do fim e reconheço que estou interrompendo conscientemente meu compromisso de concentração e estudo.

O botão de confirmação só é habilitado após digitar **exatamente** o conteúdo, inclusive acentos e pontuação. O campo bloqueia colagem pelo menu, Ctrl+V e Shift+Insert; a frase pode ser digitada manualmente ou a janela cancelada. A saída antecipada é registrada como interrupção. Se o vídeo terminar normalmente enquanto o diálogo estiver aberto, o app fecha o diálogo e conclui a sessão. O Windows continua oferecendo mecanismos externos de recuperação, inclusive Ctrl+Alt+Del; o modo não é inviolável.

O player agora possui controles básicos comparáveis ao VLC 3.x: linha do tempo com duração e posição reais (arrastar para buscar), pausa/retomar, voltar 10 segundos, velocidade variável, mute e volume 0–200%, seleção de faixas de áudio e legendas embutidas, abertura de legendas externas no modo não Intenso, captura de quadro em `Imagens\\FocusPlayer`, capítulos (Page Up/Down), tela cheia (F11 nos modos não intensos) e atalhos de teclado.

**Restrição importante:** em modos de concentração, a barra de progresso só pode avançar até a posição máxima anteriormente assistida; saltar para capítulo seguinte também fica bloqueado. O modo Normal permite navegar livremente. Alguns vídeos não disponibilizam capítulos, legendas, duração definida ou capacidade de seek.

## Biblioteca moderna de interface

A UI ainda é Win32 com controles visuais nativos e biblioteca **uxtheme** para temas. A arquitetura aprovada para a próxima evolução visual é o **WinUI 3 / Fluent Design**. Seu plano de migração está em `docs/MIGRACAO-INTERFACE-WINUI3.md`. **O player atual ainda não foi convertido para WinUI 3**; isso exigirá extrair o núcleo libVLC e compilar um frontend em C# ou C++/WinRT com pipeline Windows.


## Atualização — início reduzido e frase editável

A tela de preparação do **Focus Player Modern** foi reduzida a **Vídeo**, **Modo**, **Duração**, **Iniciar**, com **Histórico** e **Configurações** discretos no topo. Não há mais textos promocionais, avisos decorativos, barras de navegação extensas nem cartões redundantes.

Em **Configurações**, escolha a frase de encerramento antecipado. Pode editá-la livremente entre **40 e 500 caracteres**, restaurar o padrão ou cancelar sem salvar. O texto é normalizado para uma linha e persistido localmente no **QSettings** (`FocusPlayer / Modern`), para as próximas execuções. Cada sessão memoriza a frase vigente quando começou, impedindo inconsistências. A janela de encerramento mostra a frase configurada e exige uma digitação exata sem colagem. Após digitá-la, é possível clicar **Encerrar sessão** ou pressionar **Enter** para confirmar.

**Correção da falha relatada:** o código tentava avaliar `QDialog.DialogCode.Accepted` sem importar `QDialog`. Isso provocava `NameError` depois que o usuário confirmava a frase e deixava a reprodução ativa. O import foi incluído, e testes reais da GUI verificam a confirmação, a parada do backend, o registro e o retorno à preparação. A falha de gravação do histórico também não deve mais interromper a finalização.

**Segurança:** a frase dificulta a saída impulsiva, mas não bloqueia Ctrl+Alt+Del nem a recuperação do Windows. A tela de Configurações não pode ser aberta com uma sessão em andamento.


## Interface Qt compacta e configuração dos modos

O **Focus Player Modern** abre em janela pequena (~615 × 316 px, sujeita ao escalonamento de tela), sem título repetido na página e **sem a funcionalidade Histórico**. Permanecem: selecionar vídeo, modo, duração, iniciar e Configurações (ícone de sliders). O player se expande na reprodução e restaura a pequena janela ao terminar. Configurações possui abas **Frase** e **Modos e duração**, com explicações específicas dos quatro modos e do tratamento do tempo.

**Identidade visual:** `assets/focus-player.svg` usa grafite `#151922`, lima suave `#D7F178` e `#F2F3F5`; `scripts/build_icon.py` gera o ICO multirresolução para os artefatos. Os executáveis antigos continuam na CI separados do frontend Qt.
