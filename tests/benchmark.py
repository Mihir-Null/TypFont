"""Check compatibility and compare each built family to TypFont v1.0.0."""
import argparse
from functools import cache
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb


CASES = {
    "Prose": "A paragraph without math should stay readable while typing. " * 3,
    "Mixed text": "For $x in RR$, we have $x^2 >= 0$. Try $x = 1/2$.",
    "Short formula": "$x_i^2 + y_i^2$",
    "Quadratic": "$x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)$",
    "Limits": "$ sum_(i=1)^n i = (n (n+1))/2 $",
    "Matrix": "$mat(1/2,0;0,1/2)$",
    "Editing": "$x = (-b plus.minus sqrt(b^2 -",
    "Styles": "*Travel AV* and _italic_ with `code`.",
    "Heading": "= Classic Type",
}


def layout(font, text):
    """Include all visible pieces, independent of the order of the glyph table."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    pen = 0
    ink = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        if not info.codepoint:
            raise ValueError(f"Missing glyph in {text!r}")
        box = font.get_glyph_extents(info.codepoint)
        if box and box.width and box.height:
            name = font.glyph_to_string(info.codepoint)
            ink.append((name, pen + pos.x_offset, pos.y_offset))
        pen += pos.x_advance
    return ink, pen


def expected_layout(name, ink, width):
    """Adjust v1.0.0 positions only for the change in fraction side padding.

    Each side shrank from 0.12 to 0.10 em. In the matrix one fraction sets
    each column's width, so each entire column shifts by a different amount.
    """
    if name == "Matrix":
        def shift(glyph, x):
            right = x > width / 2
            if glyph.startswith("piece_dl_"):
                return 80 if right else 0
            return 60 if right else 20

        return [(g, x - shift(g, x), y) for g, x, y in ink], width - 80
    if name in ("Mixed text", "Quadratic", "Limits"):
        # Each contains one fraction immediately after an equals sign.
        split = next(i + 1 for i, (g, _, _) in enumerate(ink) if g == "piece_g0_s3D")
        # A trailing full stop after the math moves by both padding changes.
        rest = [(g, x - (40 if g == "t_002E" else 20), y) for g, x, y in ink[split:]]
        return ink[:split] + rest, width - 40
    return ink, width


def relative_layout(ink):
    """Allow new prose widths and keep every inline formula internally fixed."""
    result = []
    origin = None
    for glyph, x, y in ink:
        if glyph.startswith("piece_"):
            if origin is None:
                origin = x
            result.append((glyph, x - origin, y))
        else:
            origin = None
            result.append((glyph, None, y))
    return result


@cache
def outline(font, name):
    pen = RecordingPen()
    font.draw_glyph_with_pen(font.glyph_from_string(name), pen)
    return pen.value


def compare_layout(fonts, name, text):
    original = fonts[0]
    expected, total = expected_layout(name, *layout(original, text))
    for font in fonts[1:]:
        family = font.face.get_name(1)
        classic = family == "TypFont Classic"
        ink, width = layout(font, text)
        if classic or (text.startswith("$") and text.endswith("$")):
            matches = (ink, width) == (expected, total)
        else:
            matches = relative_layout(ink) == relative_layout(expected)
        if not matches:
            raise ValueError(f"{family} changed layout in {name}: {text}")
        for glyph, _, _ in ink:
            if not classic and not glyph.startswith("piece_"):
                continue
            if outline(font, glyph) != outline(original, glyph):
                raise ValueError(f"{family} changed the outline of {glyph} in {name}")


def measure(font, text, count):
    start = perf_counter_ns()
    for _ in range(count):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
    return (perf_counter_ns() - start) / (1000 * count)


def timings(fonts, text):
    samples = [[] for _ in fonts]
    for font in fonts:
        measure(font, text, 5)
    # Rotate the starting font and alternate directions to share warm-up
    # effects and CPU drift between candidates and the baseline.
    for i in range(9):
        for step in range(len(fonts)):
            k = (i + (step if i % 2 else -step)) % len(fonts)
            samples[k].append(measure(fonts[k], text, 50))
    return list(map(median, samples))


def report(label, values):
    old = values[0]
    cells = [f"{v:,.2f} ({v / old - 1:+.1%})" for v in values[1:]]
    print(f"| {label} | {old:,.2f} | " + " | ".join(cells) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="v1.0.0 folder containing typfont.otf and typfont.woff2")
    parser.add_argument("candidate", type=Path, nargs="?", default=Path("dist"))
    args = parser.parse_args()
    stems = [args.baseline / "typfont", args.candidate / "typfont-classic",
             args.candidate / "typfont", args.candidate / "typfont-inter",
             args.candidate / "typfont-jetbrains-mono"]
    fonts = [hb.Font(hb.Face(p.with_suffix(".otf").read_bytes())) for p in stems]
    if fonts[0].face.get_name(5) != "Version 1.000":
        parser.error("Expected the published TypFont v1.0.0 OTF as baseline")
    labels = ("Classic", "Libertinus", "Inter", "JetBrains Mono")
    for font, path, label in zip(fonts[1:], stems[1:], labels, strict=True):
        if font.face.get_name(1) != f"TypFont {label}":
            parser.error(f"Expected TypFont {label} in {path}.otf")
    for name, text in CASES.items():
        compare_layout(fonts, name, text)

    print(f"Passed {len(CASES)} v1.0.0 layout and outline checks in each of four families.\n")
    print("HarfBuzz", hb.version_string(), "· median of 9 interleaved batches · 50 shapes per batch")
    print("\nChanges relative to v1.0.0. Negative values mean smaller files or less time.\n")
    print("| Metric | v1.0.0 | " + " | ".join(labels) + " |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for suffix in ("otf", "woff2"):
        sizes = [s.with_suffix("." + suffix).stat().st_size / 1024 for s in stems]
        report(f"{suffix.upper()} (KiB)", sizes)
    results = []
    for name, text in CASES.items():
        times = timings(fonts, text)
        results.append(times)
        report(name + " (µs)", times)
    report("One of each (µs)", [sum(row) for row in zip(*results, strict=True)])


if __name__ == "__main__":
    main()
