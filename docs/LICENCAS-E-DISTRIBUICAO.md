# Revisão de licenças e distribuição — 15/12/2026

**Revisão técnica inicial realizada. Redistribuição ainda NÃO aprovada. Não submeter à Store até resolver os bloqueios abaixo.** O repositório público não possui licença explícita do código próprio; visibilidade não equivale a autorização de redistribuição. Nenhuma licença autoral foi atribuída sem autorização.

| Componente | Licenciamento de referência e avaliação |
|---|---|
| Qt/PySide6 Essentials/Shiboken6 | LGPLv3/GPLv3 ou comercial; partes de terceiros têm termos próprios. Conferir módulos, avisos, fontes correspondentes e direito de substituir bibliotecas. |
| libVLC/libvlccore 3.0.24 | LGPLv2.1 ou posterior. DLLs separadas ajudam, mas não resolvem todas as obrigações. |
| Plugins VLC e dependências | Mistura de LGPL, GPL e outros termos. O build copia amplamente o ZIP oficial. Mapear cada binário e suas dependências/contrib; não presumir que todos são LGPL. |
| python-vlc 3.0.21203 | LGPL; conferir texto e fontes da distribuição específica. |
| CPython | PSF e termos de terceiros; conservar LICENSE e avisos. |
| PyInstaller | GPLv2 com exceção de empacotamento; arquivos Apache-2.0. A exceção não altera as licenças de outras bibliotecas. |
| Codecs | Licenças autorais e possíveis patentes por mercado; licença open source não é autorização universal de patentes. |

## Medidas implementadas

O build registra versões reais das distribuições Python, METADATA, avisos disponíveis, LICENSE do CPython quando encontrado e inventário dos arquivos de staging com SHA-256. O MSIX inclui ThirdPartyLicenses/; o artefato FocusPlayer-License-Audit contém inventário e avisos. Metadados não são um SBOM definitivo e não provam cobertura de todas as licenças.

## Bloqueios

1. Conferir o inventário real; mapear DLLs Qt, plugins VLC e dependências a licenças, copyrights e fontes correspondentes (inclusive contrib, patches e scripts de build). O tarball VLC não é automaticamente fonte completa dos binários Windows.
2. Fornecer acesso durável às fontes correspondentes exatas conforme as licenças, registrando versões, hashes e método de distribuição; os links upstream abaixo são referências, não prova de cumprimento.
3. Demonstrar que o destinatário pode substituir bibliotecas LGPL e executar versões modificadas. O MSIX assinado tem pasta protegida. Avaliar termos da Store e LGPL e testar uma rota legítima de reconstrução/reempacotamento/instalação, sem desativar segurança. Um ZIP de desenvolvimento não prova isso. Se incompatível, avaliar licença comercial Qt (não resolve VLC), backend alternativo, distribuição alternativa ou licenciamento livre apropriado com autorização do autor.
4. Resolver compatibilidade GPL dos plugins e licenças/patentes de codecs por mercado. Se necessário, construir runtime reduzido auditado ou substituir backend; não remover plugins indiscriminadamente.
5. Definir expressamente a licença do código próprio e revisar termos do Partner Center. Consultar especialista em licenciamento quando necessário.

## Referências

- https://www.qt.io/development/open-source-lgpl-obligations — alerta sobre possíveis conflitos LGPL/lojas.
- https://doc.qt.io/qt-6/licensing.html
- https://doc.qt.io/qtforpython-6/licenses.html
- https://download.qt.io/archive/qt/
- https://download.qt.io/official_releases/QtForPython/
- https://get.videolan.org/vlc/3.0.24/vlc-3.0.24.tar.xz
- https://www.videolan.org/legal.html
- https://pypi.org/project/python-vlc/3.0.21203/
- https://docs.python.org/3/license.html
- https://www.pyinstaller.org/en/stable/license.html
- https://learn.microsoft.com/en-us/windows/apps/publish/store-policies

Reprodução do build: checkout do commit do artefato, Python 3.12 x64, Windows SDK, versões registradas no inventário, store/build_msix.ps1 e ZIP VLC com hash fixado. modern/README.md explica execução a partir do código. Não desative verificações de assinatura.
