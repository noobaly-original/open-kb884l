# open-kb884l

An open-source, lightweight, modern replacement driver and configurator for the **Havit KB884L** mechanical gaming keyboard (82-key layout + 160×96 TFT LCD screen).

> **Disclaimer**: `open-kb884l` is an independent, clean-room community project and is not affiliated with or endorsed by Guangzhou Havit Technology Co., Ltd. Use at your own risk.

## Features

- **Modern Dark-Mode GUI (PyQt6)** — Responsive, non-blocking interface with a custom-painted interactive 82-key KB884L preview.
- **22 RGB Lighting Modes** — Static, SingleOn, SingleOff, Glittering, Falling, Colourful, Breath, Spectrum, Outward, Scrolling, Rolling, Rotating, Explode, Launch, Ripples, Flowing, Pulsating, Tilt, Shuttle, LED Off, Inwards, and Floweriness, with brightness, speed, direction, sleep timer, and random-color controls.
- **Per-Key RGB Lighting** — Click or drag across keys to paint custom per-key colors with quick presets (WASD, Arrows, Rainbow) and instant hardware sync.
- **Key Remapping (Top & Fn Layers)** — Remap any non-locked key to standard keys, modifier combinations, mouse actions, multimedia keys, macros, or disable keys.
- **Macro Manager** — Record or manually edit macro step sequences (key down/up, mouse buttons, delays) with play-once, loop-count (1–255), or toggle modes.
- **160×96 TFT LCD Customizer** — Import PNG, JPG, or animated GIFs (up to 255 frames), choose fit/fill/stretch scaling, add text overlays, adjust per-frame delays (30–500 ms), sync the keyboard clock, and upload over the high-speed `0xFF68` HID channel with a live progress bar.
- **Profiles & Diagnostics** — Save/load/import/export JSON profiles, toggle Game Mode (Win-key lock) / factory reset, and inspect live HID packets in the built-in Packet Inspector.
- **Zero-Dependency Windows HID** — Uses native Win32 `hid.dll` / `setupapi.dll` via `ctypes` (no external native DLLs required on Windows), with `hidapi` fallback for Linux/macOS and a `--demo` mode for offline testing.

## Installation

### Windows (Installer / Portable EXE)

Download **`open-kb884l-Setup-0.1.0.exe`** (Windows Installer) or **`open-kb884l-0.1.0-portable.exe`** (standalone portable executable) from the [GitHub Releases](https://github.com/noobaly-original/open-kb884l/releases) page.

### Building the EXE & Installer from Source (Windows)

```powershell
pip install -r requirements.txt pyinstaller
# Requires Inno Setup 6 (winget install JRSoftware.InnoSetup)
.\scripts\build.ps1
```

### Windows (From Source)

```bash
git clone https://github.com/noobaly-original/open-kb884l.git
cd open-kb884l
pip install -r requirements.txt
python -m open_kb884l
```

### Offline / Demo Mode

```bash
python -m open_kb884l --demo
```

### Linux / macOS

Install `hidapi` (`pip install hidapi`) and ensure udev permissions allow access to `05ac:024f` on Linux.

## Protocol Documentation

See [docs/PROTOCOL.md](docs/PROTOCOL.md) for the reverse-engineered USB HID protocol specification (`0xFF13` control channel & `0xFF68` LCD bulk channel).

## License

MIT — see [LICENSE](LICENSE).
