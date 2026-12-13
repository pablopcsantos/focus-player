# Etapa 2 — controle de execução por conta no Windows 11 Home

O Focus Player agora possui um **candidato de política AppLocker restritiva por usuário**, em `Ferramentas/AppLocker-FocusAudit.template.xml`. Ele não altera a sessão normal do Windows. Este candidato é **somente para auditoria**, e os utilitários distribuídos nesta etapa **não instalam, ativam nem modificam políticas**.

A alteração [KB5024351](https://support.microsoft.com/en-gb/servicing/os/windows/2023/02/kb5024351-removal-of-windows-edition-checks-for-applocker) removeu a exigência de edição específica para *enforce* de políticas, mas a disponibilidade das ferramentas de gestão e o funcionamento real devem ser verificados no computador-alvo. Consulte a [documentação Microsoft de requisitos](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/requirements-to-use-applocker) e a [precedência Allow/Deny](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/understanding-applocker-allow-and-deny-actions-on-rules).

## O avanço técnico

A política de auditoria tem **duas regras EXE**:

- **Everyone — Allow `*`**: nenhuma outra conta deve ser bloqueada por este candidato.
- **Conta FocusStudy — Deny `*` com exceções explícitas**: somente os dois executáveis do Focus Player e componentes essenciais de login do Windows estão listados como exceções.

Uma regra `Deny` prevalece sobre `Allow`. Portanto, **se testada e posteriormente imposta por um administrador**, ela poderá barrar a execução de aplicativos não autorizados para a conta dedicada. Isso não garante que a conta conseguirá iniciar normalmente ou que o bloqueio abrangerá todos os vetores de acesso; justamente por isso é necessário validar eventos e recuperação, sem ativar regras agora.

**Limitação proposital:** `explorer.exe` está exceptuado, porque o login da conta de estudos usa o shell. Logo, **a política ainda não impede completamente o acesso a pastas**. Além disso, EXE não cobre scripts nem apps empacotados, e `Ctrl+Alt+Del` continuará disponível.

## Execução sem risco de bloqueio

1. Tenha uma **conta local padrão dedicada** e uma **conta administrativa separada, acessível e testada**.
2. Instale os dois executáveis em `C:\Program Files\FocusPlayer` com permissões adequadas de escrita.
3. Execute `Diagnostico-ControleApps.ps1`. Se os comandos de administração AppLocker estiverem ausentes, isso indica que a etapa de gestão precisa de outro mecanismo.
4. Gere a proposta **somente auditoria**:

```powershell
powershell -NoProfile -File .\Ferramentas\New-FocusStrictAuditPolicy.ps1 -FocusUser '.\FocusStudy' -PlayerDir 'C:\Program Files\FocusPlayer' -OutputPath '.\Focus-Strict-Audit.xml'
```

5. Simule os resultados com `Test-FocusAuditPolicy.ps1`, se o cmdlet estiver disponível:

```powershell
powershell -NoProfile -File .\Ferramentas\Test-FocusAuditPolicy.ps1 -FocusUser '.\FocusStudy' -XmlPath '.\Focus-Strict-Audit.xml' -PlayerDir 'C:\Program Files\FocusPlayer'
```

6. Analise as decisões esperadas: Focus Player permitido; `cmd.exe`, `powershell.exe`, Notepad e navegador não permitidos; Explorer ainda permitido.
7. Execute o coletor `Get-FocusAppLockerEvents.ps1` para examinar **eventos 8003** caso uma auditoria venha a ser habilitada separadamente em máquina de teste. Sem política aplicada, não espere eventos 8003.

### Observações essenciais

O arquivo gerado não é instalável com segurança sem testes: apps e serviços de Windows, atualizações e login podem exigir outras exceções; isso depende da edição, build e programas instalados. A simulação de regras **não prova que a imposição funciona**. O projeto não deve habilitar bloqueio automaticamente, modificar contas sem consentimento, executar `Set-AppLockerPolicy` ou impedir recuperação.

### Próximo critério de conclusão

A funcionalidade principal só será considerada concluída quando o Windows 11 Home alvo comprovar que a conta dedicada inicia e reproduz o vídeo, que as tentativas de executar programas não autorizados são barradas (incluindo métodos indiretos), que o acesso às pastas é limitado, e que a recuperação administrativa funciona após reinício e falhas do player.

## Limitação temporal da política por usuário

A eventual imposição desta regra AppLocker afetaria **a conta de estudos enquanto ela estivesse em uso, inclusive antes e depois da reprodução**. Não existe ainda um mecanismo no Focus Player que habilite e desabilite políticas apenas enquanto o vídeo toca. Uma alteração automática de política exigiria um componente administrativo separado, autenticado e com recuperação garantida; não se deve acoplar alteração global de segurança ao cronômetro do player sem esses controles.

O fluxo inicialmente sugerido é usar **conta padrão de estudos permanentemente restrita** para reprodução e **conta habitual/administrativa separada** para atividades convencionais. Essa arquitetura não é o mesmo que bloquear todo o computador ao apertar "Iniciar" e está sujeita a validação no Windows Home.
