"""Create dist/comparison.png for visual review. Run uv run tests/compare.py after building."""
import base64
from html import escape
import os
from pathlib import Path

from shape import shape
from playwright.sync_api import sync_playwright
import typst


DIST = Path(__file__).resolve().parents[1] / "dist"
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


def encoded(data):
    return base64.b64encode(data).decode("ascii")


def row(source):
    # 24 pt equals 32 CSS pixels. Vertical margins leave room for inline
    # formulas whose ink extends above and below Typst's normal line box.
    doc = (
        "#set page(width: auto, height: auto, margin: (x: 5pt, y: 18pt))\n"
        "#set text(size: 24pt)\n" + source
    )
    svg = typst.compile(doc.encode(), format="svg", ignore_system_fonts=True)
    return (
        f"<code>{escape(source)}</code>"
        f"<div class='test'>{escape(source)}</div>"
        f"<div><img src='data:image/svg+xml;base64,{encoded(svg)}'></div>"
    )


STYLE = """
body { margin: 0; width: fit-content; min-width: 100%; color: #182a36; font: 16px Arial, sans-serif; }
header { background: #152e3a; color: white; padding: 23px 28px; font-size: 24px; }
small { float: right; color: #d4e7ed; font-size: 16px; line-height: 28px; }
main { display: grid; grid-template-columns: minmax(max-content, 1.3fr) repeat(2, minmax(max-content, 1fr)); }
main > * { display: flex; align-items: center; justify-content: center;
           border-bottom: 1px solid #d0dbe0; padding: 10px 28px; white-space: pre; }
code, .left { justify-content: start; background: #f5f8fa; color: #23465a; }
code { font: 16px monospace; }
b { height: 46px; background: #e8f0f4; }
.test { font: 32px/3 TypFont; color: black; text-rendering: geometricPrecision; }
"""


def main():
    font = encoded((DIST / "typfont.woff2").read_bytes())
    rows = "".join(row(source) for source in EXAMPLES)
    output = DIST / "comparison.png"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_content(f"""<!doctype html><meta charset="utf-8">
            <style>
            @font-face {{ font-family: TypFont; src: url(data:font/woff2;base64,{font}) format('woff2'); }}
            {STYLE}
            </style>
            <header>TypFont rendering comparison
              <small>Chromium {browser.version} · Typst {typst.__version__} · 24 pt</small>
            </header>
            <main><b class="left">Source</b><b>TypFont in Chromium</b><b>Typst reference</b>
            {rows}</main>""")
        # Fail on a rejected font or broken image instead of recording fallback glyphs.
        page.add_script_tag(path="site/shaping.js")
        widths = page.evaluate("""async () => {
            const fonts = await document.fonts.load("32px TypFont");
            if (!fonts.length) throw Error("TypFont did not load");
            await Promise.all(Array.from(document.images, image => image.decode()));
            const pad = TypFontPreview.padding();
            return Array.from(document.querySelectorAll(".test"), el => {
                const span = document.createElement("span");
                span.textContent = el.textContent + pad;
                el.replaceChildren(span);
                return span.getBoundingClientRect().width;
            });
        }""")
        for source, width in zip(EXAMPLES, widths, strict=True):
            expected = shape(source)[1] * 32 / 1000
            assert abs(width - expected) < 1, (source, width, expected)
        page.screenshot(path=output, full_page=True)
        browser.close()
    print(f"Saved {len(EXAMPLES)} comparisons to {output}")


if __name__ == "__main__":
    main()
