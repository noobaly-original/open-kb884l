"""Clean-room USB HID protocol implementation for the Havit KB884L."""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Callable, Dict, List, Optional, Tuple

from .hid_transport import HIDTransport


class LightingMode(IntEnum):
    STATIC = 1
    SINGLE_ON = 2
    SINGLE_OFF = 3
    GLITTERING = 4
    FALLING = 5
    COLOURFUL = 6
    BREATH = 7
    SPECTRUM = 8
    OUTWARD = 9
    SCROLLING = 10
    ROLLING = 11
    ROTATING = 12
    EXPLODE = 13
    LAUNCH = 14
    RIPPLES = 15
    FLOWING = 16
    PULSATING = 17
    TILT = 18
    SHUTTLE = 19
    LED_OFF = 20
    INWARDS = 21
    FLOWERINESS = 22
    CUSTOM_PER_KEY = 0x80


LIGHTING_MODE_NAMES: Dict[LightingMode, str] = {
    LightingMode.STATIC: "Static",
    LightingMode.SINGLE_ON: "Single On",
    LightingMode.SINGLE_OFF: "Single Off",
    LightingMode.GLITTERING: "Glittering",
    LightingMode.FALLING: "Falling",
    LightingMode.COLOURFUL: "Colourful",
    LightingMode.BREATH: "Breath",
    LightingMode.SPECTRUM: "Spectrum",
    LightingMode.OUTWARD: "Outward",
    LightingMode.SCROLLING: "Scrolling",
    LightingMode.ROLLING: "Rolling",
    LightingMode.ROTATING: "Rotating",
    LightingMode.EXPLODE: "Explode",
    LightingMode.LAUNCH: "Launch",
    LightingMode.RIPPLES: "Ripples",
    LightingMode.FLOWING: "Flowing",
    LightingMode.PULSATING: "Pulsating",
    LightingMode.TILT: "Tilt",
    LightingMode.SHUTTLE: "Shuttle",
    LightingMode.LED_OFF: "LED Off",
    LightingMode.INWARDS: "Inwards",
    LightingMode.FLOWERINESS: "Floweriness",
    LightingMode.CUSTOM_PER_KEY: "Custom Per-Key",
}


class KeyActionType(IntEnum):
    DEFAULT = 0
    DISABLE = 1
    KEY = 2
    MACRO = 3
    MOUSE = 5
    MULTI_KEY = 7


class MouseButtonCode(IntEnum):
    LEFT = 1
    RIGHT = 2
    DOUBLE_LEFT = 3
    MIDDLE = 4
    BUTTON_4 = 5
    BUTTON_5 = 6


class MacroRepeatMode(IntEnum):
    PLAY_ONCE = 1
    PLAY_LOOP = 2
    TOGGLE_ON_REPRESS = 3


@dataclass
class LightingConfig:
    mode: LightingMode = LightingMode.COLOURFUL
    r: int = 0
    g: int = 206
    b: int = 201
    random_color: bool = True
    brightness: int = 5  # 0..5
    speed: int = 3       # 0..5
    direction: int = 0   # 0..3


@dataclass
class KeyBinding:
    action: KeyActionType = KeyActionType.DEFAULT
    mod_mask: int = 0
    code: int = 0
    extra: int = 0

    def to_slot_bytes(self) -> bytes:
        if self.action == KeyActionType.DISABLE:
            return bytes((0x05, 0x03, 0x00, 0x00))
        if self.action == KeyActionType.KEY:
            return bytes((0x02, self.mod_mask & 0xFF, self.code & 0xFF, 0x00))
        if self.action == KeyActionType.MOUSE:
            return bytes((0x01, 0x01, self.code & 0xFF, 0x00))
        if self.action == KeyActionType.MACRO:
            return bytes((0x06, self.code & 0xFF, self.mod_mask & 0xFF, self.extra & 0xFF))
        if self.action == KeyActionType.MULTI_KEY:
            return bytes((0x07, self.mod_mask & 0xFF, self.code & 0xFF, self.extra & 0xFF))
        return bytes((0x00, 0x00, 0x00, 0x00))


@dataclass
class MacroStep:
    kind: str  # "key_down", "key_up", "mouse_down", "mouse_up", "delay"
    value: int # HID usage code, mouse code, or delay_ms


@dataclass
class MacroDef:
    name: str = "New Macro"
    steps: List[MacroStep] = field(default_factory=list)


def make_cmd_packet(*header: int) -> bytes:
    """Create a 64-byte control packet padded with zeros."""
    buf = bytearray(64)
    buf[: len(header)] = header
    return bytes(buf)


def build_begin_packet() -> bytes:
    return make_cmd_packet(0x04, 0x18)


def build_commit_packet() -> bytes:
    return make_cmd_packet(0x04, 0x02)


def build_save_packet() -> bytes:
    return make_cmd_packet(0x04, 0xF0)


def build_lighting_select_packet() -> bytes:
    return make_cmd_packet(0x04, 0x13, 0, 0, 0, 0, 0, 0, 0x01)


def build_lighting_payload(cfg: LightingConfig) -> bytes:
    buf = bytearray(64)
    buf[0] = int(cfg.mode) & 0xFF
    buf[1] = max(0, min(255, cfg.r))
    buf[2] = max(0, min(255, cfg.g))
    buf[3] = max(0, min(255, cfg.b))
    buf[8] = 1 if cfg.random_color else 0
    buf[9] = max(0, min(5, cfg.brightness))
    buf[10] = max(0, min(5, cfg.speed))
    buf[11] = max(0, min(3, cfg.direction))
    buf[14] = 0xAA
    buf[15] = 0x55
    return bytes(buf)


def build_per_key_select_packet(chunks: int = 8) -> bytes:
    return make_cmd_packet(0x04, 0x20, 0, 0, 0, 0, 0, 0, chunks & 0xFF)


def build_per_key_save_select_packet(chunks: int = 9) -> bytes:
    return make_cmd_packet(0x04, 0x23, 0, 0, 0, 0, 0, 0, chunks & 0xFF)


def build_per_key_payload(colors: Dict[int, Tuple[int, int, int]]) -> List[bytes]:
    """Pack `{light_index: (r, g, b)}` into 9 x 64-byte indexed packets (576 bytes, 0x04 0x23)."""
    buf = bytearray(576)
    for light_idx, (r, g, b) in colors.items():
        if 0 <= light_idx < 143:
            off = light_idx * 4
            buf[off] = light_idx & 0xFF
            buf[off + 1] = max(0, min(255, r))
            buf[off + 2] = max(0, min(255, g))
            buf[off + 3] = max(0, min(255, b))
    buf[574] = 0xAA
    buf[575] = 0x55
    return [bytes(buf[i : i + 64]) for i in range(0, 576, 64)]


def build_per_key_live_payload(colors: Dict[int, Tuple[int, int, int]]) -> List[bytes]:
    """Pack `{light_index: (r, g, b)}` into 8 x 64-byte packets (512 bytes, 0x04 0x20)."""
    buf = bytearray(512)
    pos = 0
    for light_idx in sorted(colors.keys()):
        if pos + 4 > 512:
            break
        r, g, b = colors[light_idx]
        buf[pos] = light_idx & 0xFF
        buf[pos + 1] = max(0, min(255, r))
        buf[pos + 2] = max(0, min(255, g))
        buf[pos + 3] = max(0, min(255, b))
        pos += 4
    return [bytes(buf[i : i + 64]) for i in range(0, 512, 64)]


def build_keymap_select_packet(fn_layer: bool = False) -> bytes:
    cmd = 0x27 if fn_layer else 0x11
    return make_cmd_packet(0x04, cmd, 0, 0, 0, 0, 0, 0, 0x09)


def build_keymap_payload(bindings: Dict[int, KeyBinding]) -> List[bytes]:
    """Pack `{key_index: KeyBinding}` into 10 x 64-byte packets (640 bytes)."""
    buf = bytearray(640)
    for key_idx, binding in bindings.items():
        if 0 <= key_idx < 140:
            slot = binding.to_slot_bytes()
            off = key_idx * 4
            buf[off : off + 4] = slot
    buf[638] = 0xAA
    buf[639] = 0x55
    return [bytes(buf[i : i + 64]) for i in range(0, 640, 64)]


def build_macro_payload(slot: int, macro: MacroDef) -> Tuple[bytes, List[bytes]]:
    """Build macro select packet and 64-byte chunked event payload."""
    events = bytearray()
    events.append(slot & 0xFF)
    count = min(len(macro.steps), 120)
    events.append(count)
    for step in macro.steps[:count]:
        if step.kind == "key_down":
            events.extend((0x01, step.value & 0xFF, 0x00, 0x01))
        elif step.kind == "key_up":
            events.extend((0x00, step.value & 0xFF, 0x00, 0x01))
        elif step.kind == "mouse_down":
            events.extend((0x03, step.value & 0xFF, 0x00, 0x01))
        elif step.kind == "mouse_up":
            events.extend((0x02, step.value & 0xFF, 0x00, 0x01))
        elif step.kind == "delay":
            ms = max(1, min(65535, step.value))
            events.extend((0x04, ms & 0xFF, (ms >> 8) & 0xFF, 0x00))

    total_len = ((len(events) + 2 + 63) // 64) * 64
    total_len = max(64, total_len)
    buf = bytearray(total_len)
    buf[: len(events)] = events
    buf[-2] = 0xAA
    buf[-1] = 0x55
    chunks = total_len // 64
    sel = make_cmd_packet(0x04, 0x15, 0, 0, 0, 0, 0, 0, chunks & 0xFF)
    packets = [bytes(buf[i : i + 64]) for i in range(0, total_len, 64)]
    return sel, packets


def build_clock_sync_payload(slot: int = 0, now: Optional[datetime.datetime] = None) -> bytes:
    dt = now or datetime.datetime.now()
    buf = bytearray(64)
    buf[0] = 0x00
    buf[1] = (slot + 1) & 0xFF
    buf[2] = 0x5A
    buf[3] = dt.year % 2000
    buf[4] = dt.month
    buf[5] = dt.day
    buf[6] = dt.hour
    buf[7] = dt.minute
    buf[8] = dt.second
    buf[62] = 0xAA
    buf[63] = 0x55
    return bytes(buf)


def build_lcd_select_packet(chunks: int, slot: int = 0) -> bytes:
    return make_cmd_packet(
        0x04, 0x72, slot & 0xFF, 0, 0, 0, 0, 0, chunks & 0xFF, (chunks >> 8) & 0xFF
    )


class KB884LController:
    """High-level protocol controller wrapping an ``HIDTransport``."""

    def __init__(self, transport: HIDTransport) -> None:
        self.transport = transport

    def apply_lighting(self, cfg: LightingConfig) -> bool:
        if not self.transport.send_feature_packet(build_begin_packet()):
            return False
        if not self.transport.send_feature_packet(build_lighting_select_packet()):
            return False
        if not self.transport.send_feature_packet(
            build_lighting_payload(cfg), check_ack=False
        ):
            return False
        if not self.transport.send_feature_packet(build_commit_packet()):
            return False
        return self.transport.send_feature_packet(build_save_packet())

    def apply_per_key_rgb(
        self,
        colors: Dict[int, Tuple[int, int, int]],
        brightness: int = 5,
        activate_mode: bool = True,
    ) -> bool:
        packets = build_per_key_payload(colors)
        if not self.transport.send_feature_packet(build_begin_packet()):
            return False
        if not self.transport.send_feature_packet(build_per_key_save_select_packet(len(packets))):
            return False
        for pkt in packets:
            if not self.transport.send_feature_packet(pkt, delay_ms=5, check_ack=False):
                return False
        if not self.transport.send_feature_packet(build_commit_packet()):
            return False
        if not self.transport.send_feature_packet(build_save_packet()):
            return False
        if activate_mode:
            return self.apply_lighting(
                LightingConfig(
                    mode=LightingMode.CUSTOM_PER_KEY,
                    r=0,
                    g=0,
                    b=0,
                    random_color=False,
                    brightness=max(0, min(5, brightness)),
                    speed=5,
                    direction=0,
                )
            )
        return True

    def apply_per_key_live(self, colors: Dict[int, Tuple[int, int, int]]) -> bool:
        packets = build_per_key_live_payload(colors)
        if not self.transport.send_feature_packet(build_per_key_select_packet(len(packets))):
            return False
        for pkt in packets:
            if not self.transport.send_feature_packet(pkt, delay_ms=5, check_ack=False):
                return False
        return self.transport.send_feature_packet(build_commit_packet())

    def apply_keymap(
        self, bindings: Dict[int, KeyBinding], fn_layer: bool = False
    ) -> bool:
        packets = build_keymap_payload(bindings)
        if not self.transport.send_feature_packet(build_begin_packet()):
            return False
        if not self.transport.send_feature_packet(build_keymap_select_packet(fn_layer)):
            return False
        for pkt in packets:
            if not self.transport.send_feature_packet(pkt, delay_ms=5, check_ack=False):
                return False
        if not self.transport.send_feature_packet(build_commit_packet()):
            return False
        return self.transport.send_feature_packet(build_save_packet())

    def upload_macro(self, slot: int, macro: MacroDef) -> bool:
        sel, packets = build_macro_payload(slot, macro)
        if not self.transport.send_feature_packet(make_cmd_packet(0x04, 0x19)):
            return False
        if not self.transport.send_feature_packet(sel):
            return False
        for pkt in packets:
            if not self.transport.send_feature_packet(pkt, delay_ms=10, check_ack=False):
                return False
        return self.transport.send_feature_packet(build_commit_packet())

    def sync_clock(self, slot: int = 0, now: Optional[datetime.datetime] = None) -> bool:
        if not self.transport.send_feature_packet(build_begin_packet()):
            return False
        if not self.transport.send_feature_packet(
            make_cmd_packet(0x04, 0x28, 0, 0, 0, 0, 0, 0, 0x01)
        ):
            return False
        if not self.transport.send_feature_packet(
            build_clock_sync_payload(slot, now), check_ack=False
        ):
            return False
        return self.transport.send_feature_packet(build_commit_packet())

    def upload_lcd_blob(
        self,
        chunks: List[bytes],
        slot: int = 0,
        progress_cb: Optional[Callable[[int, int], None]] = None,
    ) -> bool:
        total = len(chunks)
        if not self.transport.send_feature_packet(build_begin_packet()):
            return False
        if not self.transport.send_feature_packet(build_lcd_select_packet(total, slot)):
            return False
        for i, chunk in enumerate(chunks):
            if not self.transport.send_lcd_chunk(chunk):
                return False
            if progress_cb:
                progress_cb(i + 1, total)
        return self.transport.send_feature_packet(build_commit_packet())

    def reset_lighting_default(self) -> bool:
        return self.apply_lighting(LightingConfig())
