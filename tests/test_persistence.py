import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication

from open_kb884l.profiles import KeyboardProfile, save_profile
from open_kb884l.protocol import LightingConfig, LightingMode
from open_kb884l.settings import AppSettings, load_settings, save_settings
from open_kb884l.ui.main_window import MainWindow


class TestPersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls._app = QApplication.instance() or QApplication([])

    def test_perkey_persists_across_relaunch(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            settings_path = tmp_dir / "settings.json"
            state_path = tmp_dir / "state.json"

            saved_settings = AppSettings(
                auto_apply_on_startup=True,
                per_key_brightness=4,
                auto_apply_perkey=True,
                auto_apply_lighting=True,
                last_applied_kind="perkey",
                active_tab=1,
            )
            save_settings(saved_settings, settings_path)

            saved_state = KeyboardProfile(
                name="last_state",
                lighting=LightingConfig(mode=LightingMode.STATIC, r=108, g=92, b=231, random_color=False),
                per_key_colors={1: (255, 159, 43), 2: (0, 206, 201)},
            )
            save_profile(saved_state, state_path)

            with (
                patch("open_kb884l.ui.main_window.load_settings", side_effect=lambda: load_settings(settings_path)),
                patch("open_kb884l.ui.main_window.save_settings", side_effect=lambda s: save_settings(s, settings_path)),
                patch("open_kb884l.ui.main_window.get_state_path", return_value=state_path),
            ):
                win = MainWindow(demo=True)
                # Wait past the 80ms auto-apply timer to ensure no spurious lighting apply fires
                deadline = time.time() + 0.20
                while time.time() < deadline:
                    self._app.processEvents()
                    time.sleep(0.02)

                self.assertEqual(win._settings.last_applied_kind, "perkey")
                self.assertEqual(win.perkey_tab.get_colors()[1], (255, 159, 43))
                self.assertEqual(win.perkey_tab.get_colors()[2], (0, 206, 201))
                self.assertEqual(win.perkey_tab.bright_slider.value(), 4)
                win.quit_application()

            reloaded = load_settings(settings_path)
            self.assertEqual(reloaded.last_applied_kind, "perkey")


if __name__ == "__main__":
    unittest.main()
