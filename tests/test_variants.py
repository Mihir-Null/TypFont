"""Exercise real installed families and both paths through the local CLI."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fontTools.ttLib import TTFont
import uharfbuzz as hb

sys.path.insert(0, str(Path("src").resolve()))
from variants import Face, Style, TEMPLATE, _styles, custom, engine_program


LIB = Path("sources/libertinus")
REGULAR = LIB / "LibertinusSerif-Regular.otf"
LICENSE = LIB / "OFL.txt"
FAMILIES = {
    # family name, prose/bold/italic/code/H1/H2/H3 advances for the letter A
    "typfont": ("Libertinus", [695, 740, 667, 482, 1036, 888, 740]),
    "typfont-classic": ("Classic", [750, 869, 743, 525, 1503, 1251, 1043]),
    "typfont-inter": ("Inter", [607, 657, 607, 482, 920, 788, 657]),
    "typfont-jetbrains-mono": ("JetBrains Mono", [528, 528, 528, 528, 739, 634, 528]),
}


def digest(font, tag):
    return sha256(font.reader[tag]).hexdigest()


def run(font, text, kern=True):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": kern})
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def shape_font(path):
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))


class Builtins(unittest.TestCase):
    def test_otf_and_web(self):
        with TTFont(TEMPLATE) as template:
            for stem, (variant, advances) in FAMILIES.items():
                with self.subTest(stem=stem), TTFont(f"dist/{stem}.otf") as otf, TTFont(f"dist/{stem}.woff2") as web:
                    for tag in ("name", "hmtx", "CFF ", "GPOS", "GSUB", "GDEF", "cmap"):
                        self.assertEqual(digest(otf, tag), digest(web, tag), tag)
                    for tag in ("GDEF", "cmap"):
                        self.assertEqual(digest(otf, tag), digest(template, tag), tag)
                    # Only the final text liga subtable varies across families.
                    self.assertEqual(sha256(engine_program(otf.reader["GSUB"])).digest(),
                                     sha256(engine_program(template.reader["GSUB"])).digest())
                    family = "TypFont " + variant
                    name = otf["name"].getDebugName
                    self.assertEqual(name(1), family)
                    self.assertEqual(name(6), family.replace(" ", "") + "-Regular")
                    self.assertIn("TexFont", name(10))
                    self.assertIn("GUST" if variant == "Classic" else "Open Font License", name(13))
                    if variant in ("Libertinus", "Inter"):
                        self.assertIn("Bitstream", name(13))
                    self.assertEqual(otf["CFF "].cff.topDictIndex[0].FamilyName, family)
                    self.assertEqual(otf["head"].fontRevision, round(2.1 * 65536) / 65536)
                    self.assertEqual([otf["hmtx"][s + "_0041"][0] for s in
                                      ("t", "tbf", "tit", "tt", "h0", "h1", "h2")], advances)

    def test_math_layout_and_kerning(self):
        base = shape_font(TEMPLATE)
        for stem in FAMILIES:
            font = shape_font(f"dist/{stem}.otf")
            with self.subTest(stem=stem):
                for text in ("$x_i^2 + sqrt(a/b)$", "$mat(1,2;3,4)$", "$alpha in RR$"):
                    self.assertEqual(run(font, text), run(base, text), text)
                self.assertEqual([g[0] for g in run(font, "$a/$") if g[1]],
                                 [font.get_nominal_glyph(ord(c)) for c in "$a/$"])
                self.assertEqual(run(font, "`AV`"), run(font, "`AV`", False))
                if stem.endswith("mono"):
                    self.assertEqual({p[1] for p in run(font, "Wa iAV.i")}, {528})
                else:
                    self.assertNotEqual(run(font, "AV"), run(font, "AV", False))
                if stem in ("typfont", "typfont-inter"):
                    self.assertNotEqual(run(font, "*AV*"), run(font, "*AV*", False))


class LocalGenerator(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def cli(self, *args, success=True):
        command = [sys.executable, "tools/custom.py", "--out", self.out, *args]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout if success else result.stderr

    def test_toml_cli(self):
        args = ("--config", "examples/custom.toml")
        self.assertIn("auto scale", self.cli(*args, "--inspect"))
        self.assertIn("--confirm-rights", self.cli(*args, success=False))
        self.assertFalse(list(self.out.iterdir()))
        self.cli(*args, "--confirm-rights", "--code-scale", "0.9")
        self.assertIn("already exists", self.cli(*args, "--confirm-rights", success=False))
        notice = (self.out / "NOTICE.txt").read_text()
        for word in ("TypFont Notebook", "Libertinus", "Inter Bold", "JetBrains Mono",
                     "TexFont", "GUST Font License", "LaTeX Project Public License"):
            self.assertIn(word, notice)
        self.assertNotIn(str(self.out), notice)
        path = self.out / "typfont-custom.otf"
        with TTFont(path) as otf, TTFont(path.with_suffix(".woff2")) as web:
            self.assertEqual(otf["name"].getDebugName(1), "TypFont Notebook")
            for tag in ("GSUB", "GDEF", "GPOS", "hmtx", "CFF ", "name"):
                self.assertEqual(digest(otf, tag), digest(web, tag))
            self.assertEqual(otf["hmtx"]["tt_0041"][0], 540)
            self.assertEqual(otf["hmtx"]["h0_0041"][0], 971)
        generated = shape_font(path)
        self.assertEqual(run(generated, "$root(3,a/b)$"), run(shape_font(TEMPLATE), "$root(3,a/b)$"))
        # The selected Libertinus prose has ffi. Inter headings and literal
        # JetBrains Mono code retain the three individual characters.
        for text, count in (("ffi", 1), ("*ffi*", 1), ("_ffi_", 1), ("= ffi", 3), ("`ffi`", 3)):
            self.assertEqual(sum(g[1] > 0 for g in run(generated, text)), count, text)

    def test_scale_and_synthesized_styles(self):
        regular = Face(REGULAR)
        self.assertAlmostEqual(regular.scale(), 1.0278)
        styles = _styles({"regular": regular, "code": regular}, 1, .75, (1.5, 1.25, 1))
        self.assertEqual(styles["t"], Style(regular, 1))
        self.assertEqual(styles["tit"].slant, .2)
        self.assertEqual(styles["h0"].weight, 45)
        self.assertEqual(styles["tbf"].weight, 30)
        self.assertEqual(styles["tt"].factor, .75)

    def test_license_and_setting_checks(self):
        def rejected(message, **options):
            args = dict(files={"regular": REGULAR}, licenses=[LICENSE], folder=self.out, confirm_rights=True)
            with self.assertRaisesRegex(ValueError, message):
                custom(**(args | options))

        rejected("Confirm permission", confirm_rights=False)
        rejected("license", licenses=[])
        rejected("regular", files={})
        for name in ("TypFont", "TypFont Classic", "Libertinus Serif", "Linux Libertine", "Test Arev"):
            rejected("distinct", family=name)
        for bad in (True, -.5, float("nan"), 4):
            rejected("scale", text_scale=bad)
        rejected("three", headings=[1.2])
        empty = self.out / "blank.txt"
        empty.write_text(" \n")
        rejected("non-empty", licenses=[empty])
        rejected("desktop", files={"regular": LICENSE})
        self.assertFalse((self.out / "typfont-custom.otf").exists())

    def test_embedding_flags_and_coverage(self):
        path = self.out / "regular.otf"
        with TTFont(REGULAR) as font:
            for flags in (2, 4, 0x108, 0x200):
                font["OS/2"].fsType = flags
                font.save(path)
                with self.assertRaisesRegex(ValueError, "fsType"):
                    Face(path)
            font["OS/2"].fsType = 8
            for table in font["cmap"].tables:
                table.cmap.pop(ord("$"), None)
            font.save(path)
            with self.assertRaisesRegex(ValueError, "missing printable ASCII"):
                Face(path)


if __name__ == "__main__":
    unittest.main()
