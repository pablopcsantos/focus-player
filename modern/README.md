# Focus Player — Qt / Windows

Esta é a **única implementação mantida**: PySide6 para interface escura e python-vlc/libVLC 3.x para vídeo. Os antigos protótipos Win32, isolamento de desktop e bloqueios administrativos foram retirados.

## Como executar

Requer Python 3.11+ x64 e VLC 3.x x64 instalados. Extraia o artefato `FocusPlayer-Modern-Qt-Preview.zip` e execute `Iniciar-FocusPlayer-Moderno.cmd`. Ele instala dependências numa pasta `.venv` isolada. Se quiser gerar um EXE localmente, use `Compilar-EXE-Moderno.cmd`, também com VLC instalado.

## Interface e tradução

A abertura compacta tem apenas um seletor de vídeo, a meta de duração, Iniciar e Configurações. Não há escolha de modo nem Histórico. Em **Configurações**, escolha Português (Brasil), Español ou English. A interface inteira, as mensagens e a frase padrão são localizadas. Frases personalizadas permanecem intactas ao mudar o idioma. Idioma, frase e duração ficam salvos pelo QSettings.

As legendas externas, opções do vídeo e controles da libVLC permanecem disponíveis durante a reprodução.

## Concentração

Toda sessão ocupa tela cheia e fica no topo das janelas comuns. A meta de duração serve como orientação; não encerra o vídeo quando cumprida. Pausar pede confirmação, e a saída antecipada exige a digitação de uma frase de pelo menos 40 caracteres, editável nas Configurações, sem Ctrl+V ou colagem pelo menu do campo de saída.

**Limite:** janela topmost não é bloqueio global de execução de programas. Alt+Tab, janelas do sistema, Ctrl+Alt+Del e recuperação do Windows não são suprimidos. Outros aplicativos continuam em execução.

## Estrutura e testes

- `app.py` — janela de preparação, vídeo, controles e sessão topmost
- `widgets.py` — botões, diálogo de encerramento e Configurações
- `i18n.py` — traduções PT-BR, es e en e frases de saída padrão
- `policy.py` — regra pura de duração, avanço e validação da frase
- `player.py` — libVLC
- `theme.py` e `icons.py` — interface grafite/lima e ícones vetoriais
- `windows.py` — título escuro via DWM quando disponível

GitHub Actions: [workflow de compilação e publicação](../.github/workflows/store.yml), com testes automatizados, prévia de código e dois artefatos MSIX separados (Store e teste local). A compilação EXE avulsa permanece disponível pelo script local. A validação offscreen não substitui um teste de reprodução real no Windows 11 Home.

Licenças PySide6/Qt e libVLC devem ser observadas antes de distribuição pública.
