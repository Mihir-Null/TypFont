"""Smoke-test the shipped WOFF2 and exercise real browser editing behavior."""
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from urllib.parse import quote, unquote, urlsplit
from zipfile import ZipFile

import uharfbuzz as hb
from playwright.sync_api import sync_playwright

from shape import face, shape


FONTS = {"libertinus": "typfont", "classic": "typfont-classic",
         "inter": "typfont-inter", "jetbrains-mono": "typfont-jetbrains-mono"}


def check_downloads():
    filenames = {f"{stem}.{ext}" for stem in FONTS.values() for ext in ("otf", "woff2")}
    expected = {"LICENSE", "GUST-FONT-LICENSE.txt", "LPPL-1.3c.txt", "NOTICE.md", "README.md"} | filenames
    with ZipFile("dist/typfont.zip") as archive:
        inputs = {"src/build.py", "src/frontend.py", "src/placement.py", "src/cm.json",
                  "tests/test_placement.py", "tools/package.py", "tools/metrics.py",
                  "docs/upstream.md", "Makefile", "uv.lock", "pyproject.toml", "site/shaping.js"}
        assert expected | inputs <= set(archive.namelist())
        for filename in filenames:
            assert archive.read(filename) == (Path("dist") / filename).read_bytes()
        assert archive.testzip() is None
    with ZipFile("dist/typfont-demo.zip") as archive:
        assert expected | {"index.html", "style.css", "editor.js", "shaping.js", "typfont.zip"} <= set(archive.namelist())
        assert archive.testzip() is None
        css = archive.read("style.css")
        for stem in FONTS.values():
            assert b64encode(archive.read(stem + ".woff2")) in css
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


def check_ink(page):
    """Detect engines that report correct advances but flatten all y offsets."""
    page.evaluate("""() => {
      const sample = document.createElement('div');
      sample.id = 'ink';
      sample.style.cssText = 'color:black;background:white;width:240px;text-align:center;font:100px/3 TypFont';
      sample.textContent = '$a/b$';
      document.body.append(sample);
    }""")
    ink = page.locator("#ink")
    png = b64encode(ink.screenshot()).decode("ascii")
    # Decode the screenshot in the browser, without a separate image library.
    bands = page.evaluate("""async png => {
      const image = new Image();
      image.src = 'data:image/png;base64,' + png;
      await image.decode();
      const canvas = document.createElement('canvas');
      const w = canvas.width = image.width;
      const h = canvas.height = image.height;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(image, 0, 0);
      const pixels = ctx.getImageData(0, 0, w, h).data;
      const bands = [];
      // Firefox rounds fractional screenshot edges outwards by a pixel.
      for (let y = 1; y < h - 1; y++) {
        let count = 0;
        for (let x = 0; x < w; x++) count += pixels[4 * (w * y + x)] < 160;
        if (!count) continue;
        if (!bands.length || y > bands.at(-1).end + 1) bands.push({ start: y });
        bands.at(-1).end = y;
      }
      return bands;
    }""", png)
    ink.evaluate("node => node.remove()")
    if len(bands) == 1 and bands[0]["end"] - bands[0]["start"] < 80:
        # WPE WebKit on Linux paints the fraction on one baseline. Expose
        # editable source and a clear message in place of misleading math.
        assert page.context.browser.browser_type.name == "webkit", bands
        page.get_by_role("alert").filter(has_text="stacked symbols").wait_for()
        assert page.locator("#typeset").is_disabled()
        assert page.locator("#source").is_checked()
        print("WebKit flattened vertical offsets. Verified the source-only fallback.")
        return False
    assert len(bands) == 3, bands  # numerator, bar, denominator
    assert bands[1]["end"] - bands[1]["start"] < 8, bands
    assert bands[2]["end"] - bands[0]["start"] > 85, bands
    assert page.locator("#typeset").is_enabled()
    return True


def check_examples(page):
    """Verify the shipped previews, including any generated shaping hints."""
    examples = page.locator(".samples > div").evaluate_all("""samples => samples.map(card => {
        const preview = card.querySelector('span');
        preview.style.cssText = 'width:max-content;font-size:100px';
        const width = (preview.querySelector('i') || preview).getBoundingClientRect().width;
        preview.removeAttribute('style');
        return [card.querySelector('code').textContent, width];
    })""")
    for source, width in examples:
        expected = shape(source)[1] * 100 / face.upem
        assert abs(width - expected) < 1, (source, width, expected)


def check_sharing(page, url):
    editor = page.locator("#formula")
    value = '$\n α &= 1 + 2 \\\n β &= 3\n$'
    editor.fill(value)
    original_url = page.url
    page.locator("#share").click()
    page.get_by_role("status").filter(has_text="Link copied").wait_for()
    link = page.evaluate("navigator.clipboard.readText()")
    assert page.url == original_url and link.startswith(url + "#typst=")
    assert unquote(urlsplit(link).fragment.split("=", 1)[1]) == value
    # Test a fresh page load, not only same-page navigation.
    other = page.context.new_page()
    other.goto(link)
    assert other.locator("#formula").input_value() == value
    other.evaluate("document.fonts.ready")
    assert other.locator(".joined-label").is_visible() == other.locator("#typeset").is_enabled()
    other.goto(url + "#typst=%ZZ")
    other.get_by_role("status").filter(has_text="invalid").wait_for()
    assert other.locator("#formula").input_value() == value
    other.goto(url + "#typst=" + "x" * 4097)
    other.get_by_role("status").filter(has_text="too long").wait_for()
    assert other.locator("#formula").input_value() == value
    untrusted = '</textarea><svg id="injected" onload="window.executed = true"></svg>'
    other.goto(url + "#typst=" + quote(untrusted, safe=""))
    other.wait_for_function("text => document.querySelector('#formula').value === text", arg=untrusted)
    assert other.locator("#mirror").text_content().removeprefix("\uFE0E") == untrusted
    assert not other.locator("#injected").count()
    assert not other.evaluate("window.executed")
    other.close()


def check_families(page, url, supported):
    """Compare actual WOFF2 advances against each desktop sibling."""
    select = page.get_by_role("combobox", name="Base font")
    editor = page.locator("#formula")
    assert select.input_value() == "libertinus"
    assert page.locator("#compare").is_hidden()

    # Preserve the original text, selection and all rendered examples.
    initial = "A *bold* and _italic_ word"
    editor.fill(initial)
    editor.evaluate("el => el.setSelectionRange(2, 8)")
    select.select_option("inter")
    page.wait_for_selector('#editor[aria-busy="false"]')
    assert editor.input_value() == initial
    assert editor.evaluate("el => [el.selectionStart, el.selectionEnd]") == [2, 8]
    assert "TypFontInter" in page.locator(".samples span").first.evaluate("el => getComputedStyle(el).fontFamily")
    assert page.locator("#desktop").get_attribute("href") == "./typfont-inter.otf"
    assert page.locator("#web").get_attribute("href") == "./typfont-inter.woff2"
    assert page.locator("#web-file").inner_text() == "typfont-inter.woff2"
    assert page.locator("#installed-family").inner_text() == "TypFont Inter"

    page.locator("#compare-toggle").click()
    assert page.locator("#compare-toggle").get_attribute("aria-expanded") == "true"
    assert page.locator("#compare-title").evaluate("el => el === document.activeElement")
    page.locator("#specimens .rendering").nth(3).wait_for()
    page.wait_for_selector("#specimens .rendering[hidden]", state="detached")
    assert page.locator('#specimens article[data-variant="inter"] button').is_disabled()
    text = "Rate $a/b$"
    editor.fill(text)
    for variant, stem in FONTS.items():
        card = page.locator(f'article[data-variant="{variant}"]')
        if not supported:
            assert card.locator(".comparison-ink").is_hidden()
            assert card.locator(".specimen").is_visible()
            continue
        ink = card.locator(".comparison-ink")
        assert ink.text_content().removeprefix("\uFE0E") == text
        font = hb.Font(hb.Face(hb.Blob.from_file_path(f"dist/{stem}.otf")))
        for element in (ink, card.locator(".specimen")):
            value = element.text_content().removeprefix("\uFE0E")
            buf = hb.Buffer()
            buf.add_str(value)
            buf.guess_segment_properties()
            hb.shape(font, buf)
            advance = sum(p.x_advance for p in buf.glyph_positions) * 100 / font.face.upem
            width = element.evaluate("""el => {
              const original = el.style.cssText;
              el.style.cssText = 'width:max-content;font-size:100px';
              const w = (el.querySelector('i') || el).getBoundingClientRect().width;
              el.style.cssText = original;
              return w;
            }""")
            assert abs(advance - width) < 1, (variant, value, width, advance)
    page.set_viewport_size({"width": 320, "height": 720})
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.locator('[data-variant="jetbrains-mono"] button').click()
    page.wait_for_selector('#editor[aria-busy="false"]')
    assert select.input_value() == "jetbrains-mono"
    assert editor.input_value() == text
    assert page.locator("#web-file").inner_text() == "typfont-jetbrains-mono.woff2"
    page.locator("#close-compare").click()
    assert page.locator("#compare").is_hidden()
    assert page.locator("#compare-toggle").get_attribute("aria-expanded") == "false"
    assert page.locator("#compare-toggle").evaluate("el => el === document.activeElement")
    page.set_viewport_size({"width": 1280, "height": 800})

    # Ampersands inside the source cannot change the selected family.
    text = 'A &font=classic $x^2$'
    editor.fill(text)
    page.locator("#share").click()
    page.get_by_role("status").filter(has_text="Link copied").wait_for()
    link = page.evaluate("navigator.clipboard.readText()")
    assert link == url + "#typst=" + quote(text, safe="") + "&font=jetbrains-mono"
    other = page.context.new_page()
    other.goto(link)
    other.wait_for_selector('#editor[aria-busy="false"]')
    assert other.locator("#variant").input_value() == "jetbrains-mono"
    assert other.locator("#formula").input_value() == text
    other.goto(url + "#typst=ignored&font=unknown")
    other.get_by_role("status").filter(has_text="unknown font").wait_for()
    assert other.locator("#formula").input_value() == text
    other.close()
    select.select_option("libertinus")
    page.wait_for_selector('#editor[aria-busy="false"]')


def run(browser, url):
    name = browser.browser_type.name
    native_clipboard = name == "chromium"
    context = browser.new_context(viewport={"width": 1440, "height": 960})
    if native_clipboard:
        context.grant_permissions(["clipboard-read", "clipboard-write"])
    else:
        # Granting arbitrary clipboard reads is Chromium-specific in Playwright.
        context.add_init_script("""{
          let text;
          Object.defineProperty(navigator, 'clipboard', { configurable: true,
            value: { writeText: async s => { text = s; }, readText: async () => text }
          });
        }""")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    font_requests = []
    page.on("request", lambda request: font_requests.append(request.url)
            if request.resource_type == "font" else None)
    page.goto(url)
    page.wait_for_selector('#editor[aria-busy="false"]')
    page.evaluate("document.fonts.ready")
    assert set(font_requests) == {url + "typfont.woff2"}, font_requests
    assert page.evaluate("document.fonts.check('32px TypFont')")
    supported = check_ink(page)
    if supported:
        check_examples(page)
    split = page.locator("#editor.split").count() > 0
    editor = page.locator("#formula")
    rendered = page.locator("#mirror") if split else editor
    default = editor.input_value()
    assert default.startswith("$x = ")
    for width in (1440, 900, 390, 320):
        page.set_viewport_size({"width": width, "height": 960})
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), width
        assert editor.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), width
        assert rendered.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), width
        if width in (1440, 390):
            prefix = "" if name == "chromium" else f"{name}-"
            page.screenshot(path=f"dist/{prefix}playground-{width}.png", full_page=True)

    page.set_viewport_size({"width": 1280, "height": 800})
    if supported:
        # A four-row matrix is taller than the editor's normal line box.
        editor.fill("$mat(1,2;3,4;5,6;7,8)$")
        assert rendered.evaluate("el => el.clientHeight >= 5 * parseFloat(getComputedStyle(el).fontSize)")
    # A stacked fraction without the final $ is wider. Compare the pixels of
    # a keyboard edit to a fresh render to detect stale incremental shaping.
    editor.fill("")
    editor.press_sequentially("$a/b")
    editor.blur()
    incomplete = rendered.screenshot()
    editor.press("End")
    editor.press_sequentially("$")
    editor.blur()
    complete = rendered.screenshot()
    assert editor.input_value() == "$a/b$"
    assert complete != incomplete
    editor.press("End")
    editor.press("Backspace")
    editor.blur()
    assert rendered.screenshot() == incomplete
    editor.fill("$a/b$")
    editor.blur()
    assert rendered.screenshot() == complete

    # Native copying, independent of the site's copy button.
    if native_clipboard:
        editor.select_text()
        editor.press("Control+c")
        assert page.evaluate("navigator.clipboard.readText()") == "$a/b$"
    page.get_by_text("Source", exact=True).click()
    assert editor.input_value() == "$a/b$"
    assert "TypFont" not in editor.evaluate("e => getComputedStyle(e).fontFamily")
    examples = page.locator(".samples > div").all()
    assert len(examples) >= 15
    editor.fill("$x ∈ ℝ$")
    for sample in examples:
        sample.locator("button").click()
        value = sample.locator("code").inner_text()
        assert editor.input_value() == value and page.locator("#typeset").is_checked() == supported
        assert page.locator("#mirror").text_content().removeprefix("\uFE0E") == value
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
    assert page.locator("#mirror").text_content().removeprefix("\uFE0E") == original
    assert page.locator(".joined-label").is_visible() == supported
    page.locator("#copy").click()
    page.wait_for_function("document.querySelector('[role=status]').textContent === 'Source copied'")
    assert page.evaluate("navigator.clipboard.readText()") == block
    page.get_by_role("button", name="Try aligned steps").click()
    assert editor.input_value() == original
    assert page.locator("#typeset").is_checked() == supported
    assert page.locator(".joined-label").is_hidden()
    page.locator("#restore").click()
    assert editor.input_value() == block
    for text in ('$"two\nlines"$', "$a$\n$b$"):
        editor.fill(text)
        assert page.locator("#mirror").inner_text().replace("\uFE0E", "") == text
    check_sharing(page, url)
    check_families(page, url, supported)
    # Simulate a browser denying clipboard access. Both fallbacks must
    # select clean text for the browser's own Copy command.
    page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: undefined})")
    page.locator("#share").click()
    assert page.locator("#link-field").input_value().startswith(url + "#typst=")
    page.locator("#copy").click()
    assert editor.evaluate("el => !el.selectionStart && el.selectionEnd === el.value.length")
    assert not errors, errors
    context.close()

    # Run the same finder and embedded font without an HTTP server.
    with TemporaryDirectory() as folder, ZipFile("dist/typfont-demo.zip") as archive:
        archive.extractall(folder)
        local = browser.new_page()
        requests = []
        local.on("request", lambda request: requests.append(request.url))
        local.goto((Path(folder) / "index.html").as_uri())
        local.evaluate("document.fonts.ready")
        assert local.evaluate("document.fonts.check('32px TypFont')")
        assert local.locator("#share").is_hidden()
        local.locator("#variant").select_option("classic")
        local.wait_for_selector('#editor[aria-busy="false"]')
        assert local.evaluate("document.fonts.check('32px TypFontClassic')")
        assert local.locator("#desktop").get_attribute("href") == "./typfont-classic.otf"
        local.locator("#compare-toggle").click()
        local.wait_for_selector("#specimens .rendering[hidden]", state="detached")
        assert local.locator("#specimens .rendering:visible").count() == len(FONTS)
        check_finder(local)
        assert all(urlsplit(request).scheme in {"file", "data"} for request in requests), requests
        local.close()

    # In a no-script page, verify real shaping rather than mere font loading.
    raw = browser.new_page(java_script_enabled=False)
    # Firefox suppresses promise continuations when scripts are disabled.
    # Poll synchronously while the browser decodes the downloaded font.
    raw.goto(url)
    deadline = monotonic() + 30
    while not raw.evaluate("document.fonts.check('40px TypFont')"):
        if monotonic() > deadline:
            raise AssertionError("Font did not load on the no-script page")
        sleep(0.1)
    width, plain = raw.evaluate("""() => {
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
    # In engines that size multi-word runs from source, exercise the
    # adapted preview instead of expecting raw DOM measurements to match.
    if split or not supported:
        pairs = [("$a/b$", "$frac(a,b)$"), ("$x^2$", "$x^(2)$")]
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
    blocked.locator("#variant").select_option("classic")
    blocked.wait_for_selector('#editor[aria-busy="false"]')
    assert blocked.locator("#typeset").is_enabled() == supported
    assert blocked.locator("#formula").input_value() == "$x_i^2$"
    blocked.close()


if __name__ == "__main__":
    check_downloads()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="_site")) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                for name in os.getenv("BROWSERS", "chromium").split(","):
                    name = name.strip()
                    if name not in {"chromium", "webkit", "firefox"}:
                        raise ValueError(f"Unknown browser {name!r}")
                    executable = os.getenv("CHROMIUM") if name == "chromium" else None
                    browser = playwright[name].launch(executable_path=executable)
                    try:
                        run(browser, f"http://127.0.0.1:{server.server_port}/")
                        print(f"Playground passed in {name} {browser.version}")
                    finally:
                        browser.close()
        finally:
            server.shutdown()
