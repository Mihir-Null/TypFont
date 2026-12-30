"""Every declared spelling should shape to the same atom as its aliases."""
from pathlib import Path
from string import ascii_uppercase
import sys
import unittest

from shape import names

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from typst_symbols import _NAMES, _OPERATORS


class SymbolTests(unittest.TestCase):
    def test_dictionary(self):
        identifiers = [*_OPERATORS, "mod", "dif", "Dif", *(c * 2 for c in ascii_uppercase)]
        for group in [*_NAMES.values(), *identifiers]:
            expected = None
            for word in group.split():
                with self.subTest(word=word):
                    glyphs = names(f"${word}$")
                    self.assertEqual(len(glyphs), 1)
                    self.assertTrue(glyphs[0].startswith("g0_"))
                    if expected is None:
                        expected = glyphs
                    self.assertEqual(glyphs, expected)
