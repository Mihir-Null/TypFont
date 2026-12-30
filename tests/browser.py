"""Smoke-test the shipped WOFF2 and exercise real browser editing behavior."""
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def check_downloads():
    expected = {"LICENSE", "GUST-FONT-LICENSE.txt", "LPPL-1.3c.txt", "NOTICE.md",
                "typfont.woff2", "typfont.otf", "README.md"}
    with ZipFile("dist/typfont.zip") as archive:
        assert expected | {"src/build.py", "src/frontend.py"} <= set(archive.namelist())
        assert archive.testzip() is None
    with ZipFile("dist/typfont-demo.zip") as archive:
        assert expected | {"index.html", "style.css", "editor.js", "typfont.zip"} <= set(archive.namelist())
        assert archive.testzip() is None
        assert b64encode(archive.read("typfont.woff2")) in archive.read("style.css")
        assert archive.read("typfont.zip") == Path("dist/typfont.zip").read_bytes()


def check_finder(page):
    page.get_by_text("Find a symbol", exact=True).click()
    page.get_by_role("button", name="Show more").click()
    assert page.locator("#results button").count() == 32
    search = page.get_by_role("searchbox")
    for query, name in [("ℝ", "RR"), ("α", "alpha"), ("→", "->"), ("<=>", "<=>")]:
        search.fill(query)
        page.locator("#results").get_by_role("button", name=name, exact=True).click()
        assert page.locator("#formula").input_value() == f"${name}$"
    search.fill("unknown symbol")
    assert page.locator("#results button").count() == 0
    assert page.locator("#more").is_hidden()


def run(browser, url):
    context = browser.new_context(permissions=["clipboard-read", "clipboard-write"],
                                  viewport={"width": 1440, "height": 960})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('32px TypFont')")
    editor = page.locator("#formula")
    default = editor.input_value()
    assert default.startswith("$x = ")
    for width in (1440, 900, 390, 320):
        page.set_viewport_size({"width": width, "height": 960})
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), width
        assert editor.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), width
        if width in (1440, 390):
            page.screenshot(path=f"dist/playground-{width}.png", full_page=True)

    page.set_viewport_size({"width": 1280, "height": 800})
    # A stacked fraction without the final $ is wider. Compare the pixels of
    # a keyboard edit to a fresh render to detect stale incremental shaping.
    editor.fill("")
    editor.press_sequentially("$a/b")
    editor.blur()
    incomplete = editor.screenshot()
    editor.press("End")
    editor.press_sequentially("$")
    editor.blur()
    complete = editor.screenshot()
    assert editor.input_value() == "$a/b$"
    assert complete != incomplete
    editor.press("End")
    editor.press("Backspace")
    editor.blur()
    assert editor.screenshot() == incomplete
    editor.fill("$a/b$")
    editor.blur()
    assert editor.screenshot() == complete

    # Native copying, independent of the site's copy button.
    editor.select_text()
    editor.press("Control+c")
    assert page.evaluate("navigator.clipboard.readText()") == "$a/b$"
    page.get_by_text("Source", exact=True).click()
    assert editor.input_value() == "$a/b$"
    assert "TypFont" not in editor.evaluate("e => getComputedStyle(e).fontFamily")
    examples = page.locator(".samples > div").all()
    assert len(examples) >= 12
    editor.fill("$x ∈ ℝ$")
    for sample in examples:
        sample.locator("button").click()
        value = sample.locator("code").inner_text()
        assert editor.input_value() == value and page.locator("#typeset").is_checked()
        assert page.locator("#mirror").inner_text() == value
    page.locator("#copy").click()
    page.wait_for_function("document.querySelector('[role=status]').textContent === 'Source copied'")
    assert page.evaluate("navigator.clipboard.readText()") == editor.input_value()
    page.locator("#reset").click()
    assert editor.input_value() == default
    page.get_by_role("button", name="Restore draft").click()
    assert editor.input_value() == "$x ∈ ℝ$"
    assert page.locator("#source").is_checked()
    assert page.locator("#restore").is_hidden()
    for link in page.locator("[download]").all():
        assert (Path("_site") / link.get_attribute("href")).is_file()
    check_finder(page)

    # Pasted, physically multi-line input should render as a single
    # shaped equation in the preview while copying the original lines.
    block = "$\n  2 x + 1 &= 5 \\\n  x &= 2\n$"
    original = r"$ 2 x + 1 &= 5 \ x &= 2 $"
    editor.fill(block)
    assert page.locator("#source").is_checked()
    assert page.locator("#mirror").text_content() == original
    assert page.locator(".joined-label").is_visible()
    page.locator("#copy").click()
    page.wait_for_function("document.querySelector('[role=status]').textContent === 'Source copied'")
    assert page.evaluate("navigator.clipboard.readText()") == block
    page.get_by_role("button", name="Try aligned steps").click()
    assert editor.input_value() == original
    assert page.locator("#typeset").is_checked()
    assert page.locator(".joined-label").is_hidden()
    page.locator("#restore").click()
    assert editor.input_value() == block
    for text in ('$"two\nlines"$', "$a$\n$b$"):
        editor.fill(text)
        assert page.locator("#mirror").text_content() == text
    assert not errors, errors
    context.close()

    # Run the same finder and embedded font without an HTTP server.
    with TemporaryDirectory() as folder, ZipFile("dist/typfont-demo.zip") as archive:
        archive.extractall(folder)
        local = browser.new_page()
        local.goto((Path(folder) / "index.html").as_uri())
        local.evaluate("document.fonts.ready")
        assert local.evaluate("document.fonts.check('32px TypFont')")
        check_finder(local)
        local.close()

    # In a no-script page, verify real shaping rather than mere font loading.
    raw = browser.new_page(java_script_enabled=False)
    raw.goto(url)
    width, plain = raw.evaluate("""async () => {
      await document.fonts.ready;
      const ctx = document.createElement('canvas').getContext('2d');
      ctx.font = '40px TypFont';
      return ['$a/b$', '$a/b'].map(s => ctx.measureText(s).width);
    }""")
    assert 10 < width < 0.6 * plain, (width, plain)
    # Canvas measureText can shape each word separately. Multi-word
    # equations need the same DOM shaping context as the actual examples.
    pairs = [
        ("$α^2 + β^2 = γ^2$", "$alpha^2 + beta^2 = gamma^2$"),
        ("$x ∈ ℝ$", "$x in RR$"),
        ('$mat(delim: "(", 1,2;3,4)$', "$mat(1,2;3,4)$"),
        (r"$ a &= 1 \ b &= 2 $", r"$ a&=1 \ b&=2 $"),
        ("$hat(a+b)$", "$accent(a+b, hat)$"),
    ]
    widths = raw.evaluate("""pairs => {
        const probe = document.querySelector('.samples span');
        probe.style.width = 'max-content';
        return pairs.map(pair => pair.map(value => {
            probe.textContent = value;
            return probe.getBoundingClientRect().width;
        }));
    }""", pairs)
    for (a, b), pair in zip(widths, pairs):
        assert a > 0 and abs(a - b) < 1, (pair, widths)
    # Confirm pixel-for-pixel parity in the editable field as well.
    field = raw.locator("#formula")
    for pair in pairs:
        snapshots = []
        for value in pair:
            field.fill(value)
            field.blur()
            snapshots.append(field.screenshot())
        assert snapshots[0] == snapshots[1], pair
    raw.close()

    # A failed font request must leave a usable source editor.
    blocked = browser.new_page()
    blocked.route("**/typfont.woff2", lambda route: route.abort())
    blocked.goto(url)
    blocked.locator("#font-error").wait_for(state="visible", timeout=5000)
    assert blocked.locator("#source").is_checked()
    assert blocked.locator("#typeset").is_disabled()
    blocked.get_by_role("button", name="Try scripts").click()
    assert blocked.locator("#formula").input_value() == "$x_i^2$"
    assert blocked.locator("#source").is_checked()
    blocked.close()


if __name__ == "__main__":
    check_downloads()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="_site")) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
                run(browser, f"http://127.0.0.1:{server.server_port}/")
                print(f"Playground passed in Chromium {browser.version}")
                browser.close()
        finally:
            server.shutdown()
