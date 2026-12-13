"""Tokens centralizados do tema grafite do Focus Player Modern."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    bg: str = "#0D0F14"
    bg_lower: str = "#121821"
    bg_teal: str = "#132324"
    panel: str = "#151922"
    card: str = "#1C212B"
    card_raised: str = "#232A35"
    video: str = "#090B0E"
    stroke: str = "#323945"
    stroke_soft: str = "#272D37"
    text: str = "#F2F3F5"
    muted: str = "#A4ACBA"
    subtle: str = "#788394"
    accent: str = "#D7F178"
    accent_hover: str = "#E4FB98"
    accent_text: str = "#20251B"
    danger: str = "#F2A5A8"
    danger_bg: str = "#39242D"
    success: str = "#D7F178"
    radius_window: int = 28
    radius_card: int = 22
    radius_control: int = 20
    radius_small: int = 12
    gap: int = 16
    pad: int = 24


T = Theme()


def qss(t: Theme = T) -> str:
    return f"""
    * {{
        font-family: 'Segoe UI Variable', 'Segoe UI';
        font-size: 13px;
        color: {t.text};
    }}
    QWidget#AppRoot, QWidget#VideoPage {{background: transparent;}}
    QFrame#Sidebar {{
        background-color: {t.panel};
        border: 1px solid {t.stroke_soft};
        border-radius: {t.radius_card}px;
    }}
    QFrame#Surface, QFrame#SessionCard, QFrame#Transport {{
        background-color: {t.card};
        border: 1px solid {t.stroke_soft};
        border-radius: {t.radius_card}px;
    }}
    QFrame#ToolbarSurface {{
        background: rgba(255,255,255,0.045);
        border: 1px solid {t.stroke_soft};
        border-radius: 20px;
    }}
    QFrame#VideoFrame {{
        background: {t.video};
        border: 1px solid {t.stroke};
        border-radius: 20px;
    }}
    QLabel#Heading {{font-size: 31px; font-weight: 700; letter-spacing: -0.5px;}}
    QLabel#Title {{font-size: 22px; font-weight: 600;}}
    QLabel#Section {{font-size: 17px; font-weight: 600;}}
    QLabel#Eyebrow {{font-size: 11px; font-weight: 700; color: {t.accent}; letter-spacing: 2px;}}
    QLabel#Muted {{color: {t.muted}; font-size: 13px;}}
    QLabel#Tiny {{color: {t.subtle}; font-size: 11px;}}
    QLabel#TimeCode {{font-size: 12px; color: {t.muted}; font-weight: 600;}}
    QLabel#StatusPill {{
        background: #293626; border: 1px solid #526039;
        border-radius: 13px; color: {t.accent};
        padding: 7px 14px; font-size: 11px; font-weight: 700;
    }}
    QPushButton {{
        border-radius: {t.radius_control}px;
        border: 1px solid {t.stroke};
        background: {t.card_raised};
        color: {t.text};
        padding: 10px 16px;
        min-height: 22px;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton:hover {{background: #303A46; border-color: #505A69;}}
    QPushButton:pressed {{background: #1E252E;}}
    QPushButton:focus {{border: 2px solid {t.accent};}}
    QPushButton:disabled {{color: #75808C; background: #252B34; border-color: #2A303A;}}
    QPushButton#Primary {{
        background: {t.accent}; color: {t.accent_text};
        border: 1px solid {t.accent}; font-weight: 700;
    }}
    QPushButton#Primary:hover {{background: {t.accent_hover}; border-color: {t.accent_hover};}}
    QPushButton#Primary:pressed {{background: #B6D359;}}
    QPushButton#Primary:disabled {{background: #67774B; color: #30392D; border-color: #67774B;}}
    QPushButton#Danger {{
        color: {t.danger}; background: {t.danger_bg};
        border: 1px solid #604047;
    }}
    QPushButton#Danger:hover {{background: #4B2D35; border-color: {t.danger};}}
    QPushButton#NavItem {{
        border: none; background: transparent;
        text-align: left; padding: 12px 16px;
        color: {t.muted}; font-weight: 500;
    }}
    QPushButton#NavItem:hover {{background: #242B35; color: {t.text};}}
    QPushButton#NavSelected {{
        background: #2B372C; color: {t.accent};
        border: 1px solid #3A4931; text-align: left;
        padding: 12px 16px;
    }}
    QPushButton#ModeOption {{
        border-radius: 15px; padding: 14px;
        border: 1px solid {t.stroke};
        color: {t.muted}; background: #222832;
        text-align: left; font-weight: 600;
    }}
    QPushButton#ModeOption:hover {{background: #2B343D; border-color: #56624F;}}
    QPushButton#ModeActive {{
        background: #2A3827; color: {t.accent};
        border: 1px solid {t.accent}; border-radius: 15px;
        padding: 14px; text-align: left; font-weight: 700;
    }}
    QLineEdit, QPlainTextEdit, QSpinBox, QComboBox {{
        border-radius: 14px;
        border: 1px solid {t.stroke};
        background: #252B35; color: {t.text};
        padding: 12px 14px;
        selection-background-color: #657D46;
        selection-color: {t.text};
        font-size: 14px;
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus {{
        border: 2px solid {t.accent}; background: #29303A;
    }}
    QLineEdit::placeholder, QPlainTextEdit::placeholder {{color: {t.subtle};}}
    QSpinBox::up-button, QSpinBox::down-button {{width: 18px; border: none;}}
    QComboBox::drop-down {{border: none; width: 32px;}}
    QComboBox QAbstractItemView {{
        background: {t.card_raised}; color: {t.text};
        border: 1px solid {t.stroke}; selection-background-color: #3C4B35;
        padding: 8px; outline: none;
    }}
    QSlider::groove:horizontal {{
        border: none; height: 6px; background: #38404B; border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{
        background: {t.accent}; border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {t.text}; width: 17px; height: 17px;
        margin: -6px 0; border-radius: 8px;
        border: 3px solid {t.accent};
    }}
    QSlider::handle:horizontal:hover {{background: {t.accent_hover};}}
    QMenu {{
        background: {t.card}; color: {t.text};
        border: 1px solid {t.stroke}; border-radius: 14px; padding: 8px;
    }}
    QMenu::item {{padding: 9px 24px; border-radius: 10px;}}
    QMenu::item:selected {{background: #354335; color: {t.accent};}}
    QMenu::separator {{height: 1px; background: {t.stroke}; margin: 6px 10px;}}
    QTabWidget::pane {{
        border: 1px solid {t.stroke_soft}; border-radius: 13px;
        background: {t.card}; top: -1px;
    }}
    QTabBar::tab {{
        background: {t.bg_lower}; color: {t.muted};
        padding: 10px 20px; margin-right: 5px;
        border-top-left-radius: 12px; border-top-right-radius: 12px;
    }}
    QTabBar::tab:selected {{
        background: {t.card}; color: {t.accent};
        border: 1px solid {t.stroke};
        border-bottom: none;
    }}
    QTabBar::tab:hover {{ color: {t.text}; background: {t.card_raised}; }}
    QGroupBox {{
        background: {t.bg_lower}; border: 1px solid {t.stroke_soft};
        border-radius: 12px; margin-top: 16px;
        font-weight: 600; color: {t.text};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin; left: 12px; padding: 1px 7px;
    }}
    QStatusBar {{
        background-color: {t.bg};
        color: {t.muted};
        border-top: 1px solid {t.stroke_soft};
        padding: 3px 12px;
    }}
    QStatusBar::item {{border: none;}}
    QScrollArea, QScrollArea>QWidget>QWidget {{background: transparent; border: none;}}
    QScrollBar:vertical {{background: transparent; width: 8px; border: none;}}
    QScrollBar::handle:vertical {{background: #454E5A; border-radius: 4px; min-height: 26px;}}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height: 0px;}}
    """