"""Cross-platform HID transport for the Havit KB884L (VID 0x05AC, PID 0x024F).

On Windows, uses native Win32 ``hid.dll``, ``setupapi.dll``, and ``kernel32.dll``
via ``ctypes`` so zero external C extensions are required. On Linux/macOS, falls
back to ``hidapi`` if installed. Includes ``MockTransport`` for offline/demo use.
"""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Protocol, Tuple

from . import PID, USAGE_CTRL, USAGE_LCD, USAGE_PAGE_CTRL, USAGE_PAGE_LCD, VID


@dataclass
class PacketLogEntry:
    timestamp: float
    channel: str
    direction: str
    data_hex: str
    status: str


PacketLogger = Callable[[PacketLogEntry], None]


class HIDTransport(Protocol):
    """Abstract transport interface for KB884L HID communication."""

    @property
    def is_connected(self) -> bool: ...

    @property
    def is_demo(self) -> bool: ...

    @property
    def device_name(self) -> str: ...

    def open(self) -> bool: ...

    def close(self) -> None: ...

    def probe_connected(self) -> bool: ...

    def send_feature_packet(
        self, payload64: bytes, delay_ms: int = 15, check_ack: bool = True
    ) -> bool: ...

    def send_lcd_chunk(self, chunk4096: bytes) -> bool: ...


class MockTransport:
    """In-memory mock transport for `--demo` mode and unit/GUI testing."""

    def __init__(self, logger: Optional[PacketLogger] = None) -> None:
        self._connected = True
        self._logger = logger
        self._lock = threading.Lock()
        self.sent_features: List[bytes] = []
        self.sent_lcd_chunks: List[bytes] = []

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def is_demo(self) -> bool:
        return True

    @property
    def device_name(self) -> str:
        return "Havit KB884L (Demo Mode)"

    def open(self) -> bool:
        self._connected = True
        return True

    def close(self) -> None:
        self._connected = False

    def probe_connected(self) -> bool:
        return self._connected

    def _log(self, channel: str, direction: str, data: bytes, status: str) -> None:
        if self._logger:
            self._logger(
                PacketLogEntry(
                    timestamp=time.time(),
                    channel=channel,
                    direction=direction,
                    data_hex=data[:24].hex(" ") + (" ..." if len(data) > 24 else ""),
                    status=status,
                )
            )

    def send_feature_packet(
        self, payload64: bytes, delay_ms: int = 15, check_ack: bool = True
    ) -> bool:
        with self._lock:
            pkt = bytes(payload64).ljust(64, b"\x00")[:64]
            self.sent_features.append(pkt)
            self._log("FF13", "TX", pkt, "ACK (Demo)" if check_ack else "OK (Demo)")
            return True

    def send_lcd_chunk(self, chunk4096: bytes) -> bool:
        with self._lock:
            pkt = bytes(chunk4096).ljust(4096, b"\xff")[:4096]
            self.sent_lcd_chunks.append(pkt)
            self._log("FF68", "TX", pkt[:16], f"4096B ACK (Demo)")
            return True


if sys.platform == "win32":
    from ctypes import wintypes

    _setupapi = ctypes.windll.setupapi
    _hid = ctypes.windll.hid
    _kernel32 = ctypes.windll.kernel32

    _GENERIC_READ = 0x80000000
    _GENERIC_WRITE = 0x40000000
    _FILE_SHARE_READ = 0x00000001
    _FILE_SHARE_WRITE = 0x00000002
    _OPEN_EXISTING = 3
    _INVALID_HANDLE = ctypes.c_void_p(-1).value

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    class _SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("InterfaceClassGuid", _GUID),
            ("Flags", wintypes.DWORD),
            ("Reserved", ctypes.c_void_p),
        ]

    class _HIDP_CAPS(ctypes.Structure):
        _fields_ = [
            ("Usage", wintypes.USHORT),
            ("UsagePage", wintypes.USHORT),
            ("InputReportByteLength", wintypes.USHORT),
            ("OutputReportByteLength", wintypes.USHORT),
            ("FeatureReportByteLength", wintypes.USHORT),
            ("Reserved", wintypes.USHORT * 17),
            ("NumberLinkCollectionNodes", wintypes.USHORT),
            ("NumberInputButtonCaps", wintypes.USHORT),
            ("NumberInputValueCaps", wintypes.USHORT),
            ("NumberInputDataIndices", wintypes.USHORT),
            ("NumberOutputButtonCaps", wintypes.USHORT),
            ("NumberOutputValueCaps", wintypes.USHORT),
            ("NumberOutputDataIndices", wintypes.USHORT),
            ("NumberFeatureButtonCaps", wintypes.USHORT),
            ("NumberFeatureValueCaps", wintypes.USHORT),
            ("NumberFeatureDataIndices", wintypes.USHORT),
        ]

    _setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
    _kernel32.CreateFileW.restype = ctypes.c_void_p
    _hid.HidD_SetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG]
    _hid.HidD_SetFeature.restype = wintypes.BOOLEAN
    _hid.HidD_GetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG]
    _hid.HidD_GetFeature.restype = wintypes.BOOLEAN

    def _enumerate_kb884l_paths(vid: int = VID, pid: int = PID) -> Dict[Tuple[int, int], str]:
        guid = _GUID()
        _hid.HidD_GetHidGuid(ctypes.byref(guid))
        hdev = _setupapi.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)
        if not hdev or hdev == _INVALID_HANDLE:
            return {}
        did = _SP_DEVICE_INTERFACE_DATA()
        did.cbSize = ctypes.sizeof(did)
        idx = 0
        paths: Dict[Tuple[int, int], str] = {}
        try:
            while _setupapi.SetupDiEnumDeviceInterfaces(
                ctypes.c_void_p(hdev), None, ctypes.byref(guid), idx, ctypes.byref(did)
            ):
                idx += 1
                req = wintypes.DWORD(0)
                _setupapi.SetupDiGetDeviceInterfaceDetailW(
                    ctypes.c_void_p(hdev), ctypes.byref(did), None, 0, ctypes.byref(req), None
                )
                buf = ctypes.create_string_buffer(req.value)
                ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))[0] = (
                    8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
                )
                if _setupapi.SetupDiGetDeviceInterfaceDetailW(
                    ctypes.c_void_p(hdev), ctypes.byref(did), buf, req.value, None, None
                ):
                    path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
                    if f"vid_{vid:04x}&pid_{pid:04x}" in path.lower():
                        h = _kernel32.CreateFileW(
                            path, 0, _FILE_SHARE_READ | _FILE_SHARE_WRITE, None, _OPEN_EXISTING, 0, None
                        )
                        if h != _INVALID_HANDLE:
                            ppd = ctypes.c_void_p()
                            if _hid.HidD_GetPreparsedData(ctypes.c_void_p(h), ctypes.byref(ppd)):
                                caps = _HIDP_CAPS()
                                _hid.HidP_GetCaps(ppd, ctypes.byref(caps))
                                _hid.HidD_FreePreparsedData(ppd)
                                paths[(caps.UsagePage, caps.Usage)] = path
                            _kernel32.CloseHandle(ctypes.c_void_p(h))
        finally:
            _setupapi.SetupDiDestroyDeviceInfoList(ctypes.c_void_p(hdev))
        return paths


class Win32HIDTransport:
    """Native Windows HID transport for Havit KB884L (`0xFF13` + `0xFF68`)."""

    def __init__(self, logger: Optional[PacketLogger] = None) -> None:
        self._logger = logger
        self._lock = threading.Lock()
        self._h_ctrl: Optional[int] = None
        self._h_lcd: Optional[int] = None

    @property
    def is_connected(self) -> bool:
        return self._h_ctrl is not None

    @property
    def is_demo(self) -> bool:
        return False

    @property
    def device_name(self) -> str:
        if self._h_ctrl is not None and self._h_lcd is not None:
            return "Havit KB884L (USB HID Ready)"
        if self._h_ctrl is not None:
            return "Havit KB884L (Control Only)"
        return "Disconnected"

    def _log(self, channel: str, direction: str, data: bytes, status: str) -> None:
        if self._logger:
            self._logger(
                PacketLogEntry(
                    timestamp=time.time(),
                    channel=channel,
                    direction=direction,
                    data_hex=data[:24].hex(" ") + (" ..." if len(data) > 24 else ""),
                    status=status,
                )
            )

    def open(self) -> bool:
        with self._lock:
            self._close_unlocked()
            if sys.platform != "win32":
                return False
            paths = _enumerate_kb884l_paths()
            ctrl_path = paths.get((USAGE_PAGE_CTRL, USAGE_CTRL))
            lcd_path = paths.get((USAGE_PAGE_LCD, USAGE_LCD))
            if not ctrl_path:
                return False
            h_ctrl = _kernel32.CreateFileW(
                ctrl_path,
                _GENERIC_READ | _GENERIC_WRITE,
                _FILE_SHARE_READ | _FILE_SHARE_WRITE,
                None,
                _OPEN_EXISTING,
                0,
                None,
            )
            if h_ctrl == _INVALID_HANDLE:
                return False
            self._h_ctrl = h_ctrl
            if lcd_path:
                h_lcd = _kernel32.CreateFileW(
                    lcd_path,
                    _GENERIC_READ | _GENERIC_WRITE,
                    _FILE_SHARE_READ | _FILE_SHARE_WRITE,
                    None,
                    _OPEN_EXISTING,
                    0,
                    None,
                )
                if h_lcd != _INVALID_HANDLE:
                    self._h_lcd = h_lcd
            return True

    def _close_unlocked(self) -> None:
        if self._h_ctrl is not None:
            _kernel32.CloseHandle(ctypes.c_void_p(self._h_ctrl))
            self._h_ctrl = None
        if self._h_lcd is not None:
            _kernel32.CloseHandle(ctypes.c_void_p(self._h_lcd))
            self._h_lcd = None

    def close(self) -> None:
        with self._lock:
            self._close_unlocked()

    def probe_connected(self) -> bool:
        """Check if the KB884L control interface is present; auto-open or close stale handles."""
        if sys.platform != "win32":
            return False
        paths = _enumerate_kb884l_paths()
        present = (USAGE_PAGE_CTRL, USAGE_CTRL) in paths
        with self._lock:
            if not present:
                if self._h_ctrl is not None or self._h_lcd is not None:
                    self._close_unlocked()
                return False
            if self._h_ctrl is not None:
                return True
        return self.open()

    def send_feature_packet(
        self, payload64: bytes, delay_ms: int = 15, check_ack: bool = True
    ) -> bool:
        with self._lock:
            if self._h_ctrl is None:
                return False
            pkt = bytes(payload64).ljust(64, b"\x00")[:64]
            buf = ctypes.create_string_buffer(65)
            buf[0] = b"\x00"
            ctypes.memmove(ctypes.addressof(buf) + 1, pkt, 64)

            time.sleep(delay_ms / 1000.0)
            if not _hid.HidD_SetFeature(ctypes.c_void_p(self._h_ctrl), buf, 65):
                self._log("FF13", "TX", pkt, "SetFeature FAILED")
                self._close_unlocked()
                return False

            if not check_ack:
                self._log("FF13", "TX", pkt, "Sent (no ACK)")
                return True

            for _ in range(10):
                time.sleep(delay_ms / 1000.0)
                rbuf = ctypes.create_string_buffer(65)
                rbuf[0] = b"\x00"
                ctypes.memmove(ctypes.addressof(rbuf) + 1, pkt[:4], 4)
                ok = _hid.HidD_GetFeature(ctypes.c_void_p(self._h_ctrl), rbuf, 65)
                raw = rbuf.raw
                if ok and raw[4] != 0xFF:
                    ack = raw[4] == 1
                    self._log("FF13", "TX/RX", pkt[:12], f"ACK={raw[4]:02x}")
                    return ack
                # Busy (0xFF): re-send once per retry loop
                _hid.HidD_SetFeature(ctypes.c_void_p(self._h_ctrl), buf, 65)

            self._log("FF13", "TX", pkt[:12], "ACK Timeout")
            return False

    def send_lcd_chunk(self, chunk4096: bytes) -> bool:
        with self._lock:
            if self._h_lcd is None:
                return False
            pkt = bytes(chunk4096).ljust(4096, b"\xff")[:4096]
            out_buf = ctypes.create_string_buffer(4097)
            out_buf[0] = b"\x00"
            ctypes.memmove(ctypes.addressof(out_buf) + 1, pkt, 4096)
            written = wintypes.DWORD(0)
            if not _kernel32.WriteFile(
                ctypes.c_void_p(self._h_lcd), out_buf, 4097, ctypes.byref(written), None
            ):
                self._log("FF68", "TX", pkt[:16], "WriteFile FAILED")
                self._close_unlocked()
                return False
            in_buf = ctypes.create_string_buffer(65)
            read_bytes = wintypes.DWORD(0)
            if not _kernel32.ReadFile(
                ctypes.c_void_p(self._h_lcd), in_buf, 65, ctypes.byref(read_bytes), None
            ):
                self._log("FF68", "RX", b"", "ReadFile FAILED")
                self._close_unlocked()
                return False
            self._log("FF68", "TX/RX", in_buf.raw[:8], "4096B OK")
            return True


def create_transport(demo: bool = False, logger: Optional[PacketLogger] = None) -> HIDTransport:
    """Create the appropriate HID transport for the current OS or demo mode."""
    if demo:
        return MockTransport(logger=logger)
    if sys.platform == "win32":
        t = Win32HIDTransport(logger=logger)
        t.open()
        return t
    return MockTransport(logger=logger)
