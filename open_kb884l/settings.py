"""Application settings and Windows logon autostart management."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "open-kb884l"


def get_config_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", str(Path.home()))
    else:
        base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
    path = Path(base) / "open-kb884l"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_settings_path() -> Path:
    return get_config_dir() / "settings.json"


def get_state_path() -> Path:
    return get_config_dir() / "state.json"


@dataclass
class AppSettings:
    minimize_to_tray: bool = True
    start_minimized: bool = True
    auto_apply_on_startup: bool = False
    per_key_brightness: int = 5
    auto_apply_perkey: bool = True
    auto_apply_lighting: bool = True
    last_applied_kind: str = "lighting"
    active_tab: int = 0
    window_width: int = 1160
    window_height: int = 760
    last_profile_path: str = ""


def load_settings(path: Path | None = None) -> AppSettings:
    target = path or get_settings_path()
    if not target.exists():
        return AppSettings()
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
        return AppSettings(
            minimize_to_tray=bool(data.get("minimize_to_tray", True)),
            start_minimized=bool(data.get("start_minimized", True)),
            auto_apply_on_startup=bool(data.get("auto_apply_on_startup", False)),
            per_key_brightness=max(1, min(5, int(data.get("per_key_brightness", 5)))),
            auto_apply_perkey=bool(data.get("auto_apply_perkey", True)),
            auto_apply_lighting=bool(data.get("auto_apply_lighting", True)),
            last_applied_kind=str(data.get("last_applied_kind", "lighting")),
            active_tab=max(0, int(data.get("active_tab", 0))),
            window_width=max(800, int(data.get("window_width", 1160))),
            window_height=max(560, int(data.get("window_height", 760))),
            last_profile_path=str(data.get("last_profile_path", "")),
        )
    except Exception:
        return AppSettings()


def save_settings(settings: AppSettings, path: Path | None = None) -> None:
    target = path or get_settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(asdict(settings), f, indent=2)


def build_autostart_command(
    frozen: bool | None = None,
    executable: str | None = None,
    tray: bool = True,
) -> str:
    """Build the Windows Run command for launching open-kb884l at logon."""
    is_frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    exe = executable or sys.executable
    flag = " --tray" if tray else ""
    if is_frozen:
        return f'"{exe}"{flag}'
    exe_path = Path(exe)
    pythonw = exe_path.with_name("pythonw.exe")
    runner = str(pythonw) if pythonw.exists() else str(exe_path)
    return f'"{runner}" -m open_kb884l{flag}'


def is_autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, RUN_VALUE_NAME)
            return bool(val)
    except OSError:
        return False


def set_autostart_enabled(enabled: bool, tray: bool = True) -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(
                    key, RUN_VALUE_NAME, 0, winreg.REG_SZ, build_autostart_command(tray=tray)
                )
            else:
                try:
                    winreg.DeleteValue(key, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
