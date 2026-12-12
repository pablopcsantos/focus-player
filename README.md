# Focus Player

Reprodutor de vídeos para Windows, baseado na **libVLC**, com sessões voluntárias de foco. O projeto é gratuito e está em fase inicial de desenvolvimento.

## Objetivo

Reproduzir vídeos locais em tela cheia e ajudar o usuário a não interromper o estudo para alternar para outros programas. O modo de foco é **voluntário e reversível**: não há bloqueio global de teclado, de outros aplicativos ou dos recursos de segurança do Windows.

## Protótipo analisado

O protótipo fornecido (`FocoPlayer.zip`) é um programa Win32 em C que carrega a libVLC 3.x do VLC 64-bit previamente instalado. Ele usa um gancho global `WH_KEYBOARD_LL` para interceptar algumas teclas de alternância e uma janela `TOPMOST`. Essa abordagem **não é incluída** nesta base, por riscos de usabilidade, acessibilidade, recuperação de falhas e certificação da Microsoft Store.

O ZIP `vlc-master.zip` enviado é uma árvore-fonte do VLC (não uma biblioteca binária pronta). A cópia integral não é necessária ao app. A libVLC é distribuída sob LGPL, mas módulos e dependências podem ter outras licenças; auditar as licenças efetivamente incluídas no pacote final.

## MVP planejado

- Abrir vídeo local por seletor de arquivos.
- Reproduzir com libVLC, preferencialmente empacotada em versão fixada junto ao aplicativo para não exigir uma instalação externa do VLC.
- Tela cheia imersiva, cronômetro de foco baseado em tempo real de reprodução e indicação de progresso.
- Pausa deliberada com confirmação opcional e anotação da razão; períodos pausados não contam no cronômetro.
- Ao perder o foco da janela, mostrar um lembrete ao retornar, sem capturar atalhos globais nem forçar ativação da janela.
- Botão visível **Sair do modo de foco** e atalhos de saída (Esc), acessibilidade e recuperação de falhas.
- Preferências e dados locais, sem telemetria por padrão.
- Pacote MSIX x64 para testes e posterior envio à Microsoft Store, depois de verificar identidade, licenças e políticas.

## Estado

Este commit documenta a arquitetura e os critérios de segurança. **Ainda não há build executável ou MSIX** neste repositório.

Veja [docs/ARQUITETURA.md](docs/ARQUITETURA.md) e [docs/LICENCAS-E-DISTRIBUICAO.md](docs/LICENCAS-E-DISTRIBUICAO.md).
