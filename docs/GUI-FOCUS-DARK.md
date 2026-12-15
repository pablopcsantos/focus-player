# Interface e experiência de foco

## Identidade visual

Tema grafite muito escuro: fundo `#0D0F14`, superfícies `#151922` / `#1C212B`, destaque lima `#D7F178`, texto `#F2F3F5`. Botões arredondados, ícones SVG outline e janela inicial pequena (535 × 255 pixels no escalonamento padrão). Apenas um botão de ajustes com ícone de controles deslizantes.

O ícone principal é mantido em `assets/focus-player.svg` e convertido em ICO multirresolução por `scripts/build_icon.py`. O acabamento do ícone usa degradê grafite, anel lima de 20 px e contorno discreto. O triângulo central usa vértices (112,98), (160,128), (112,158), cujo centroide é (128,128).

## Fluxo

1. **Preparação:** Abrir vídeo, Duração, Iniciar ou Configurações. Sem nome repetido, seleção de modos ou Histórico.
2. **Configurações:** selecionar PT-BR, Español ou English; editar a frase de encerramento; ler a explicação da sessão e da duração.
3. **Reprodução:** janela em tela cheia sempre no topo, com controles de VLC.
4. **Encerramento antecipado:** redigitar a frase configurada integralmente, sem colagem. O fim natural dispensa a frase.
5. **Depois:** retornar à janela compacta.

## Duração e limites

Duração é uma **meta**, não um temporizador que força a saída: só conta o tempo efetivamente assistido, desconsiderando pausas; 0 significa sem meta. No término natural do vídeo, a sessão é concluída. A janela topmost reduz distrações mas não barra outros programas, janelas de segurança nem mecanismos de recuperação do Windows.

## Tecnologia

PySide6/Qt, libVLC 3.x, QSettings, PyInstaller (EXE opcional). Nenhum componente de quiosque, política de apps, desktop dedicado, AppLocker ou Shell Launcher está ativo ou incluído na base atual.
