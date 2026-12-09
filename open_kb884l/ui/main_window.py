"""Main application window with sidebar navigation, system tray, and async HID worker."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QCloseEvent, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from ..hid_transport import PacketLogEntry, create_transport
from ..profiles import KeyboardProfile, load_profile, save_profile
from ..protocol import KB884LController, LightingConfig, LightingMode
from ..settings import AppSettings, get_state_path, load_settings, save_settings
from .keymap_tab import KeymapTab
from .lcd_tab import LcdTab
from .lighting_tab import LightingTab
from .macro_tab import MacroTab
from .perkey_tab import PerKeyTab
from .settings_tab import SettingsTab


def resolve_app_icon() -> QIcon:
    """Load assets/open-kb884l.ico from source or PyInstaller bundle, with fallback."""
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "assets" / "open-kb884l.ico")
    candidates.append(Path(__file__).resolve().parents[2] / "assets" / "open-kb884l.ico")
    for p in candidates:
        if p.exists():
            return QIcon(str(p))

    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#161821"))
    painter.setPen(QColor("#00cec9"))
    painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
    painter.setBrush(QColor("#00cec9"))
    painter.drawRoundedRect(14, 24, 36, 20, 4, 4)
    painter.end()
    return QIcon(pix)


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


class MainWindow(QMainWindow):
    def __init__(self, demo: bool = False) -> None:
        super().__init__()
        self.setWindowTitle("open-kb884l — Havit KB884L Configurator")
        self._settings: AppSettings = load_settings()
        self.resize(self._settings.window_width, self._settings.window_height)
        self._app_icon = resolve_app_icon()
        self.setWindowIcon(self._app_icon)
        self._quitting = False
        self._tray_notified = False
        self._signals = _TaskSignals()
        self._active_worker: _HidWorker | None = None
        self._pending_task: tuple[str, Callable[[], bool]] | None = None
        self._demo = demo
        self._transport = create_transport(demo=demo, logger=self._on_packet_logged)
        self._controller = KB884LController(self._transport)
        self._was_connected = self._transport.is_connected

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        header.setFixedHeight(58)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(20, 8, 20, 8)
        hl.setSpacing(12)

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
        self.settings_tab = SettingsTab(settings=self._settings)

        pages = [
            ("Lighting", self.lighting_tab),
            ("Per-Key RGB", self.perkey_tab),
            ("Key Remap", self.keymap_tab),
            ("Macros", self.macro_tab),
            ("TFT LCD", self.lcd_tab),
            ("Settings && Logs", self.settings_tab),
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
        self._setup_tray()
        self._wire_signals()
        self._restore_persistent_state()
        self._update_badge()

        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setInterval(5000)
        self._reconnect_timer.timeout.connect(self._check_device_connection)
        self._reconnect_timer.start()

    def _setup_tray(self) -> None:
        self.tray_icon: QSystemTrayIcon | None = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        tray = QSystemTrayIcon(self._app_icon, self)
        tray.setToolTip("open-kb884l — Havit KB884L")

        menu = QMenu()
        open_act = QAction("Open open-kb884l", self)
        open_act.triggered.connect(self.restore_from_tray)
        menu.addAction(open_act)

        quick_menu = menu.addMenu("Quick Lighting")
        for label, cfg in [
            ("Colourful", LightingConfig(mode=LightingMode.COLOURFUL, random_color=True, brightness=5, speed=3)),
            ("Static Cyan", LightingConfig(mode=LightingMode.STATIC, r=0, g=206, b=201, random_color=False, brightness=5)),
            ("Custom Per-Key", LightingConfig(mode=LightingMode.CUSTOM_PER_KEY, random_color=False, brightness=5)),
            ("LED Off", LightingConfig(mode=LightingMode.LED_OFF, random_color=False, brightness=0)),
        ]:
            act = QAction(label, self)
            act.triggered.connect(
                lambda _=False, c=cfg, lbl=label: self._run_hid(
                    f"Lighting ({lbl})", lambda: self._controller.apply_lighting(c)
                )
            )
            quick_menu.addAction(act)

        sync_act = QAction("Sync LCD Clock", self)
        sync_act.triggered.connect(
            lambda: self._run_hid("Sync LCD Clock", lambda: self._controller.sync_clock(0))
        )
        menu.addAction(sync_act)
        menu.addSeparator()

        quit_act = QAction("Quit", self)
        quit_act.triggered.connect(self.quit_application)
        menu.addAction(quit_act)

        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()
        self.tray_icon = tray

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.restore_from_tray()

    def restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def minimize_to_tray(self) -> None:
        self.hide()
        if self.tray_icon and not self._tray_notified:
            self._tray_notified = True
            self.tray_icon.showMessage(
                "open-kb884l",
                "Running in the system tray. Click the tray icon to reopen.",
                QSystemTrayIcon.MessageIcon.Information,
                2500,
            )

    def quit_application(self) -> None:
        self._quitting = True
        self._save_persistent_state()
        self._transport.close()
        if self.tray_icon:
            self.tray_icon.hide()
        QApplication.quit()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._save_persistent_state()
        if not self._quitting and self._settings.minimize_to_tray and self.tray_icon is not None:
            event.ignore()
            self.minimize_to_tray()
            return
        self._transport.close()
        if self.tray_icon:
            self.tray_icon.hide()
        super().closeEvent(event)

    def _wire_signals(self) -> None:
        self._signals.finished.connect(self._on_task_done)
        self._signals.lcdProgress.connect(self.lcd_tab.set_progress)
        self._signals.packetLogged.connect(self.settings_tab.append_log)

        self.lighting_tab.applyRequested.connect(self._on_apply_lighting)
        self.perkey_tab.applyRequested.connect(self._on_apply_perkey)
        self.keymap_tab.applyRequested.connect(self._on_apply_keymap)
        self.macro_tab.uploadRequested.connect(self._on_upload_macro)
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
        self.settings_tab.settingsChanged.connect(self._on_settings_changed)
        self.settings_tab.minimizeToTrayRequested.connect(self.minimize_to_tray)

    def _on_apply_lighting(self, cfg: LightingConfig) -> None:
        self._settings.last_applied_kind = "lighting"
        self._save_persistent_state()
        self._run_hid("Apply Lighting", lambda: self._controller.apply_lighting(cfg))

    def _on_apply_perkey(self, cols: dict, br: int) -> None:
        self._settings.last_applied_kind = "perkey"
        self._save_persistent_state()
        self._run_hid(
            "Apply Per-Key RGB",
            lambda: self._controller.apply_per_key_rgb(cols, brightness=br, activate_mode=True),
        )

    def _on_apply_keymap(self, bm: dict, fn: bool) -> None:
        self._save_persistent_state()
        self._run_hid("Apply Keymap", lambda: self._controller.apply_keymap(bm, fn))

    def _on_upload_macro(self, slot: int, macro) -> None:
        self._save_persistent_state()
        self._run_hid("Upload Macro", lambda: self._controller.upload_macro(slot, macro))

    def _restore_persistent_state(self) -> None:
        tab_idx = min(self._settings.active_tab, max(0, self.stack.count() - 1))
        self.stack.setCurrentIndex(tab_idx)
        btn = self._nav_group.button(tab_idx)
        if btn:
            btn.setChecked(True)
        self.perkey_tab.bright_slider.blockSignals(True)
        self.perkey_tab.bright_slider.setValue(self._settings.per_key_brightness)
        self.perkey_tab.bright_slider.blockSignals(False)
        self.perkey_tab.auto_cb.setChecked(self._settings.auto_apply_perkey)
        self.lighting_tab.auto_cb.setChecked(self._settings.auto_apply_lighting)

        state_path = get_state_path()
        if state_path.exists():
            try:
                prof = load_profile(state_path)
                self.lighting_tab.load_config(prof.lighting)
                if prof.per_key_colors:
                    self.perkey_tab.load_colors(prof.per_key_colors)
                self.keymap_tab.load_layers(prof.top_keymap, prof.fn_keymap)
                if prof.macros:
                    self.macro_tab.load_macros(prof.macros)
                if (
                    self._settings.auto_apply_on_startup
                    and self._transport.is_connected
                    and not self._transport.is_demo
                ):
                    self._run_hid(
                        "Startup Lighting",
                        lambda: self._controller.apply_lighting(prof.lighting),
                    )
            except Exception:
                pass

    def _save_persistent_state(self) -> None:
        self._settings.per_key_brightness = self.perkey_tab.bright_slider.value()
        self._settings.auto_apply_perkey = self.perkey_tab.auto_cb.isChecked()
        self._settings.auto_apply_lighting = self.lighting_tab.auto_cb.isChecked()
        self._settings.active_tab = self.stack.currentIndex()
        self._settings.window_width = self.width()
        self._settings.window_height = self.height()
        save_settings(self._settings)

        top, fn = self.keymap_tab.get_layers()
        state = KeyboardProfile(
            name="last_state",
            lighting=self.lighting_tab.current_config(),
            per_key_colors=self.perkey_tab.get_colors(),
            top_keymap=top,
            fn_keymap=fn,
            macros=self.macro_tab.get_macros(),
        )
        save_profile(state, get_state_path())

    def _on_settings_changed(self, settings: AppSettings) -> None:
        self._settings = settings
        save_settings(settings)

    def _on_packet_logged(self, entry: PacketLogEntry) -> None:
        self._signals.packetLogged.emit(entry)

    def _run_hid(self, label: str, fn: Callable[[], bool]) -> None:
        if self._active_worker and self._active_worker.isRunning():
            self._pending_task = (label, fn)
            return
        self.statusBar().showMessage(f"{label}...")
        self._active_worker = _HidWorker(fn, label, self._signals)
        self._active_worker.start()

    def _on_task_done(self, label: str, ok: bool) -> None:
        msg = f"{label}: Success" if ok else f"{label}: Failed (check connection)"
        self.statusBar().showMessage(msg, 4000)
        if not ok:
            self._was_connected = self._transport.is_connected
            self._update_badge()
        if self._pending_task is not None:
            next_label, next_fn = self._pending_task
            self._pending_task = None
            self._run_hid(next_label, next_fn)

    def _check_device_connection(self) -> None:
        if self._demo or (self._active_worker and self._active_worker.isRunning()):
            return
        now_connected = self._transport.probe_connected()
        if now_connected != self._was_connected:
            self._was_connected = now_connected
            self._update_badge()
            if now_connected:
                self.statusBar().showMessage("Reconnected to KB884L — re-applying colors...", 4000)
                self._reapply_last_colors()
            else:
                self.statusBar().showMessage("KB884L disconnected — waiting to reconnect...", 4000)

    def _reapply_last_colors(self) -> None:
        if self._settings.last_applied_kind == "perkey":
            cols = self.perkey_tab.get_colors()
            br = self.perkey_tab.bright_slider.value()
            self._run_hid(
                "Auto-Restore Per-Key RGB",
                lambda: self._controller.apply_per_key_rgb(cols, brightness=br, activate_mode=True),
            )
        else:
            cfg = self.lighting_tab.current_config()
            self._run_hid("Auto-Restore Lighting", lambda: self._controller.apply_lighting(cfg))

    def _reconnect(self) -> None:
        self._transport.close()
        self._transport = create_transport(demo=self._demo, logger=self._on_packet_logged)
        self._controller = KB884LController(self._transport)
        self._was_connected = self._transport.is_connected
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
