# Publicar Focus Player na Microsoft Store — MSIX

## Erro 0x800B010A ao instalar o MSIX pelo Windows

**Causa neste projeto:** o job `store-msix` constrói deliberadamente um pacote **sem assinatura digital** para entregar ao Partner Center. O Windows **não deve instalar** diretamente esse arquivo. A Microsoft Store aplica sua assinatura confiável **após a certificação**.

Dois arquivos com objetivos diferentes:

- **Para enviar ao Partner Center:** `store-msix` → `pablopcdsantos.FocusPlayer_1.0.0.0_x64.msix`, **sem assinatura**. Não executar nem tentar corrigir com instalação de certificados.
- **Para testar em seu Windows antes da publicação:** `store-msix-local-test` → `pablopcdsantos.FocusPlayer_1.0.0.0_x64_LOCAL-TEST.msix`, **assinado com certificado temporário de desenvolvimento**. Esse job entrega também **somente a parte pública** `FocusPlayer-LOCAL-TEST-PUBLIC.cer` e instruções `LEIA-ME-TESTE-LOCAL.txt`. Ele não distribui o arquivo secreto PFX ou a chave privada.

### Alternativa quando os minutos de CI/CD do GitLab se esgotam

Se `store-msix-local-test` aparecer como `ci_quota_exceeded`, o build **não foi executado**. É possível assinar o **MSIX sem assinatura já produzido** no seu próprio Windows, sem recriar o player inteiro:

1. Baixe o arquivo MSIX do job `store-msix` que já tenha sido aprovado. No repositório, baixe também `store/sign_local_test.ps1` e `store/prepare_local_test_from_unsigned.ps1`. Coloque os três arquivos **na mesma pasta**, após conferir que vieram do projeto.
2. Instale as ferramentas de assinatura `SignTool` do **Windows SDK x64** no seu Windows, caso não estejam presentes. A Microsoft documenta a instalação via `winget install --id Microsoft.WindowsSDK.10.0.22621 --accept-source-agreements --accept-package-agreements`.
3. Abra **Windows PowerShell** na pasta onde estão os scripts e o MSIX original e execute o script, usando o caminho real do arquivo:

   ```powershell
   .\prepare_local_test_from_unsigned.ps1 -UnsignedMsixPath ".\pablopcdsantos.FocusPlayer_1.0.0.0_x64.msix"
   ```

4. O script recusa pacotes já assinados ou de outra identidade e **não modifica o MSIX original**. Gera `*_LOCAL-TEST.msix` e **somente o certificado público** `FocusPlayer-LOCAL-TEST-PUBLIC.cer`. A chave privada PFX temporária é apagada. **Não há instalação automática de certificados**.
5. Para instalar o novo arquivo assinado apenas no seu próprio computador, siga as instruções abaixo de importar o `.cer` em **Cert:\LocalMachine\TrustedPeople**. Remova o certificado quando encerrar os testes.

A política de execução do PowerShell pode bloquear scripts baixados da internet: revise a origem e o conteúdo e utilize os controles usuais do Windows para permitir **somente os scripts que reconhece**, sem desativar a verificação de assinaturas MSIX. Caso o Windows SDK ou o PowerShell não estejam disponíveis, prefira enviar o MSIX original ao Partner Center em vez de contornar a segurança.

O GitLab documenta a cota de minutos de execução em https://docs.gitlab.com/ci/pipelines/compute_minutes/. Para reativar a geração automatizada, recarregue os minutos da conta/namespace, utilize seu próprio runner Windows ou aguarde a renovação da cota.

### Instalação de teste no Windows 11 Home

1. Faça download dos artefatos do job **store-msix-local-test** (somente após o job mostrar **success**). Extraia-os e confirme que o MSIX e o certificado `.cer` vieram do mesmo job.
2. Abra **PowerShell como administrador** e navegue à pasta que contém `FocusPlayer-LOCAL-TEST-PUBLIC.cer`.
3. Confirme que o certificado foi gerado para o Publisher esperado:

   ```powershell
   $cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new((Resolve-Path .\FocusPlayer-LOCAL-TEST-PUBLIC.cer).Path)
   $cert.Subject
   $cert.Thumbprint
   # Subject esperado: CN=A3E973B8-1411-4314-B754-F3DADD99C070
   ```

4. **Somente no seu PC de teste**, importe o certificado público para **Pessoas Confiáveis do Computador Local** (**não** para Autoridades de Certificação Raiz Confiáveis):

   ```powershell
   Import-Certificate -FilePath ".\FocusPlayer-LOCAL-TEST-PUBLIC.cer" -CertStoreLocation "Cert:\LocalMachine\TrustedPeople"
   ```

5. Feche o PowerShell elevado; clique duas vezes no arquivo `*_LOCAL-TEST.msix` para instalar. Ou use `Add-AppxPackage` num PowerShell normal com o caminho local.
6. Ao terminar os testes, desinstale o Focus Player e abra `certlm.msc` → **Pessoas Confiáveis → Certificados** para excluir **somente** o certificado específico deste teste, identificando-o pela impressão digital mostrada no passo 3.

**Aviso:** adicionar um certificado a Pessoas Confiáveis permite que pacotes assinados com essa identidade sejam reconhecidos no computador enquanto ele estiver confiável. Use essa medida **apenas para testes temporários** com artefatos do próprio repositório. Não desative a checagem de assinaturas, o SmartScreen, o antivírus, nem importe certificados autoassinados para o repositório de **raízes confiáveis**.

**Não envie** `*_LOCAL-TEST.msix` ao Partner Center e não tente distribuí-lo aos usuários da Store. Cada novo build de teste utiliza um certificado temporário diferente, o que pode exigir importar seu novo `.cer`. Remova uma instalação de teste antes de instalar a versão certificada pela Microsoft Store.

Documentação da Microsoft: https://learn.microsoft.com/pt-br/windows/msix/package/sign-msix-package-guide

---

## Identidade oficial recebida do Partner Center

O aplicativo **Focus Player** já possui nome reservado e identidade vinculada a este repositório no arquivo `store/identity.json`. Os valores públicos usados no manifesto são:

- **Package/Identity/Name:** `pablopcdsantos.FocusPlayer`
- **Package/Identity/Publisher:** `CN=A3E973B8-1411-4314-B754-F3DADD99C070`
- **PublisherDisplayName:** `pablopcdsantos`
- **Package Family Name (informativo):** `pablopcdsantos.FocusPlayer_hs8prrfh4q9y2`
- **Package SID (informativo):** consta em `store/identity.json`; não deve entrar no manifesto.
- **Primeira versão:** `1.0.0.0`.

Para gerar o MSIX de produção, o job `store-msix` utiliza estes valores versionados automaticamente, **sem exigir variáveis GitLab da identidade**. Se alguma variável antiga com nome `FOCUS_STORE_...` estiver configurada e entrar em conflito, o build falha deliberadamente.


## Decisão

A versão PySide6/Qt com libVLC é **viável tecnicamente** como aplicativo Windows Desktop clássico empacotado em **MSIX**. O upload final exige validação real em Windows, conformidade de licenças, identidade reservada e aprovação da Microsoft. Os testes atuais simulam a interface e **não** validam codecs, vídeos reais ou certificação. Esta implementação **não anuncia que o app já foi aprovado**.

**Escolha MSIX em vez do envio de EXE/MSI**: o MSIX recebe assinatura e atualizações pela Store após certificação, sem precisar comprar certificado Authenticode; o EXE/MSI exige certificado de CA reconhecida, hospedagem HTTPS do instalador offline e atualização por URL versionada.

## Etapas já automatizadas

1. Gerar um executável Windows **PyInstaller onedir** (não um bootloader onefile temporário).
2. Baixar em tempo de **compilação** o ZIP oficial **VideoLAN VLC 3.0.24 x64**, ou receber o mesmo arquivo localmente, e conferir SHA-256 pré-fixado no script (`fcf30850371ad10c9373cc4f0f4501e7dee49e3e9ae9f20c72fb2661a1ca6323`). O processo interrompe se o hash não conferir. A versão ZIP Windows inclui `COPYING.txt`, mas não `COPYING.LIB`; o build também inclui o texto LGPL 2.1 da árvore de fontes VideoLAN, validando sua soma SHA-256 separadamente.
3. Incluir, no MSIX, `libvlc.dll`, `libvlccore.dll`, plugins, dependências e arquivos de licença. Não incluir o executável independente `vlc.exe`. A instalação do usuário final não faz downloads nem requer VLC separado.
4. Gerar ícones de pacote e três idiomas de recursos: `pt-BR`, `es-ES`, `en-US`.
5. Criar o manifesto clássico x64 `Windows.FullTrustApplication`, apenas `runFullTrust`, com versão `A.B.C.0`, mínimos Windows 10 build 19041 ou Windows 11.
6. Empacotar via **MakeAppx.exe** do Windows SDK, sem pular a validação semântica; conferir o MSIX e publicar artefato GitLab com checksum.

A implementação está em `store/prepare_msix.py`, `store/build_msix.ps1`, `store/verify_msix.py` e no job **store-msix**. O job automático **store-preflight** testa manifesto, hashes e organização do pacote com amostras locais. O job **store-msix** é manual e deliberadamente não executa sem a identidade correta.

## Conferência dos dados oficiais no Partner Center

1. O nome **Focus Player** já foi reservado e a identidade foi fornecida pelo proprietário. Revise a página **Product identity** no Partner Center em caso de mudanças.
2. Confira os três campos públicos armazenados no repositório:
   - `Package/Identity/Name` → variável CI `FOCUS_STORE_IDENTITY_NAME`;
   - `Package/Identity/Publisher` → `FOCUS_STORE_PUBLISHER`;
   - `PublisherDisplayName` → `FOCUS_STORE_PUBLISHER_DISPLAY`.
3. A primeira versão é `1.0.0.0`. Para publicar atualizações, aumente o número da versão em `store/identity.json` ou defina `FOCUS_STORE_VERSION` (sempre com último campo `0`).
4. **Não é necessário criar variáveis de identidade no GitLab**: os valores já estão registrados em `store/identity.json`. Não é preciso armazenar certificado privado ou credenciais do Partner Center. O ZIP VideoLAN x64 e seu checksum estão fixados no script; opcionalmente forneça o arquivo no runner Windows usando `FOCUS_VLC_ARCHIVE_PATH`.

**Identidade do Focus Player recebida e configurada.** Não reutilizar identidades de outros aplicativos.

## Job Microsoft Store MSIX

Acesse a última pipeline `main` com testes aprovados e inicie manualmente **store-msix**. Com a identidade versionada e o Windows SDK disponíveis, será criado `dist/Store/<Name>_<Version>_x64.msix`, ainda sem assinatura, **para upload ao Partner Center**; a Store assina após aprovar o pacote.

A compilação falha de propósito caso faltem identidade, SDK, runtime VLC validado, licença LGPL ou recursos. O MSIX **não é um arquivo instalável diretamente com duplo clique enquanto estiver sem assinatura**. Para testes locais fora da Store, use um pacote de teste assinado com certificado confiável, sem confundi-lo com a identidade final.

## Testes e revisão pré-publicação obrigatórios

- Instalar **através da Microsoft Store ou de MSIX de testes assinado** em Windows 11 Home limpo, **sem VLC instalado**. Verificar que a reprodução com libVLC embarcada e plugins funciona offline com MP4/H.264, MKV, áudio, legendas e controle de velocidade.
- Conferir ícones, seletor de arquivos, modo sempre no topo, Ctrl+Alt+Del, saída por frase, pausa, fim natural, preferências multilíngues e retorno à janela compacta.
- Executar o **Windows App Certification Kit** no pacote real e corrigir erros relevantes. Avaliar acessibilidade (teclado, Narrador, DPI e alto contraste) e restauração segura da janela.
- Revisar **licenças de componentes Qt/PySide6, libVLC e codecs/plugins**, incluindo avisos, fontes e obrigações de relink LGPL. O documento `THIRD-PARTY-NOTICES.txt` é ponto de partida, **não prova de conformidade jurídica**.
- Preparar pelo menos uma **captura real** do aplicativo em PNG para a listagem, de desktop 1366 × 768 ou maior. As capturas do job GUI headless de 535 × 255 não atendem a esse propósito e não devem ser esticadas artificialmente.
- Inserir as descrições de `store/listing/`, classificação indicativa e requisitos de sistema no Partner Center. Disponibilizar política de privacidade em URL pública caso aplicável; consulte `docs/PRIVACIDADE.md`.
- A função sempre no topo **não impede a execução de outros programas**; não afirmar o contrário na descrição de loja.
- Só enviar para certificação após testes com a instalação completa, não apenas com o player executado a partir do repositório.

## Referências oficiais

- https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements
- https://learn.microsoft.com/en-us/windows/apps/publish/get-started
- https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-manual-conversion
- https://learn.microsoft.com/en-us/windows/msix/package/create-app-package-with-makeappx-tool
- https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images
- https://docs.videolan.me/vlc-user/desktop/3.0/en/support/faq/legalconcerns.html

### Teste técnico com identidade sintética (não publicar)

Para verificar os scripts MSIX e o SDK sem o cadastro real, é possível executar `store-msix` com variáveis temporárias `FOCUS_STORE_SMOKE_ONLY=1`, `FOCUS_STORE_IDENTITY_NAME=UnitTests.FocusPlayer`, `FOCUS_STORE_PUBLISHER=CN=Automated Unit Tests`, `FOCUS_STORE_PUBLISHER_DISPLAY=Test Build`. O artefato terá o sufixo `_TEST-ONLY.msix` e **jamais pode ser enviado à Store**. A publicação real exige os identificadores do Focus Player copiados do Partner Center e o teste do pacote assinado.
