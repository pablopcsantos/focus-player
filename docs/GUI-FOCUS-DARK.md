# Guia visual — Focus Player Modern (tema grafite profundo)

Esta especificação adapta os princípios do documento anexado `prompt_design_moderno_python.md`, sem copiar sua estrutura de dashboard de forma literal. O usuário pediu **tons mais escuros**, não o tema claro original.

## Diretrizes aplicadas

| Princípio do prompt | Aplicação ao player |
|---|---|
| Suavidade | Pílulas, cantos de 14–22 px, fontes suaves e botões sem linhas duras |
| Três camadas | Fundo `#0D0F14` + painel `#151922` + cartões `#1C212B` |
| Único acento | Verde-limão moderado `#D7F178`, somente ações/seleções |
| Respiro | Margens 20–28 px, espaçamentos 8/12/16/24 px |
| Tipografia | Segoe UI Variable ou Segoe UI, texto geral 13 px |
| Componentes | `PillButton`, `Surface`, `ConfirmExitDialog` e ícones SVG |
| Estados | `hover`, `pressed`, `focus`, `disabled` para botões/inputs |
| Escala de tela | Layout Qt com layouts, `QScrollArea`, geometria responsiva e inicialização maximizada |
| Tela do vídeo | O vídeo ocupa o espaço principal, sem barra lateral durante a reprodução |
| Clareza | Distinção visível entre controles comuns, ação primária e encerramento |
| Segurança | Tela Intenso topmost, frase digitada e recuperação Windows preservada |

## Hierarquia de uso

1. Tela inicial: selecionar vídeo, intensidade e meta em cartão lateral.
2. Player: grande superfície de vídeo em preto, timeline, controles de áudio, legenda, taxa e ações secundárias.
3. Encerrar: diálogo próprio, texto e digitação em campos escuros, confirmação desabilitada até a frase coincidir.

## Diferenças deliberadas

- **Não** usar cartões brancos: pedido do usuário foi tema escuro predominante.
- **Não** forçar tabelas, páginas ou navegação SaaS: um player não precisa de painel de gestão pesado.
- **Não** usar cores berrantes em gradientes de botão; eles devem ser planos ou quase planos.
- Não adicionar dependências iconográficas externas: ícones vetoriais próprios com mesmo traço, renderizados via `QtSvg`.
- Não substituir automaticamente o executável Win32: dependências Qt exigem validação Windows do frontend e do runtime.
- O novo frontend não equivale ainda ao desktop dedicado antigo. Só a sobreposição topmost e a fricção de saída foram implementadas nesta etapa.

## Fontes oficiais das bibliotecas

- Estilos QSS: https://doc.qt.io/qtforpython-6/tutorials/basictutorial/widgetstyling.html
- Qt for Python: https://doc.qt.io/qtforpython-6/
- Python-vlc: https://python-vlc.readthedocs.io/en/latest/
- Empacotamento para Windows com `pyside6-deploy`: https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html

## Validação

O job `modern-static` valida regras puras de foco, tokens, código e arquivos. O job `modern-package` produz o ZIP com lançador. O job Windows opcional deve validar importação e renderização de Qt em ambiente sem tela (screenshot) e gerar EXE pelo PyInstaller. **Não anunciar paridade funcional do isolamento antigo** até testes em Windows 11 Home com o usuário.
