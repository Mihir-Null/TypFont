"""Calibrate the native reference and guard selected difficult equations."""
from string import ascii_letters
import unittest

import uharfbuzz as hb

from fidelity import (DELIMITERS, DIST, GROUPS, REFERENCES, ROOT, measured, native_baseline,
                      native_box, native_metrics, reference_svg)


class ReferenceTests(unittest.TestCase):
    def test_native_typst_recipes(self):
        def width(source):
            return native_metrics(reference_svg("typfont", source))[0]

        self.assertAlmostEqual(width("Hx"), 1.220)
        for level, factor in enumerate((1.4, 1.2, 1.0), start=1):
            self.assertAlmostEqual(width("=" * level + " Hx"), factor * width("*Hx*"))
        self.assertAlmostEqual(width("`Hx`"), 2 * 0.8 * 1233 / 2048)

    def test_ink_and_advance_against_same_original(self):
        path = ROOT / "sources/libertinus/LibertinusSerif-Regular.otf"
        font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        for text in ("AVATAR", "Typography", "Office affinity", "Café", "final flight", "traffic overflow"):
            with self.subTest(text=text):
                svg = reference_svg("typfont", text)
                for actual, expected in zip(measured(font, text), native_metrics(svg), strict=True):
                    self.assertAlmostEqual(actual, expected, places=5)

    def test_native_ligatures_enabled(self):
        # A reference compiled with ligatures disabled would agree with
        # broken output. Check the actual number of positioned ink glyphs.
        from xml.etree import ElementTree as ET

        page = ET.fromstring(reference_svg("typfont", "Office"))
        self.assertEqual(len(page.findall(".//{*}use")), 4)  # O, ffi, c, e

    def test_inline_fraction_extends_below_typst_line_box(self):
        # The glyphs extend past Typst's page layout box of 0.683 em.
        for stem in REFERENCES:
            with self.subTest(stem=stem):
                width, height = native_metrics(reference_svg(stem, "$a/b$"))
                self.assertAlmostEqual(width, 0.634)
                self.assertAlmostEqual(height, 1.0547)

    def test_native_baseline_and_assemblies(self):
        # One variant, one assembled delimiter, and one fraction with
        # different top and bottom distances from the math axis.
        for text, ascent, descent in [
            ("$vec(a,b,c)$", 1.745, 1.245),
            ("$vec(a,b,c,d,e,f)$", 3.10076, 2.60076),
            ("$round((x/y)/(a/b))$", 1.1628, 0.650),
        ]:
            for stem in REFERENCES:
                with self.subTest(source=text, stem=stem):
                    y = native_baseline(stem, text)
                    _, top, bottom = native_box(reference_svg(stem, text))
                    self.assertAlmostEqual(y - top, ascent)
                    self.assertAlmostEqual(bottom - y, descent)

    def test_corpus(self):
        strings = [s for group in GROUPS.values() for s in group]
        self.assertEqual(len(strings), 80)
        self.assertEqual(len(set(strings)), len(strings))
        self.assertEqual(len(DELIMITERS), 16)


class EquationTests(unittest.TestCase):
    vector_styles = ("$vec({})$", "$ vec({}) $", "$script(vec({}))$")

    @classmethod
    def setUpClass(cls):
        cls.font = hb.Font(hb.Face((DIST / "typfont.otf").read_bytes()))

    def check_equation(self, source, tolerance=0.005):
        expected = native_metrics(reference_svg("typfont", source))
        actual = measured(self.font, source)
        for value, target in zip(actual, expected, strict=True):
            self.assertAlmostEqual(value, target, delta=tolerance)

    def test_indexed_root_with_fraction(self):
        self.check_equation("$root(3,x/y)$")

    def test_vector_row_count(self):
        # Width should be stable as we add rows, even when the return
        # movement is quantized differently from the letter's advance.
        for rows in range(2, 11):
            cells = ",".join("x" * rows)
            for template in self.vector_styles:
                source = template.format(cells)
                with self.subTest(source=source):
                    self.check_equation(source)

    def test_vector_letter_widths(self):
        # The selected optical size and per-letter italic correction can
        # affect the width even when every row has just one variable.
        for letter in ascii_letters:
            for template in self.vector_styles:
                source = template.format(",".join(letter * 6))
                with self.subTest(source=source):
                    self.check_equation(source, tolerance=0.006)


if __name__ == "__main__":
    unittest.main()
