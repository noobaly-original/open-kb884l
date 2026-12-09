"""Key Remapping tab (Top Layer & Fn Layer) for the Havit KB884L."""

from __future__ import annotations

from typing import Dict, Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..layout import HID_KEYCODES, KeyDef
from ..protocol import KeyActionType, KeyBinding, MouseButtonCode
from .keyboard_widget import KeyboardWidget


class KeymapTab(QWidget):
    applyRequested = pyqtSignal(dict, bool)  # bindings, fn_layer

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._top_bindings: Dict[int, KeyBinding] = {}
        self._fn_bindings: Dict[int, KeyBinding] = {}
        self._selected_key: Optional[KeyDef] = None

        root = QVBoxLayout(self)
        root.setSpacing(14)

        self.board = KeyboardWidget()
        self.board.keyClicked.connect(self._on_key_selected)
        root.addWidget(self.board, 3)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        top_row.addWidget(QLabel("Layer:"))
        self.layer_combo = QComboBox()
        self.layer_combo.addItems(["Top Layer", "Fn Layer"])
        self.layer_combo.currentIndexChanged.connect(self._refresh_badges)
        top_row.addWidget(self.layer_combo)

        self.selected_lbl = QLabel("Selected Key: (Click any key above)")
        self.selected_lbl.setObjectName("SectionTitle")
        top_row.addWidget(self.selected_lbl, 1)
        cl.addLayout(top_row)

        assign_row = QHBoxLayout()
        assign_row.addWidget(QLabel("Action:"))
        self.action_combo = QComboBox()
        self.action_combo.addItem("Default", KeyActionType.DEFAULT)
        self.action_combo.addItem("Standard Key / Combo", KeyActionType.KEY)
        self.action_combo.addItem("Mouse Button", KeyActionType.MOUSE)
        self.action_combo.addItem("Macro", KeyActionType.MACRO)
        self.action_combo.addItem("Disable Key", KeyActionType.DISABLE)
        self.action_combo.currentIndexChanged.connect(self._update_controls)
        assign_row.addWidget(self.action_combo)

        self.key_combo = QComboBox()
        for label, code in HID_KEYCODES:
            self.key_combo.addItem(f"{label} (0x{code:02X})", code)
        assign_row.addWidget(self.key_combo)

        self.mouse_combo = QComboBox()
        for btn in MouseButtonCode:
            self.mouse_combo.addItem(btn.name.replace("_", " ").title(), int(btn))
        assign_row.addWidget(self.mouse_combo)

        self.macro_slot = QSpinBox()
        self.macro_slot.setRange(0, 15)
        self.macro_slot.setPrefix("Macro #")
        assign_row.addWidget(self.macro_slot)

        self.mod_ctrl = QCheckBox("Ctrl")
        self.mod_shift = QCheckBox("Shift")
        self.mod_alt = QCheckBox("Alt")
        self.mod_win = QCheckBox("Win")
        for cb in (self.mod_ctrl, self.mod_shift, self.mod_alt, self.mod_win):
            assign_row.addWidget(cb)

        set_btn = QPushButton("Assign Key")
        set_btn.setObjectName("PrimaryBtn")
        set_btn.clicked.connect(self._assign_selected)
        assign_row.addWidget(set_btn)
        cl.addLayout(assign_row)

        footer = QHBoxLayout()
        reset_layer = QPushButton("Reset Current Layer")
        reset_layer.clicked.connect(self._reset_layer)
        footer.addWidget(reset_layer)
        footer.addStretch()
        apply_btn = QPushButton("Apply Keymap to Keyboard")
        apply_btn.setObjectName("AccentBtn")
        apply_btn.clicked.connect(self._emit_apply)
        footer.addWidget(apply_btn)
        cl.addLayout(footer)

        root.addWidget(card, 2)
        self._update_controls()

    def _is_fn(self) -> bool:
        return self.layer_combo.currentIndex() == 1

    def _current_map(self) -> Dict[int, KeyBinding]:
        return self._fn_bindings if self._is_fn() else self._top_bindings

    def _on_key_selected(self, key: KeyDef) -> None:
        self._selected_key = key
        lock_note = " [Fn-locked]" if (self._is_fn() and key.fn_locked) else ""
        self.selected_lbl.setText(f"Selected Key: {key.label.upper()} (index {key.key_index}){lock_note}")

    def _update_controls(self) -> None:
        act = self.action_combo.currentData()
        is_key = act == KeyActionType.KEY
        self.key_combo.setVisible(is_key)
        for cb in (self.mod_ctrl, self.mod_shift, self.mod_alt, self.mod_win):
            cb.setVisible(is_key)
        self.mouse_combo.setVisible(act == KeyActionType.MOUSE)
        self.macro_slot.setVisible(act == KeyActionType.MACRO)

    def _assign_selected(self) -> None:
        if not self._selected_key:
            return
        if self._is_fn() and self._selected_key.fn_locked:
            return
        act = self.action_combo.currentData()
        cmap = self._current_map()
        if act == KeyActionType.DEFAULT:
            cmap.pop(self._selected_key.key_index, None)
        elif act == KeyActionType.DISABLE:
            cmap[self._selected_key.key_index] = KeyBinding(action=KeyActionType.DISABLE)
        elif act == KeyActionType.KEY:
            mod = (
                (0x01 if self.mod_ctrl.isChecked() else 0)
                | (0x02 if self.mod_shift.isChecked() else 0)
                | (0x04 if self.mod_alt.isChecked() else 0)
                | (0x08 if self.mod_win.isChecked() else 0)
            )
            cmap[self._selected_key.key_index] = KeyBinding(
                action=KeyActionType.KEY, mod_mask=mod, code=int(self.key_combo.currentData())
            )
        elif act == KeyActionType.MOUSE:
            cmap[self._selected_key.key_index] = KeyBinding(
                action=KeyActionType.MOUSE, code=int(self.mouse_combo.currentData())
            )
        elif act == KeyActionType.MACRO:
            cmap[self._selected_key.key_index] = KeyBinding(
                action=KeyActionType.MACRO, code=self.macro_slot.value(), mod_mask=1, extra=1
            )
        self._refresh_badges()

    def _refresh_badges(self) -> None:
        cmap = self._current_map()
        self.board.set_badges({k: "*" for k in cmap.keys()})

    def _reset_layer(self) -> None:
        self._current_map().clear()
        self._refresh_badges()

    def _emit_apply(self) -> None:
        self.applyRequested.emit(dict(self._current_map()), self._is_fn())

    def get_layers(self):
        return dict(self._top_bindings), dict(self._fn_bindings)

    def load_layers(self, top: Dict[int, KeyBinding], fn: Dict[int, KeyBinding]) -> None:
        self._top_bindings = dict(top)
        self._fn_bindings = dict(fn)
        self._refresh_badges()
