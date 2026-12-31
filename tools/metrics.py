"""Measure native Typst math in 1000 units per em. Run uv run --frozen tools/metrics.py."""

from dataclasses import dataclass
from functools import cache
from xml.etree import ElementTree as ET

import typst


# One expression per auto-sized page, with no margins or surrounding prose.
# Use the bundled font so local installations cannot change the measurements.
HEADER = """#set page(width: auto, height: auto, margin: 0pt)
#set text(size: 100pt)
"""
UNITS_PER_POINT = 1000 / 100


@dataclass
class Layout:
    width: float
    height: float
    x: list[float]
    y: list[float]
    rules: list[float]


@cache
def layout(expression, style="display"):
    if style == "display":
        source = f"$ {expression} $"
    elif style == "inline":
        source = f"${expression}$"
    else:
        source = f"${style}({expression})$"
    svg = typst.compile((HEADER + source).encode(), format="svg", ignore_system_fonts=True)
    page = ET.fromstring(svg)
    _, _, width, height = (float(v) * UNITS_PER_POINT for v in page.attrib["viewBox"].split())
    result = Layout(width, height, [], [], [])
    # Only inspect drawn glyphs and strokes, never the paths in <defs>.
    for node in page:
        if node.tag.endswith("}g"):
            matrix = node.get("transform", "")
            if not matrix.startswith("matrix(1 0 0 -1 ") or node.find("{*}use") is None:
                raise ValueError(f"Unrecognized SVG placement in {source}: {matrix}")
            x, y = matrix.removesuffix(")").split()[-2:]
            result.x.append(float(x) * UNITS_PER_POINT)
            result.y.append(float(y) * UNITS_PER_POINT)
        elif "stroke-width" in node.attrib:
            result.rules.append(float(node.attrib["stroke-width"]) * UNITS_PER_POINT)
    return result


def report(label, *values):
    print(f"{label:32}", *(f"{v:9.2f}" for v in values))


def main():
    print(f"Native Typst {typst.__version__} · bundled fonts · 1000 units per em")
    styles = ("display", "inline", "script", "sscript")
    print(f"{'Metric':32}", *(f"{s:>9}" for s in styles))
    for expr in ("a/b", "sqrt(x)", "overline(x)", "underline(x)"):
        report(f"Rule thickness for {expr}", *(layout(expr, s).rules[0] for s in styles))
    for suffix in ("double", "triple", "quad"):
        report(f"Extra width of integral.{suffix}",
               *(layout(f"integral.{suffix}", s).width - layout("integral", s).width for s in styles))

    # Typst emits the matrix in column order. The first two baselines
    # therefore give the distance between the first and second rows.
    matrices = [layout("mat(delim:#none,1,2;3,4)", s) for s in styles]
    report("Width of bare 2×2 matrix", *(r.width for r in matrices))
    report("Matrix baseline separation", *(r.y[1] - r.y[0] for r in matrices))
    report("Gap after quoted word", *(layout('"a" b', s).x[1] - layout('"a"', s).width for s in styles))

    # The initial x supplies the baseline. The degree and radical follow it.
    for body in ("x", "y", "x/y"):
        roots = [layout(f"x root(3,{body})", s) for s in styles]
        report(f"Degree raise in root(3,{body})", *(r.y[0] - r.y[1] for r in roots))
    roots = [layout("x root(3,x)", s) for s in styles]
    report("Kern before degree", *(r.x[1] - layout("x", s).width for r, s in zip(roots, styles)))
    report("Kern after degree", *(r.x[2] - r.x[1] - layout("3", "sscript").width for r in roots))

    print("\nDisplay measurements")
    for symbol in ("sum", "product"):
        box = layout(symbol)
        report(f"{symbol} ascent and depth", box.y[0], box.height - box.y[0])
    for expr in ("x", "1", "y", "sum", "integral"):
        rows = layout(rf"{expr} \ {expr}")
        report(f"Gap between rows of {expr}", rows.height - 2 * layout(expr).height)
    aligned = layout(r"x &= x & x &= x \ x &= x & x &= x")
    report("Aligned and unaligned widths", aligned.width, layout("x=x x=x").width)


if __name__ == "__main__":
    main()
