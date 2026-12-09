"""Macro Manager tab with step editor and live keystroke recorder."""

from __future__ import annotations

import time
from typing import List

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..layout import HID_KEYCODES
from ..protocol import MacroDef, MacroStep

# Minimal Qt.Key -> USB HID usage mapping for the macro recorder
_QT_TO_HID = {
    Qt.Key.Key_A: 0x04, Qt.Key.Key_B: 0x05, Qt.Key.Key_C: 0x06, Qt.Key.Key_D: 0x07,
    Qt.Key.Key_E: 0x08, Qt.Key.Key_F: 0x09, Qt.Key.Key_G: 0x0A, Qt.Key.Key_H: 0x0B,
    Qt.Key.Key_I: 0x0C, Qt.Key.Key_J: 0x0D, Qt.Key.Key_K: 0x0E, Qt.Key.Key_L: 0x0F,
    Qt.Key.Key_M: 0x10, Qt.Key.Key_N: 0x11, Qt.Key.Key_O: 0x12, Qt.Key.Key_P: 0x13,
    Qt.Key.Key_Q: 0x14, Qt.Key.Key_R: 0x15, Qt.Key.Key_S: 0x16, Qt.Key.Key_T: 0x17,
    Qt.Key.Key_U: 0x18, Qt.Key.Key_V: 0x19, Qt.Key.Key_W: 0x1A, Qt.Key.Key_X: 0x1B,
    Qt.Key.Key_Y: 0x1C, Qt.Key.Key_Z: 0x1D,
    Qt.Key.Key_1: 0x1E, Qt.Key.Key_2: 0x1F, Qt.Key.Key_3: 0x20, Qt.Key.Key_4: 0x21,
    Qt.Key.Key_5: 0x22, Qt.Key.Key_6: 0x23, Qt.Key.Key_7: 0x24, Qt.Key.Key_8: 0x25,
    Qt.Key.Key_9: 0x26, Qt.Key.Key_0: 0x27,
    Qt.Key.Key_Return: 0x28, Qt.Key.Key_Escape: 0x29, Qt.Key.Key_Backspace: 0x2A,
    Qt.Key.Key_Tab: 0x2B, Qt.Key.Key_Space: 0x2C,
    Qt.Key.Key_Control: 0xE0, Qt.Key.Key_Shift: 0xE1, Qt.Key.Key_Alt: 0xE2,
}


class MacroTab(QWidget):
    uploadRequested = pyqtSignal(int, object)  # slot, MacroDef

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._macros: List[MacroDef] = [MacroDef(name="Macro 1")]
        self._recording = False
        self._last_rec_ts = 0.0

        root = QHBoxLayout(self)
        root.setSpacing(14)

        # Left: Macro list
        left = QFrame()
        left.setObjectName("Card")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(10)
        ll.addWidget(QLabel("Macros"))
        self.macro_list = QListWidget()
        self.macro_list.addItem("Macro 1")
        self.macro_list.setCurrentRow(0)
        self.macro_list.currentRowChanged.connect(self._refresh_steps)
        ll.addWidget(self.macro_list, 1)

        m_btns = QHBoxLayout()
        add_m = QPushButton("New")
        add_m.clicked.connect(self._new_macro)
        del_m = QPushButton("Delete")
        del_m.clicked.connect(self._del_macro)
        m_btns.addWidget(add_m)
        m_btns.addWidget(del_m)
        ll.addLayout(m_btns)

        name_row = QHBoxLayout()
        self.name_edit = QLineEdit("Macro 1")
        self.name_edit.textEdited.connect(self._rename_macro)
        name_row.addWidget(QLabel("Name:"))
        name_row.addWidget(self.name_edit)
        ll.addLayout(name_row)

        root.addWidget(left, 1)

        # Right: Step editor & recorder
        right = QFrame()
        right.setObjectName("Card")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.rec_btn = QPushButton("Start Recording")
        self.rec_btn.setObjectName("PrimaryBtn")
        self.rec_btn.setCheckable(True)
        self.rec_btn.toggled.connect(self._toggle_record)
        top.addWidget(self.rec_btn)

        self.key_combo = QComboBox()
        for label, code in HID_KEYCODES:
            self.key_combo.addItem(label, code)
        top.addWidget(self.key_combo)

        add_kp = QPushButton("+ Key Press")
        add_kp.clicked.connect(self._insert_key_press)
        top.addWidget(add_kp)

        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(10, 5000)
        self.delay_spin.setValue(50)
        self.delay_spin.setSuffix(" ms")
        top.addWidget(self.delay_spin)

        add_dl = QPushButton("+ Delay")
        add_dl.clicked.connect(self._insert_delay)
        top.addWidget(add_dl)
        rl.addLayout(top)

        self.step_list = QListWidget()
        rl.addWidget(self.step_list, 1)

        bottom = QHBoxLayout()
        del_step = QPushButton("Remove Step")
        del_step.clicked.connect(self._remove_step)
        clear_steps = QPushButton("Clear Steps")
        clear_steps.clicked.connect(self._clear_steps)
        bottom.addWidget(del_step)
        bottom.addWidget(clear_steps)
        bottom.addStretch()

        upload_btn = QPushButton("Upload Macro to Keyboard")
        upload_btn.setObjectName("AccentBtn")
        upload_btn.clicked.connect(self._emit_upload)
        bottom.addWidget(upload_btn)
        rl.addLayout(bottom)

        root.addWidget(right, 2)

    def _cur_macro(self) -> MacroDef:
        idx = max(0, self.macro_list.currentRow())
        return self._macros[idx]

    def _new_macro(self) -> None:
        m = MacroDef(name=f"Macro {len(self._macros) + 1}")
        self._macros.append(m)
        self.macro_list.addItem(m.name)
        self.macro_list.setCurrentRow(len(self._macros) - 1)

    def _del_macro(self) -> None:
        if len(self._macros) <= 1:
            return
        idx = self.macro_list.currentRow()
        if idx >= 0:
            self._macros.pop(idx)
            self.macro_list.takeItem(idx)
            self.macro_list.setCurrentRow(max(0, idx - 1))

    def _rename_macro(self, txt: str) -> None:
        idx = self.macro_list.currentRow()
        if idx >= 0:
            self._macros[idx].name = txt
            self.macro_list.item(idx).setText(txt)

    def _refresh_steps(self) -> None:
        idx = self.macro_list.currentRow()
        if idx < 0 or idx >= len(self._macros):
            return
        m = self._macros[idx]
        self.name_edit.setText(m.name)
        self.step_list.clear()
        code_names = {c: n for n, c in HID_KEYCODES}
        for s in m.steps:
            if s.kind == "delay":
                self.step_list.addItem(f"Delay: {s.value} ms")
            else:
                kname = code_names.get(s.value, f"0x{s.value:02X}")
                self.step_list.addItem(f"{s.kind.replace('_', ' ').title()}: {kname}")

    def _insert_key_press(self) -> None:
        code = int(self.key_combo.currentData())
        m = self._cur_macro()
        m.steps.append(MacroStep("key_down", code))
        m.steps.append(MacroStep("delay", 20))
        m.steps.append(MacroStep("key_up", code))
        self._refresh_steps()

    def _insert_delay(self) -> None:
        self._cur_macro().steps.append(MacroStep("delay", self.delay_spin.value()))
        self._refresh_steps()

    def _remove_step(self) -> None:
        row = self.step_list.currentRow()
        m = self._cur_macro()
        if 0 <= row < len(m.steps):
            m.steps.pop(row)
            self._refresh_steps()

    def _clear_steps(self) -> None:
        self._cur_macro().steps.clear()
        self._refresh_steps()

    def _toggle_record(self, checked: bool) -> None:
        self._recording = checked
        self.rec_btn.setText("Stop Recording" if checked else "Start Recording")
        if checked:
            self._last_rec_ts = time.time()
            self.setFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self._recording and not event.isAutoRepeat():
            hid_code = _QT_TO_HID.get(Qt.Key(event.key()))
            if hid_code is not None:
                now = time.time()
                dt_ms = int((now - self._last_rec_ts) * 1000)
                self._last_rec_ts = now
                m = self._cur_macro()
                if m.steps and dt_ms >= 10:
                    m.steps.append(MacroStep("delay", min(5000, dt_ms)))
                m.steps.append(MacroStep("key_down", hid_code))
                self._refresh_steps()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if self._recording and not event.isAutoRepeat():
            hid_code = _QT_TO_HID.get(Qt.Key(event.key()))
            if hid_code is not None:
                now = time.time()
                dt_ms = int((now - self._last_rec_ts) * 1000)
                self._last_rec_ts = now
                m = self._cur_macro()
                if dt_ms >= 10:
                    m.steps.append(MacroStep("delay", min(5000, dt_ms)))
                m.steps.append(MacroStep("key_up", hid_code))
                self._refresh_steps()
                return
        super().keyReleaseEvent(event)

    def _emit_upload(self) -> None:
        slot = max(0, self.macro_list.currentRow())
        self.uploadRequested.emit(slot, self._cur_macro())

    def get_macros(self) -> List[MacroDef]:
        return list(self._macros)

    def load_macros(self, macros: List[MacroDef]) -> None:
        self._macros = list(macros) if macros else [MacroDef(name="Macro 1")]
        self.macro_list.clear()
        for m in self._macros:
            self.macro_list.addItem(m.name)
        self.macro_list.setCurrentRow(0)
        self._refresh_steps()
