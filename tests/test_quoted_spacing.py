"""Spacing between quoted words and adjacent Typst math operands."""
import unittest

from shape import names, shape


class QuotedSpacingTests(unittest.TestCase):
    def test_one_word_space_at_a_quote_boundary(self):
        for source, expected in (
            ('"a" b', '"a "b'),
            ('a "b"', 'a" b"'),
            ('"a"   "b"', '"a b"'),
            ('"a" 12', '"a "12'),
            ('alpha "b"', 'alpha" b"'),
            ('sqrt(a) "b"', 'sqrt(a)" b"'),
            (r'"speed in" upright(m) \/ upright(s)', r'"speed in "upright(m) \/ upright(s)'),
        ):
            with self.subTest(source=source):
                result = shape(f"${source}$")
                self.assertEqual(result[2], 0)
                self.assertNotIn("t_0024", names(f"${source}$"))
                self.assertEqual(result[:3], shape(f"${expected}$")[:3])

    def test_math_spacing_remains_automatic(self):
        for expr in ('"a" = "b"', '"a" subset "b"', '"a" + "b"', '"a" sin(b)'):
            with self.subTest(expr=expr):
                self.assertEqual(shape(f"${expr}$")[:3], shape("$" + expr.replace(" ", "") + "$")[:3])
        self.assertEqual(shape("$a b$")[1], shape("$a$")[1] + shape("$b$")[1])

    def test_invalid_formula_preserves_repeated_spaces(self):
        source = '$"a"   b/$'
        self.assertEqual(names(source), [f"t_{ord(c):04X}" for c in source])


if __name__ == "__main__":
    unittest.main()
