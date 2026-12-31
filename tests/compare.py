"""Verify the shipped WOFF2 files and render side-by-side native references."""
import base64
from html import escape
import os

from playwright.sync_api import sync_playwright
import typst

from fidelity import DIST, EXAMPLES, GROUPS, MARGIN_Y, POINTS, REFERENCES, ROOT, benchmark, reference_svg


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
            svg = encoded(reference_svg(stem, source))
            rows.append(
                f"<code>{escape(source)}</code>"
                f"<div class='test' style='font-family:{family}'>{escape(source)}</div>"
                f"<div><img src='data:image/svg+xml;base64,{svg}'></div>"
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
    widths = page.evaluate("""async margin => {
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
            if (document.body.classList.contains("variants")) {
                // Every text panel has one baseline, with exactly the page
                // margin beneath it. Align CSS and Typst baselines for review.
                const baseline = document.createElement("i");
                baseline.style.display = "inline-block";
                span.append(baseline);
                const image = el.nextElementSibling.querySelector("img");
                const target = image.getBoundingClientRect().bottom - margin;
                const offset = target - baseline.getBoundingClientRect().bottom;
                span.style.transform = `translateY(${offset}px)`;
            }
            return span.getBoundingClientRect().width;
        });
    }""", MARGIN_Y * 96 / 72)
    for (stem, source, expected), width in zip(checks, widths, strict=True):
        assert abs(width - expected) < 1, (stem, source, width, expected)
    output = DIST / (filename + ".png")
    page.screenshot(path=output, full_page=True)
    page.close()
    print(f"Saved {len(checks)} comparisons to {output}")


def main():
    report = benchmark()
    panel = [GROUPS[name][0] for name in ("headings", "prose", "emphasis", "code", "mixed")]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        render(browser, "comparison", "TypFont Libertinus and native Typst", {"typfont": EXAMPLES}, report)
        render(browser, "variants", "Text styles and inline math", {stem: panel for stem in REFERENCES}, report)
        browser.close()


if __name__ == "__main__":
    main()
