"""Verify the shipped WOFF2 files and render side-by-side native references."""
import base64
from html import escape
import os
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright
import typst

from fidelity import (DELIMITERS, DIST, EXAMPLES, GROUPS, LIGATURES, MARGIN_X, MARGIN_Y, POINTS,
                      REFERENCES, ROOT, benchmark, native_baseline, reference_svg)


def encoded(data):
    return base64.b64encode(data).decode("ascii")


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
.test { font: 32px/3.6 serif; color: black; text-rendering: geometricPrecision; }
h2 { grid-column: 1 / -1; margin: 0; justify-content: start; padding: 16px 28px;
     background: #23465a; color: white; font-size: 19px; }
.variants .test { line-height: 2; }
.variants main > div { padding-block: 2px; }
"""


def baseline(stem, source, svg):
    if source in DELIMITERS:
        return native_baseline(stem, source) * POINTS
    if source.startswith("$"):
        return None
    # Every text row begins with prose. Heading wrappers add a translation
    # to the position of the first glyph, which supplies the baseline.
    page = ET.fromstring(svg)
    group = page.find("{*}g")
    offset = 0
    if group.get("transform") == f"translate({MARGIN_X} {MARGIN_Y})":
        offset = MARGIN_Y
        group = group.find("{*}g")
    return offset + float(group.attrib["transform"].removesuffix(")").split()[-1])


def check_tall_ink(page, stems, report):
    """Catch flattened or clipped output even if the text width is correct."""
    # The included examples fit in 5 × 8 em at 100 CSS pixels per em. Read
    # actual alpha coverage, independent of the browser's reported metrics.
    edges = page.evaluate("""({count, sources}) => {
        const canvas = document.createElement("canvas");
        canvas.width = 500;
        canvas.height = 800;
        const ctx = canvas.getContext("2d", {willReadFrequently: true});
        ctx.textRendering = "geometricPrecision";
        const result = [];
        for (let i = 0; i < count; ++i) {
            ctx.font = "100px Variant" + i;
            const hint = TypFontPreview.padding("Variant" + i);
            for (const source of sources) {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                ctx.fillText(source + hint, 20, 400);
                const {data} = ctx.getImageData(0, 0, canvas.width, canvas.height);
                let first = canvas.height, last = -1;
                for (let j = 3; j < data.length; j += 4) {
                    if (data[j] < 48) continue;
                    const row = Math.floor(j / (4 * canvas.width));
                    first = Math.min(first, row);
                    last = row;
                }
                result.push([400 - first, last + 1 - 400]);
            }
        }
        return result;
    }""", {"count": len(stems), "sources": DELIMITERS})
    samples = ((stem, item) for stem in stems
               for item in report["families"][stem]["delimiters"]["samples"])
    for (stem, item), (up, down) in zip(samples, edges, strict=True):
        # The painted extent includes partial pixels at the edges.
        for px, field in [(up, "ascent_em"), (down, "descent_em")]:
            expected = item[field] * 100
            assert abs(px - expected) <= 2, (stem, item["source"], field, px, expected)
    print(f"Verified {len(edges)} WOFF2 ink bounds in Chromium")


def render(browser, filename, title, sources, report):
    # One CSS alias per font, so a fallback to the default face cannot pass
    # a load check for another family. Compare against desktop advances again
    # after loading to catch partial shaping in specific Chromium versions.
    fonts, rows, checks = [], [], []
    for index, (stem, examples) in enumerate(sources.items()):
        family = f"Variant{index}"
        font = encoded((DIST / (stem + ".woff2")).read_bytes())
        fonts.append(f"@font-face {{ font-family: {family}; "
                     f"src: url(data:font/woff2;base64,{font}) format('woff2'); }}")
        if len(sources) > 1:
            rows.append(f"<h2>TypFont {REFERENCES[stem].label}</h2>")
        widths = {item["source"]: item["advance_em"]
                  for group in report["families"][stem].values() for item in group["samples"]}
        for source in examples:
            svg = reference_svg(stem, source)
            y = baseline(stem, source, svg)
            anchor = f"data-baseline='{y * 96 / 72}'" if y is not None else ""
            rows.append(
                f"<code>{escape(source)}</code>"
                f"<div class='test' {anchor} style='font-family:{family}'>{escape(source)}</div>"
                f"<div><img src='data:image/svg+xml;base64,{encoded(svg)}'></div>"
            )
            checks.append((stem, source, widths[source] * POINTS * 96 / 72))

    page = browser.new_page(viewport={"width": 1400, "height": 900})
    page.set_content(f"""<!doctype html><meta charset="utf-8">
        <style>{''.join(fonts)}{STYLE}</style>
        <body class="{filename}">
        <header>{title}
          <small>Chromium {browser.version} · Typst {typst.__version__} · {POINTS} pt</small>
        </header>
        <main><b class="left">Source</b><b>TypFont in Chromium</b><b>Typst reference</b>
        {''.join(rows)}</main>""")
    page.add_script_tag(path=str(ROOT / "site" / "shaping.js"))
    widths = page.evaluate("""async () => {
        const cells = Array.from(document.querySelectorAll(".test"));
        const hints = new Map();
        for (const family of new Set(cells.map(el => el.style.fontFamily))) {
            const fonts = await document.fonts.load("32px " + family);
            if (!fonts.length) throw Error("Failed to load " + family);
            hints.set(family, TypFontPreview.padding(family));
        }
        await Promise.all(Array.from(document.images, image => image.decode()));
        return cells.map(el => {
            const span = document.createElement("span");
            span.textContent = el.textContent + hints.get(el.style.fontFamily);
            el.replaceChildren(span);
            if (el.dataset.baseline !== undefined) {
                // Align on the true text baseline, including deep descenders.
                const baseline = document.createElement("i");
                baseline.style.display = "inline-block";
                span.append(baseline);
                const image = el.nextElementSibling.querySelector("img");
                const target = image.getBoundingClientRect().top + Number(el.dataset.baseline);
                const offset = target - baseline.getBoundingClientRect().bottom;
                span.style.transform = `translateY(${offset}px)`;
            }
            return span.getBoundingClientRect().width;
        });
    }""")
    for (stem, source, expected), width in zip(checks, widths, strict=True):
        assert abs(width - expected) < 1, (stem, source, width, expected)
    if len(sources) == len(REFERENCES):
        check_tall_ink(page, sources, report)
    output = DIST / (filename + ".png")
    page.screenshot(path=output, full_page=True)
    page.close()
    print(f"Saved {len(checks)} comparisons to {output}")


def main():
    report = benchmark()
    panel = [GROUPS[name][0] for name in ("headings", "prose", "emphasis", "code", "mixed")]
    panel.extend(LIGATURES)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        render(browser, "comparison", "TypFont Libertinus and native Typst", {"typfont": EXAMPLES + DELIMITERS}, report)
        render(browser, "variants", "Text styles and inline math", {stem: panel for stem in REFERENCES}, report)
        browser.close()


if __name__ == "__main__":
    main()
