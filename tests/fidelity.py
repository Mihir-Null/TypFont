"""Measure the four published fonts against native Typst, without a browser."""
import argparse
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
import typst
import uharfbuzz as hb


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
POINTS = 24
MARGIN_X, MARGIN_Y = 5, 18


@dataclass(frozen=True)
class Reference:
    """Independent native typesetting recipe. Never give TypFont itself to Typst."""
    label: str
    paths: tuple[str, ...] = ()
    rules: str = ""


# Use Typst's own unmodified defaults for Libertinus, including raw and math.
# For the other families only override the corresponding text styles. Keep
# New Computer Modern Math at the original size even when the prose is smaller.
REFERENCES = {
    "typfont": Reference("Libertinus"),
    "typfont-classic": Reference("Classic", ("lm", "newcm"), """
#set text(font: "Latin Modern Roman")
#show strong: set text(font: "New Computer Modern")
#show emph: set text(font: "New Computer Modern")
#show raw: set text(font: "New Computer Modern Mono", size: 24pt)
#show heading.where(level: 1): set text(font: "New Computer Modern", size: 41.52pt)
#show heading.where(level: 2): set text(font: "New Computer Modern", size: 34.56pt)
#show heading.where(level: 3): set text(font: "New Computer Modern", size: 28.8pt)
"""),
    "typfont-inter": Reference("Inter", ("inter",), """
#set text(font: "Inter", size: 21.12pt)
#show raw: set text(size: 19.2pt)
#show math.equation: set text(size: 24pt)
"""),
    "typfont-jetbrains-mono": Reference("JetBrains Mono", ("jetbrains",), """
#set text(font: "JetBrains Mono", size: 21.12pt)
#show raw: set text(font: "JetBrains Mono", size: 21.12pt)
#show math.equation: set text(size: 24pt)
"""),
}

# Include the playground's default and examples, then exercise additional
# constructs whose geometry is especially useful to inspect side by side.
EXAMPLES = (
    "$x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)$",
    "$(a+b)/sqrt(c)$",
    "$x_i^2$",
    "$alpha + beta = gamma$",
    "$ sum_(i=1)^n i = (n (n+1))/2 $",
    "$mat(1,2;3,4)$",
    "*bold* and _italic_",
    "$binom(n, k)$",
    "$cal(A) subset.eq RR$",
    "$abs(-x) = abs(x)$",
    "$ integral_0^1 x^2 dif x = 1/3 $",
    "$vec(x,y,z)$",
    "$hat(x) + arrow(v)$",
    "$α^2 + β^2 = γ^2$",
    "$x ∈ ℝ$",
    '$mat(delim: "[", 1, 2; 3, 4)$',
    '$vec(delim: "|", x, y)$',
    "$root(j, x)$",
    "$display(sum_(i=1)^n i)$",
    "$script(x) + sscript(y)$",
    r"$ 2 x + 1 &= 5 \ x &= 2 $",
    r"$ a + b \ c $",
    '$underbrace(a+b+c, "sum")$',
    "$overbrace(1 + dots.c + n, n)$",
    "$hat(a+b) + tilde(x+y)$",
    "$arrow.l(x) + arrow.l.r(y)$",
    "$accent(x, harpoon)$",
    "$root(3,x/y)$",
    "$integral.double + integral.triple$",
    "$lr(|a/b|)$",
    "$lr([0,1))$",
    r"$lr(\{x mid(|) x/2 \})$",
    "$round(a/b)$",
    "$vec(x,y,delim: bracket)$",
    "$vec(x,y,delim: chevron)$",
    "$ mat(1,2;3,4) $",
    "$mat(delim: #none,1,2;3,4)$",
    "$cases(reverse: #true,x,y)$",
    r"$a\/b$",
    r'$"speed in" upright(m) \/ upright(s)$',
)


# Keep the original six groups intact for comparisons to v2.0.0. Report
# ligature-rich text and challenging delimiters independently of those groups.
LIGATURES = (
    "Office staff", "final flight", "traffic overflow", "efficient fiction",
    "*Office file*", "_fluffy offline_", "= Official", "Office $x/y$ floor",
)
DELIMITERS = (
    "$vec(a,b,c)$",
    "$vec(w,x,y,z)$",
    "$vec(a,b,c,d,e)$",
    "$vec(a,b,c,d,e,f)$",
    '$vec(delim: "|", x,y,z)$',
    '$vec(delim: "[", 1,2,3,4)$',
    "$mat(1,2;3,4;5,6)$",
    "$mat(1;2;3;4;5)$",
    '$mat(delim: "[", a,b;c,d;e,f)$',
    "$mat(1/2,0;0,1/2)$",
    "$cases(a,b,c)$",
    "$cases(reverse: #true,a,b,c,d)$",
    "$round((x/y)/(a/b))$",
    "$ceil(x/(a/b))$",
    "$norm(mat(1;2;3))$",
    "$chevron(vec(x,y,z))$",
)

# Include ligatures, kerning pairs, diacritics and descenders. Do not strip
# features from the reference to make its output agree with the generated font.
GROUPS = {
    "prose": ("A café in Vienna.", "Wave AV To", "Office affinity", "The quick brown fox jumps over a lazy dog."),
    "emphasis": ("*bold* and _italic_", "*Travel AV*", "_Typography_"),
    "headings": ("= Theorem", "== Vectors", "=== Variables"),
    "code": ("`let y = x + 1`", "`#let n = 42`", "`a_b(x) = 2 * y`"),
    "mixed": ("If $x in RR$, then $x^2 >= 0$.", "The ratio $a/b$ is small.",
              "Area $A = pi r^2$.", "Write `x_i` for $x_i$."),
    "math": tuple(s for s in EXAMPLES if s.startswith("$")),
    "ligatures": LIGATURES,
    "delimiters": DELIMITERS,
}


@cache
def reference_svg(stem, source):
    ref = REFERENCES[stem]
    doc = (
        f"#set page(width: auto, height: auto, margin: (x: {MARGIN_X}pt, y: {MARGIN_Y}pt))\n"
        f"#set text(size: {POINTS}pt)\n{ref.rules}\n{source}"
    )
    svg, warnings = typst.compile_with_warnings(
        doc.encode(), format="svg", ignore_system_fonts=True,
        font_paths=[str(ROOT / "sources" / folder) for folder in ref.paths],
    )
    if warnings:
        raise ValueError(f"Typst warnings for {stem}, {source}: {warnings}")
    return svg


@cache
def path_bounds(data):
    # Typst starts a glyph with a move to (0,0), which is not visible ink.
    pen = BoundsPen(None, ignoreSinglePoints=True)
    parse_path(data, pen)
    return pen.bounds


def native_box(svg):
    """Read the advance and vertical ink extrema in Typst's SVG coordinates.

    Typst's page height ignores some ascenders and descenders. Use glyph
    contours and horizontal strokes instead of the page's height or padding.
    """
    page = ET.fromstring(svg)
    width = float(page.attrib["viewBox"].split()[2]) - 2 * MARGIN_X
    symbols = {
        node.attrib["id"]: path_bounds(node.find("{*}path").attrib["d"])
        for node in page.iterfind(".//{*}symbol")
    }
    ys = []
    for group in page.iterfind(".//{*}g"):
        matrix = group.get("transform")
        if not matrix or matrix == f"translate({MARGIN_X} {MARGIN_Y})":
            continue  # heading wrapper shifts all glyphs equally
        if not matrix.startswith("matrix(1 0 0 -1 "):
            raise ValueError(f"Unexpected glyph transform: {matrix}")
        baseline = float(matrix.removesuffix(")").split()[-1])
        for use in group.iterfind("{*}use"):
            name = use.attrib["{http://www.w3.org/1999/xlink}href"][1:]
            _, bottom, _, top = symbols[name]
            y = baseline - float(use.get("y", "0"))
            ys.extend([y - top, y - bottom])
    for path in page.iterfind(".//{*}path[@stroke-width]"):
        # The benchmark's strokes are horizontal fraction and radical rules.
        if not path.attrib["d"].startswith("M 0 0h "):
            raise ValueError(f"Unexpected rule path: {path.attrib}")
        y = float(path.attrib["transform"].removesuffix(")").split()[-1])
        half = float(path.attrib["stroke-width"]) / 2
        ys.extend([y - half, y + half])
    return width / POINTS, min(ys) / POINTS, max(ys) / POINTS


def native_metrics(svg):
    width, top, bottom = native_box(svg)
    return width, bottom - top


@cache
def native_baseline(stem, source):
    """Find the inline math baseline in em from the top of the Typst page.

    A preceding x reveals the line baseline via its SVG transform. Check
    that the marker preserves the equation's advance and vertical extrema.
    """
    marked = reference_svg(stem, "x" + source)
    marker = ET.fromstring(marked).find("{*}g")
    if marker is None or len(marker.findall("{*}use")) != 1:
        raise ValueError(f"Expected a single baseline marker in {source}")
    width, top, bottom = native_box(reference_svg(stem, source))
    x_width, _ = native_metrics(reference_svg(stem, "x"))
    observed = native_box(marked)
    if any(abs(a - b) > 1e-5 for a, b in zip((width + x_width, top, bottom), observed)):
        raise ValueError(f"The baseline marker changed equation bounds in {source}")
    return float(marker.attrib["transform"].removesuffix(")").split()[-1]) / POINTS


def measured_box(font, source):
    """Measure positioned CFF contours, including zero-advance math pieces."""
    buf = hb.Buffer()
    buf.add_str(source)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    pen = BoundsPen(None)
    x = 0
    for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not glyph.codepoint:
            raise ValueError(f"Missing glyph in {source!r}")
        transform = (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)
        font.draw_glyph_with_pen(glyph.codepoint, TransformPen(pen, transform))
        x += pos.x_advance
    _, bottom, _, top = pen.bounds
    return x / font.face.upem, top / font.face.upem, bottom / font.face.upem


def measured(font, source):
    width, top, bottom = measured_box(font, source)
    return width, top - bottom


def sample(stem, font, source):
    expected, native_top, native_bottom = native_box(reference_svg(stem, source))
    actual, top, bottom = measured_box(font, source)
    height, ink = native_bottom - native_top, top - bottom
    item = {
        "source": source,
        "native_advance_em": round(expected, 6), "advance_em": round(actual, 6),
        "native_ink_height_em": round(height, 6), "ink_height_em": round(ink, 6),
        "advance_error_em": round(abs(actual - expected), 6),
        "advance_error_pct": round(100 * abs(actual - expected) / expected, 5),
        "height_error_em": round(abs(height - ink), 6),
    }
    if source in DELIMITERS:
        baseline = native_baseline(stem, source)
        ascent = baseline - native_top
        descent = native_bottom - baseline
        item.update(
            native_ascent_em=round(ascent, 6), ascent_em=round(top, 6),
            native_descent_em=round(descent, 6), descent_em=round(-bottom, 6),
            # A shifted equation can have the right total height. Check both
            # extremes relative to the surrounding text's baseline.
            edge_error_em=round(max(abs(ascent - top), abs(descent + bottom)), 6),
        )
    return item


def analyze(stem, label, path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    groups = {}
    for name, examples in GROUPS.items():
        items = [sample(stem, font, s) for s in examples]
        widths = [item["advance_error_pct"] for item in items]
        heights = [item["height_error_em"] for item in items]
        advances = [item["advance_error_em"] for item in items]
        groups[name] = {
            "median_advance_error_em": round(median(advances), 6),
            "max_advance_error_em": max(advances),
            "median_advance_error_pct": round(median(widths), 5),
            "max_advance_error_pct": max(widths),
            "median_height_error_em": round(median(heights), 6),
            "max_height_error_em": max(heights),
            "samples": items,
        }
        if name == "delimiters":
            edges = [item["edge_error_em"] for item in items]
            groups[name].update(median_edge_error_em=round(median(edges), 6),
                                max_edge_error_em=max(edges))
        print(f"{label:15} {name:10} n={len(items):2}  "
              f"median advance error {median(widths):6.3f}%  "
              f"median ink height error {median(heights):6.3f} em")
    return groups


def check_limits(stem, name, stats):
    # Constrain typical and worst-case errors separately. See docs/fidelity.md.
    metrics = ("median_advance_error_pct", "max_advance_error_pct",
               "median_height_error_em", "max_height_error_em")
    if name == "delimiters":
        metrics += ("median_edge_error_em", "max_edge_error_em")
        limits = (0.12, 0.35, 0.001, 0.015, 0.001, 0.015)
    elif name == "ligatures" and stem in ("typfont", "typfont-classic"):
        limits = (0.01, 0.02, 0.001, 0.002)
    elif name == "math":
        limits = (0.27, 9, 0.002, 0.30)
    elif name == "mixed":
        limits = (0.1, 0.5, 0.005, 0.1)
    elif stem == "typfont-classic" and name in ("headings", "emphasis"):
        limits = (5, 6, 0.002, 0.005)
    else:
        limits = (0.1, 0.15, 0.002, 0.005)
    for metric, limit in zip(metrics, limits, strict=True):
        if stats[metric] > limit:
            raise AssertionError(f"{stem} {name} {metric} {stats[metric]} exceeds {limit}")


def benchmark(baseline=None):
    """Save per-sample values and group statistics before testing for regressions."""
    families = {
        stem: analyze(stem, ref.label, DIST / (stem + ".otf"))
        for stem, ref in REFERENCES.items()
    }
    report = {"typst": typst.__version__, "harfbuzz": hb.version_string(),
              "size_pt": POINTS, "families": families}
    if baseline is not None:
        report["baseline"] = {
            "sha256": sha256(baseline.read_bytes()).hexdigest(),
            "native_reference": "typfont",
            "groups": analyze("typfont", "Baseline", baseline),
        }
    (DIST / "fidelity.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    for stem, groups in families.items():
        for name, stats in groups.items():
            check_limits(stem, name, stats)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, metavar="FONT.otf",
                        help="Also compare this earlier font to Typst's defaults")
    benchmark(parser.parse_args().baseline)
