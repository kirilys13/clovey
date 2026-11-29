"""Render desktop branding using the shared cloveY design assets."""

from __future__ import annotations

import ctypes
import json
import sys
from pathlib import Path
from typing import cast

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QFrame

ASSETS = Path(__file__).with_name("desktop_assets")


def reduced_motion() -> bool:
    if sys.platform != "win32":
        return False
    animations = ctypes.c_int()
    # SPI_GETCLIENTAREAANIMATION. Leave motion disabled if the preference cannot be read.
    ok = ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(animations), 0)
    return not (ok and animations.value)


def colors(theme: str) -> dict[str, str]:
    document = json.loads((ASSETS / "tokens.json").read_text(encoding="utf-8"))
    return cast(dict[str, str], document["color"][theme])


def waypoint(theme: str, size: int, *, tile: bool = False) -> QPixmap:
    logo = QSvgRenderer(str(ASSETS / f"waypoint-color-{theme}.svg"))
    if not logo.isValid():
        raise RuntimeError("The bundled Waypoint mark could not be opened.")
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    inset = size * 0.12 if tile else 0
    if tile:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors(theme)["surface"]))
        painter.drawRoundedRect(QRectF(0, 0, size, size), size * 0.2, size * 0.2)
    logo.render(painter, QRectF(inset, inset, size - 2 * inset, size - 2 * inset))
    painter.end()
    return pixmap


def window_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(waypoint("dark", size, tile=True))
    return icon


class Hero(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("hero")
        self.grid = QSvgRenderer(str(ASSETS / "warped-grid.svg"), self)
        self.grid_visible = False

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self.grid_visible:
            painter = QPainter(self)
            painter.setClipRect(self.rect().adjusted(12, 8, -12, -8))
            self.grid.render(painter, QRectF(self.width() * 0.48, -35, self.width() * 0.53, 280))
            painter.end()


class DesktopTheme:
    def __init__(self, app: QApplication) -> None:
        self.app = app
        system_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
        self.base_size = max(11.0, system_font.pointSizeF())
        font_id = QFontDatabase.addApplicationFont(str(ASSETS / "InterVariable.ttf"))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if not families:
            raise RuntimeError("The bundled Inter font could not be loaded.")
        self.family = families[0]
        app.setStyle("Fusion")

    def apply(self, theme: str, text_scale: int) -> None:
        c = colors(theme)
        font = QFont(self.family)
        points = self.base_size * text_scale / 100
        font.setPointSizeF(points)
        self.app.setFont(font)
        palette = QPalette()
        for role, token in {
            "Window": "canvas",
            "WindowText": "text",
            "Base": "surface",
            "AlternateBase": "raised",
            "Text": "text",
            "Button": "raised",
            "ButtonText": "text",
            "Highlight": "accent",
            "HighlightedText": "on-accent",
            "ToolTipBase": "raised",
            "ToolTipText": "text",
            "PlaceholderText": "muted",
        }.items():
            palette.setColor(QPalette.ColorRole[role], QColor(c[token]))
        self.app.setPalette(palette)
        indicator = max(15, round(points * 1.33))
        check = (ASSETS / f"check-{theme}.svg").as_posix()
        down = (ASSETS / f"down-{theme}.svg").as_posix()
        self.app.setStyleSheet(f"""
            QWidget {{ color: {c["text"]}; }}
            QFrame#header, QFrame#card, QFrame#hero {{
                background: {c["surface"]};
                border: 1px solid {c["outline"]};
                border-radius: 14px;
            }}
            QLabel[role="title"] {{ font-size: {points * 1.65:.1f}pt; font-weight: 700; }}
            QLabel[role="wordmark"] {{ font-size: {points * 3.25:.1f}pt; font-weight: 800; }}
            QLabel[role="heading"] {{ font-size: {points * 1.16:.1f}pt; font-weight: 650; }}
            QLabel[role="muted"] {{ color: {c["muted"]}; }}
            QLabel[role="error"] {{ color: {c["text"]}; font-weight: 650; }}
            QPushButton, QLineEdit, QComboBox {{
                background: {c["raised"]};
                border: 1px solid {c["control-outline"]};
                border-radius: 7px;
                padding: 6px 10px;
                min-height: 20px;
            }}
            QComboBox {{ padding-right: {indicator + 12}px; }}
            QComboBox::drop-down {{
                subcontrol-origin: padding; subcontrol-position: center right;
                width: {indicator + 8}px; border: none;
            }}
            QComboBox::down-arrow {{ image: url("{down}"); width: 14px; height: 14px; }}
            QPushButton:hover {{ background: {c["field-glow"]}; }}
            QPushButton[primary="true"], QPushButton:checked {{
                background: {c["accent"]}; color: {c["on-accent"]};
                border-color: {c["accent"]}; font-weight: 650;
            }}
            QPushButton:disabled {{ color: {c["muted"]}; background: {c["surface"]}; }}
            QPushButton[disclosure="true"], QPushButton[disclosure="true"]:checked {{
                text-align: left; background: {c["raised"]}; color: {c["text"]};
                border: 1px solid {c["control-outline"]}; font-weight: 650;
            }}
            QPushButton:focus, QLineEdit:focus, QComboBox:focus,
            QTextEdit:focus, QListWidget:focus, QPushButton[disclosure="true"]:focus {{
                border: 2px solid {c["focus"]};
            }}
            QCheckBox {{ border: 2px solid transparent; padding: 2px; spacing: 8px; }}
            QCheckBox:focus {{ border: 2px solid {c["focus"]}; }}
            QCheckBox::indicator {{
                width: {indicator}px; height: {indicator}px;
                background: {c["surface"]}; border: 1px solid {c["control-outline"]};
                border-radius: 3px;
            }}
            QCheckBox::indicator:checked {{
                background: {c["accent"]}; border-color: {c["accent"]}; image: url("{check}");
            }}
            QLineEdit, QTextEdit, QListWidget {{ background: {c["surface"]}; }}
            QLineEdit {{ placeholder-text-color: {c["muted"]}; }}
            QTextEdit, QListWidget {{
                border: 1px solid {c["control-outline"]}; border-radius: 7px;
            }}
            QListWidget::item:selected {{
                background: {c["accent"]}; color: {c["on-accent"]};
            }}
            QScrollBar:vertical {{ background: {c["surface"]}; width: 11px; margin: 0; }}
            QScrollBar:horizontal {{ background: {c["surface"]}; height: 11px; margin: 0; }}
            QScrollBar::handle {{
                background: {c["control-outline"]}; border-radius: 4px;
                min-height: 22px; min-width: 22px;
            }}
            QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
            QScrollBar::add-page, QScrollBar::sub-page {{ background: {c["surface"]}; }}
            QScrollArea {{ border: 0; background: transparent; }}
            QWidget[clearBackground="true"] {{ background: transparent; }}
            QLabel#checkStatus {{
                background: {c["field-glow"]}; border: 1px solid {c["control-outline"]};
                border-radius: 7px; padding: 8px; font-weight: 650;
            }}
            QLabel#checkStatus[warning="true"] {{
                background: {c["accent"]}; color: {c["on-accent"]};
                border: 2px solid {c["accent"]}; font-weight: 750;
            }}
        """)
