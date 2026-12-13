# Licenças e distribuição

O Focus Player usa **PySide6/Qt** e **python-vlc/libVLC 3.x**. As condições de distribuição dependem dos pacotes e componentes efetivamente incluídos. Antes de publicar instaladores, revisar as licenças Qt (LGPL/GPL/comercial), as obrigações de LGPL das bibliotecas libVLC, avisos de copyright e a possibilidade de substituição/relink das bibliotecas quando aplicável.

A prévia ZIP instala PySide6 via pip em um ambiente virtual e utiliza VLC instalado separadamente; o EXE PyInstaller incorpora partes da distribuição Qt, portanto requer auditoria adicional das bibliotecas Qt embarcadas. Nenhuma licença ou chave de terceiros é fornecida neste repositório.

Documentação oficial:
- Qt / licensing: https://www.qt.io/licensing/
- python-vlc / libVLC: https://www.videolan.org/vlc/libvlc.html
- PyInstaller: https://pyinstaller.org/
