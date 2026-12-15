# Publicar Focus Player na Microsoft Store — MSIX

## Erro 0x800B010A ao instalar o MSIX pelo Windows

**Causa neste projeto:** o job `store-msix` constrói deliberadamente um pacote **sem assinatura digital** para entregar ao Partner Center. O Windows **não deve instalar** diretamente esse arquivo. A Microsoft Store aplica sua assinatura confiável **após a certificação**.

Dois arquivos com objetivos diferentes:

- **Para enviar ao Partner Center:** artefato `FocusPlayer-MSIX-STORE` → `pablopcdsantos.FocusPlayer_1.0.1.0_x64.msix`, **sem assinatura**. Não executar nem tentar corrigir com instalação de certificados.
- **Para testar em seu Windows antes da publicação:** artefato `FocusPlayer-MSIX-LOCAL-TEST` → `pablopcdsantos.FocusPlayer_1.0.1.0_x64_LOCAL-TEST.msix`, **assinado com certificado temporário de desenvolvimento**. Esse artefato entrega também **somente a parte pública** `FocusPlayer-LOCAL-TEST-PUBLIC.cer` e instruções `LEIA-ME-TESTE-LOCAL.txt`. Ele não distribui o arquivo secreto PFX ou a chave privada.

### Alternativa de assinatura no próprio Windows

Se a compilação ou assinatura no GitHub Actions falhar, é possível assinar localmente o MSIX original já produzido. Baixe os scripts [sign_local_test.ps1](sign_local_test.ps1) e [prepare_local_test_from_unsigned.ps1](prepare_local_test_from_unsigned.ps1), coloque-os ao lado do MSIX original e instale o SignTool x64 do Windows SDK. No Windows PowerShell, execute:

```powershell
.\prepare_local_test_from_unsigned.ps1 -UnsignedMsixPath ".\pablopcdsantos.FocusPlayer_1.0.1.0_x64.msix"
```

O script preserva o original, gera uma cópia assinada e um certificado público. Não instala certificados automaticamente. Siga as instruções abaixo. Não altere a segurança do Windows para instalar um MSIX sem assinatura confiável.

### Instalação de teste no Windows 11 Home

1. Em [Actions](https://github.com/pablopcsantos/focus-player/actions/workflows/store.yml), faça download de **FocusPlayer-MSIX-LOCAL-TEST** em uma execução concluída com sucesso. Extraia-os e confirme que o MSIX e o certificado `.cer` vieram do mesmo job.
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

O aplicativo **Focus Player** possui identidade vinculada a este repositório no arquivo `store/identity.json`. Os valores públicos usados no manifesto são:

- **Package/Identity/Name:** `pablopcdsantos.FocusPlayer`
- **Package/Identity/Publisher:** `CN=A3E973B8-1411-4314-B754-F3DADD99C070`
- **PublisherDisplayName:** `pablopcdsantos`
- **Package Family Name (informativo):** `pablopcdsantos.FocusPlayer_hs8prrfh4q9y2`
- **Package SID (informativo):** consta em `store/identity.json`; não deve entrar no manifesto.
- **Versão candidata atual:** `1.0.1.0` (substitui `1.0.0.0`).
- **Package/Properties/DisplayName e VisualElements/DisplayName:** `FocusPlayer` (sem espaço), hipótese de correção após rejeição de `Focus Player`; confirme o nome reservado no Partner Center.

Para gerar o MSIX de produção, o workflow GitHub Actions utiliza estes valores versionados automaticamente, **sem exigir variáveis de identidade do GitHub**. Se alguma variável antiga com nome `FOCUS_STORE_...` estiver configurada e entrar em conflito, o build falha deliberadamente.


## Decisão

A versão PySide6/Qt com libVLC é **viável tecnicamente** como aplicativo Windows Desktop clássico empacotado em **MSIX**. O upload final exige validação real em Windows, conformidade de licenças, identidade reservada e aprovação da Microsoft. Os testes atuais simulam a interface e **não** validam codecs, vídeos reais ou certificação. Esta implementação **não anuncia que o app já foi aprovado**.

**Escolha MSIX em vez do envio de EXE/MSI**: o MSIX recebe assinatura e atualizações pela Store após certificação, sem precisar comprar certificado Authenticode; o EXE/MSI exige certificado de CA reconhecida, hospedagem HTTPS do instalador offline e atualização por URL versionada.

## Etapas já automatizadas

1. Gerar um executável Windows **PyInstaller onedir** (não um bootloader onefile temporário).
2. Baixar em tempo de **compilação** o ZIP oficial **VideoLAN VLC 3.0.24 x64**, ou receber o mesmo arquivo localmente, e conferir SHA-256 pré-fixado no script (`fcf30850371ad10c9373cc4f0f4501e7dee49e3e9ae9f20c72fb2661a1ca6323`). O processo interrompe se o hash não conferir. A versão ZIP Windows inclui `COPYING.txt`, mas não `COPYING.LIB`; o build também inclui o texto LGPL 2.1 da árvore de fontes VideoLAN, validando sua soma SHA-256 separadamente.
3. Incluir, no MSIX, `libvlc.dll`, `libvlccore.dll`, plugins, dependências e arquivos de licença. Não incluir o executável independente `vlc.exe`. A instalação do usuário final não faz downloads nem requer VLC separado.
4. Gerar ícones de pacote e três idiomas de recursos: `pt-BR`, `es-ES`, `en-US`.
5. Criar o manifesto clássico x64 `Windows.FullTrustApplication`, apenas `runFullTrust`, com versão `A.B.C.0`, mínimos Windows 10 build 19041 ou Windows 11.
6. Empacotar via **MakeAppx.exe** do Windows SDK, sem pular a validação semântica; conferir o MSIX e publicar artefato GitHub Actions com checksum.

A implementação está em `store/prepare_msix.py`, `store/build_msix.ps1`, `store/verify_msix.py` e no workflow `.github/workflows/store.yml`. O job **validate** testa manifesto, hashes, organização do pacote e interface. O job **store-msix** compila no Windows e publica primeiro o pacote original sem assinatura, depois assina uma cópia de teste.

## Conferência dos dados oficiais no Partner Center

1. Confirme o nome reservado em **Product management > Manage app names**. O candidato usa `FocusPlayer` sem espaço; se a grafia reservada for outra, atualize `package_display_name` em `store/identity.json` e reconstrua. O nome técnico da identidade não comprova o nome reservado.
2. Confira os três campos públicos armazenados no repositório:
   - `Package/Identity/Name` → variável CI `FOCUS_STORE_IDENTITY_NAME`;
   - `Package/Identity/Publisher` → `FOCUS_STORE_PUBLISHER`;
   - `PublisherDisplayName` → `FOCUS_STORE_PUBLISHER_DISPLAY`.
3. A versão candidata atual é `1.0.1.0`. Para publicar atualizações, aumente o número da versão em `store/identity.json` ou defina `FOCUS_STORE_VERSION` (sempre com último campo `0`).
4. **Não é necessário criar variáveis de identidade no GitHub**: os valores já estão registrados em `store/identity.json`. Não é preciso armazenar certificado privado ou credenciais do Partner Center. O ZIP VideoLAN x64 e seu checksum estão fixados no script; opcionalmente forneça o arquivo no runner Windows usando `FOCUS_VLC_ARCHIVE_PATH`.

**Identidade do Focus Player recebida e configurada.** Não reutilizar identidades de outros aplicativos.

## Job Microsoft Store MSIX

Acesse [Actions](https://github.com/pablopcsantos/focus-player/actions/workflows/store.yml) e selecione a última execução da branch `main` ou clique em **Run workflow**. Após os testes e o build bem-sucedidos, baixe o artefato **FocusPlayer-MSIX-STORE**. Com a identidade versionada e o Windows SDK disponíveis, será criado `dist/Store/<Name>_<Version>_x64.msix`, ainda sem assinatura, **para upload ao Partner Center**; a Store assina após aprovar o pacote.

A compilação falha de propósito caso faltem identidade, SDK, runtime VLC validado, licença LGPL ou recursos. O MSIX **não é um arquivo instalável diretamente com duplo clique enquanto estiver sem assinatura**. Para testes locais fora da Store, use um pacote de teste assinado com certificado confiável, sem confundi-lo com a identidade final.

## Artes da listagem

Baixe `FocusPlayer-Store-Art` em Actions. O ícone 300×300 e as artes hero Full HD/4K estão preparados para a listagem. O [guia de artes](ARTES.md) detalha o envio e as capturas reais ainda necessárias. Não é necessário criar arte de jogos, Xbox ou HoloLens.

## Testes e revisão pré-publicação obrigatórios

- Instalar **através da Microsoft Store ou de MSIX de testes assinado** em Windows 11 Home limpo, **sem VLC instalado**. Verificar que a reprodução com libVLC embarcada e plugins funciona offline com MP4/H.264, MKV, áudio, legendas e controle de velocidade.
- Conferir ícones, seletor de arquivos, modo sempre no topo, Ctrl+Alt+Del, saída por frase, pausa, fim natural, preferências multilíngues e retorno à janela compacta.
- O WACK está descontinuado; a verificação local é opcional. Consulte [o guia WACK](WACK.md) e o artefato FocusPlayer-WACK; corrija erros aplicáveis. Avaliar acessibilidade (teclado, Narrador, DPI e alto contraste) e restauração segura da janela.
- Revisar **licenças de componentes Qt/PySide6, libVLC e codecs/plugins**, incluindo avisos, fontes e obrigações de relink LGPL. Consulte [a revisão de licenças](../docs/LICENCAS-E-DISTRIBUICAO.md) e o artefato FocusPlayer-License-Audit. O inventário não comprova conformidade; **não publicar até resolver os bloqueios de redistribuição**.
- Preparar pelo menos uma **captura real** do aplicativo em PNG para a listagem, de desktop 1366 × 768 ou maior. As capturas do job GUI headless de 535 × 255 não atendem a esse propósito e não devem ser esticadas artificialmente.
- Inserir as descrições de `store/listing/`, classificação indicativa e requisitos de sistema no Partner Center. A [política de privacidade pública](https://github.com/pablopcsantos/focus-player/blob/main/docs/PRIVACIDADE.md) está disponível no repositório público; informe a URL no Partner Center. Use [as notas de certificação](CERTIFICATION-NOTES.md).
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

O script local `store/build_msix.ps1` ainda aceita o modo de teste sintético `FOCUS_STORE_SMOKE_ONLY=1` com os identificadores UnitTests definidos para testes de desenvolvimento. O workflow principal usa exclusivamente a identidade oficial. Nunca envie um arquivo `_TEST-ONLY.msix` ou `_LOCAL-TEST.msix` ao Partner Center.

## Corrigir rejeição de upload por nome e famílias de dispositivos

O Partner Center rejeitou `Focus Player` como DisplayName. O manifesto agora lê `package_display_name` da identidade versionada; ambos os campos DisplayName são verificados no MSIX. Confirme `FocusPlayer` em Manage app names ou reserve o nome desejado no **mesmo produto**. Não altere Name/Publisher/PFN. Remova o pacote rejeitado `1.0.0.0`, carregue o novo MSIX de produção e aguarde a validação. Em Device family availability mantenha apenas Windows 10/11 Desktop; não marque Xbox, mobile, IoT, HoloLens, Team ou famílias futuras não testadas. `Windows.Desktop` já é a única família do manifesto, arquitetura x64. Se usar grupos de mercado, atribua um pacote aceito a cada grupo ou simplifique para um grupo de mercados com o mesmo pacote. Os avisos de ausência de pacote e de validação podem ser consequências da rejeição de nome. Não enviar para certificação enquanto houver erros ou bloqueios de licenciamento.
