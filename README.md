# Focus Player

Um reprodutor de vídeo para Windows 11/10 x64 com **interface escura em Qt/PySide6**, reprodução libVLC e concentração em tela cheia **sempre no primeiro plano**. Há apenas um tipo de sessão — sem seletor de modos.

## Instalação para teste

Baixe o artefato do job `modern-package` da última pipeline `main` e extraia `FocusPlayer-Modern-Qt-Preview.zip`. A prévia inclui `Iniciar-FocusPlayer-Moderno.cmd` e requer Python 3.11+ x64 e VLC 3.x x64 instalados. O script prepara um ambiente virtual e instala PySide6 e python-vlc nele. A primeira execução necessita de internet. No job opcional `modern-windows-exe`, o GitLab pode gerar `FocusPlayer-Modern.exe`, que não exige Python instalado, mas ainda exige VLC x64.

## Funcionamento

- Janela de abertura pequena, com **Abrir vídeo**, **Duração**, **Iniciar** e **Configurações**.
- Ao iniciar vídeo: tela cheia e janela sempre no topo das janelas comuns (`Qt.WindowStaysOnTopHint`).
- A duração configurada (0–240 min) é uma **meta de tempo efetivamente assistido**. Pausas não contam; a reprodução prossegue até o vídeo terminar, independentemente de a meta ter sido alcançada. Zero desativa a meta.
- Para encerrar antes do final, o usuário deve **digitar exatamente a frase longa** definida em Configurações. Colagem pelo campo de confirmação é bloqueada; cancelar volta à sessão.
- Pausar durante a reprodução solicita confirmação. Pode rever segmentos já assistidos, mas não avançar para partes ainda não vistas.
- Controles de vídeo: velocidade 0,25x–4x, linha do tempo, volume 0–200%, silenciar, selecionar faixas de áudio/legendas, legendas externas, proporção e captura de quadro.
- **Idiomas:** Português (Brasil), Español e English, selecionáveis em **Configurações**; preferência salva localmente e frase padrão adaptada ao idioma. Frases personalizadas são preservadas.

## Importante sobre a concentração

A janela sempre no topo é uma barreira **visual**, não um controle de segurança do Windows. Pode haver outras janelas topmost, telas de sistema ou mecanismos de recuperação que se sobreponham. O Focus Player **não impede o lançamento de aplicativos** nem bloqueia `Ctrl+Alt+Del`, o Gerenciador de Tarefas ou outros mecanismos de recuperação. Não deve ser usado como quiosque seguro.

## Código enxuto

O repositório mantém **somente** o frontend Qt/libVLC: `modern/`, `focus_modern.py`, `scripts/` (ícone, testes e empacotamento), `tests/`, `assets/focus-player.svg`, documentação e CI. Os protótipos antigos Win32, desktop isolado, Job Objects, scripts AppLocker, Shell Launcher, quiosque, MSIX e as rotas de compilação correspondentes foram excluídos da versão principal; permanecem recuperáveis no histórico Git.

O ícone SVG possui anel `#D7F178`, fundo grafite `#151922` e triângulo reduzido centrado em (128,128). A CI gera o ICO com sete tamanhos para ZIP/EXE.

Mais detalhes em `modern/README.md` e `docs/GUI-FOCUS-DARK.md`. Informações de bibliotecas e licenças em `docs/LICENCAS-E-DISTRIBUICAO.md`.


## Preparação para Microsoft Store

A estrutura para gerar **MSIX offline** foi adicionada em `store/`. O job `store-preflight` testa a estrutura, e `store-msix` constrói o MSIX no Windows com a identidade **real do Focus Player**, após fornecer os valores correspondentes ao Partner Center e a soma SHA-256 oficial do VLC. **O app ainda não foi submetido, assinado ou certificado pela Microsoft.** Consulte [store/README.md](store/README.md).



## Teste de MSIX no Windows

O MSIX para upload no Partner Center é **intencionalmente sem assinatura** e falha na instalação direta (por exemplo, 0x800B010A). Para testar antes da certificação, use o novo job `store-msix-local-test`, que produz o MSIX assinado temporariamente e um certificado **público** `.cer` para confiar apenas no PC de testes. Veja `store/README.md`. Não altere as configurações de segurança do Windows para instalar o pacote de produção sem assinatura.
