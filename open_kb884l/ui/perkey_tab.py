"""Per-Key RGB painter tab for the Havit KB884L."""

from __future__ import annotations

import colorsys
from typing import Dict, Tuple

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QColorDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..layout import KB884L_KEYS, KeyDef
from .keyboard_widget import KeyboardWidget


class PerKeyTab(QWidget):
    applyRequested = pyqtSignal(dict)  # {light_index: (r, g, b)}

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._brush = (0, 206, 201)
        self._erase = False
        self._colors: Dict[int, Tuple[int, int, int]] = {
            k.light_index: (24, 28, 40) for k in KB884L_KEYS
        }

        root = QVBoxLayout(self)
        root.setSpacing(14)

        self.board = KeyboardWidget()
        self.board.set_paint_mode(True)
        self.board.set_key_colors(self._colors)
        self.board.keyPainted.connect(self._paint_key)
        root.addWidget(self.board, 3)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)

        row = QHBoxLayout()
        self.brush_btn = QPushButton("Brush Color")
        self.brush_btn.setStyleSheet("background-color: rgb(0, 206, 201); color: #111; border: none;")
        self.brush_btn.clicked.connect(self._pick_brush)
        row.addWidget(self.brush_btn)

        erase_btn = QPushButton("Eraser (Off)")
        erase_btn.setCheckable(True)
        erase_btn.toggled.connect(self._toggle_erase)
        row.addWidget(erase_btn)

        wasd_btn = QPushButton("Preset: WASD + Arrows")
        wasd_btn.clicked.connect(self._preset_wasd)
        row.addWidget(wasd_btn)

        rainbow_btn = QPushButton("Preset: Rainbow")
        rainbow_btn.clicked.connect(self._preset_rainbow)
        row.addWidget(rainbow_btn)

        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self._clear_all)
        row.addWidget(clear_btn)

        row.addStretch()
        apply_btn = QPushButton("Apply Per-Key RGB")
        apply_btn.setObjectName("AccentBtn")
        apply_btn.clicked.connect(lambda: self.applyRequested.emit(dict(self._colors)))
        row.addWidget(apply_btn)
        cl.addLayout(row)

        hint = QLabel("Tip: Click or drag across keycaps above to paint custom per-key RGB colors.")
        hint.setObjectName("MutedText")
        cl.addWidget(hint)

        root.addWidget(card, 1)

    def _pick_brush(self) -> None:
        c = QColorDialog.getColor(QColor(*self._brush), self, "Select Brush Color")
        if c.isValid():
            self._brush = (c.red(), c.green(), c.blue())
            lum = c.red() + c.green() + c.blue()
            self.brush_btn.setStyleSheet(
                f"background-color: rgb({c.red()},{c.green()},{c.blue()}); color: {'#111' if lum > 420 else '#fff'}; border: none;"
            )

    def _toggle_erase(self, checked: bool) -> None:
        self._erase = checked

    def _paint_key(self, key: KeyDef) -> None:
        self._colors[key.light_index] = (0, 0, 0) if self._erase else self._brush
        self.board.set_key_colors(self._colors)

    def _preset_wasd(self) -> None:
        wasd_codes = {0x1A, 0x04, 0x16, 0x07}
        arrow_codes = {0x4F, 0x50, 0x51, 0x52}
        for k in KB884L_KEYS:
            if k.code in wasd_codes:
                self._colors[k.light_index] = (255, 70, 85)
            elif k.code in arrow_codes:
                self._colors[k.light_index] = (0, 206, 201)
            else:
                self._colors[k.light_index] = (25, 28, 42)
        self.board.set_key_colors(self._colors)

    def _preset_rainbow(self) -> None:
        for k in KB884L_KEYS:
            hue = (k.x / 800.0) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, 0.9, 1.0)
            self._colors[k.light_index] = (int(r * 255), int(g * 255), int(b * 255))
        self.board.set_key_colors(self._colors)

    def _clear_all(self) -> None:
        self._colors = {k.light_index: (0, 0, 0) for k in KB884L_KEYS}
        self.board.set_key_colors(self._colors)

    def get_colors(self) -> Dict[int, Tuple[int, int, int]]:
        return dict(self._colors)

    def load_colors(self, colors: Dict[int, Tuple[int, int, int]]) -> None:
        self._colors.update(colors)
        self.board.set_key_colors(self._colors)
