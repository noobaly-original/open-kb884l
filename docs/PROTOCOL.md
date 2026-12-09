# Havit KB884L USB HID Protocol Specification

This document describes the USB HID protocol used by the **Havit KB884L** (HFD / SONiX-family MCU, `VID 0x05AC`, `PID 0x024F`, 82-key layout + 160×96 RGB565 TFT LCD).

## USB HID Interfaces

The keyboard exposes multiple HID collections; configuration and display uploads use two vendor-defined interfaces:

| Interface | Usage Page | Usage | Input | Output | Feature | Purpose |
|---|---|---|---|---|---|---|
| `MI_03` | `0xFF13` | `0x0001` | 65 B | 65 B | 65 B | Control channel (lighting, keymap, macros, settings, LCD handshake) |
| `MI_02` | `0xFF68` | `0x0061` | 65 B | 4097 B | 0 B | High-speed LCD frame bulk transfer |

---

## 1. Control Channel (`0xFF13`)

All control transactions use **65-byte HID Feature Reports**:
- Byte `0`: Report ID (`0x00`)
- Bytes `1..64`: 64-byte command or data payload

### ACK / Busy Polling

After `HidD_SetFeature`, the host waits (`~15 ms`) and reads back a 65-byte Feature Report via `HidD_GetFeature` (seeded with bytes `0..4` of the command):
- `response[4] == 0x01`: **ACK** (success)
- `response[4] == 0xFF`: **Busy** (sleep and retry `SetFeature`/`GetFeature`)

### Transaction Envelope

Write operations follow a standard 4-step sequence:

1. **Begin**: `[0x04, 0x18, 0x00, ...]`
2. **Select Command**: `[0x04, <cmd>, <sub_id>, 0x00, 0x00, 0x00, 0x00, 0x00, <count_or_flag>, ...]`
3. **Data Payload(s)**: One or more 64-byte payloads (multi-packet payloads end with `0xAA, 0x55` at the last 2 bytes of the payload buffer).
4. **Commit**: `[0x04, 0x02, 0x00, ...]`
5. **Save (optional / persistent commands)**: `[0x04, 0xF0, 0x00, ...]`

### Command Reference

| Command | Select Bytes | Payload & Notes |
|---|---|---|
| Begin | `04 18` | Starts a configuration transaction |
| Commit | `04 02` | Commits buffered configuration |
| Save | `04 F0` | Persists changes to flash |
| Lighting Mode | `04 13 ... 01` | 64-byte payload: `[mode, R, G, B, 0,0,0,0, random, brightness, speed, direction, 0,0, 0xAA, 0x55]` (`mode=0x80` activates Custom Per-Key) |
| Per-Key RGB (Flash) | `04 23 ... 09` | 576 bytes (9 × 64-byte packets, `0xAA 0x55` at end): indexed 4-byte slots `[light_index, R, G, B]` at `light_index * 4` |
| Per-Key RGB (Live) | `04 20 ... 08` (or `03`) | 512 bytes (8 × 64-byte packets): packed `[light_index, R, G, B]` entries |
| Top Layer Keymap | `04 11 ... 09` | 640 bytes (10 × 64-byte packets, `0xAA 0x55` at end): 4-byte slot per `key_index` |
| Fn Layer Keymap | `04 27 ... 09` | 640 bytes (10 × 64-byte packets, `0xAA 0x55` at end): 4-byte slot per `key_index` |
| Macro Upload | `04 19` / `04 15 ... <chunks>` | Chunked 64-byte macro event list ending with `0xAA 0x55` |
| Music Reactive | `04 17 ... 01` | 64-byte payload with visualization mode, RGB, brightness, speed, ending `0xAA 0x55` |
| LCD Clock Sync | `04 28 ... 01` | `[0x00, slot+1, 0x5A, year%2000, month, day, hour, minute, second, ..., 0xAA, 0x55]` |
| LCD Upload Prep | `04 72 <slot> 00 00 00 00 00 <chunks_lo> <chunks_hi>` | Prepares `0xFF68` for `chunks` × 4096-byte transfers |

### Keymap 4-Byte Slot Encoding

Each key at `key_index` occupies 4 bytes `[b0, b1, b2, b3]`:
- **Disable**: `[0x05, 0x03, 0x00, 0x00]`
- **Standard Key / Combo**: `[0x02, mod_mask, hid_keycode, 0x00]`
- **Mouse Button**: `[0x01, 0x01, btn_code, 0x00]` (Left=1, Right=2, Double=3, Middle=4, Back=5, Forward=6)
- **Macro**: `[0x06, macro_slot, repeat_mode, loop_count]`
- **Multi-key**: `[0x07, b1, b2, b3]`

---

## 2. LCD Bulk Data Channel (`0xFF68`)

1. Send `04 18` (Begin) on `0xFF13`.
2. Build the LCD binary blob:
   - **256-byte Header** (initialized to `0xFF`):
     - Byte `0`: `frame_count` (`1..255`)
     - Bytes `1..frame_count`: `max(1, delay_ms // 2)` per frame (2 ms units, so `15..250` = `30..500 ms`)
   - **Pixel Data**: `frame_count` frames × `30,720` bytes (`160 × 96 × 2` bytes per pixel in **RGB565**).
   - Pad total blob to a multiple of `4096` bytes with `0xFF`.
3. Send `04 72 <slot> 00 00 00 00 00 <chunks_lo> <chunks_hi>` on `0xFF13`.
4. For each 4096-byte chunk:
   - Write `4097` bytes (`0x00` + 4096-byte chunk) via `WriteFile` to `0xFF68`.
   - Read `65` bytes via `ReadFile` from `0xFF68` to wait for chunk ACK.
5. Send `04 02` (Commit) on `0xFF13`.
