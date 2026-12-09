"""Settings, Startup/Tray, Profile Manager, and HID Packet Inspector tab."""

from __future__ import annotations

import datetime
import sys

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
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
from ..settings import AppSettings, is_autostart_enabled, set_autostart_enabled


class SettingsTab(QWidget):
    saveProfileRequested = pyqtSignal(str)
    loadProfileRequested = pyqtSignal(str)
    resetLightingRequested = pyqtSignal()
    settingsChanged = pyqtSignal(object)  # AppSettings
    minimizeToTrayRequested = pyqtSignal()

    def __init__(self, settings: AppSettings | None = None, parent=None) -> None:
        super().__init__(parent)
        self._settings = settings or AppSettings()

        root = QHBoxLayout(self)
        root.setSpacing(14)

        # Left: Startup & Tray + Profile Manager + Device Actions
        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        startup_card = QFrame()
        startup_card.setObjectName("Card")
        sl = QVBoxLayout(startup_card)
        sl.setContentsMargins(16, 14, 16, 14)
        sl.setSpacing(8)
        sl.addWidget(QLabel("Startup & System Tray"))

        self.autostart_cb = QCheckBox("Start at Windows logon (minimized to tray)")
        self.autostart_cb.setEnabled(sys.platform == "win32")
        self.autostart_cb.setChecked(is_autostart_enabled())
        self.autostart_cb.toggled.connect(self._on_autostart_toggled)
        sl.addWidget(self.autostart_cb)

        self.tray_close_cb = QCheckBox("Minimize to system tray when closing window")
        self.tray_close_cb.setChecked(self._settings.minimize_to_tray)
        self.tray_close_cb.toggled.connect(self._on_tray_close_toggled)
        sl.addWidget(self.tray_close_cb)

        self.auto_apply_cb = QCheckBox("Re-apply saved lighting config on startup")
        self.auto_apply_cb.setChecked(self._settings.auto_apply_on_startup)
        self.auto_apply_cb.toggled.connect(self._on_auto_apply_toggled)
        sl.addWidget(self.auto_apply_cb)

        tray_btn = QPushButton("Minimize to Tray Now")
        tray_btn.clicked.connect(self.minimizeToTrayRequested.emit)
        sl.addWidget(tray_btn)
        left_col.addWidget(startup_card)

        prof_card = QFrame()
        prof_card.setObjectName("Card")
        ll = QVBoxLayout(prof_card)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(8)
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
        left_col.addWidget(prof_card, 1)

        root.addLayout(left_col, 1)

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

    def _on_autostart_toggled(self, checked: bool) -> None:
        if not set_autostart_enabled(checked, tray=True):
            self.autostart_cb.blockSignals(True)
            self.autostart_cb.setChecked(is_autostart_enabled())
            self.autostart_cb.blockSignals(False)

    def _on_tray_close_toggled(self, checked: bool) -> None:
        self._settings.minimize_to_tray = checked
        self.settingsChanged.emit(self._settings)

    def _on_auto_apply_toggled(self, checked: bool) -> None:
        self._settings.auto_apply_on_startup = checked
        self.settingsChanged.emit(self._settings)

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
