"""Ícones de traço fino consistentes, renderizados em SVG pelo Qt."""
from xml.sax.saxutils import escape

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


PATHS = {
    "play": '<polygon points="8 5 19 12 8 19 8 5"/>',
    "pause": '<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>',
    "volume": '<path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="M15 9a5 5 0 0 1 0 6"/><path d="M18 6a9 9 0 0 1 0 12"/>',
    "mute": '<path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="m16 9 5 6m0-6-5 6"/>',
    "folder": '<path d="M3 7v12h18V7H11l-2-3H3v3Z"/>',
    "monitor": '<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M8 21h8m-4-3v3"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>',
    "lock": '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    "shield": '<path d="M12 2 20 5v6c0 6-4 9-8 11-4-2-8-5-8-11V5l8-3Z"/><path d="m9 12 2 2 4-4"/>',
    "chevron": '<path d="m7 10 5 5 5-5"/>',
    "sliders": '<path d="M4 6h6m4 0h6M4 12h2m4 0h10M4 18h10m4 0h2"/>'
               '<circle cx="12" cy="6" r="2"/><circle cx="8" cy="12" r="2"/>'
               '<circle cx="16" cy="18" r="2"/>',
    "more": '<circle cx="12" cy="5" r="1.3"/><circle cx="12" cy="12" r="1.3"/>'
            '<circle cx="12" cy="19" r="1.3"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19 12h3M2 12h3m7-7V2m0 20v-3m4.9-11.9 2.1-2.1M5 19l2.1-2.1m9.8 0L19 19M5 5l2.1 2.1"/>',
    "back": '<path d="m12 5-7 7 7 7"/><path d="M5 12h15"/>',
    "forward": '<path d="m12 5 7 7-7 7"/><path d="M19 12H4"/>',
    "skipback": '<path d="m9 8-5 4 5 4"/><path d="M4 12h10a5 5 0 1 1-5 5"/>',
    "maximize": '<path d="M8 3H3v5m0-5 7 7M16 21h5v-5m0 5-7-7"/>',
    "exit": '<rect x="3" y="3" width="13" height="18" rx="2"/><path d="M10 12h11m-4-4 4 4-4 4"/>',
    "tracks": '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2" fill="currentColor"/>',
    "captions": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M6 12h5m3 0h4M6 16h7"/>',
    "snapshot": '<rect x="2" y="6" width="20" height="15" rx="2"/><path d="m7 6 2-3h6l2 3"/><circle cx="12" cy="13" r="4"/>',
    "spark": '<path d="m12 2 1.8 6.2L20 10l-6.2 1.8L12 18l-1.8-6.2L4 10l6.2-1.8L12 2Z"/>',
    "minus": '<path d="M5 12h14"/>',
    "plus": '<path d="M5 12h14M12 5v14"/>',
}


def icon(name: str, color: str = "#F2F3F5", size: int = 20) -> QIcon:
    if name not in PATHS:
        raise KeyError(name)
    clean = escape(color)
    markup = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" stroke="' + clean + '" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        + PATHS[name] + '</svg>'
    )
    renderer = QSvgRenderer(QByteArray(markup.encode("utf-8")))
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)
