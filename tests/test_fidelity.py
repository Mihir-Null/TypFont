"""Calibrate the fidelity benchmark independently of the generated fonts."""
import unittest

import uharfbuzz as hb

from fidelity import REFERENCES, ROOT, measured, native_metrics, reference_svg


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
        for text in ("AVATAR", "Typography", "Office affinity", "Café"):
            with self.subTest(text=text):
                svg = reference_svg("typfont", text)
                for actual, expected in zip(measured(font, text), native_metrics(svg), strict=True):
                    self.assertAlmostEqual(actual, expected, places=5)

    def test_inline_fraction_extends_below_typst_line_box(self):
        # The glyphs extend past Typst's page layout box of 0.683 em.
        for stem in REFERENCES:
            with self.subTest(stem=stem):
                width, height = native_metrics(reference_svg(stem, "$a/b$"))
                self.assertAlmostEqual(width, 0.634)
                self.assertAlmostEqual(height, 1.0547)


if __name__ == "__main__":
    unittest.main()
