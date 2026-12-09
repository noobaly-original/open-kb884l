import datetime
import unittest

from open_kb884l.hid_transport import MockTransport
from open_kb884l.layout import KB884L_KEYS
from open_kb884l.protocol import (
    KB884LController,
    KeyActionType,
    KeyBinding,
    LightingConfig,
    LightingMode,
    MacroDef,
    MacroStep,
    build_clock_sync_payload,
    build_keymap_payload,
    build_lighting_payload,
    build_macro_payload,
    build_per_key_payload,
)


class TestProtocol(unittest.TestCase):
    def test_layout_has_82_keys(self):
        self.assertEqual(len(KB884L_KEYS), 82)

    def test_lighting_payload(self):
        cfg = LightingConfig(
            mode=LightingMode.STATIC, r=10, g=200, b=255, random_color=False, brightness=4, speed=2, direction=1
        )
        pkt = build_lighting_payload(cfg)
        self.assertEqual(len(pkt), 64)
        self.assertEqual(pkt[0], int(LightingMode.STATIC))
        self.assertEqual((pkt[1], pkt[2], pkt[3]), (10, 200, 255))
        self.assertEqual(pkt[8], 0)
        self.assertEqual(pkt[9], 4)
        self.assertEqual(pkt[10], 2)
        self.assertEqual(pkt[11], 1)
        self.assertEqual(pkt[14:16], b"\xaa\x55")

    def test_per_key_payload(self):
        pkts = build_per_key_payload({1: (255, 0, 128), 2: (0, 255, 0)})
        self.assertEqual(len(pkts), 9)
        self.assertTrue(all(len(p) == 64 for p in pkts))
        self.assertEqual(pkts[0][4:12], bytes([1, 255, 0, 128, 2, 0, 255, 0]))
        self.assertEqual(pkts[-1][62:64], b"\xaa\x55")

    def test_keymap_payload_trailer(self):
        pkts = build_keymap_payload({1: KeyBinding(action=KeyActionType.DISABLE)})
        self.assertEqual(len(pkts), 10)
        self.assertEqual(pkts[0][4:8], bytes([0x05, 0x03, 0x00, 0x00]))
        self.assertEqual(pkts[-1][62:64], b"\xaa\x55")

    def test_macro_payload(self):
        m = MacroDef(name="Test", steps=[MacroStep("key_down", 0x04), MacroStep("delay", 50), MacroStep("key_up", 0x04)])
        sel, pkts = build_macro_payload(0, m)
        self.assertEqual(sel[0:2], b"\x04\x15")
        self.assertEqual(len(pkts), 1)
        self.assertEqual(pkts[0][62:64], b"\xaa\x55")

    def test_clock_sync_payload(self):
        dt = datetime.datetime(2026, 12, 9, 20, 15, 30)
        pkt = build_clock_sync_payload(0, dt)
        self.assertEqual(pkt[:9], bytes([0x00, 0x01, 0x5A, 26, 12, 9, 20, 15, 30]))
        self.assertEqual(pkt[62:64], b"\xaa\x55")

    def test_controller_demo_flow(self):
        t = MockTransport()
        c = KB884LController(t)
        self.assertTrue(c.apply_lighting(LightingConfig()))
        self.assertTrue(c.apply_per_key_rgb({1: (255, 255, 255)}))
        self.assertTrue(c.apply_keymap({1: KeyBinding(action=KeyActionType.DISABLE)}))
        self.assertTrue(c.sync_clock(0))
        self.assertGreater(len(t.sent_features), 10)


if __name__ == "__main__":
    unittest.main()
