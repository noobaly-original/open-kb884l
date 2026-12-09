"""Fine-tuned Per-Key RGB painter tab for the Havit KB884L."""

from __future__ import annotations

import colorsys
from typing import Dict, List, Tuple

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..layout import KB884L_KEYS, KeyDef
from .keyboard_widget import KeyboardWidget

_SWATCHES: List[Tuple[str, Tuple[int, int, int]]] = [
    ("#00CEC9", (0, 206, 201)),
    ("#6C5CE7", (108, 92, 231)),
    ("#FF4757", (255, 71, 87)),
    ("#2ED573", (46, 213, 115)),
    ("#FFA502", (255, 165, 2)),
    ("#FF6B81", (255, 107, 129)),
    ("#1E90FF", (30, 144, 255)),
    ("#FFFFFF", (255, 255, 255)),
]


class PerKeyTab(QWidget):
    applyRequested = pyqtSignal(dict, int)  # {light_index: (r, g, b)}, brightness (1..5)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._brush: Tuple[int, int, int] = (0, 206, 201)
        self._tool = "brush"  # "brush", "eyedropper", "eraser"
        self._colors: Dict[int, Tuple[int, int, int]] = {
            k.light_index: (24, 28, 40) for k in KB884L_KEYS
        }
        self._undo_stack: List[Dict[int, Tuple[int, int, int]]] = []
        self._redo_stack: List[Dict[int, Tuple[int, int, int]]] = []

        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(80)
        self._auto_timer.timeout.connect(self._emit_apply)

        root = QVBoxLayout(self)
        root.setSpacing(12)

        self.board = KeyboardWidget()
        self.board.set_paint_mode(True)
        self.board.set_key_colors(self._colors)
        self.board.keyPainted.connect(self._on_key_painted)
        root.addWidget(self.board, 3)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        # Row 1: Tools + Color Picker + RGB + Hex
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self._tool_group = QButtonGroup(self)
        self._tool_group.setExclusive(True)
        for tid, label in [("brush", "Brush"), ("eyedropper", "Eyedropper"), ("eraser", "Eraser")]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            if tid == "brush":
                btn.setChecked(True)
            btn.clicked.connect(lambda _=False, t=tid: self._set_tool(t))
            self._tool_group.addButton(btn)
            row1.addWidget(btn)

        fill_btn = QPushButton("Fill All")
        fill_btn.clicked.connect(self._fill_all)
        row1.addWidget(fill_btn)

        self.preview_chip = QPushButton("Pick")
        self.preview_chip.clicked.connect(self._pick_brush)
        row1.addWidget(self.preview_chip)

        self.r_spin = self._make_channel_spin("R:", self._brush[0])
        self.g_spin = self._make_channel_spin("G:", self._brush[1])
        self.b_spin = self._make_channel_spin("B:", self._brush[2])
        for lbl_txt, spin in [("R", self.r_spin), ("G", self.g_spin), ("B", self.b_spin)]:
            row1.addWidget(QLabel(lbl_txt))
            row1.addWidget(spin)

        self.hex_edit = QLineEdit("#00CEC9")
        self.hex_edit.setFixedWidth(82)
        self.hex_edit.editingFinished.connect(self._on_hex_edited)
        row1.addWidget(self.hex_edit)
        row1.addStretch()
        cl.addLayout(row1)

        # Row 2: Swatches + Brightness + Zone Quick-Paint
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        row2.addWidget(QLabel("Swatches:"))
        for hex_code, rgb in _SWATCHES:
            sw = QPushButton()
            sw.setFixedSize(24, 24)
            sw.setToolTip(hex_code)
            sw.setStyleSheet(
                f"background-color: rgb({rgb[0]},{rgb[1]},{rgb[2]}); border: 1px solid #444; border-radius: 6px; padding: 0; margin: 1px;"
            )
            sw.clicked.connect(lambda _=False, c=rgb: self._set_brush(*c))
            row2.addWidget(sw)

        row2.addSpacing(8)
        self.bright_lbl = QLabel("Brightness: 5")
        row2.addWidget(self.bright_lbl)
        self.bright_slider = QSlider(Qt.Orientation.Horizontal)
        self.bright_slider.setRange(1, 5)
        self.bright_slider.setValue(5)
        self.bright_slider.setFixedWidth(90)
        self.bright_slider.valueChanged.connect(
            lambda v: (self.bright_lbl.setText(f"Brightness: {v}"), self._maybe_auto_apply())
        )
        row2.addWidget(self.bright_slider)

        row2.addSpacing(8)
        row2.addWidget(QLabel("Zones:"))
        for z_name in ("WASD", "Arrows", "F-Row", "Numbers", "Modifiers"):
            zb = QPushButton(z_name)
            zb.clicked.connect(lambda _=False, z=z_name: self._paint_zone(z))
            row2.addWidget(zb)
        row2.addStretch()
        cl.addLayout(row2)

        # Row 3: Presets
        row3 = QHBoxLayout()
        row3.setSpacing(8)
        row3.addWidget(QLabel("Presets:"))
        for p_name, fn in [
            ("WASD+Arrows", self._preset_wasd),
            ("Rainbow", self._preset_rainbow),
            ("Cyberpunk", self._preset_cyberpunk),
            ("Sunset", self._preset_sunset),
            ("Stealth", self._preset_stealth),
            ("Clear", self._clear_all),
        ]:
            pb = QPushButton(p_name)
            pb.clicked.connect(fn)
            row3.addWidget(pb)
        row3.addStretch()
        cl.addLayout(row3)

        # Row 4: Undo/Redo + Auto-Apply + Apply
        row4 = QHBoxLayout()
        row4.setSpacing(8)
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.clicked.connect(self._undo)
        self.redo_btn = QPushButton("Redo")
        self.redo_btn.clicked.connect(self._redo)
        row4.addWidget(self.undo_btn)
        row4.addWidget(self.redo_btn)

        self.auto_cb = QCheckBox("Auto-Apply")
        self.auto_cb.setChecked(True)
        row4.addWidget(self.auto_cb)
        row4.addStretch()

        apply_btn = QPushButton("Apply Per-Key RGB")
        apply_btn.setObjectName("AccentBtn")
        apply_btn.clicked.connect(self._emit_apply)
        row4.addWidget(apply_btn)
        cl.addLayout(row4)

        root.addWidget(card, 2)

        QShortcut(QKeySequence.StandardKey.Undo, self, activated=self._undo)
        QShortcut(QKeySequence.StandardKey.Redo, self, activated=self._redo)
        self._sync_color_widgets()

    def _make_channel_spin(self, _label: str, initial: int) -> QSpinBox:
        sp = QSpinBox()
        sp.setRange(0, 255)
        sp.setValue(initial)
        sp.setFixedWidth(78)
        sp.valueChanged.connect(self._on_rgb_spin_changed)
        return sp

    def _set_tool(self, tool: str) -> None:
        self._tool = tool

    def _set_brush(self, r: int, g: int, b: int) -> None:
        self._brush = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
        self._sync_color_widgets()

    def _sync_color_widgets(self) -> None:
        r, g, b = self._brush
        for sp, val in ((self.r_spin, r), (self.g_spin, g), (self.b_spin, b)):
            sp.blockSignals(True)
            sp.setValue(val)
            sp.blockSignals(False)
        self.hex_edit.setText(f"#{r:02X}{g:02X}{b:02X}")
        lum = r + g + b
        self.preview_chip.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); color: {'#111' if lum > 420 else '#fff'}; border: none;"
        )

    def _on_rgb_spin_changed(self) -> None:
        self._set_brush(self.r_spin.value(), self.g_spin.value(), self.b_spin.value())

    def _on_hex_edited(self) -> None:
        txt = self.hex_edit.text().strip().lstrip("#")
        if len(txt) == 6:
            try:
                r = int(txt[0:2], 16)
                g = int(txt[2:4], 16)
                b = int(txt[4:6], 16)
                self._set_brush(r, g, b)
            except ValueError:
                self._sync_color_widgets()
        else:
            self._sync_color_widgets()

    def _pick_brush(self) -> None:
        c = QColorDialog.getColor(QColor(*self._brush), self, "Select Brush Color")
        if c.isValid():
            self._set_brush(c.red(), c.green(), c.blue())

    def _push_undo(self) -> None:
        self._undo_stack.append(dict(self._colors))
        if len(self._undo_stack) > 40:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def _undo(self) -> None:
        if not self._undo_stack:
            return
        self._redo_stack.append(dict(self._colors))
        self._colors = self._undo_stack.pop()
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _redo(self) -> None:
        if not self._redo_stack:
            return
        self._undo_stack.append(dict(self._colors))
        self._colors = self._redo_stack.pop()
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _on_key_painted(self, key: KeyDef) -> None:
        if self._tool == "eyedropper":
            rgb = self._colors.get(key.light_index, (0, 0, 0))
            self._set_brush(*rgb)
            return
        new_col = (0, 0, 0) if self._tool == "eraser" else self._brush
        if self._colors.get(key.light_index) == new_col:
            return
        self._push_undo()
        self._colors[key.light_index] = new_col
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _maybe_auto_apply(self) -> None:
        if self.auto_cb.isChecked():
            self._auto_timer.start()

    def _fill_all(self) -> None:
        self._push_undo()
        for k in KB884L_KEYS:
            self._colors[k.light_index] = self._brush
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _paint_zone(self, zone: str) -> None:
        self._push_undo()
        wasd = {0x1A, 0x04, 0x16, 0x07}
        arrows = {0x4F, 0x50, 0x51, 0x52}
        frow = set(range(0x3A, 0x46)) | {0x29}
        nums = set(range(0x1E, 0x28)) | {0x2D, 0x2E, 0x35}
        mods = set(range(0xE0, 0xE8)) | {0x28, 0x29, 0x2A, 0x2B, 0x39, 0xAF}
        targets = {
            "WASD": wasd,
            "Arrows": arrows,
            "F-Row": frow,
            "Numbers": nums,
            "Modifiers": mods,
        }.get(zone, set())
        for k in KB884L_KEYS:
            if k.code in targets:
                self._colors[k.light_index] = self._brush
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _preset_wasd(self) -> None:
        self._push_undo()
        wasd = {0x1A, 0x04, 0x16, 0x07}
        arrows = {0x4F, 0x50, 0x51, 0x52}
        for k in KB884L_KEYS:
            if k.code in wasd:
                self._colors[k.light_index] = (255, 70, 85)
            elif k.code in arrows:
                self._colors[k.light_index] = (0, 206, 201)
            else:
                self._colors[k.light_index] = (25, 28, 42)
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _preset_rainbow(self) -> None:
        self._push_undo()
        for k in KB884L_KEYS:
            hue = (k.x / 800.0) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
            self._colors[k.light_index] = (int(r * 255), int(g * 255), int(b * 255))
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _preset_cyberpunk(self) -> None:
        self._push_undo()
        for k in KB884L_KEYS:
            t = max(0.0, min(1.0, k.x / 760.0))
            r = int(0 * (1 - t) + 235 * t)
            g = int(220 * (1 - t) + 40 * t)
            b = int(240 * (1 - t) + 220 * t)
            self._colors[k.light_index] = (r, g, b)
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _preset_sunset(self) -> None:
        self._push_undo()
        for k in KB884L_KEYS:
            t = max(0.0, min(1.0, k.y / 280.0))
            r = 255
            g = int(175 * (1 - t) + 45 * t)
            b = int(35 * (1 - t) + 110 * t)
            self._colors[k.light_index] = (r, g, b)
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _preset_stealth(self) -> None:
        self._push_undo()
        for k in KB884L_KEYS:
            self._colors[k.light_index] = (18, 28, 42)
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _clear_all(self) -> None:
        self._push_undo()
        self._colors = {k.light_index: (0, 0, 0) for k in KB884L_KEYS}
        self.board.set_key_colors(self._colors)
        self._maybe_auto_apply()

    def _emit_apply(self) -> None:
        self.applyRequested.emit(dict(self._colors), self.bright_slider.value())

    def get_colors(self) -> Dict[int, Tuple[int, int, int]]:
        return dict(self._colors)

    def load_colors(self, colors: Dict[int, Tuple[int, int, int]]) -> None:
        self._colors.update(colors)
        self.board.set_key_colors(self._colors)
