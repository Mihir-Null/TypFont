"""Check Typst accents, optional brace annotations and malformed input."""
import unittest

from shape import names, shape


class AccentTests(unittest.TestCase):
    def test_annotation_side_and_size(self):
        for function, sign in (("overbrace", 1), ("underbrace", -1)):
            with self.subTest(function=function):
                glyphs, width, end, *_ = shape(f"${function}(a + b, n)$")
                pos = {g: (x, y) for g, x, y in glyphs}
                self.assertEqual(end, 0)
                self.assertEqual(pos["g0_a"][1], pos["g0_b"][1])
                self.assertGreater(sign * (pos["g1_n"][1] - pos["g0_a"][1]), 0)
                self.assertTrue(0 < pos["g1_n"][0] < width)
                unlabelled = names(f"${function}(a + b)$")
                self.assertIn("g0_a", unlabelled)
                self.assertNotIn("t_0024", unlabelled)

    def test_nested_annotation(self):
        for source in (
            '$underbrace(a + b + c, "three terms")$',
            '$overbrace(frac(a,b) + sqrt(c), n + 1)$',
            '$underbrace(x, overbrace(y,z))$',
            '$overbrace(x_1 + x_2, "sum, total")/2$',
        ):
            with self.subTest(source=source):
                glyphs, width, end, *_ = shape(source)
                self.assertGreater(width, 0)
                self.assertEqual(end, 0)
                self.assertFalse(any(g.startswith(("t_", ".")) for g, _, _ in glyphs))

    def test_named_and_explicit_accents(self):
        for symbol, accent in [
            ("macron", "bar"), ("diaer", "ddot"), ("dot.quad", "ddddot"),
            ("acute.double", "doubleacute"), ("arrow.l", "vecleft"), ("arrow.l.r", "vecboth"),
            ("harpoon", "harpoon"), ("harpoon.lt", "harpoonleft"), ("arrow.r", "vec"),
            ("->", "vec"), ("<-", "vecleft"), ("<->", "vecboth"),
        ]:
            with self.subTest(symbol=symbol):
                short = f"${symbol}(x)$"
                self.assertIn(f"acc_{accent}_0", names(short))
                self.assertEqual(shape(short)[:3], shape(f"$accent(x, {symbol})$")[:3])
        self.assertEqual(shape("$a arrow b$")[:3], shape("$a -> b$")[:3])
        self.assertNotIn("t_0024", names("$a -> b$"))

    def test_compound_base(self):
        for name in ("hat", "tilde"):
            with self.subTest(name=name):
                self.assertIn(f"acc_{name}_0", names(f"${name}(x)$"))
                short = f"${name}(a+b)$"
                self.assertTrue(any(g.startswith(f"acc_wide{name}_") for g in names(short)))
                self.assertEqual(shape(short)[:3], shape(f"$accent(a+b, {name})$")[:3])
        nested = "$accent(frac(a,b), arrow.l)$"
        self.assertIn("acc_vecleft_0", names(nested))
        self.assertEqual(shape(nested)[:3], shape("$arrow.l(frac(a,b))$")[:3])

    def test_recover_source(self):
        for source in (
            "$overbrace(x,)$", "$underbrace(,n)$", "$overbrace(a, b, c)$",
            "$underbrace(a;n)$", "$underbrace(a,b$",
            "$accent(x)$", "$accent(x,)$", "$accent(,hat)$", "$accent(x, pi)$",
            "$accent(x, arrow + y)$", "$accent(x, arrow, dot)$", "$dot.quad(x, y)$",
        ):
            with self.subTest(source=source):
                self.assertEqual(names(source), [f"t_{ord(ch):04X}" for ch in source])


if __name__ == "__main__":
    unittest.main()
