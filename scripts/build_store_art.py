"""Render upload-ready Microsoft Store artwork from versioned vector masters.

Uses the Qt SVG renderer already installed for the app; no stock imagery.
Run: python -m scripts.build_store_art
"""
import os
import struct
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def render(source: Path, target: Path, w: int, h: int):
    renderer = QSvgRenderer(str(source))
    if not renderer.isValid():
        raise ValueError(f"Invalid SVG: {source}")
    image = QImage(w, h, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, w, h))
    painter.end()
    if not image.save(str(target), "PNG"):
        raise RuntimeError(f"PNG save failed: {target}")
    header = target.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", header[16:24]) != (w,h):
        raise ValueError(f"Incorrect PNG dimensions: {target}")
    if target.stat().st_size > 50 * 1024 * 1024:
        raise ValueError(f"Image exceeds Store limit: {target}")
    print(f"{target.name}: {w}x{h}, {target.stat().st_size:,} bytes")


def main():
    app = QGuiApplication([])
    out = Path("dist/StoreArt")
    out.mkdir(parents=True, exist_ok=True)
    render(Path("assets/focus-player.svg"), out/"FocusPlayer-Store-Icon-300x300.png", 300, 300)
    render(Path("assets/focus-player.svg"), out/"FocusPlayer-Icon-1024x1024.png", 1024, 1024)
    for w,h in ((1920,1080),(3840,2160)):
        render(Path("assets/store/hero.svg"), out/f"FocusPlayer-Super-Hero-{w}x{h}.png", w, h)


if __name__ == "__main__":
    main()
