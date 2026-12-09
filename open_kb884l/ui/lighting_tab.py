"""Lighting Mode tab for all 22 KB884L RGB effects."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..protocol import LIGHTING_MODE_NAMES, LightingConfig, LightingMode
from .keyboard_widget import KeyboardWidget

PRESET_COLORS = [
    ("Cyan", (0, 206, 201)),
    ("Violet", (108, 92, 231)),
    ("Crimson", (231, 76, 60)),
    ("Emerald", (46, 204, 113)),
    ("Amber", (243, 156, 18)),
    ("White", (255, 255, 255)),
]


class LightingTab(QWidget):
    applyRequested = pyqtSignal(object)  # LightingConfig

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._color = QColor(0, 206, 201)
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(80)
        self._auto_timer.timeout.connect(self._emit_apply)

        root = QVBoxLayout(self)
        root.setSpacing(14)

        self.preview = KeyboardWidget()
        self.preview.set_uniform_color(0, 206, 201)
        root.addWidget(self.preview, 3)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(12)

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        row1.addWidget(QLabel("Effect Mode:"))
        self.mode_combo = QComboBox()
        for mode, name in LIGHTING_MODE_NAMES.items():
            self.mode_combo.addItem(name, mode)
        self.mode_combo.setCurrentIndex(5)  # Colourful
        self.mode_combo.currentIndexChanged.connect(self._maybe_auto_apply)
        row1.addWidget(self.mode_combo, 1)

        self.random_cb = QCheckBox("Random Color")
        self.random_cb.setChecked(True)
        self.random_cb.toggled.connect(self._maybe_auto_apply)
        row1.addWidget(self.random_cb)

        self.color_btn = QPushButton("Pick Color")
        self.color_btn.clicked.connect(self._pick_color)
        row1.addWidget(self.color_btn)
        cl.addLayout(row1)

        swatch_row = QHBoxLayout()
        swatch_row.addWidget(QLabel("Quick Swatches:"))
        for label, (r, g, b) in PRESET_COLORS:
            btn = QPushButton(label)
            btn.setStyleSheet(
                f"background-color: rgb({r},{g},{b}); color: {'#111' if r+g+b > 420 else '#fff'}; border: none;"
            )
            btn.clicked.connect(lambda _=False, rgb=(r, g, b): self._set_rgb(*rgb))
            swatch_row.addWidget(btn)
        swatch_row.addStretch()
        cl.addLayout(swatch_row)

        sliders = QHBoxLayout()
        self.bright_slider, self.bright_lbl, bright_box = self._make_slider("Brightness", 0, 5, 5)
        self.speed_slider, self.speed_lbl, speed_box = self._make_slider("Speed", 0, 5, 3)
        sliders.addLayout(bright_box)
        sliders.addLayout(speed_box)

        dir_box = QVBoxLayout()
        dir_box.addWidget(QLabel("Direction"))
        self.dir_combo = QComboBox()
        self.dir_combo.addItems(["Left → Right", "Right → Left", "Up → Down", "Down → Up"])
        self.dir_combo.currentIndexChanged.connect(self._maybe_auto_apply)
        dir_box.addWidget(self.dir_combo)
        sliders.addLayout(dir_box)
        cl.addLayout(sliders)

        actions = QHBoxLayout()
        self.auto_cb = QCheckBox("Auto-Apply")
        self.auto_cb.setChecked(True)
        actions.addWidget(self.auto_cb)
        actions.addStretch()
        apply_btn = QPushButton("Apply Lighting")
        apply_btn.setObjectName("AccentBtn")
        apply_btn.clicked.connect(self._emit_apply)
        actions.addWidget(apply_btn)
        cl.addLayout(actions)

        root.addWidget(card, 2)

    def _make_slider(self, title: str, lo: int, hi: int, val: int):
        box = QVBoxLayout()
        lbl = QLabel(f"{title}: {val}")
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(val)
        slider.valueChanged.connect(lambda v: (lbl.setText(f"{title}: {v}"), self._maybe_auto_apply()))
        box.addWidget(lbl)
        box.addWidget(slider)
        return slider, lbl, box

    def _set_rgb(self, r: int, g: int, b: int) -> None:
        self._color = QColor(r, g, b)
        self.random_cb.setChecked(False)
        self.preview.set_uniform_color(r, g, b)
        self._maybe_auto_apply()

    def _maybe_auto_apply(self) -> None:
        if self.auto_cb.isChecked():
            self._auto_timer.start()

    def _pick_color(self) -> None:
        c = QColorDialog.getColor(self._color, self, "Select Backlight Color")
        if c.isValid():
            self._set_rgb(c.red(), c.green(), c.blue())

    def current_config(self) -> LightingConfig:
        mode = self.mode_combo.currentData()
        return LightingConfig(
            mode=mode if isinstance(mode, LightingMode) else LightingMode.COLOURFUL,
            r=self._color.red(),
            g=self._color.green(),
            b=self._color.blue(),
            random_color=self.random_cb.isChecked(),
            brightness=self.bright_slider.value(),
            speed=self.speed_slider.value(),
            direction=self.dir_combo.currentIndex(),
        )

    def load_config(self, cfg: LightingConfig) -> None:
        widgets = (
            self.mode_combo,
            self.random_cb,
            self.bright_slider,
            self.speed_slider,
            self.dir_combo,
        )
        for w in widgets:
            w.blockSignals(True)
        try:
            idx = self.mode_combo.findData(cfg.mode)
            if idx >= 0:
                self.mode_combo.setCurrentIndex(idx)
            self._color = QColor(cfg.r, cfg.g, cfg.b)
            self.random_cb.setChecked(cfg.random_color)
            self.bright_slider.setValue(cfg.brightness)
            self.bright_lbl.setText(f"Brightness: {cfg.brightness}")
            self.speed_slider.setValue(cfg.speed)
            self.speed_lbl.setText(f"Speed: {cfg.speed}")
            self.dir_combo.setCurrentIndex(cfg.direction)
            self.preview.set_uniform_color(cfg.r, cfg.g, cfg.b)
        finally:
            for w in widgets:
                w.blockSignals(False)
            self._auto_timer.stop()

    def _emit_apply(self) -> None:
        self.applyRequested.emit(self.current_config())
