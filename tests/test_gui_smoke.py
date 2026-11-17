"""GUIの基本操作をテスト。画面を作れない環境ではスキップする。"""

import importlib.util
from pathlib import Path
import sys
import tkinter as tk
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "golden-ratio.py"
_spec = importlib.util.spec_from_file_location("golden_ratio_gui_smoke", SOURCE)
assert _spec and _spec.loader
_app_module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _app_module
_spec.loader.exec_module(_app_module)


class GoldenRatioGuiSmokeTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"GUI表示環境がありません: {exc}")
        self.root.withdraw()
        self.app = _app_module.GoldenRatioApp(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        if hasattr(self, "root"):
            self.root.destroy()

    def test_startup_is_blank(self):
        self.assertEqual(self.app.input_var.get(), "")
        self.assertTrue(all(a.get() == b.get() == "" for a, b in self.app.results))
        self.assertEqual(self.app.main_header_var.get(), "入力値 : x")

    def test_calculate_and_dynamic_header(self):
        self.app.input_var.set("100")
        self.app.calculate()
        self.assertEqual(self.app.main_header_var.get(), "100 : x")
        self.assertEqual(self.app.other_header_var.get(), "x : 100")
        self.assertEqual(self.app.results[0][0].get(), "161.80")
        self.assertEqual(self.app.results[0][1].get(), "61.80")

    def test_change_input_clears_old_results(self):
        self.app.input_var.set("100")
        self.app.calculate()
        self.app.input_var.set("200")
        self.assertTrue(all(a.get() == b.get() == "" for a, b in self.app.results))

    def test_empty_calculation_shows_error(self):
        self.app.calculate()
        self.assertIn("入力エラー", self.app.status_var.get())
        self.assertTrue(all(a.get() == b.get() == "—" for a, b in self.app.results))

    def test_decimal_change_recalculates(self):
        self.app.input_var.set("100")
        self.app.calculate()
        self.app.digits_var.set("0")
        self.app._on_digits_changed(None)
        self.assertEqual(self.app.results[0][0].get(), "162")

    def test_copy_result_excludes_grouping_commas(self):
        self.app.copy_value("1,234.56")
        self.root.update()
        self.assertEqual(self.root.clipboard_get(), "1234.56")


if __name__ == "__main__":
    unittest.main()
