# Integridade do modo de concentração — Windows 11 Home

O modo `FocusPlayer-Foco.exe` usa um desktop Win32 criado exclusivamente para a execução atual. Ele escolhe o arquivo no desktop original e só depois ativa o desktop isolado. O player **não abre o seletor de arquivos durante o foco** e encerra seu processo ao terminar a sessão. O launcher tenta restaurar o desktop original. O modo de concentração dentro do desktop separado é iniciado como Intenso.

Essa abordagem limita a exposição ao Explorador de Arquivos e às janelas que já estavam abertas, sem hooks globais de teclado e sem alterar o shell do Windows.

## Garantias e limitações

- **Isolamento de interface:** sim. As janelas criadas no desktop original não estão no novo desktop.
- **Bloqueio absoluto de aplicativos e pastas:** não. Há mecanismos do próprio Windows que podem acessar, encerrar ou alternar a sessão. Não se impede Ctrl+Alt+Del nem a recuperação administrativa.
- **Velocidade de vídeo:** 0,25x a 4x, utilizando libVLC, conforme suporte real do arquivo.
- **Retorno ao ambiente de trabalho:** implementado ao encerrar o player, mas requer validação com falhas reais, várias telas e diferentes condições de reprodução.
- **Exigência de administrador:** não. O app não instala serviços nem muda políticas do sistema.

Para isolamento mais forte, será necessário acrescentar uma política de controle de execução suportada e testada na máquina-alvo, ou usar uma edição Windows com recursos oficiais de quiosque. Não implementar um mecanismo que indiscriminadamente encerre programas ou bloqueie recuperação do Windows.

## Testes manuais no Windows 11 Home

1. Salve seu trabalho e teste primeiro em uma conta sem privilégio de administrador.
2. Execute `FocusPlayer-Foco.exe`, selecione o vídeo na área de trabalho original e confirme a troca de desktop.
3. Inicie a sessão, experimente acelerar e desacelerar o vídeo, pausar e retomar.
4. Observe que o seletor de pastas não é disponibilizado no desktop de concentração.
5. Encerre com Esc e confirme que a área de trabalho anterior retorna.
6. Repita com vídeo que termina normalmente, vídeo inexistente, sem VLC, e processo interrompido abruptamente.
7. Se houver problema para retornar, use Ctrl+Alt+Del e saia da conta do Windows.

Os resultados do CI não substituem esses testes reais.
