"""Every declared spelling should shape to the same atom as its aliases."""
from pathlib import Path
from string import ascii_uppercase
import sys
import unittest

from shape import names

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from typst_symbols import _NAMES, _OPERATORS, symbol_index


class SymbolTests(unittest.TestCase):
    def test_pasted_symbols(self):
        for ch, aliases in _NAMES.items():
            if not ch.isascii():
                with self.subTest(symbol=ch):
                    self.assertEqual(names(f"${ch}$"), names(f"${aliases.split()[0]}$"))

    def test_dictionary(self):
        identifiers = [*_OPERATORS, "mod", "dif", "Dif", *(c * 2 for c in ascii_uppercase)]
        words = set(identifiers) | {word for group in _NAMES.values() for word in group.split()}
        self.assertEqual(words, set(symbol_index()))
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
