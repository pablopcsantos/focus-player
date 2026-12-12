# Arquitetura inicial

## Escopo e modelo de foco

A versão inicial de Focus Player é uma ferramenta de autocontrole, não um mecanismo de restrição do sistema operacional. O app pode manter sua própria janela em tela cheia enquanto estiver ativa, mas deve permitir alternância para outros aplicativos, o Gerenciador de Tarefas e as funções de acessibilidade. Não deve usar ganchos globais de teclado (`WH_KEYBOARD_LL`), políticas de grupo, persistência forçada, topmost reimposto periodicamente, nem métodos para impedir o encerramento.

## Módulos

1. **UI Windows:** tela de escolha de arquivo, visualização e comandos de sessão; iniciar em tela cheia apenas mediante escolha consciente.
2. **Reprodução:** integração com libVLC 3.x estável (ou versão atual compatível após testes), com ciclo de vida seguro, tratamento de erro e limpeza de recursos.
3. **Foco:** cronômetro contado apenas quando mídia está em estado de reprodução; pausa e retomada sob controle do usuário; interrupções registradas localmente e sem punição.
4. **Configuração:** preferências locais e persistentes; opção de desativar lembretes e mudar atalhos não essenciais.
5. **Distribuição:** compilação Windows x64 e MSIX usando identidade real fornecida pelo Partner Center; assinatura e instalação verificadas em ambiente de teste.

## Critérios de aceitação iniciais

- O usuário abre e fecha a aplicação normalmente, mesmo sem vídeo selecionado.
- O vídeo reproduz e o relógio contabiliza somente reprodução válida (não buffering, erro ou pausa).
- Alt+Tab, Win, Ctrl+Alt+Del, leitor de tela e Gerenciador de Tarefas continuam funcionando.
- Escape ou botão de saída encerra a sessão prontamente; perda do VLC não deixa janela bloqueante.
- A aplicação não força continuamente o primeiro plano.
- Reprodução de conteúdo local é testada com diferentes formatos e DPI/múltiplos monitores.
- O pacote de publicação contém avisos de licença, componentes, versões e acesso ao código-fonte aplicável.

## Nota sobre o protótipo recebido

`foco_player.c` do ZIP fornecido exige VLC 3.x instalado, usa `LoadLibraryExW` para carregar `libvlc.dll`, `SetWindowsHookExW(WH_KEYBOARD_LL)` para consumir combinações de teclas e `SetWindowPos(HWND_TOPMOST)`/`SetForegroundWindow` em timer. Ele também permite pausar com espaço, procura limitar avanço a `maxpos`, e implementa saída emergencial ao pressionar Esc por 20 segundos. Não reutilizar a parte de bloqueio global do sistema.
