"""Physical 82-key layout and HID usage codes for the Havit KB884L."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class KeyDef:
    code: int
    label: str
    x: int
    y: int
    w: int
    h: int
    key_index: int
    light_index: int
    fn_locked: bool = False


KB884L_WIDTH = 800
KB884L_HEIGHT = 300

KB884L_KEYS: List[KeyDef] = [
    KeyDef(0x29, 'esc', 56, 33, 30, 30, 1, 1, True),
    KeyDef(0x3a, 'F1', 137, 33, 30, 30, 2, 2, False),
    KeyDef(0x3b, 'F2', 177, 33, 30, 30, 3, 3, False),
    KeyDef(0x3c, 'F3', 217, 33, 30, 30, 4, 4, False),
    KeyDef(0x3d, 'F4', 258, 33, 30, 30, 5, 5, False),
    KeyDef(0x3e, 'F5', 316, 33, 30, 30, 6, 6, True),
    KeyDef(0x3f, 'F6', 357, 33, 30, 30, 7, 7, True),
    KeyDef(0x40, 'F7', 397, 33, 30, 30, 8, 8, False),
    KeyDef(0x41, 'F8', 437, 33, 30, 30, 9, 9, False),
    KeyDef(0x42, 'F9', 496, 33, 30, 30, 10, 10, False),
    KeyDef(0x43, 'F10', 536, 33, 30, 30, 11, 11, False),
    KeyDef(0x44, 'F11', 576, 33, 30, 30, 12, 12, False),
    KeyDef(0x45, 'F12', 617, 33, 30, 30, 13, 13, False),
    KeyDef(0x35, '~', 56, 85, 30, 30, 19, 19, False),
    KeyDef(0x1e, '1', 97, 85, 30, 30, 20, 20, False),
    KeyDef(0x1f, '2', 137, 85, 30, 30, 21, 21, False),
    KeyDef(0x20, '3', 177, 85, 30, 30, 22, 22, False),
    KeyDef(0x21, '4', 217, 85, 30, 30, 23, 23, False),
    KeyDef(0x22, '5', 257, 85, 30, 30, 24, 24, False),
    KeyDef(0x23, '6', 297, 85, 30, 30, 25, 25, False),
    KeyDef(0x24, '7', 337, 85, 30, 30, 26, 26, False),
    KeyDef(0x25, '8', 377, 85, 30, 30, 27, 27, False),
    KeyDef(0x26, '9', 417, 85, 30, 30, 28, 28, False),
    KeyDef(0x27, '0', 457, 85, 30, 30, 29, 29, False),
    KeyDef(0x2d, '-', 497, 85, 30, 30, 30, 30, False),
    KeyDef(0x2e, '=', 537, 85, 30, 30, 31, 31, False),
    KeyDef(0x2a, 'backspace', 577, 85, 70, 30, 103, 103, True),
    KeyDef(0x49, 'insert', 671, 85, 30, 30, 116, 116, False),
    KeyDef(0x4a, 'home', 712, 85, 30, 30, 117, 117, False),
    KeyDef(0x2b, 'tab', 56, 124, 52, 30, 37, 37, False),
    KeyDef(0x14, 'Q', 117, 124, 30, 30, 38, 38, False),
    KeyDef(0x1a, 'W', 157, 124, 30, 30, 39, 39, False),
    KeyDef(0x08, 'E', 197, 124, 30, 30, 40, 40, False),
    KeyDef(0x15, 'R', 237, 124, 30, 30, 41, 41, False),
    KeyDef(0x17, 'T', 277, 124, 30, 30, 42, 42, False),
    KeyDef(0x1c, 'Y', 317, 124, 30, 30, 43, 43, False),
    KeyDef(0x18, 'U', 357, 124, 30, 30, 44, 44, False),
    KeyDef(0x0c, 'I', 397, 124, 30, 30, 45, 45, False),
    KeyDef(0x12, 'O', 437, 124, 30, 30, 46, 46, False),
    KeyDef(0x13, 'P', 477, 124, 30, 30, 47, 47, False),
    KeyDef(0x2f, '[', 517, 124, 30, 30, 48, 48, False),
    KeyDef(0x30, ']', 557, 124, 30, 30, 49, 49, False),
    KeyDef(0x31, '\\|', 598, 124, 50, 30, 67, 67, True),
    KeyDef(0x4c, 'del', 671, 124, 30, 30, 119, 119, False),
    KeyDef(0x4d, 'end', 712, 124, 30, 30, 120, 120, False),
    KeyDef(0x39, 'Caps', 56, 163, 62, 30, 55, 55, False),
    KeyDef(0x04, 'A', 128, 163, 30, 30, 56, 56, False),
    KeyDef(0x16, 'S', 168, 163, 30, 30, 57, 57, False),
    KeyDef(0x07, 'D', 208, 163, 30, 30, 58, 58, False),
    KeyDef(0x09, 'F', 248, 163, 30, 30, 59, 59, False),
    KeyDef(0x0a, 'G', 288, 163, 30, 30, 60, 60, False),
    KeyDef(0x0b, 'H', 328, 163, 30, 30, 61, 61, False),
    KeyDef(0x0d, 'J', 368, 163, 30, 30, 62, 62, False),
    KeyDef(0x0e, 'K', 408, 163, 30, 30, 63, 63, False),
    KeyDef(0x0f, 'L', 448, 163, 30, 30, 64, 64, False),
    KeyDef(0x33, ';:', 488, 163, 30, 30, 65, 65, False),
    KeyDef(0x34, '&apos;&quot;', 528, 163, 30, 30, 66, 66, False),
    KeyDef(0x28, 'enter', 568, 163, 81, 30, 85, 85, False),
    KeyDef(0x4b, 'page up', 671, 163, 30, 30, 118, 118, False),
    KeyDef(0x4e, 'page down', 712, 163, 30, 30, 121, 121, False),
    KeyDef(0xe1, 'shift', 56, 203, 83, 30, 73, 73, False),
    KeyDef(0x1d, 'Z', 147, 203, 30, 30, 74, 74, False),
    KeyDef(0x1b, 'X', 187, 203, 30, 30, 75, 75, False),
    KeyDef(0x06, 'C', 227, 203, 30, 30, 76, 76, False),
    KeyDef(0x19, 'V', 267, 203, 30, 30, 77, 77, False),
    KeyDef(0x05, 'B', 307, 203, 30, 30, 78, 78, False),
    KeyDef(0x11, 'N', 347, 203, 30, 30, 79, 79, False),
    KeyDef(0x10, 'M', 387, 203, 30, 30, 80, 80, False),
    KeyDef(0x36, '<', 427, 203, 30, 30, 81, 81, False),
    KeyDef(0x38, '?', 507, 203, 30, 30, 83, 83, False),
    KeyDef(0xe5, 'shift', 548, 203, 100, 30, 84, 84, False),
    KeyDef(0x52, '↑', 671, 212, 30, 30, 101, 101, False),
    KeyDef(0xe0, 'control', 56, 243, 42, 30, 91, 91, False),
    KeyDef(0xe3, 'win', 107, 243, 42, 30, 92, 92, True),
    KeyDef(0xe2, 'alt', 157, 243, 42, 30, 93, 93, False),
    KeyDef(0x2c, 'space', 210, 243, 236, 30, 94, 94, False),
    KeyDef(0xe6, 'alt', 456, 243, 42, 30, 95, 95, False),
    KeyDef(0xaf, 'fn', 507, 243, 42, 30, 96, 96, True),
    KeyDef(0xe4, 'control', 557, 243, 42, 30, 98, 98, False),
    KeyDef(0x50, '←', 632, 252, 30, 30, 99, 99, False),
    KeyDef(0x51, '↓', 671, 252, 30, 30, 100, 100, False),
    KeyDef(0x4f, '→', 712, 252, 30, 30, 102, 102, False),
]

KEY_BY_INDEX: Dict[int, KeyDef] = {k.key_index: k for k in KB884L_KEYS}
KEY_BY_CODE: Dict[int, KeyDef] = {k.code: k for k in KB884L_KEYS}

# Common USB HID Keyboard/Keypad Usage IDs (Usage Page 0x07)
HID_KEYCODES: List[Tuple[str, int]] = [
    ("A", 0x04), ("B", 0x05), ("C", 0x06), ("D", 0x07), ("E", 0x08), ("F", 0x09),
    ("G", 0x0A), ("H", 0x0B), ("I", 0x0C), ("J", 0x0D), ("K", 0x0E), ("L", 0x0F),
    ("M", 0x10), ("N", 0x11), ("O", 0x12), ("P", 0x13), ("Q", 0x14), ("R", 0x15),
    ("S", 0x16), ("T", 0x17), ("U", 0x18), ("V", 0x19), ("W", 0x1A), ("X", 0x1B),
    ("Y", 0x1C), ("Z", 0x1D),
    ("1", 0x1E), ("2", 0x1F), ("3", 0x20), ("4", 0x21), ("5", 0x22),
    ("6", 0x23), ("7", 0x24), ("8", 0x25), ("9", 0x26), ("0", 0x27),
    ("Enter", 0x28), ("Esc", 0x29), ("Backspace", 0x2A), ("Tab", 0x2B), ("Space", 0x2C),
    ("Minus (-)", 0x2D), ("Equal (=)", 0x2E), ("LBracket ([)", 0x2F), ("RBracket (])", 0x30),
    ("Backslash (\\)", 0x31), ("Semicolon (;)", 0x33), ("Quote (')", 0x34), ("Grave (`)", 0x35),
    ("Comma (,)", 0x36), ("Period (.)", 0x37), ("Slash (/)", 0x38), ("Caps Lock", 0x39),
    ("F1", 0x3A), ("F2", 0x3B), ("F3", 0x3C), ("F4", 0x3D), ("F5", 0x3E), ("F6", 0x3F),
    ("F7", 0x40), ("F8", 0x41), ("F9", 0x42), ("F10", 0x43), ("F11", 0x44), ("F12", 0x45),
    ("PrintScreen", 0x46), ("ScrollLock", 0x47), ("Pause", 0x48), ("Insert", 0x49),
    ("Home", 0x4A), ("PageUp", 0x4B), ("Delete", 0x4C), ("End", 0x4D), ("PageDown", 0x4E),
    ("Right", 0x4F), ("Left", 0x50), ("Down", 0x51), ("Up", 0x52),
    ("Left Ctrl", 0xE0), ("Left Shift", 0xE1), ("Left Alt", 0xE2), ("Left Win", 0xE3),
    ("Right Ctrl", 0xE4), ("Right Shift", 0xE5), ("Right Alt", 0xE6), ("Right Win", 0xE7),
]
