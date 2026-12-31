"""Native Linux check. Run /usr/bin/python3 tests/pango.py after make build."""
import ctypes as ct
from pathlib import Path

import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo


def check(stem, family):
    # Load only in the test process. No desktop font installation is needed.
    fc = ct.CDLL("libfontconfig.so.1")
    fc.FcConfigGetCurrent.restype = ct.c_void_p
    fc.FcConfigAppFontAddFile.argtypes = [ct.c_void_p, ct.c_char_p]
    path = (Path("dist") / f"{stem}.otf").resolve()
    assert fc.FcConfigAppFontAddFile(fc.FcConfigGetCurrent(), bytes(path)), path
    ctx = PangoCairo.FontMap.new().create_context()
    ctx.set_round_glyph_positions(False)
    layout = Pango.Layout.new(ctx)
    layout.set_font_description(Pango.FontDescription.from_string(f"{family} 100px"))

    def measure(text):
        layout.set_text(text, -1)
        assert not layout.get_unknown_glyphs_count(), text
        ink, logical = layout.get_pixel_extents()
        return logical.width, ink.height

    plain = measure("$a/b")
    frac = measure("$a/b$")
    assert 30 < frac[0] < plain[0] * .6, (frac, plain)
    assert frac[1] > 1.15 * measure("ab")[1], frac
    assert frac == measure("$frac(a,b)$")
    assert measure(r"$ x &= 1 \ y &= 2 $")[1] > 180
    assert measure("$mat(1,2;3,4)$")[1] > 150
    # Pango used to reverse negative advances and make a pasted equation
    # much wider than its ink. The width must be additive in running text.
    assert abs(measure("A $a/b$ B")[0] - sum(measure(t)[0] for t in ["A ", "$a/b$", " B"])) <= 2
    print(family, "Pango", Pango.version_string(), "fraction, aligned rows, matrix and inline width passed")


if __name__ == "__main__":
    for name, label in [("typfont", "Libertinus"), ("typfont-classic", "Classic"),
                        ("typfont-inter", "Inter"), ("typfont-jetbrains-mono", "JetBrains Mono")]:
        check(name, f"TypFont {label}")
