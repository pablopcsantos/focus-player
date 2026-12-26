# FocusPlayer

*Outros idiomas: [English](README-en.md) · [Español](README-es.md)*

---

Reprodutor de vídeos locais para Windows 10/11 x64, com interface escura Qt/PySide6 e libVLC. Durante a sessão, o vídeo ocupa a tela inteira e a janela permanece sempre acima das janelas comuns para reduzir distrações.

**Repositório oficial:** [pablopcsantos/focus-player](https://github.com/pablopcsantos/focus-player). O desenvolvimento e a compilação agora utilizam o GitHub e GitHub Actions. A identidade do produto na Microsoft Store permanece a mesma.

## Testar o programa

Abra [Actions](https://github.com/pablopcsantos/focus-player/actions/workflows/store.yml), selecione uma execução concluída da branch `main` e baixe o artefato desejado (é necessário estar conectado ao GitHub). O ZIP externo deve ser extraído antes de usar seus arquivos.

| Artefato | Finalidade |
| --- | --- |
| `FocusPlayer-MSIX-LOCAL-TEST` | Instalar em seu PC de testes. Inclui MSIX assinado, certificado público temporário, instruções e SHA-256. |
| `FocusPlayer-MSIX-STORE` | Enviar ao Partner Center. MSIX sem assinatura; não é instalável diretamente. |
| `FocusPlayer-Store-Art` | Ícone 300×300, arte hero 16:9 em Full HD/4K e fontes vetoriais para a listagem. |
| `FocusPlayer-Source-Preview` | Prévia de código com iniciador e captura de interface; requer Python 3.11+ x64 e VLC 3.x x64 instalados. |

Para testar o MSIX, siga o arquivo `LEIA-ME-TESTE-LOCAL.txt` do próprio artefato. O certificado deve ser confiado somente em **Pessoas Confiáveis do Computador Local**, no computador de testes. Não use o arquivo de teste para publicação. Ambos os MSIX incluem o motor VLC e o runtime Python/Qt, sem instalação separada dessas dependências. O erro 0x800B010A ao abrir o MSIX da Store é esperado enquanto estiver sem assinatura confiável.

## Funcionamento

- Abertura compacta com Abrir vídeo, Duração, Iniciar e Configurações, sem seleção de modos nem histórico.
- Tela cheia sempre em primeiro plano durante a sessão. Retorno à janela compacta ao terminar.
- Duração (0–240 minutos) é apenas uma meta de tempo assistido; pausas não contam. Zero desativa a meta e atingir a meta não termina o vídeo.
- Confirmação para pausar e digitação exata, sem colagem, de uma frase editável de 40–500 caracteres para sair antes do fim.
- Em Configurações → Reprodução, ajuste o retrocesso do botão e da seta esquerda (1–3600 s, padrão de 10 s) e escolha se a janela deve abrir ao entrar no Windows (MSIX). Os botões − e + ajustam a velocidade em 0,05×.
- Revisão de segmentos já vistos, velocidade 0,25–4x, volume 0–200%, mudo, faixa de áudio, legendas externas, proporção e captura de quadro.
- Idiomas Português (Brasil), Español e English. Preferências armazenadas localmente; frases personalizadas são preservadas.

O primeiro plano é uma barreira visual, não um bloqueio do Windows. Outros aplicativos podem continuar em execução e telas de segurança ou outras janelas prioritárias podem se sobrepor. Ctrl+Alt+Del e a recuperação do sistema permanecem disponíveis.

## Compilação e publicação

O workflow [FocusPlayer - Microsoft Store](.github/workflows/store.yml) executa testes de domínio, manifesto, interface Qt offscreen, empacotamento Windows x64 com PyInstaller onedir e MakeAppx e verificação da assinatura do pacote de teste. É acionado por push em main ou manualmente em Actions > Run workflow. O MSIX de produção é preservado antes de assinar uma cópia separada. Nenhuma chave privada é distribuída.

A identidade oficial e a versão candidata `1.0.3.0` estão em [store/identity.json](store/identity.json). O nome reservado confirmado pelo responsável pelo aplicativo é `FocusPlayer` (sem espaço), usado nos dois campos DisplayName do MSIX e na interface. Apenas Windows 10/11 Desktop x64 é suportado.

**Situação:** os testes automatizados e o empacotamento Windows do workflow de identidade visual foram concluídos com sucesso. O autor relatou sucesso no teste local do Windows (sem detalhar cada cenário ou a presença de VLC externo). **Publicação ainda pendente:** confirmação de reprodução sem VLC separado, avaliação de licenças Qt/libVLC e plugins, WACK, capturas reais, privacidade e submissão ao Partner Center. Os artefatos de CI não equivalem a uma aprovação da Microsoft. Leia [o guia de publicação e teste](store/README.md).

## Estrutura

`modern/` (player Qt, tradução e regras de foco), `assets/` (ícone), `scripts/` (empacotamento/testes), `store/` (MSIX, identidade, listagem e assinatura local), `tests/` e `.github/workflows/` (CI). Os mecanismos de isolamento Win32 e as antigas políticas de bloqueio não fazem parte desta implementação. O histórico Git foi preservado.

Documentação: [interface](docs/GUI-FOCUS-DARK.md), [código Qt](modern/README.md), [licenças](docs/LICENCAS-E-DISTRIBUICAO.md), [privacidade](docs/PRIVACIDADE.md).

## Artes da Microsoft Store

O ícone do executável e do MSIX utiliza o acabamento grafite/lima atualizado. O artefato `FocusPlayer-Store-Art` contém os PNGs de listagem e as fontes SVG. Consulte [o guia de artes e capturas](store/ARTES.md). As capturas reais do programa instalado ainda precisam ser produzidas; não use as imagens promocionais como screenshots.


## Preparação para certificação

[Política de privacidade pública](https://github.com/pablopcsantos/focus-player/blob/main/docs/PRIVACIDADE.md) · [Revisão de licenças](docs/LICENCAS-E-DISTRIBUICAO.md) · [Notas de certificação](store/CERTIFICATION-NOTES.md) · [WACK](store/WACK.md). O workflow coleta inventário e avisos em `FocusPlayer-License-Audit` e tenta o WACK opcional em `FocusPlayer-WACK`. O WACK está descontinuado; examine os relatórios reais. A revisão técnica não autoriza redistribuição: resolver os bloqueios de licenças antes do envio.

## 👤 Autoria e desenvolvimento

Aplicação desktop de reprodução de vídeos desenvolvida de forma independente por Pablo Phillipe Cândido dos Santos, destinada a apoiar sessões de estudo com menos distrações, por meio da reprodução em tela cheia e de uma confirmação de encerramento antecipado.

O desenvolvimento contou com ferramentas de inteligência artificial generativa como recurso auxiliar, mantendo-se sob responsabilidade do autor a concepção, implementação, integração e verificação do projeto.

Currículo Lattes: [http://lattes.cnpq.br/9500873674712528](http://lattes.cnpq.br/9500873674712528)
