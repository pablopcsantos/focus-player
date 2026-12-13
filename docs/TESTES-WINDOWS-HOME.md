# Focus Player — plano de teste no Windows 11 Home

## Preparação

- Extraia ambos os executáveis para a mesma pasta; VLC 3.x x64 precisa estar instalado.
- Salve seu trabalho antes de iniciar `FocusPlayer-Foco.exe`.
- Escolha um vídeo MP4 ou MKV com pelo menos 3 minutos; um segundo vídeo com trilhas de áudio/legendas ajuda a verificar as demais funções.
- **Ctrl+Alt+Del** continua sendo o caminho de recuperação do Windows caso haja problema com o desktop dedicado. Nenhuma função do player deve interceptar isso.

## 1. Digitação obrigatória para encerrar

1. Inicie um vídeo em **Intenso**. Clique em **Encerrar**.
2. Observe o texto completo exibido. Com a caixa vazia, o botão de confirmação deve permanecer desabilitado.
3. Tente colar texto com **Ctrl+V**, **Shift+Insert**, menu de contexto e arrastar um arquivo. A caixa não deve aceitar colagem.
4. Digite parte da frase: não deve liberar. Digite integralmente, inclusive acentos e ponto final: deve habilitar.
5. Clique em **Voltar ao vídeo**: não encerra. Abra novamente e digite; deve registrar encerramento antecipado.
6. Repita com **Esc** e **Alt+F4**. Não deve haver caminho de encerramento fácil só com uma caixa Sim/Não.
7. Com a caixa aberta, deixe um vídeo curto terminar. A caixa deve desaparecer e a sessão encerrar sem exigir digitação.
8. Caso haja falha grave, confirme que o Windows ainda permite recuperação pelo **Ctrl+Alt+Del**.

## 2. Linha do tempo e reprodução

1. Inicie em **Normal**. Confirme a exibição `mm:ss / mm:ss` e arraste a barra para o meio e para o fim do vídeo.
2. Inicie em **Intenso**, assista alguns segundos e tente arrastar para a metade do vídeo. O programa deve limitar a busca ao trecho já assistido.
3. Volte 10 segundos, pause e retome. Verifique o comportamento quando o vídeo não tem duração definida.
4. Teste as velocidades 0,25x, 1,00x, 1,5x e 4x; teste botão +/− e menu de velocidades.

## 3. Áudio, legendas e opções VLC

1. Ajuste volume 0–200% e botão **Mudo**. Observe se silencia/restaura.
2. Em vídeo com múltiplas faixas de áudio, clique **Faixa de áudio** e troque a trilha.
3. Em vídeo com legendas internas, clique **Legendas** e alterne entre faixas / desligado. Teste sincronização +/- 0,1 segundo.
4. No modo **Normal** ou **Leve**, carregue uma legenda externa `.srt` pelo menu.
5. No modo Intenso, confirme que **não** há seletor de arquivo externo para legendas.
6. Abra **Opções**: altere proporção original/16:9/4:3/21:9; teste captura de quadro (F12) em `Imagens\FocusPlayer`.
7. Em vídeo com capítulos, teste PageUp/PageDown. Modo Intenso não deve permitir avançar para capítulo ainda não assistido.
8. Nos modos não Intensos, use F11 para entrar e sair de tela cheia.

## 4. Design e acessibilidade

- Verifique que o campo de duração não possui borda 3D, mas tem contorno arredondado e legibilidade.
- Verifique os quatro cartões, botões rápidos e modal de saída com fonte Segoe UI, foco visível e navegação por Tab.
- Teste escalas de exibição de 100%, 125% e 150% e resolução de tela padrão.
- Confira texto, botões e controles: sem sobreposição em 1366×768 e 1920×1080 (dois monitores, se disponível).
- O aplicativo **ainda utiliza Win32**, não WinUI 3. Ver `docs/MIGRACAO-INTERFACE-WINUI3.md` no repositório.

## 5. Segurança e recuperabilidade

- O modo Intenso permanece `TOPMOST` até o vídeo terminar (a meta de minutos não encerra antecipadamente).
- O modo dedicado deve restaurar o desktop original ao encerrar.
- Teste falha de arquivo/codec e cancelamento de diálogo.
- Confirme que o aplicativo não instala serviços, não modifica políticas nem tenta bloquear atalhos globais do Windows.
- Limite: o programa dificulta **distrações**, mas não impede um usuário determinado de encerrar processos ou acessar todos os recursos do Windows Home.

**Dados locais:** sessões em `%LOCALAPPDATA%\FocusPlayer\sessions.tsv`; capturas em `Imagens\FocusPlayer`. Os nomes dos vídeos podem aparecer no histórico e nas capturas salvas, que permanecem locais.
