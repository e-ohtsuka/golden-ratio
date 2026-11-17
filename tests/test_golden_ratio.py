"""golden-ratio.py をファイルパスから読み込み、計算ロジックを検証。"""
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest
import sys

SOURCE = Path(__file__).resolve().parents[1] / "golden-ratio.py"
spec = importlib.util.spec_from_file_location("golden_ratio_app", SOURCE)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class CalculationTests(unittest.TestCase):
    def test_original_ratio_constants(self):
        self.assertEqual([r.value for r in module.RATIOS],
                         [1.618, 1.414, 2.414, 3.302, 1.732, 2.618])

    def test_golden_ratio_both_sides(self):
        divided, multiplied = module.calculate_pair(100, 1.618)
        self.assertAlmostEqual(divided, 61.80469715698393)
        self.assertAlmostEqual(multiplied, 161.8)

    def test_all_ratios(self):
        for ratio in module.RATIOS:
            divided, multiplied = module.calculate_pair(125.5, ratio.value)
            self.assertAlmostEqual(divided * ratio.value, 125.5)
            self.assertAlmostEqual(multiplied / ratio.value, 125.5)

    def test_valid_inputs(self):
        self.assertEqual(module.parse_input(" 100 "), 100)
        self.assertEqual(module.parse_input("1,234.5"), 1234.5)
        self.assertEqual(module.parse_input("0"), 0)

    def test_invalid_inputs(self):
        for s in ("", "abc", "100mm", "nan", "inf", "-1"):
            with self.subTest(s=s), self.assertRaises(ValueError):
                module.parse_input(s)

    def test_invalid_ratio(self):
        for r in (0, -1, math.inf, math.nan):
            with self.subTest(r=r), self.assertRaises(ValueError):
                module.calculate_pair(100, r)

    def test_display_order_and_format(self):
        self.assertEqual(module.format_result(161.8, 2), "161.80")
        self.assertEqual(module.format_result(61.8046971, 2), "61.80")
        self.assertEqual(module.format_result(1234567, 0), "1,234,567")

    def test_long_number_fits(self):
        s = module.format_result(12345678901234567890.0, 4)
        self.assertLessEqual(len(s), 12)

    def test_dynamic_headings(self):
        self.assertEqual(module.heading_for("100"), ("100 : x", "x : 100"))
        self.assertEqual(module.heading_for("123456789"),
                         ("入力値 : x", "x : 入力値"))

    def test_initial_input_value_is_empty(self):
        import ast
        source = SOURCE.read_text(encoding="utf-8")
        tree = ast.parse(source)
        init = next(node for node in tree.body
                    if isinstance(node, ast.ClassDef) and node.name == "GoldenRatioApp")
        source_segment = ast.get_source_segment(source, init)
        self.assertIn('self.input_var = tk.StringVar(value="")', source_segment)
        self.assertNotIn('self.calculate()\n        root.after_idle', source_segment)

    def test_blank_headings(self):
        self.assertEqual(module.heading_for(""),
                         ("入力値 : x", "x : 入力値"))

    def test_colors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "design_theme.json"
            p.write_text('{"colors":{"background":"#113355","text":"bad"}}',
                         encoding="utf-8")
            colors = module.read_colors(p)
        self.assertEqual(colors["background"], "#113355")
        self.assertEqual(colors["text"], "#F2F2F2")


if __name__ == "__main__":
    unittest.main()
