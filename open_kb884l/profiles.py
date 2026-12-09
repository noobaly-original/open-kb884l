"""JSON profile persistence for open-kb884l."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

from .protocol import KeyActionType, KeyBinding, LightingConfig, LightingMode, MacroDef, MacroStep


def get_profiles_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", str(Path.home()))
    else:
        base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
    path = Path(base) / "open-kb884l" / "profiles"
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class KeyboardProfile:
    name: str = "Default"
    lighting: LightingConfig = field(default_factory=LightingConfig)
    per_key_colors: Dict[int, Tuple[int, int, int]] = field(default_factory=dict)
    top_keymap: Dict[int, KeyBinding] = field(default_factory=dict)
    fn_keymap: Dict[int, KeyBinding] = field(default_factory=dict)
    macros: List[MacroDef] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "lighting": asdict(self.lighting),
            "per_key_colors": {str(k): list(v) for k, v in self.per_key_colors.items()},
            "top_keymap": {str(k): asdict(v) for k, v in self.top_keymap.items()},
            "fn_keymap": {str(k): asdict(v) for k, v in self.fn_keymap.items()},
            "macros": [
                {"name": m.name, "steps": [asdict(s) for s in m.steps]}
                for m in self.macros
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "KeyboardProfile":
        ld = data.get("lighting", {})
        lighting = LightingConfig(
            mode=LightingMode(ld.get("mode", LightingMode.COLOURFUL)),
            r=int(ld.get("r", 0)),
            g=int(ld.get("g", 206)),
            b=int(ld.get("b", 201)),
            random_color=bool(ld.get("random_color", True)),
            brightness=int(ld.get("brightness", 5)),
            speed=int(ld.get("speed", 3)),
            direction=int(ld.get("direction", 0)),
        )
        per_key = {
            int(k): (int(v[0]), int(v[1]), int(v[2]))
            for k, v in data.get("per_key_colors", {}).items()
        }
        top_km = {
            int(k): KeyBinding(
                action=KeyActionType(v.get("action", 0)),
                mod_mask=int(v.get("mod_mask", 0)),
                code=int(v.get("code", 0)),
                extra=int(v.get("extra", 0)),
            )
            for k, v in data.get("top_keymap", {}).items()
        }
        fn_km = {
            int(k): KeyBinding(
                action=KeyActionType(v.get("action", 0)),
                mod_mask=int(v.get("mod_mask", 0)),
                code=int(v.get("code", 0)),
                extra=int(v.get("extra", 0)),
            )
            for k, v in data.get("fn_keymap", {}).items()
        }
        macros = [
            MacroDef(
                name=m.get("name", "Macro"),
                steps=[
                    MacroStep(kind=s["kind"], value=int(s["value"]))
                    for s in m.get("steps", [])
                ],
            )
            for m in data.get("macros", [])
        ]
        return cls(
            name=data.get("name", "Default"),
            lighting=lighting,
            per_key_colors=per_key,
            top_keymap=top_km,
            fn_keymap=fn_km,
            macros=macros,
        )


def save_profile(profile: KeyboardProfile, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(profile.to_dict(), f, indent=2)


def load_profile(path: Path) -> KeyboardProfile:
    with open(path, "r", encoding="utf-8") as f:
        return KeyboardProfile.from_dict(json.load(f))


def list_profiles() -> List[Path]:
    return sorted(get_profiles_dir().glob("*.json"))
