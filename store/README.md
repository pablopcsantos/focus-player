# Publicar Focus Player na Microsoft Store — MSIX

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

## Dados indispensáveis do Partner Center

1. Reservar **Focus Player** (ou o nome disponível escolhido) em **Partner Center → Apps and games → New product → MSIX or PWA app**. Não reutilizar a identidade do StartupMessage/Floatly.
2. Abrir **Product identity** do Focus Player e copiar literalmente:
   - `Package/Identity/Name` → variável CI `FOCUS_STORE_IDENTITY_NAME`;
   - `Package/Identity/Publisher` → `FOCUS_STORE_PUBLISHER`;
   - `PublisherDisplayName` → `FOCUS_STORE_PUBLISHER_DISPLAY`.
3. Definir `FOCUS_STORE_VERSION=1.0.0.0` na primeira publicação (ou a versão posterior, sempre maior e com último campo `0`).
4. Em GitLab → Settings → CI/CD → Variables, adicionar as **três variáveis de identidade** (e opcionalmente `FOCUS_STORE_VERSION`). `Name`, `Publisher` e `PublisherDisplayName` não são senhas; não é preciso armazenar certificado privado ou credenciais do Partner Center. O ZIP VideoLAN x64 e seu hash oficial já estão fixados no script. O ZIP pode ser fornecido a um runner Windows via `FOCUS_VLC_ARCHIVE_PATH`, se disponível.

**Não foi fornecida uma identidade do Focus Player para o Partner Center.** Os únicos identificadores de loja anteriormente mencionados são de outros aplicativos e não devem ser usados aqui.

## Job Microsoft Store MSIX

Acesse a última pipeline `main` com testes aprovados e inicie manualmente **store-msix**. Se todas as variáveis e o Windows SDK estiverem disponíveis, será criado `dist/Store/<Name>_<Version>_x64.msix`, ainda sem assinatura, **para upload ao Partner Center**; a Store assina após aprovar o pacote.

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
