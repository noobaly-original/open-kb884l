"""160x96 TFT LCD image/GIF processing and RGB565 chunking for Havit KB884L."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageSequence

LCD_WIDTH = 160
LCD_HEIGHT = 96
MAX_LCD_FRAMES = 255
MIN_DELAY_MS = 30
MAX_DELAY_MS = 500
CHUNK_SIZE = 4096


@dataclass
class LcdFrame:
    image: Image.Image  # 160x96 RGB
    delay_ms: int = 100


def fit_image_to_lcd(
    img: Image.Image,
    mode: str = "contain",
    bg_color: Tuple[int, int, int] = (0, 0, 0),
) -> Image.Image:
    """Resize an image to 160x96 using ``contain``, ``cover``, or ``stretch``."""
    rgb = img.convert("RGB")
    if mode == "stretch":
        return rgb.resize((LCD_WIDTH, LCD_HEIGHT), Image.Resampling.LANCZOS)

    sw, sh = rgb.size
    if sw <= 0 or sh <= 0:
        return Image.new("RGB", (LCD_WIDTH, LCD_HEIGHT), bg_color)

    if mode == "cover":
        scale = max(LCD_WIDTH / sw, LCD_HEIGHT / sh)
        nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
        resized = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - LCD_WIDTH) // 2
        top = (nh - LCD_HEIGHT) // 2
        return resized.crop((left, top, left + LCD_WIDTH, top + LCD_HEIGHT))

    # Default: contain (letterbox)
    scale = min(LCD_WIDTH / sw, LCD_HEIGHT / sh)
    nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    resized = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (LCD_WIDTH, LCD_HEIGHT), bg_color)
    canvas.paste(resized, ((LCD_WIDTH - nw) // 2, (LCD_HEIGHT - nh) // 2))
    return canvas


def add_text_overlay(
    img: Image.Image,
    text: str,
    color: Tuple[int, int, int] = (255, 255, 255),
    y_pos: int = 76,
) -> Image.Image:
    """Render centered text overlay onto a 160x96 frame."""
    if not text.strip():
        return img
    out = img.copy()
    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = max(2, (LCD_WIDTH - tw) // 2)
    draw.rectangle([0, max(0, y_pos - 2), LCD_WIDTH, min(LCD_HEIGHT, y_pos + 14)], fill=(0, 0, 0))
    draw.text((x, y_pos), text, fill=color, font=font)
    return out


def load_lcd_frames(
    path: str,
    fit_mode: str = "contain",
    overlay_text: str = "",
    overlay_color: Tuple[int, int, int] = (255, 255, 255),
) -> List[LcdFrame]:
    """Load a static image or animated GIF into up to 255 160x96 ``LcdFrame`` items."""
    frames: List[LcdFrame] = []
    with Image.open(path) as src:
        for idx, frame in enumerate(ImageSequence.Iterator(src)):
            if idx >= MAX_LCD_FRAMES:
                break
            delay = int(frame.info.get("duration", 100) or 100)
            delay = max(MIN_DELAY_MS, min(MAX_DELAY_MS, delay))
            fitted = fit_image_to_lcd(frame, mode=fit_mode)
            if overlay_text:
                fitted = add_text_overlay(fitted, overlay_text, color=overlay_color)
            frames.append(LcdFrame(image=fitted, delay_ms=delay))
    return frames


def image_to_rgb565(img: Image.Image, big_endian: bool = True) -> bytes:
    """Convert a 160x96 RGB image into 30,720 bytes of RGB565 pixel data."""
    rgb = img.convert("RGB")
    if rgb.size != (LCD_WIDTH, LCD_HEIGHT):
        rgb = rgb.resize((LCD_WIDTH, LCD_HEIGHT), Image.Resampling.LANCZOS)
    fmt = ">H" if big_endian else "<H"
    out = bytearray(LCD_WIDTH * LCD_HEIGHT * 2)
    raw = rgb.tobytes()
    pack_into = struct.pack_into
    for i in range(LCD_WIDTH * LCD_HEIGHT):
        r = raw[i * 3]
        g = raw[i * 3 + 1]
        b = raw[i * 3 + 2]
        val = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        pack_into(fmt, out, i * 2, val)
    return bytes(out)


def build_lcd_chunks(frames: List[LcdFrame], big_endian: bool = True) -> List[bytes]:
    """Encode frames into a 256-byte header + RGB565 pixels, split into 4096-byte chunks."""
    clipped = frames[:MAX_LCD_FRAMES]
    if not clipped:
        raise ValueError("At least one LCD frame is required.")

    header = bytearray(b"\xff" * 256)
    header[0] = len(clipped) & 0xFF
    pixel_parts: List[bytes] = []
    for idx, frame in enumerate(clipped):
        delay_units = max(1, min(250, frame.delay_ms // 2))
        header[1 + idx] = delay_units
        pixel_parts.append(image_to_rgb565(frame.image, big_endian=big_endian))

    blob = bytes(header) + b"".join(pixel_parts)
    rem = len(blob) % CHUNK_SIZE
    if rem:
        blob += b"\xff" * (CHUNK_SIZE - rem)
    return [blob[i : i + CHUNK_SIZE] for i in range(0, len(blob), CHUNK_SIZE)]
