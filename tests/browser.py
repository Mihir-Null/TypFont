"""Smoke-test the shipped WOFF2 and exercise real browser editing behavior."""
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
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
    assert len(examples) >= 6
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
    for link in page.locator("[download]").all():
        assert (Path("_site") / link.get_attribute("href")).is_file()
    assert not errors, errors
    context.close()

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
    raw.close()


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
