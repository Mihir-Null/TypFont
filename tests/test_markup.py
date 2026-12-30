"""Exercise text markup through the compiled font's shaping tables."""
import unittest

from shape import names


def letters(text, style="t"):
    return [f"{style}_{ord(ch):04X}" for ch in text]


class MarkupTests(unittest.TestCase):
    def test_independent_spans(self):
        self.assertEqual(
            names("(*one*) _two words_ *three*!"),
            letters("(") + letters("one", "tbf") + letters(") ")
            + letters("two words", "tit") + letters(" ")
            + letters("three", "tbf") + letters("!"),
        )

    def test_inline_code_protects_equations_and_markup(self):
        self.assertEqual(
            names("`$x$ *bold* a_b` and `x`"),
            letters("$x$ *bold* a_b", "tt") + letters(" and ") + letters("x", "tt"),
        )

    def test_heading_levels(self):
        for level in range(3):
            with self.subTest(level=level):
                self.assertEqual(names("=" * (level + 1) + " A title"), letters("A title", f"h{level}"))

    def test_formula_inside_emphasis(self):
        self.assertEqual(names("*let $x$ vary*"), letters("let ", "tbf") + names("$x$") + letters(" vary", "tbf"))

    def test_inline_boundaries(self):
        self.assertEqual(names("*let $x$*"), letters("let ", "tbf") + names("$x$"))
        self.assertEqual(names("_$x$ varies_"), names("$x$") + letters(" varies", "tit"))
        self.assertEqual(names(r"\$5 *sale*"), letters(r"\$5 ") + letters("sale", "tbf"))

    def test_literal_text(self):
        for text in ("mid_word_name", "2 * 3 * 4", "a*b*c", "a = b", "a == b",
                     "=== ", "==== Title", "==Title", "_open", "*open", "`open",
                     "$x _a_ + *b*", "= "):
            with self.subTest(text=text):
                self.assertEqual(names(text), letters(text))


if __name__ == "__main__":
    unittest.main()
