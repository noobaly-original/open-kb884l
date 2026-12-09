"""Custom-painted interactive 82-key Havit KB884L keyboard widget."""

from __future__ import annotations

import html
from typing import Dict, Optional, Set, Tuple

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen
from PyQt6.QtWidgets import QWidget

from ..layout import KB884L_HEIGHT, KB884L_KEYS, KB884L_WIDTH, KeyDef


_COMPACT_LABELS = {
    "CONTROL": "CTRL",
    "INSERT": "INS",
    "PAGE UP": "PGUP",
    "PAGE DOWN": "PGDN",
    "BACKSPACE": "BKSP",
}


def _format_key_label(raw: str) -> str:
    txt = html.unescape(raw).upper()
    return _COMPACT_LABELS.get(txt, txt)


class KeyboardWidget(QWidget):
    """Renders the 82-key KB884L chassis with live RGB glow and click/drag support."""

    keyClicked = pyqtSignal(object)  # emits KeyDef
    keyPainted = pyqtSignal(object)  # emits KeyDef during click or drag

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self._key_colors: Dict[int, Tuple[int, int, int]] = {}
        self._badges: Dict[int, str] = {}
        self._selected_key_index: Optional[int] = None
        self._hovered_key_index: Optional[int] = None
        self._dragging = False
        self._paint_mode = False
        self._locked_indices: Set[int] = {k.key_index for k in KB884L_KEYS if k.fn_locked}

    def set_paint_mode(self, enabled: bool) -> None:
        self._paint_mode = enabled

    def set_key_colors(self, colors: Dict[int, Tuple[int, int, int]]) -> None:
        self._key_colors = dict(colors)
        self.update()

    def set_uniform_color(self, r: int, g: int, b: int) -> None:
        self._key_colors = {k.light_index: (r, g, b) for k in KB884L_KEYS}
        self.update()

    def set_badges(self, badges: Dict[int, str]) -> None:
        self._badges = dict(badges)
        self.update()

    def set_selected_key(self, key_index: Optional[int]) -> None:
        self._selected_key_index = key_index
        self.update()

    def _transform(self) -> Tuple[float, float, float]:
        pad = 12.0
        avail_w = max(100.0, self.width() - 2 * pad)
        avail_h = max(60.0, self.height() - 2 * pad)
        scale = min(avail_w / KB884L_WIDTH, avail_h / KB884L_HEIGHT)
        ox = (self.width() - KB884L_WIDTH * scale) / 2.0
        oy = (self.height() - KB884L_HEIGHT * scale) / 2.0
        return scale, ox, oy

    def _key_rect(self, key: KeyDef, scale: float, ox: float, oy: float) -> QRectF:
        return QRectF(
            ox + key.x * scale,
            oy + key.y * scale,
            key.w * scale,
            key.h * scale,
        )

    def _hit_test(self, pos) -> Optional[KeyDef]:
        scale, ox, oy = self._transform()
        for key in KB884L_KEYS:
            if self._key_rect(key, scale, ox, oy).contains(pos.x(), pos.y()):
                return key
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            key = self._hit_test(event.position())
            if key is not None:
                self._selected_key_index = key.key_index
                self.keyClicked.emit(key)
                if self._paint_mode:
                    self.keyPainted.emit(key)
                self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        key = self._hit_test(event.position())
        new_hover = key.key_index if key else None
        if new_hover != self._hovered_key_index:
            self._hovered_key_index = new_hover
            if key:
                self.setToolTip(
                    f"{key.label} (HID 0x{key.code:02X}, idx {key.key_index}, led {key.light_index})"
                )
            else:
                self.setToolTip("")
            self.update()
        if self._dragging and self._paint_mode and key is not None:
            self.keyPainted.emit(key)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        scale, ox, oy = self._transform()
        chassis = QRectF(ox + 28 * scale, oy + 18 * scale, 744 * scale, 272 * scale)
        painter.setBrush(QColor("#181b24"))
        painter.setPen(QPen(QColor("#2c3245"), 1.5))
        painter.drawRoundedRect(chassis, 14, 14)

        # Draw mini 160x96 LCD bezel on top-right of chassis
        lcd_rect = QRectF(ox + 688 * scale, oy + 28 * scale, 64 * scale, 38 * scale)
        painter.setBrush(QColor("#0d1017"))
        painter.setPen(QPen(QColor("#00cec9"), 1.2))
        painter.drawRoundedRect(lcd_rect, 4, 4)
        painter.setPen(QColor("#00cec9"))
        painter.setFont(QFont("Segoe UI", max(6, int(7 * scale))))
        painter.drawText(lcd_rect, Qt.AlignmentFlag.AlignCenter, "LCD")

        key_font = QFont("Segoe UI", max(7, int(9.5 * scale)), QFont.Weight.DemiBold)
        badge_font = QFont("Segoe UI", max(6, int(7 * scale)))

        for key in KB884L_KEYS:
            rect = self._key_rect(key, scale, ox, oy)
            r, g, b = self._key_colors.get(key.light_index, (0, 206, 201))
            glow = QColor(r, g, b)

            is_sel = key.key_index == self._selected_key_index
            is_hov = key.key_index == self._hovered_key_index

            # Keycap body
            painter.setBrush(QColor("#232735") if not is_hov else QColor("#2c3144"))
            border_color = QColor("#ffffff") if is_sel else glow
            pen_width = 2.2 if is_sel else 1.4
            painter.setPen(QPen(border_color, pen_width))
            painter.drawRoundedRect(rect, 5, 5)

            # Subtle inner RGB underglow bar
            bar = QRectF(rect.left() + 4, rect.bottom() - 3.5, max(4, rect.width() - 8), 2.0)
            painter.setBrush(glow)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(bar, 1, 1)

            # Label
            painter.setFont(key_font)
            painter.setPen(QColor("#e8ebf4"))
            painter.drawText(
                rect.adjusted(2, 1, -2, -4),
                Qt.AlignmentFlag.AlignCenter,
                _format_key_label(key.label),
            )

            # Optional remapped badge
            if key.key_index in self._badges:
                painter.setFont(badge_font)
                painter.setPen(QColor("#00cec9"))
                painter.drawText(rect.adjusted(2, 1, -3, -2), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight, "*")
