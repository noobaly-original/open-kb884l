"""160x96 TFT LCD customizer tab (PNG/JPG/GIF import, text overlay, clock sync, upload)."""

from __future__ import annotations

from typing import List

from PIL import Image
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..lcd import (
    LCD_HEIGHT,
    LCD_WIDTH,
    MAX_DELAY_MS,
    MIN_DELAY_MS,
    LcdFrame,
    add_text_overlay,
    build_lcd_chunks,
    fit_image_to_lcd,
    load_lcd_frames,
)


class LcdTab(QWidget):
    uploadRequested = pyqtSignal(list, int)  # chunks, slot
    clockSyncRequested = pyqtSignal(int)   # slot

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._frames: List[LcdFrame] = []
        self._source_path: str = ""
        self._anim_idx = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance_preview)

        root = QHBoxLayout(self)
        root.setSpacing(14)

        # Left: 160x96 live preview + upload controls
        left = QFrame()
        left.setObjectName("Card")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(10)

        ll.addWidget(QLabel("160×96 TFT LCD Preview"))
        self.preview_lbl = QLabel("Import a PNG, JPG, or GIF")
        self.preview_lbl.setFixedSize(LCD_WIDTH * 2, LCD_HEIGHT * 2)
        self.preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_lbl.setStyleSheet(
            "background-color: #0b0d13; border: 2px solid #00cec9; border-radius: 8px; color: #8b92a7;"
        )
        ll.addWidget(self.preview_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        import_row = QHBoxLayout()
        import_btn = QPushButton("Import Image / GIF")
        import_btn.setObjectName("PrimaryBtn")
        import_btn.clicked.connect(self._import_file)
        import_row.addWidget(import_btn)

        sample_btn = QPushButton("Generate Banner")
        sample_btn.clicked.connect(self._generate_sample)
        import_row.addWidget(sample_btn)
        ll.addLayout(import_row)

        opts = QHBoxLayout()
        opts.addWidget(QLabel("Fit:"))
        self.fit_combo = QComboBox()
        self.fit_combo.addItems(["contain", "cover", "stretch"])
        self.fit_combo.currentTextChanged.connect(self._reload_source)
        opts.addWidget(self.fit_combo)

        self.big_endian_cb = QCheckBox("Big-Endian RGB565")
        self.big_endian_cb.setChecked(True)
        opts.addWidget(self.big_endian_cb)
        ll.addLayout(opts)

        txt_row = QHBoxLayout()
        txt_row.addWidget(QLabel("Overlay:"))
        self.overlay_edit = QLineEdit()
        self.overlay_edit.setPlaceholderText("Optional text overlay...")
        self.overlay_edit.editingFinished.connect(self._reload_source)
        txt_row.addWidget(self.overlay_edit)
        ll.addLayout(txt_row)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        ll.addWidget(self.progress)

        up_row = QHBoxLayout()
        sync_btn = QPushButton("Sync Clock")
        sync_btn.clicked.connect(lambda: self.clockSyncRequested.emit(0))
        up_row.addWidget(sync_btn)

        self.upload_btn = QPushButton("Upload to Keyboard LCD")
        self.upload_btn.setObjectName("AccentBtn")
        self.upload_btn.clicked.connect(self._emit_upload)
        up_row.addWidget(self.upload_btn)
        ll.addLayout(up_row)

        root.addWidget(left, 1)

        # Right: Frame list & delay editor
        right = QFrame()
        right.setObjectName("Card")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(10)
        rl.addWidget(QLabel("Animation Frames (max 255)"))
        self.frame_list = QListWidget()
        self.frame_list.currentRowChanged.connect(self._on_frame_selected)
        rl.addWidget(self.frame_list, 1)

        delay_row = QHBoxLayout()
        delay_row.addWidget(QLabel("Selected Frame Delay:"))
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(MIN_DELAY_MS, MAX_DELAY_MS)
        self.delay_spin.setSingleStep(10)
        self.delay_spin.setSuffix(" ms")
        self.delay_spin.valueChanged.connect(self._update_frame_delay)
        delay_row.addWidget(self.delay_spin)
        rl.addLayout(delay_row)

        root.addWidget(right, 1)
        self._generate_sample()

    def _import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Image or GIF", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if path:
            self._source_path = path
            self._reload_source()

    def _reload_source(self) -> None:
        if not self._source_path:
            return
        self._frames = load_lcd_frames(
            self._source_path,
            fit_mode=self.fit_combo.currentText(),
            overlay_text=self.overlay_edit.text(),
        )
        self._refresh_frame_list()

    def _generate_sample(self) -> None:
        self._source_path = ""
        base = Image.new("RGB", (LCD_WIDTH, LCD_HEIGHT), (18, 20, 26))
        fitted = fit_image_to_lcd(base)
        banner = add_text_overlay(fitted, "open-kb884l", color=(0, 206, 201), y_pos=40)
        self._frames = [LcdFrame(image=banner, delay_ms=100)]
        self._refresh_frame_list()

    def _refresh_frame_list(self) -> None:
        self.frame_list.clear()
        for i, f in enumerate(self._frames):
            self.frame_list.addItem(f"Frame {i + 1} — {f.delay_ms} ms")
        self._anim_idx = 0
        if self._frames:
            self.frame_list.setCurrentRow(0)
            self._show_frame(self._frames[0])
            self._timer.start(self._frames[0].delay_ms)
        else:
            self._timer.stop()

    def _on_frame_selected(self, row: int) -> None:
        if 0 <= row < len(self._frames):
            self.delay_spin.blockSignals(True)
            self.delay_spin.setValue(self._frames[row].delay_ms)
            self.delay_spin.blockSignals(False)

    def _update_frame_delay(self, val: int) -> None:
        row = self.frame_list.currentRow()
        if 0 <= row < len(self._frames):
            self._frames[row].delay_ms = val
            self.frame_list.item(row).setText(f"Frame {row + 1} — {val} ms")

    def _show_frame(self, frame: LcdFrame) -> None:
        raw = frame.image.tobytes("raw", "RGB")
        qimg = QImage(raw, LCD_WIDTH, LCD_HEIGHT, LCD_WIDTH * 3, QImage.Format.Format_RGB888)
        pix = QPixmap.fromImage(qimg).scaled(
            LCD_WIDTH * 2, LCD_HEIGHT * 2, Qt.AspectRatioMode.KeepAspectRatio
        )
        self.preview_lbl.setPixmap(pix)

    def _advance_preview(self) -> None:
        if len(self._frames) <= 1:
            return
        self._anim_idx = (self._anim_idx + 1) % len(self._frames)
        f = self._frames[self._anim_idx]
        self._show_frame(f)
        self._timer.setInterval(f.delay_ms)

    def set_progress(self, done: int, total: int) -> None:
        if total > 0:
            self.progress.setValue(int(done * 100 / total))

    def _emit_upload(self) -> None:
        if not self._frames:
            return
        chunks = build_lcd_chunks(self._frames, big_endian=self.big_endian_cb.isChecked())
        self.progress.setValue(0)
        self.uploadRequested.emit(chunks, 0)
