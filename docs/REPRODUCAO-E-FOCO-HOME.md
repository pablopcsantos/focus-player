# Focus Player — experiência de reprodução e modo dedicado (Windows 11 Home)

## Como executar

O pacote de desenvolvimento contém dois programas: `FocusPlayer.exe` (modo convencional) e `FocusPlayer-Foco.exe` (desktop separado).

No **modo dedicado**, o seletor de vídeo abre **antes** da troca de desktop, na área de trabalho normal. Depois, o player recebe o caminho do arquivo pela linha de comando, sem disponibilizar outro seletor de pastas no desktop dedicado. Ao finalizar ou encerrar o vídeo e confirmar o resumo, o aplicativo sai e o launcher tenta restaurar o desktop original.

Nenhum dos modos impede totalmente novos processos, Ctrl+Alt+Del, ferramentas administrativas ou recuperação do Windows. Desktop separado ≠ política de execução de aplicativos.

## Velocidade

Os botões `-`, `velocidade atual`, `+` permitem velocidades 0,25x / 0,50x / 0,75x / 1x / 1,25x / 1,5x / 1,75x / 2x / 2,5x / 3x / 4x. Clique no valor para voltar a 1x. Os atalhos `+` e `-` também alteram a velocidade. A preferência é salva no registro por usuário.

Alguns arquivos, decodificadores ou protocolos podem não permitir a velocidade solicitada; o libVLC retornará erro nesse caso. Consulte: https://videolan.videolan.me/vlc-3.0/group__libvlc__media__player.html.

## Observações de teste

1. Salve o trabalho antes de usar o modo dedicado.
2. Instale VLC 3.x x64. Execute ambos os EXEs a partir da mesma pasta.
3. Escolha o arquivo no desktop convencional; confira se o diálogo não reaparece no desktop dedicado.
4. Confira os botões de velocidade, persistência, pausa e retorno à área de trabalho ao terminar ou encerrar.
5. Se o desktop não retornar, Ctrl+Alt+Del permite sair da conta.
6. Validar em Windows 11 Home 26H2, monitor múltiplo, DPI escalado, libVLC e falhas de reprodução.

Os pipelines de Linux fazem **compilação cruzada**, mas não simulam a sessão gráfica do Windows: um pipeline aprovado não garante funcionamento em tempo real.
