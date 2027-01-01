"""Check layout compatibility and compare shaping speed against TypFont v2.0.0."""
import argparse
from functools import cache
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb

from fidelity import REFERENCES, ROOT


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
    "Ligatures": "Office affinity and final flight",
    "Literal code": "`Office file`",
}


def layout(font, text, *, liga=True):
    """Return every visible glyph and position independent of glyph ID changes."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"liga": liga})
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


@cache
def outline(font, name):
    pen = RecordingPen()
    font.draw_glyph_with_pen(font.glyph_from_string(name), pen)
    return pen.value


@cache
def newcm():
    path = ROOT / "sources/newcm/NewCMMath-Regular.otf"
    return hb.Font(hb.Face(path.read_bytes()))


def native_parenthesis(font, glyph, side, variant=""):
    # The matrix uses Typst's 2.092 em design. Ordinary delimiters use
    # the unscaled 0.996 em design. Compare each complete cubic contour.
    name = ("parenleft" if side == "(" else "parenright") + variant
    if outline(font, glyph) != outline(newcm(), name):
        raise ValueError(f"Expected native {name} outline in {glyph}")


def matrix_layout(ink, width):
    # Each of the two columns is as wide as the script-sized fraction in
    # it. Each side of the fraction loses 30 units of padding. Both columns
    # shift by the change in the left parenthesis width, then by -30 / -90.
    left, *cells, right = ink
    if not (left[0].startswith("piece_dl_0028_") and right[0].startswith("piece_dl_0029_")
            and left[1:] == (0, 0) and right[2] == 0):
        raise ValueError(f"Invalid matrix frame {left}, {right}")
    new_side = newcm().get_glyph_h_advance(newcm().glyph_from_string("parenleft.v5"))
    old_side = width - right[1]
    shift = new_side - old_side
    # NewCM's script numerator shift changes from 269 to 276, rounded
    # to 270 and 275 in the layout engine. Only the two 1s move up.
    expected = []
    correction = 0
    for glyph, x, y in cells:
        dx = shift - (30 if x < width / 2 else 90) + correction
        dy = 5 if glyph == "piece_g2_n1" else 0
        expected.append((glyph, x + dx, y + dy))
        # Single-cell advances match the 10-unit return grid. Each zero
        # now advances by 400 units instead of 399.
        if glyph == "piece_g1_n0":
            correction += 1
    return expected, width + 2 * shift - 120 + correction, new_side


def compare_layout(original, font, name, text):
    family = font.face.get_name(1)
    expected, total = layout(original, text)
    # The new optional liga pass can be disabled to recover v2.0.0 text.
    # The fidelity benchmark also checks the default, enabled ligatures.
    ink, width = layout(font, text, liga=name != "Ligatures")
    if name == "Matrix":
        native_parenthesis(font, ink[0][0], "(", ".v5")
        native_parenthesis(font, ink[-1][0], ")", ".v5")
        expected, total, side = matrix_layout(expected, total)
        if ink[0][1:] != (0, 0) or ink[-1][1:] != (width - side, 0):
            raise ValueError(f"{family} misplaced matrix parentheses")
        ink = ink[1:-1]
    if (ink, width) != (expected, total):
        raise ValueError(f"{family} changed layout in {name}: {text}")
    for glyph, _, _ in ink:
        if name == "Limits" and glyph.startswith("piece_dl_"):
            native_parenthesis(font, glyph, chr(int(glyph.split("_")[2], 16)))
        elif outline(font, glyph) != outline(original, glyph):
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
    cells = []
    for old, new in zip(values[::2], values[1::2], strict=True):
        cells.append(f"{old:,.2f} → {new:,.2f} ({new / old - 1:+.1%})")
    print(f"| {label} | " + " | ".join(cells) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="v2.0.0 folder containing all four OTF and WOFF2 pairs")
    parser.add_argument("candidate", type=Path, nargs="?", default=Path("dist"))
    args = parser.parse_args()
    stems = [folder / key for key in REFERENCES for folder in (args.baseline, args.candidate)]
    fonts = [hb.Font(hb.Face(p.with_suffix(".otf").read_bytes())) for p in stems]
    labels = [ref.label for ref in REFERENCES.values()]
    for old, new, label in zip(fonts[::2], fonts[1::2], labels, strict=True):
        if old.face.get_name(5) != "Version 2.000":
            parser.error(f"Expected the published TypFont v2.0.0 OTF for {label}")
        if any(font.face.get_name(1) != f"TypFont {label}" for font in (old, new)):
            parser.error(f"Mismatched family in {label} comparison")
        for name, text in CASES.items():
            compare_layout(old, new, name, text)

    print(f"Passed {len(CASES)} v2.0.0 compatibility checks in each of four families.\n")
    print("HarfBuzz", hb.version_string(), "· median of 9 interleaved batches · 50 shapes per batch")
    print("\nEach cell compares v2.0.0 → candidate. Negative changes mean smaller files or less time.\n")
    print("| Metric | " + " | ".join(labels) + " |")
    print("| --- |" + " ---: |" * len(labels))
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
