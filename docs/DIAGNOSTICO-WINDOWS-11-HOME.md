# Resultado do diagnóstico recebido — Windows 11 Home Single Language 26H2

Diagnóstico realizado em Windows 11 **CoreSingleLanguage**, versão **26H2**, compilação base **26300** (configuração fornecida para o Focus Player).

## Resultado observado

| Recurso | Resultado do diagnóstico |
|---|---|
| Serviço Application Identity (AppIDSvc) | Presente; **Stopped**; início **Manual** |
| Get-AppLockerPolicy, Set-AppLockerPolicy, New-AppLockerPolicy | **Indisponíveis** |
| Test-AppLockerPolicy, Get-AppLockerFileInformation | **Indisponíveis** |
| Get-CIPolicy, ConvertFrom-CIPolicy | **Indisponíveis** |
| CiTool.exe | **Presente** |
| Logs AppLocker EXE/DLL, MSI/Script | Presentes e habilitados |

O diagnóstico é **somente leitura**, sem alterações no Windows. Logs disponíveis não provam que uma política exista ou esteja sendo aplicada.

## Decisão de arquitetura

1. **Não** chamar Set-AppLockerPolicy a partir do player: os cmdlets de administração e teste necessários **não estão disponíveis** no Windows Home observado.
2. **Não** iniciar AppIDSvc automaticamente nem instalar uma regra global. A habilitação de AppLocker requer provisionamento e ensaio administrativo separado.
3. **Não** confundir a presença de CiTool com AppLocker por usuário: CiTool gerencia **App Control for Business** (WDAC), cujas políticas podem afetar **todo o dispositivo**, inclusive a conta administrativa usada para recuperação. Não instalar uma política WDAC global automaticamente.
4. Manter modo de desktop dedicado + Job Object no próprio player; esse conjunto reduz a interface e restringe processos filhos, mas **não é** a função principal concluída.
5. Evoluir o modo reforçado exclusivamente em **conta local padrão separada**, e só explorar políticas por usuário se puderem ser auditadas, aplicadas, removidas e testadas num ambiente com recuperação administrativa.
6. Manter Ctrl+Alt+Del e mecanismos de recuperação do Windows. Não bloquear ações essenciais do sistema operacional.

A Microsoft confirma que AppLocker *pode aplicar regras* em Windows 11 Home após KB5024351, mas **essa compatibilidade não fornece automaticamente a interface de administração de regras**. O relatório concreto do computador deve prevalecer sobre suposições a respeito da edição.

## Próxima verificação somente leitura

Incluí `scripts/Verificar-Politicas-Windows.ps1` para investigar, sem configurar nada, a disponibilidade de consulta ao CSP AppLocker e a enumeração anônima das políticas App Control existentes com `CiTool.exe -lp -json`. O inventário contabiliza políticas sem expor seus identificadores.

Isso **não ativa** o AppLocker nem confirma que uma eventual política de bloqueio funcionaria. Só permite decidir se há um caminho de gestão compatível.

## Documentação oficial

- https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/requirements-to-use-applocker
- https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/citool-commands
- https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/feature-availability

