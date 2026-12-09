import tempfile
import unittest
from pathlib import Path

from open_kb884l.settings import (
    AppSettings,
    build_autostart_command,
    load_settings,
    save_settings,
)


class TestSettings(unittest.TestCase):
    def test_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "settings.json"
            s = AppSettings(
                minimize_to_tray=False,
                start_minimized=True,
                auto_apply_perkey=True,
                auto_apply_lighting=False,
                last_applied_kind="perkey",
                last_profile_path="foo.json",
            )
            save_settings(s, p)
            loaded = load_settings(p)
            self.assertEqual(loaded, s)

    def test_autostart_command_frozen(self):
        cmd = build_autostart_command(frozen=True, executable=r"C:\Program Files\open-kb884l\open-kb884l.exe", tray=True)
        self.assertEqual(cmd, r'"C:\Program Files\open-kb884l\open-kb884l.exe" --tray')

    def test_autostart_command_python(self):
        cmd = build_autostart_command(frozen=False, executable=r"C:\Python315\python.exe", tray=True)
        self.assertIn("-m open_kb884l --tray", cmd)


if __name__ == "__main__":
    unittest.main()
