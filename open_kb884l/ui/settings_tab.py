"""Settings, Profile Manager, and HID Packet Inspector tab."""

from __future__ import annotations

import datetime
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..hid_transport import PacketLogEntry
from ..profiles import get_profiles_dir, list_profiles


class SettingsTab(QWidget):
    saveProfileRequested = pyqtSignal(str)
    loadProfileRequested = pyqtSignal(str)
    resetLightingRequested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setSpacing(14)

        # Left: Profile Manager & Device Actions
        left = QFrame()
        left.setObjectName("Card")
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("Saved Profiles"))

        self.profile_list = QListWidget()
        ll.addWidget(self.profile_list, 1)

        p_btns = QHBoxLayout()
        save_btn = QPushButton("Save Profile")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save_dialog)
        load_btn = QPushButton("Load Selected")
        load_btn.clicked.connect(self._load_selected)
        import_btn = QPushButton("Import JSON")
        import_btn.clicked.connect(self._import_json)
        p_btns.addWidget(save_btn)
        p_btns.addWidget(load_btn)
        p_btns.addWidget(import_btn)
        ll.addLayout(p_btns)

        reset_btn = QPushButton("Reset Lighting to Default")
        reset_btn.setObjectName("DangerBtn")
        reset_btn.clicked.connect(self._confirm_reset)
        ll.addWidget(reset_btn)

        root.addWidget(left, 1)

        # Right: Live HID Packet Inspector
        right = QFrame()
        right.setObjectName("Card")
        rl = QVBoxLayout(right)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("HID Packet Inspector"))
        hdr.addStretch()
        clr = QPushButton("Clear Log")
        clr.clicked.connect(lambda: self.log_view.clear())
        hdr.addWidget(clr)
        rl.addLayout(hdr)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        rl.addWidget(self.log_view, 1)

        root.addWidget(right, 2)
        self.refresh_profiles()

    def refresh_profiles(self) -> None:
        self.profile_list.clear()
        for p in list_profiles():
            self.profile_list.addItem(str(p))

    def _save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Profile",
            str(get_profiles_dir() / "profile.json"),
            "JSON Profiles (*.json)",
        )
        if path:
            self.saveProfileRequested.emit(path)

    def _load_selected(self) -> None:
        item = self.profile_list.currentItem()
        if item:
            self.loadProfileRequested.emit(item.text())

    def _import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Profile", "", "JSON Profiles (*.json)"
        )
        if path:
            self.loadProfileRequested.emit(path)

    def _confirm_reset(self) -> None:
        reply = QMessageBox.question(
            self,
            "Reset Lighting",
            "Reset keyboard lighting to default Colourful mode?",
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.resetLightingRequested.emit()

    def append_log(self, entry: PacketLogEntry) -> None:
        ts = datetime.datetime.fromtimestamp(entry.timestamp).strftime("%H:%M:%S.%f")[:-3]
        self.log_view.append(
            f"[{ts}] {entry.channel} {entry.direction} | {entry.status} | {entry.data_hex}"
        )
