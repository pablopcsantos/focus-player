# Modo Intenso — Tela Sempre no Topo (Windows 11 Home)

## Funcionamento implementado

O modo **Intenso** é uma janela em tela cheia sem bordas, cobrindo o retângulo virtual dos monitores do Windows, com o estilo `WS_EX_TOPMOST` e `SetWindowPos(HWND_TOPMOST)`. Também é usado no `FocusPlayer-Foco.exe`, que mantém o desktop Win32 separado e as limitações de processos filhos já implementadas.

A tela é posicionada **acima das janelas comuns** da mesma área de trabalho mesmo quando outra janela recebe foco. Ao detectar mudança de configuração de vídeo (`WM_DISPLAYCHANGE`), a janela reajusta posição e tamanho. Ao sair do player, remove a prioridade (`HWND_NOTOPMOST`) e destrói a janela, restaurando o ambiente anterior.

O **fim normal do vídeo** agora é o evento que encerra o modo Intenso. A duração configurada, por exemplo 25 minutos, torna-se **meta de estudo**: ela não libera a tela antes que o vídeo termine. Modos Normal, Leve e Moderado preservam sua semântica anterior de duração.

## Limites de segurança e de plataforma

- Janela topmost **não equivale** a bloqueio de outros programas nem de atalhos Win/Alt+Tab.
- Janelas que também são topmost, prompts do sistema e o desktop seguro podem ser mostrados.
- Nenhum hook global, bloqueio indiscriminado de teclado, serviço administrativo ou alteração de shell foi adicionado.
- **Esc**, **Alt+F4** e o botão Encerrar oferecem saída de emergência com confirmação. `Ctrl+Alt+Del` continua como recurso de recuperação. O encerramento normal e falhas de mídia também desfazem a sobreposição.
- Não há garantia de impedir um usuário determinado de acessar outros aplicativos; o benefício é reduzir drasticamente a visibilidade e a possibilidade de distração casual.

## Plano de validação no Windows 11 Home

1. Salve o trabalho, abra um navegador e o Explorador de Arquivos e inicie `FocusPlayer.exe` no modo **Intenso**.
2. Verifique que a janela fica acima dos outros programas e ocupa a tela virtual.
3. Use **Alt+Tab** e a tecla Windows: verifique o comportamento real, **sem interpretar a visibilidade topmost como bloqueio de processos**.
4. Configure uma meta menor do que a duração do vídeo e verifique que a janela **não desaparece** quando a meta termina.
5. Ao terminar o vídeo, verifique que o app libera a tela e registra o resultado da sessão.
6. Teste o botão Encerrar, **Esc** e Alt+F4. Confirme a saída de emergência e o retorno da interface inicial.
7. Repita com `FocusPlayer-Foco.exe`, verificando a restauração do desktop original após o término.
8. Teste múltiplos monitores e falhas de reprodução; em problema grave use **Ctrl+Alt+Del** para sair da conta.

Documentação da Microsoft: https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos
