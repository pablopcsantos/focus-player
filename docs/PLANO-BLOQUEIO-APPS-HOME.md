# Plano de bloqueio de aplicativos no Windows 11 Home (pesquisa atualizada)

## Descoberta importante

A limitação do Shell Launcher/Assigned Access no Windows Home **não significa** que todas as tecnologias de controle de execução estejam indisponíveis.

A Microsoft informa que, desde a atualização KB5024351, o **AppLocker pode aplicar políticas em todas as edições do Windows 11**. Regras AppLocker podem ser direcionadas a usuários/grupos. Fonte oficial: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/requirements-to-use-applocker

A documentação de disponibilidade da Microsoft acrescenta que **App Control for Business** também tem mecanismos efetivos em Home, mas seus **cmdlets PowerShell não estão disponíveis** nessa edição. Políticas App Control são **globais para o dispositivo**, não por usuário. Fonte oficial: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/feature-availability

Isso abre uma hipótese tecnicamente mais forte para o Focus Player do que apenas um desktop separado. **Não comprovamos que o provisionamento/gerenciamento específico funciona no Windows 11 Home Single Language 26H2 do usuário.** A ausência de determinadas ferramentas de gerenciamento no Home ainda precisa ser considerada.

## Arquitetura a investigar: desktop separado + AppLocker por conta dedicada

1. Manter o Focus Player e o seletor de vídeo no desktop dedicado criado pelo launcher Win32.
2. Utilizar uma **conta local padrão de estudos**, diferente da conta administradora usada para recuperar o computador.
3. Investigar mecanismos de distribuição de regras AppLocker para permitir, nessa conta, apenas executáveis estritamente necessários ao Windows e ao Focus Player, incluindo runtime VLC e componentes indispensáveis.
4. Antes de aplicar bloqueios, criar regras em **modo auditoria** e coletar eventos, inclusive para recursos do Windows que precisam continuar funcionando.
5. Verificar políticas pré-existentes, inicialização e funcionamento do serviço Application Identity (`AppIDSvc`), compatibilidade com o Windows Home e existência das ferramentas locais. Avaliar a granularidade por usuário e as exceções de segurança indispensáveis.
6. Validar **reversão pela conta administradora separada** e assegurar que o sistema possa iniciar normalmente após qualquer falha, logout ou reinício.
7. Somente após testes em uma máquina de testes/VM e validação manual, avaliar opção explícita de ativação/desativação. Nunca aplicar automaticamente durante simples reprodução de vídeo.

**Não é seguro** aplicar uma allowlist global do WDAC/App Control sem modelo de recuperação comprovado: ela também poderia bloquear ferramentas usadas para reverter a própria configuração.

## Diagnóstico sem alterações

Execute voluntariamente no PowerShell:

`powershell -NoProfile -File .\scripts\Diagnostico-ControleApps.ps1`

O script **somente lê** edição Windows, disponibilidade de cmdlets e serviço AppIDSvc e logs de auditoria. Não muda políticas, registro ou serviços. O resultado pode ser usado para escolher uma estratégia aplicável, sem adivinhar capacidades do computador.

## O que já está implementado vs o que falta

- Implementado: interface em desktop separado, vídeo escolhido ANTES de entrar, retorno à área de trabalho original, modo intenso e saída de recuperação.
- A investigar e testar: aplicação de política AppLocker no Windows 11 Home, capacidade de auditoria/gestão, conta dedicada, exceções, rollback e cenários de evasão.
- Não implementado: política de bloqueio efetivo de execução, garantia contra Ctrl+Alt+Del, proteção contra usuário administrador e isolamento total.

Preservar os mecanismos de segurança do Windows e a possibilidade de saída de emergência. Não anunciar bloqueio absoluto até ter evidências reais de teste.
