"""Exercise alignment in the font, with no editor preprocessor."""
import unittest

from shape import names, shape


class AlignmentTests(unittest.TestCase):
    def layout(self, text):
        glyphs, width, end, *_ = shape(text)
        self.assertGreater(width, 0)
        self.assertEqual(end, 0)
        self.assertFalse(any(g.startswith(("t_", "dl_", ".")) for g, _, _ in glyphs), glyphs)
        return glyphs

    def test_align(self):
        for text in [
            r"$ 12 &= 3 \ 4 &= 5 $",
            r"$ a^2 &= 1/2 \ b &= sqrt(x) \ &= 3 $",
            r"$a &= b \ c &= d$",
        ]:
            with self.subTest(text=text):
                points = [(x, y) for g, x, y in self.layout(text) if g == "g0_s3D"]
                self.assertEqual(len(points), text.count("="))
                for (x, y), (xx, yy) in zip(points, points[1:]):
                    self.assertAlmostEqual(x, xx, delta=10)
                    self.assertGreater(y - yy, 900)

    def test_two_alignment_pairs(self):
        glyphs = self.layout(r"$ a &= 12 & b &= 3 \ c &= 4 & d &= 5 $")
        xs = [x for g, x, _ in glyphs if g == "g0_s3D"]
        self.assertEqual(len(xs), 4)
        self.assertLess(xs[0], xs[1])
        # The layout registers measure columns to 1/100 em (10 units).
        for top, bottom in zip(xs[:2], xs[2:]):
            self.assertAlmostEqual(top, bottom, delta=10)

    def test_centered(self):
        text = r"$ 123 \ 4 $"
        one, two, three, four = self.layout(text)
        self.assertAlmostEqual(two[1], four[1], delta=10)
        self.assertGreater(two[2], four[2])
        self.assertEqual(names(text + " $x$"), names(text) + ["t_0020", "g0_x"])
        self.assertEqual(names('$"&"$'), ["g0_rm26"])

    def test_recovery(self):
        for text in (r"$ \ a $", r"$ a \ $", r"$ a \ \ b $", r"$ a \b $",
                     r"$ a/ & b \ c $", r"$ frac(a&b,c) $", r"$sqrt(x \ y)$",
                     r"$ a&b&c&d&e&f&g&h&i $", r"$ a \ unknown $", r"$ & $"):
            with self.subTest(text=text):
                self.assertEqual(names(text), [f"t_{ord(c):04X}" for c in text])
