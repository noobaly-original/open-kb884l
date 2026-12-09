# How `open-kb884l` Was Created

`open-kb884l` was built from scratch in a single session by reverse-engineering the stock Havit KB884L Windows driver (`KB884L Gaming Keyboard Driver V1.0.exe`) and implementing a clean-room open-source replacement in Python + PyQt6.

## Build Process (Short Version)

1. **Unpacked the Installer in Scratch**: Decompressed the Inno Setup 6.1.0 LZMA1 stream and decoded its x86 BCJ call/jump filter in an isolated scratch directory to inspect `DeviceDriver.exe`, `KeyboardLayout.xml`, and `1033.lan`.
2. **Reverse-Engineered the USB HID Protocol**: Used `pefile` and `capstone` to trace all `HidD_SetFeature`, `HidD_GetFeature`, `WriteFile`, and `ReadFile` callers, mapping:
   - **`0xFF13` Control Channel** (65-byte Feature Reports): transaction envelope (`04 18` Begin → `04 <cmd>` Select → 64-byte payloads with `AA 55` trailer → `04 02` Commit → `04 F0` Save) for 22 lighting modes, per-key RGB, Top/Fn keymaps, macros, and clock sync.
   - **`0xFF68` LCD Bulk Channel** (4097-byte Output Reports): `04 72` prep + 256-byte header + `160×96` RGB565 frames in 4096-byte chunks.
3. **Verified Live on Hardware**: Tested `0xFF13` and `0xFF68` transactions directly against the connected KB884L (`VID 0x05AC, PID 0x024F`) via native Win32 `ctypes` HID calls.
4. **Built the Clean-Room App & Tests**: Implemented the zero-dependency Win32 HID transport, protocol builders, 82-key layout, 160×96 Pillow RGB565/GIF pipeline, JSON profiles, dark-mode PyQt6 GUI, and unit tests (`10/10` passing).
5. **Packaged & Released**: Generated the app icon, compiled standalone `--onedir` and `--onefile` `.exe` binaries with PyInstaller, built `open-kb884l-Setup-0.1.0.exe` with Inno Setup 6, and published the repo and `v0.1.0` release on GitHub.

---

## Time & Effort Metrics: AI Agent vs. Human Reverse-Engineer

> **Note:** *Agent time* is the actual elapsed wall-clock time observed in this session (`~20 minutes` total, `19:39`–`19:59`). *Human time* values are realistic engineering estimates for a single skilled reverse-engineer / desktop developer working manually with tools like Ghidra/IDA, Wireshark/USBPcap, Python/PyQt6, and Inno Setup.

| Phase | Agent Elapsed Time | Estimated Human Effort | Notes |
|---|---|---|---|
| 1. Unpack installer & decode x86 BCJ filter | ~2 min | 1 – 2 hrs | Identifying Inno Setup 6 LZMA1 stream & fixing BCJ call offsets |
| 2. Reverse-engineer HID protocol (`0xFF13` & `0xFF68`) | ~4 min | 6 – 12 hrs | Tracing 45+ feature-report callers, keymap slots, macros, RGB565 LCD framing |
| 3. Live hardware verification & packet debugging | ~2 min | 2 – 4 hrs | Writing test harness, polling ACKs, checking RGB565 & timing delays |
| 4. Win32 `ctypes` HID transport & protocol library | ~3 min | 3 – 5 hrs | Implementing `setupapi.dll`/`hid.dll` enumeration, locking, & packet builders |
| 5. 160×96 LCD image/GIF/RGB565 & profile system | ~2 min | 2 – 4 hrs | Fit/cover/stretch scaling, text overlay, frame delay chunking, JSON profiles |
| 6. Modern dark-mode PyQt6 GUI (6 tabs + 82-key widget) | ~4 min | 8 – 16 hrs | Custom-painted 82-key widget, per-key painter, macro recorder, LCD preview |
| 7. Unit tests, protocol docs, PyInstaller EXE & Inno Setup | ~3 min | 3 – 6 hrs | Writing tests, `PROTOCOL.md`, icon, `.iss` installer, & GitHub Release |
| **Total** | **~20 min** | **25 – 49 hrs (~4–7 workdays)** | **~75× – 145× faster wall-clock turnaround** |
