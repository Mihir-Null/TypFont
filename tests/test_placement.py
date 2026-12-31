"""Inspect the final positioning program without normalizing hidden glyphs."""
import unittest

import uharfbuzz as hb

from shape import font, shape


def raw(text):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(font, b)
    return [(font.glyph_to_string(i.codepoint), i.cluster, p.x_advance)
            for i, p in zip(b.glyph_infos, b.glyph_positions)]


class PlacementTests(unittest.TestCase):
    def test_cluster_and_advance(self):
        for text in ["$a/b$", '$"a b" + x$', "$ sin(x) + cos(y) $", r"$ x &=1 \ y&=2 $"]:
            with self.subTest(text=text):
                glyphs = raw(text)
                self.assertEqual({cluster for _, cluster, _ in glyphs}, {0})
                self.assertTrue(any(g.startswith("piece_g") for g, _, _ in glyphs))
                self.assertGreater(sum(w for _, _, w in glyphs), 0)
                for g, _, width in glyphs:
                    self.assertTrue(g.startswith(("piece_", "pay_")) or g == "pad", g)
                    self.assertGreaterEqual(width, 0, g)
                    self.assertEqual(width > 0, g.startswith("pay_"), g)

    def test_spaces_and_boundaries(self):
        compact = shape('$"ab"$')[1]
        for count in (1, 2, 3):
            self.assertEqual(shape('$"a' + ' ' * count + 'b"$')[1], compact + 330 * count)
        parts = ("A ", "$a/b$", " and ", "$mat(1,2;3,4)$", ".")
        self.assertEqual(shape("".join(parts))[1], sum(shape(s)[1] for s in parts))

    def test_feature_selection(self):
        for text in ("$a/b$", "$mat(1,2;3,4)$", "$root(3,x/y)$"):
            expected = shape(text)[:3]
            self.assertEqual(shape(text, {"curs": False, "mkmk": False})[:3], expected)
            self.assertEqual(shape(text, {"mark": False})[:3], expected)

    def test_overflow_switches_to_cursive(self):
        # Five hexadecimal digits cover just under 1,049 em. Do not wrap
        # the width to the low 20 bits or change the following punctuation.
        text = "$" + "+".join("a" * 750) + "$!"
        glyphs = raw(text)
        self.assertGreater(sum(w for _, _, w in glyphs), 1 << 20)
        self.assertFalse(any(g.startswith("piece_") for g, _, _ in glyphs))
        self.assertEqual(sum(g == "g0_a" for g, _, _ in glyphs), 750)
        self.assertEqual(glyphs[-1][0], "t_0021")

    def test_degree_follows_radical(self):
        def degree(radicand):
            return next(y for g, _, y in shape(f"$root(3,{radicand})$")[0] if g == "g0_ix33")

        self.assertAlmostEqual(degree("x"), 357, delta=25)
        self.assertAlmostEqual(degree("x/y"), 228, delta=25)

    def test_integrals(self):
        for padding, step in [("", 370), (" ", 420)]:
            widths = [shape(f"${padding}integral{name}{padding}$")[1]
                      for name in ("", ".double", ".triple", ".quad")]
            self.assertEqual([b - a for a, b in zip(widths, widths[1:])], [step] * 3)


if __name__ == "__main__":
    unittest.main()
