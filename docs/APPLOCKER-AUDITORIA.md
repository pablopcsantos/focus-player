# Protótipo de controle de execução com AppLocker — sem aplicação de política

## O objetivo permanece: impedir outros aplicativos no modo foco

A documentação da Microsoft confirma que Windows 11 Home pode **aplicar** regras AppLocker após a mudança KB5024351. Isso não implica que a edição ofereça a interface de gerenciamento, um modo quiosque completo, ou que uma política pronta vá funcionar com o Focus Player. Em especial, o AppLocker não foi validado no Windows 11 Home Single Language 26H2 alvo.

Fonte: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/requirements-to-use-applocker

## Desenvolvimento nesta etapa

Criamos `scripts/New-FocusAuditPolicy.ps1`, que gera um candidato XML **AuditOnly**, não o aplica. O arquivo é específico da conta padrão de estudos e da pasta dos dois EXEs; preserva regras de permissão para administradores e contas de serviço; enumera outras contas locais para evitar afetá-las. O XML inclui, como ponto de partida **não final**, vários executáveis necessários ao login, incluindo Explorer. Isso significa que **a proposta ainda não impede o Explorador de Arquivos**.

Requisitos para usar o gerador voluntariamente:
- preparar uma conta de estudos **sem administrador** e manter uma outra conta administradora de recuperação;
- colocar os dois executáveis em uma pasta fixa com ACL que impeça a conta de estudos de substituí-los;
- executar o diagnóstico somente leitura antes de qualquer outra medida;
- gerar o candidato pela linha de comando abaixo, **não aplicá-lo**:

```powershell
powershell -NoProfile -File .\scripts\New-FocusAuditPolicy.ps1 -FocusUser '.\FocusStudy' -PlayerDir 'C:\Program Files\FocusPlayer' -OutputPath '.\Focus-Audit.xml'
```

O script recusa contas administrativas, sobrescrita e caminhos de instalação que tipicamente são modificáveis pela conta comum. Mas **não verifica todas as ACLs ou contas de domínio**; ainda exige revisão por especialista e ensaios em VM. O arquivo não é uma solução de produção.

## Próximo marco técnico

Validar em máquina de testes:
1. disponibilidade de módulo/cmdlets e serviço AppIDSvc no Windows Home;
2. efetividade de política em *AuditOnly*, sem introduzir restrições reais;
3. logs de programas de que a sessão precisa para abrir corretamente;
4. políticas para permitir apenas o player na conta de estudos sem quebrar o logon ou o retorno administrativo;
5. backup, aplicação opt-in, rollback testado e recuperação offline;
6. testes de evasão e de abertura de pastas, executáveis, navegador e gerenciador de tarefas.

A política AppLocker é globalmente instalada no sistema embora suas regras possam mirar contas. Não ative enforcement ou alteração de shell por padrão. O desktop separado atual não é uma fronteira de segurança.

Documentação: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/test-and-update-an-applocker-policy

## Simulação offline das decisões da política

O pacote também contém `Ferramentas/Test-FocusAuditPolicy.ps1`. Após gerar o XML, é possível simular como o AppLocker classificaria executáveis para a conta de estudos, **sem aplicar regras**:

```powershell
powershell -NoProfile -File .\Ferramentas\Test-FocusAuditPolicy.ps1 -FocusUser '.\FocusStudy' -XmlPath '.\Focus-Audit.xml' -PlayerDir 'C:\Program Files\FocusPlayer'
```

Se o comando `Test-AppLockerPolicy` estiver ausente no Windows Home, o script informa isso e encerra sem mudanças. Esse é um resultado útil do diagnóstico de compatibilidade, não uma falha da compilação do Focus Player. A proposta atual permite Explorer; não é uma política de bloqueio definitiva.
