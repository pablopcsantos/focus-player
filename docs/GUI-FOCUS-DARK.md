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

1. Tela de preparação **compacta**: selecionar vídeo, modo e duração no mesmo cartão, botão Iniciar e Configurações sem o título interno do aplicativo.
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

Os jobs `modern-static` e `modern-gui-smoke` validam regras e exercitam a interface Qt, incluindo a janela de configurações, o botão Encerrar e a volta ao início após a confirmação. O smoke exporta `FocusPlayer-Modern-Preview.png` como artefato da CI.\n\nA página Histórico foi removida da versão Qt. A janela abre em tamanho reduzido (aproximadamente 615 × 316 px); expandir ou maximizar é reservado à reprodução. O ícone gráfico principal é gerado por `scripts/build_icon.py` com a mesma paleta da GUI, em resoluções de 16 a 256 px. A ação Configurações utiliza ícone próprio com controles deslizantes, em lugar da engrenagem anterior.\n\nO job `modern-static` valida regras puras de foco, tokens, código e arquivos. O job `modern-package` produz o ZIP com lançador. O job Windows opcional deve validar importação e renderização de Qt em ambiente sem tela (screenshot) e gerar EXE pelo PyInstaller. **Não anunciar paridade funcional do isolamento antigo** até testes em Windows 11 Home com o usuário.

## Atualização — início reduzido e frase editável

A tela de preparação do **Focus Player Modern** foi reduzida a **Vídeo**, **Modo**, **Duração**, **Iniciar**, com **Histórico** e **Configurações** discretos no topo. Não há mais textos promocionais, avisos decorativos, barras de navegação extensas nem cartões redundantes.

Em **Configurações**, escolha a frase de encerramento antecipado. Pode editá-la livremente entre **40 e 500 caracteres**, restaurar o padrão ou cancelar sem salvar. O texto é normalizado para uma linha e persistido localmente no **QSettings** (`FocusPlayer / Modern`), para as próximas execuções. Cada sessão memoriza a frase vigente quando começou, impedindo inconsistências. A janela de encerramento mostra a frase configurada e exige uma digitação exata sem colagem. Após digitá-la, é possível clicar **Encerrar sessão** ou pressionar **Enter** para confirmar.

**Correção da falha relatada:** o código tentava avaliar `QDialog.DialogCode.Accepted` sem importar `QDialog`. Isso provocava `NameError` depois que o usuário confirmava a frase e deixava a reprodução ativa. O import foi incluído, e testes reais da GUI verificam a confirmação, a parada do backend, o registro e o retorno à preparação. A falha de gravação do histórico também não deve mais interromper a finalização.

**Segurança:** a frase dificulta a saída impulsiva, mas não bloqueia Ctrl+Alt+Del nem a recuperação do Windows. A tela de Configurações não pode ser aberta com uma sessão em andamento.


## Ajuda dentro de Configurações

A janela Configurações contém duas abas, **Frase** e **Modos e duração**. A aba informativa diferencia Normal, Leve, Moderado e Intenso de acordo com a implementação de `modern/policy.py`. Os modos Leve e Moderado terminam ao completar o tempo efetivamente assistido configurado; o Intenso não interrompe o vídeo por atingir a meta. No modo Moderado ou Intenso, pausar exige confirmação. Valor 0 deixa a reprodução continuar até o fim.
