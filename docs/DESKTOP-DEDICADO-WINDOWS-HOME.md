# Modo de desktop dedicado — Windows 11 Home

## Alternativa ao modo quiosque

O Windows 11 Home oferece a API Win32 `CreateDesktopW` / `SwitchDesktop`. Ela permite criar um **desktop distinto** dentro da sessão do usuário. As janelas já abertas, inclusive Explorer e outros programas, não são transferidas para esse desktop.

O novo executável `FocusPlayer-Foco.exe` cria o desktop `FocusPlayerSession`, inicia `FocusPlayer.exe` nele e muda a visualização para esse desktop. Ao terminar o processo do player, o launcher tenta retornar ao desktop original.

Este é um **isolamento de interface** mais efetivo que uma janela em tela cheia, mas **não é bloqueio completo de execução de aplicativos**: não há política de allowlist, processos já abertos continuam executando, e mecanismos de segurança/recuperação do Windows permanecem acessíveis. O launcher não intercepta teclas globais, não altera shell, não exige administrador e não instala serviço.

## Teste seguro

1. Salve documentos e feche tarefas importantes.
2. Preferencialmente utilize uma conta Windows separada para testes.
3. Instale VLC 3.x x64, extraia os dois executáveis do ZIP para a mesma pasta.
4. Execute `FocusPlayer-Foco.exe`; selecione um vídeo no player e inicie.
5. Teste a ausência do Explorer e das janelas de aplicativos preexistentes nesse desktop.
6. Feche o Focus Player pela janela principal para o launcher tentar restaurar o desktop original.
7. Em caso de falha, use **Ctrl+Alt+Del** para acessar recursos de recuperação, como sair da conta. Não desligue abruptamente sem necessidade.

## Critérios de validação pendentes

- Compilação cruzada x64 em CI.
- Teste funcional em Windows 11 Home 26H2, inclusive entrada, reprodução e retorno.
- Falha de reprodução e encerramento abrupto do processo.
- Múltiplos monitores, acessibilidade, aplicativos que criam janelas em desktops separados.
- Política futura de allowlist se for necessário impedir a execução de novos processos.

**Não divulgar como bloqueio inviolável.** Uma aplicação sem controle administrativo da sessão não pode impedir todos os mecanismos de recuperação do Windows.
