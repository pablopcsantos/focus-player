# Sessão restrita experimental (Windows Shell Launcher)

## Estado

Foi adicionado um **provisionador opcional**, não um bloqueio já validado. Ele substitui o shell (Explorer) de **uma conta dedicada não administradora** pelo FocusPlayer.exe. A conta administrativa de recuperação deve permanecer separada. O Shell Launcher é recurso do Windows Enterprise/Education/IoT Enterprise compatível; não está disponível em todas as edições Home/Pro.

**Importante:** o protótipo Focus Player atual ainda oferece seletor de arquivos e não restringe o uso de todas as ferramentas do Windows. Shell Launcher sozinho **não garante** que outros processos não sejam executados. Para uma restrição efetiva, será necessário complementar com políticas de execução de aplicativos (AppLocker/WDAC), configuração de conta, e testes reais de evasão. Não use como solução de bloqueio concluída.

## Preparação (administrador, computador de testes)

1. Crie uma conta local **padrão**, dedicada ao foco, por exemplo `FocusStudy`, e mantenha **outra conta administradora** com senha e acesso testado.
2. Instale e teste o FocusPlayer.exe e a libVLC 3.x x64 em um caminho fixo acessível à conta dedicada.
3. Verifique a edição do Windows. Habilite a funcionalidade opcional `Client-EmbeddedShellLauncher` pelo gerenciamento de recursos do Windows e reinicie. Não execute em computador de produção antes de testar recuperação.
4. Abra PowerShell **como administrador** na conta administrativa e simule:
   ` .\scripts\Set-FocusKiosk.ps1 -FocusUser '.\FocusStudy' -PlayerExe 'C:\FocusPlayer\FocusPlayer.exe' -WhatIf `
5. Configure a conta dedicada (ainda sem ativar o Shell Launcher global):
   ` .\scripts\Set-FocusKiosk.ps1 -FocusUser '.\FocusStudy' -PlayerExe 'C:\FocusPlayer\FocusPlayer.exe' -Confirm:$false `
6. Depois de validar o plano de recuperação, repita com `-Enable -Confirm:$false`. Entre na conta dedicada para testar.

**Recuperação:** entre na conta administradora separada e execute:
` .\scripts\Restore-FocusKiosk.ps1 -FocusUser '.\FocusStudy' -Confirm:$false `

Para desativar globalmente o recurso (somente se não houver outras configurações que o utilizem), acrescente `-DisableShellLauncher`.

## Critérios de aceitação ainda pendentes

- Verificar em Windows real a disponibilidade do recurso e os retornos WMI.
- Verificar que a conta dedicada inicia o player e não o Explorer.
- Verificar Ctrl+Alt+Del, acesso a gerenciador de tarefas, abrir/executar, atalhos, seletor de arquivos e aplicativos auxiliares.
- Configurar e testar lista de aplicativos permitidos por política do Windows.
- Testar saída de emergência, falha do player, reinício e recuperação administrativa.
- Testar reprodução libVLC, acessibilidade e várias telas.

**Não executar em conta única ou conta administrativa.** O uso deste recurso é opt-in, não é ativado automaticamente na instalação e não é adequado para prometer bloqueio total nesta fase.
