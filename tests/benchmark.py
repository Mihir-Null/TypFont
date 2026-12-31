"""Compare a candidate OTF and WOFF2 with a local copy of an earlier build."""
import argparse
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import uharfbuzz as hb


CASES = {
    "Prose": "A paragraph without math should stay readable while typing. " * 3,
    "Mixed text": "For $x in RR$, we have $x^2 >= 0$. Try $x = 1/2$.",
    "Short formula": "$x_i^2 + y_i^2$",
    "Quadratic": "$x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)$",
    "Limits": "$ sum_(i=1)^n i = (n (n+1))/2 $",
    "Matrix": "$mat(1/2,0;0,1/2)$",
    "Editing": "$x = (-b plus.minus sqrt(b^2 -",
}


def layout(font, text):
    """Compare glyph names and positions independently of glyph ordering."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    pen = 0
    ink = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = font.glyph_to_string(info.codepoint).removeprefix("piece_")
        if name.startswith(("g", "t_", "bar", "rad", "acc", "dl_", "cb_", ".")):
            ink.append((name, pen + pos.x_offset, pos.y_offset))
        pen += pos.x_advance
    return ink, pen


def compare_layout(fonts, name, text):
    """Check the same visible glyphs, x positions and total advance.

    Changes to script clearance, radical rules and display operator heights
    intentionally move ink vertically. Inline matrices also shrink their cells
    by one style and use Typst's half-em column gap.
    """
    (left, a), (right, b) = (layout(font, text) for font in fonts)
    if name == "Matrix":
        digits = lambda ink: [g.split("_", 1)[1] for g, _, _ in ink if g.startswith("g")]
        if digits(left) != digits(right) or not 0 < b < a:
            raise ValueError(f"Unexpected matrix contents or width: {left}, {right}")
        return
    if a != b or [g[:2] for g in left] != [g[:2] for g in right]:
        raise ValueError(f"Horizontal layout changed for {name}: {text}")
    delta = max(abs(x[2] - y[2]) for x, y in zip(left, right))
    if delta > {"Short formula": 40, "Quadratic": 20, "Limits": 100}.get(name, 0):
        raise ValueError(f"Unexpected vertical shift of {delta} units in {name}")


def measure(font, text, count):
    start = perf_counter_ns()
    for _ in range(count):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
    return (perf_counter_ns() - start) / (1000 * count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="folder containing typfont.otf and typfont.woff2")
    parser.add_argument("candidate", type=Path, nargs="?", default=Path("dist"))
    args = parser.parse_args()
    dirs = (args.baseline, args.candidate)
    fonts = [hb.Font(hb.Face((d / "typfont.otf").read_bytes())) for d in dirs]
    print("HarfBuzz", hb.version_string(), "· median of 9 paired batches · 50 shapes per batch")
    print("| Metric | Baseline | Candidate | Reduction |")
    print("| --- | ---: | ---: | ---: |")

    def report(label, old, new):
        print(f"| {label} | {old:,.2f} | {new:,.2f} | {(1 - new / old):+.1%} |")

    for suffix in ("otf", "woff2"):
        report(f"{suffix.upper()} (KiB)", *((d / f"typfont.{suffix}").stat().st_size / 1024 for d in dirs))
    totals = [0, 0]
    for name, text in CASES.items():
        compare_layout(fonts, name, text)
        samples = [[], []]
        for font in fonts:
            measure(font, text, 5)
        for i in range(9):
            for k in ((0, 1) if i % 2 else (1, 0)):
                samples[k].append(measure(fonts[k], text, 50))
        for k in range(2):
            totals[k] += median(samples[k])
        report(name + " (µs)", *map(median, samples))
    report("One of each (µs)", *totals)


if __name__ == "__main__":
    main()
