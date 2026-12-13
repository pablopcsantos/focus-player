"""Only SVG controls used by the one-mode Qt player."""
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
    "sliders": '<path d="M4 6h6m4 0h6M4 12h2m4 0h10M4 18h10m4 0h2"/>'
               '<circle cx="12" cy="6" r="2"/><circle cx="8" cy="12" r="2"/>'
               '<circle cx="16" cy="18" r="2"/>',
    "more": '<circle cx="12" cy="5" r="1.3"/><circle cx="12" cy="12" r="1.3"/>'
            '<circle cx="12" cy="19" r="1.3"/>',
    "forward": '<path d="m12 5 7 7-7 7"/><path d="M19 12H4"/>',
    "skipback": '<path d="m9 8-5 4 5 4"/><path d="M4 12h10a5 5 0 1 1-5 5"/>',
    "exit": '<rect x="3" y="3" width="13" height="18" rx="2"/><path d="M10 12h11m-4-4 4 4-4 4"/>',
    "tracks": '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2" fill="currentColor"/>',
    "captions": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M6 12h5m3 0h4M6 16h7"/>',
}


def icon(name: str, color: str = "#F2F3F5", size: int = 20) -> QIcon:
    if name not in PATHS:
        raise KeyError(name)
    markup = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" stroke="' + escape(color) + '" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'
        + PATHS[name] + '</svg>'
    )
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(QByteArray(markup.encode("utf-8"))).render(painter)
    painter.end()
    return QIcon(pix)
