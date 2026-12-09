import unittest
from PIL import Image

from open_kb884l.lcd import (
    CHUNK_SIZE,
    LCD_HEIGHT,
    LCD_WIDTH,
    LcdFrame,
    build_lcd_chunks,
    fit_image_to_lcd,
    image_to_rgb565,
)


class TestLcd(unittest.TestCase):
    def test_fit_modes(self):
        src = Image.new("RGB", (320, 100), (10, 20, 30))
        for mode in ("contain", "cover", "stretch"):
            out = fit_image_to_lcd(src, mode=mode)
            self.assertEqual(out.size, (LCD_WIDTH, LCD_HEIGHT))

    def test_rgb565_size_and_endianness(self):
        img = Image.new("RGB", (LCD_WIDTH, LCD_HEIGHT), (255, 0, 0))
        be = image_to_rgb565(img, big_endian=True)
        le = image_to_rgb565(img, big_endian=False)
        self.assertEqual(len(be), LCD_WIDTH * LCD_HEIGHT * 2)
        self.assertEqual(be[:2], b"\xf8\x00")
        self.assertEqual(le[:2], b"\x00\xf8")

    def test_chunking_header(self):
        img = Image.new("RGB", (LCD_WIDTH, LCD_HEIGHT), (0, 255, 0))
        chunks = build_lcd_chunks([LcdFrame(img, delay_ms=120), LcdFrame(img, delay_ms=200)])
        self.assertTrue(all(len(c) == CHUNK_SIZE for c in chunks))
        # 256 + 2 * 30720 = 61696 -> 16 chunks of 4096
        self.assertEqual(len(chunks), 16)
        self.assertEqual(chunks[0][0], 2)
        self.assertEqual(chunks[0][1], 60)
        self.assertEqual(chunks[0][2], 100)
        self.assertEqual(chunks[0][3], 0xFF)


if __name__ == "__main__":
    unittest.main()
