# Artes e capturas — Microsoft Store (Windows desktop)

Identidade visual: grafite, verde-lima e branco suave. O triângulo pequeno permanece com centroide (128,128) no ícone. O acabamento utiliza degradês suaves, anel mais espesso e borda discreta; sem letras no ícone. A arte hero usa planos abstratos que convergem para o símbolo central, sem texto, sem mockups de dispositivos e sem imagens de terceiros.

## Arquivos da listagem

O artefato **FocusPlayer-Store-Art** é gerado pelo workflow no GitHub Actions.
- `FocusPlayer-Store-Icon-300x300.png`: ícone 1:1 recomendado para a listagem; enviar na seção Store logos / App tile icon.
- `FocusPlayer-Super-Hero-1920x1080.png`: arte promocional 16:9 recomendada, sem título nem outros textos.
- `FocusPlayer-Super-Hero-3840x2160.png`: alternativa 4K da mesma arte; escolher uma das duas resoluções.
- `FocusPlayer-Icon-1024x1024.png`: matriz de alta resolução para usos futuros, não substitui o ícone 300x300.
- `assets/focus-player.svg` e `assets/store/hero.svg`: fontes vetoriais editáveis.
- O ICO Windows e as imagens do manifesto MSIX (44, 150 e 50 px, com escalas) são gerados automaticamente a partir da mesma identidade visual. Não enviar o ICO na listagem.

Não são necessários os materiais específicos para Xbox, jogos ou HoloLens, pois o aplicativo é Windows desktop. Trailer é opcional; não há necessidade de criá-lo para a primeira publicação.

## Capturas de tela reais (pendentes)

É necessário pelo menos 1 screenshot PNG desktop, de 1366x768 ou maior (máximo 50 MB por arquivo). Recomendamos 5, em 1920x1080, capturadas no Focus Player instalado. Não use a prévia pequena do CI como screenshot de loja, não estique imagens nem invente telas.

1. Reprodução em tela cheia, mostrando os controles e um vídeo de sua autoria ou licenciado para divulgação.
2. Controles de velocidade, volume e linha do tempo.
3. Menu de faixas de áudio/legendas (com mídia apropriada).
4. Configurações de idioma e frase.
5. Confirmação de encerramento antecipado (com frase padrão).

Use Win+PrtSc (pasta Imagens/Capturas de Tela) ou a Ferramenta de Captura, em uma tela limpa, sem nomes de arquivos pessoais, notificações ou dados privados. Para janelas pequenas, capture o desktop em resolução adequada, sem ampliar artificialmente. Prefira PNG original, sem logotipos sobrepostos, texto de marketing ou elementos acrescentados. Para cada listagem PT-BR, es-ES e en-US, use capturas da interface no idioma correspondente quando possível; a arte hero e o ícone não contêm texto e são reutilizáveis. A Microsoft permite legenda descritiva de até 200 caracteres, fornecida separadamente.

## Publicação

Na seção Listagens da Store do Partner Center, selecione as imagens correspondentes. As capturas de tela ainda dependem de execução real do aplicativo em Windows. As artes geradas não são capturas de tela. A aprovação do pacote e das artes cabe à Microsoft.

Referência: https://learn.microsoft.com/pt-br/windows/apps/publish/publish-your-app/msix/screenshots-and-images
