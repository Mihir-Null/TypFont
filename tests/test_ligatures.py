"""Test native Latin ligatures without losing Typst's source and markup."""
from functools import cache
import unittest

from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb


@cache
def font(path):
    return hb.Font(hb.Face(hb.Blob.from_file_path(path)))


def shape(face, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf, features)
    return [(face.glyph_to_string(i.codepoint), i.cluster, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


def outline(face, name):
    pen = RecordingPen()
    face.draw_glyph_with_pen(face.glyph_from_string(name), pen)
    return pen.value


def ligatures(rows):
    return [row for row in rows if "_liga_" in row[0] and row[2] > 0]


class TextLigatures(unittest.TestCase):
    def test_regular_outlines_and_widths(self):
        common = ("ff", "fi", "fl", "ffi", "ffl")
        for stem, original, sequences in (
            ("typfont", "libertinus/LibertinusSerif-Regular.otf",
             (*common, "fh", "fj", "fk", "ft", "ffh", "ffj", "ffk")),
            ("typfont-classic", "lm/lmroman10-regular.otf", common),
        ):
            generated = font(f"dist/{stem}.otf")
            native = font(f"sources/{original}")
            for text in sequences:
                with self.subTest(stem=stem, text=text):
                    actual, = shape(generated, text)
                    expected, = shape(native, text)
                    self.assertTrue(actual[0].startswith("t_liga_"))
                    self.assertEqual(actual[1:], expected[1:])
                    self.assertEqual(outline(generated, actual[0]), outline(native, expected[0]))
                    separate = shape(generated, text, liga=False)
                    self.assertEqual([g[1] for g in separate], list(range(len(text))))

    def test_styles_and_kerning(self):
        generated = font("dist/typfont.otf")
        for source, prefix, weight, scale in (
            ("staff!", "t", "Regular", 1), ("*staff!*", "tbf", "Bold", 1),
            ("_staff!_", "tit", "Italic", 1), ("= staff!", "h0", "Bold", 1.4),
            ("== staff!", "h1", "Bold", 1.2), ("=== staff!", "h2", "Bold", 1),
        ):
            with self.subTest(source=source):
                original = font(f"sources/libertinus/LibertinusSerif-{weight}.otf")
                width = shape(original, "ff")[0][2]
                extra = shape(original, "ff!")[0][2] - width
                self.assertGreater(extra, 0)
                actual, = ligatures(shape(generated, source))
                unkerned, = ligatures(shape(generated, source, kern=False))
                self.assertTrue(actual[0].startswith(prefix + "_liga_"))
                self.assertEqual(actual[2], round(width * scale) + round(extra * scale))
                self.assertEqual(unkerned[2], round(width * scale))

    def test_face_coverage_and_literal_code(self):
        for path in ("typfont-jetbrains-mono", "typfont-inter"):
            face = font(f"dist/{path}.otf")
            text = "Office staff *ffi* _flight_"
            self.assertEqual(shape(face, text), shape(face, text, liga=False))
        face = font("dist/typfont.otf")
        for text in ("`Office affinity`", '$"Office affinity"$', "$f i + f l$", "$floor(a/b)$",
                     "f`i`", "f$i$", "*f* _i_"):
            self.assertEqual(shape(face, text), shape(face, text, liga=False), text)
        mixed = shape(face, "Office $a/b$ floor")
        self.assertEqual([row[1] for row in ligatures(mixed)], [1, 13])
        self.assertTrue(any(row[4] > 0 for row in mixed))
        self.assertTrue(any(row[4] < 0 for row in mixed))

    def test_editable_unfinished_source(self):
        face = font("dist/typfont.otf")
        for text in ("$floor(", "$office$", "$ffi + AV$", "$x^fl$", "$x *file* _fluff_"):
            with self.subTest(text=text):
                visible = [g[0] for g in shape(face, text) if g[2]]
                self.assertEqual(visible, [f"t_{ord(c):04X}" for c in text])
        self.assertEqual(len(ligatures(shape(face, "$office$ office"))), 1)
        self.assertEqual(len(ligatures(shape(face, r"\$5 office"))), 1)


if __name__ == "__main__":
    unittest.main()
