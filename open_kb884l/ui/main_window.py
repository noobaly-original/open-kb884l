"""Main application window with sidebar navigation and async HID worker."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..hid_transport import PacketLogEntry, create_transport
from ..profiles import KeyboardProfile, load_profile, save_profile


class _TaskSignals(QObject):
    finished = pyqtSignal(str, bool)
    lcdProgress = pyqtSignal(int, int)
    packetLogged = pyqtSignal(object)


class _HidWorker(QThread):
    def __init__(self, fn: Callable[[], bool], label: str, signals: _TaskSignals) -> None:
        super().__init__()
        self._fn = fn
        self._label = label
        self._signals = signals

    def run(self) -> None:
        try:
            ok = self._fn()
        except Exception:
            ok = False
        self._signals.finished.emit(self._label, ok)


from ..protocol import KB884LController
from .keymap_tab import KeymapTab
from .lcd_tab import LcdTab
from .lighting_tab import LightingTab
from .macro_tab import MacroTab
from .perkey_tab import PerKeyTab
from .settings_tab import SettingsTab


class MainWindow(QMainWindow):
    def __init__(self, demo: bool = False) -> None:
        super().__init__()
        self.setWindowTitle("open-kb884l — Havit KB884L Configurator")
        self.resize(1120, 740)

        self._signals = _TaskSignals()
        self._active_worker: _HidWorker | None = None
        self._demo = demo
        self._transport = create_transport(demo=demo, logger=self._on_packet_logged)
        self._controller = KB884LController(self._transport)

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        header.setFixedHeight(54)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 0, 18, 0)

        title = QLabel("open-kb884l")
        title.setStyleSheet("font-size: 17px; font-weight: 800; color: #00cec9;")
        hl.addWidget(title)
        sub = QLabel("Havit KB884L Open-Source Driver")
        sub.setObjectName("MutedText")
        hl.addWidget(sub)
        hl.addStretch()

        self.status_badge = QLabel()
        hl.addWidget(self.status_badge)

        reconnect_btn = QPushButton("Reconnect")
        reconnect_btn.clicked.connect(self._reconnect)
        hl.addWidget(reconnect_btn)

        self.demo_btn = QPushButton("Demo Mode")
        self.demo_btn.setCheckable(True)
        self.demo_btn.setChecked(demo)
        self.demo_btn.toggled.connect(self._toggle_demo)
        hl.addWidget(self.demo_btn)
        outer.addWidget(header)

        # Body: Sidebar + Stacked Pages
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(200)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(12, 16, 12, 16)
        sl.setSpacing(6)

        self.stack = QStackedWidget()
        self.lighting_tab = LightingTab()
        self.perkey_tab = PerKeyTab()
        self.keymap_tab = KeymapTab()
        self.macro_tab = MacroTab()
        self.lcd_tab = LcdTab()
        self.settings_tab = SettingsTab()

        pages = [
            ("Lighting", self.lighting_tab),
            ("Per-Key RGB", self.perkey_tab),
            ("Key Remap", self.keymap_tab),
            ("Macros", self.macro_tab),
            ("TFT LCD", self.lcd_tab),
            ("Profiles & Logs", self.settings_tab),
        ]

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for idx, (label, widget) in enumerate(pages):
            self.stack.addWidget(widget)
            btn = QPushButton(label)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            if idx == 0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _=False, i=idx: self.stack.setCurrentIndex(i))
            self._nav_group.addButton(btn, idx)
            sl.addWidget(btn)
        sl.addStretch()

        body.addWidget(sidebar)
        body.addWidget(self.stack, 1)
        outer.addLayout(body, 1)

        self.setStatusBar(QStatusBar())
        self._wire_signals()
        self._update_badge()

    def _wire_signals(self) -> None:
        self._signals.finished.connect(self._on_task_done)
        self._signals.lcdProgress.connect(self.lcd_tab.set_progress)
        self._signals.packetLogged.connect(self.settings_tab.append_log)

        self.lighting_tab.applyRequested.connect(
            lambda cfg: self._run_hid("Apply Lighting", lambda: self._controller.apply_lighting(cfg))
        )
        self.perkey_tab.applyRequested.connect(
            lambda cols: self._run_hid("Apply Per-Key RGB", lambda: self._controller.apply_per_key_rgb(cols))
        )
        self.keymap_tab.applyRequested.connect(
            lambda bm, fn: self._run_hid("Apply Keymap", lambda: self._controller.apply_keymap(bm, fn))
        )
        self.macro_tab.uploadRequested.connect(
            lambda slot, m: self._run_hid("Upload Macro", lambda: self._controller.upload_macro(slot, m))
        )
        self.lcd_tab.clockSyncRequested.connect(
            lambda slot: self._run_hid("Sync LCD Clock", lambda: self._controller.sync_clock(slot))
        )
        self.lcd_tab.uploadRequested.connect(
            lambda chunks, slot: self._run_hid(
                "Upload LCD Animation",
                lambda: self._controller.upload_lcd_blob(
                    chunks, slot, progress_cb=lambda d, t: self._signals.lcdProgress.emit(d, t)
                ),
            )
        )
        self.settings_tab.resetLightingRequested.connect(
            lambda: self._run_hid("Reset Lighting", self._controller.reset_lighting_default)
        )
        self.settings_tab.saveProfileRequested.connect(self._save_profile)
        self.settings_tab.loadProfileRequested.connect(self._load_profile)

    def _on_packet_logged(self, entry: PacketLogEntry) -> None:
        self._signals.packetLogged.emit(entry)

    def _run_hid(self, label: str, fn: Callable[[], bool]) -> None:
        if self._active_worker and self._active_worker.isRunning():
            self.statusBar().showMessage("Busy with previous HID operation...", 2500)
            return
        self.statusBar().showMessage(f"{label}...")
        self._active_worker = _HidWorker(fn, label, self._signals)
        self._active_worker.start()

    def _on_task_done(self, label: str, ok: bool) -> None:
        msg = f"{label}: Success" if ok else f"{label}: Failed (check connection)"
        self.statusBar().showMessage(msg, 4000)

    def _reconnect(self) -> None:
        self._transport.close()
        self._transport = create_transport(demo=self._demo, logger=self._on_packet_logged)
        self._controller = KB884LController(self._transport)
        self._update_badge()

    def _toggle_demo(self, checked: bool) -> None:
        self._demo = checked
        self._reconnect()

    def _update_badge(self) -> None:
        if self._transport.is_demo:
            self.status_badge.setText("● Demo Mode")
            self.status_badge.setStyleSheet("color: #f39c12; font-weight: 700; padding-right: 8px;")
        elif self._transport.is_connected:
            self.status_badge.setText("● Connected (KB884L)")
            self.status_badge.setStyleSheet("color: #00cec9; font-weight: 700; padding-right: 8px;")
        else:
            self.status_badge.setText("● Disconnected")
            self.status_badge.setStyleSheet("color: #e74c3c; font-weight: 700; padding-right: 8px;")

    def _save_profile(self, path: str) -> None:
        top, fn = self.keymap_tab.get_layers()
        prof = KeyboardProfile(
            name=Path(path).stem,
            lighting=self.lighting_tab.current_config(),
            per_key_colors=self.perkey_tab.get_colors(),
            top_keymap=top,
            fn_keymap=fn,
            macros=self.macro_tab.get_macros(),
        )
        save_profile(prof, Path(path))
        self.settings_tab.refresh_profiles()
        self.statusBar().showMessage(f"Saved profile to {path}", 4000)

    def _load_profile(self, path: str) -> None:
        prof = load_profile(Path(path))
        self.lighting_tab.load_config(prof.lighting)
        self.perkey_tab.load_colors(prof.per_key_colors)
        self.keymap_tab.load_layers(prof.top_keymap, prof.fn_keymap)
        self.macro_tab.load_macros(prof.macros)
        self.statusBar().showMessage(f"Loaded profile {prof.name}", 4000)
