"""Exercise the standalone custom font compiler from file: with Chromium offline."""
from io import BytesIO
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
import uharfbuzz as hb


FAMILY = "TypFont Sample"
INTER = Path("sources/inter")
MONO = Path("sources/jetbrains")
LICENSES = [INTER / "OFL.txt", MONO / "OFL.txt"]
# Source file, typed markup, expected text slot, configured scale.
STYLES = {
    "regular": (INTER / "Inter-Regular.otf", "H", "t_0048", 1.125),
    "italic": (INTER / "Inter-Italic.otf", "_H_", "tit_0048", 1.125),
    "bold": (INTER / "Inter-Bold.otf", "*H*", "tbf_0048", 1.125),
    "heading": (MONO / "JetBrainsMono-Bold.ttf", "= H", "h0_0048", 1.125 * 1.3),
    "code": (MONO / "JetBrainsMono-Regular.ttf", "`H`", "tt_0048", .75),
}


def check_downloads(folder):
    notice = (folder / "NOTICE.txt").read_text(encoding="utf-8")
    assert all(credit in notice for credit in (FAMILY, "TexFont", "GUST Font License"))
    for name in ("GUST-FONT-LICENSE.txt", "LPPL-1.3c.txt"):
        assert (Path("sources") / name).read_text(encoding="utf-8").strip() in notice, name
    with TTFont(folder / "typfont-custom.otf") as desktop, TTFont(folder / "typfont-custom.woff2") as web:
        assert desktop.flavor is None and web.flavor == "woff2"
        for table in ("name", "cmap", "hmtx", "CFF ", "GDEF", "GSUB", "GPOS"):
            assert desktop.getTableData(table) == web.getTableData(table), table
        assert desktop["name"].getDebugName(1) == FAMILY
        for path in LICENSES:
            terms = path.read_text(encoding="utf-8").strip()
            assert terms in notice and terms in desktop["name"].getDebugName(13), path

    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(folder / "typfont-custom.otf"))))

    def shape(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        return {font.glyph_to_string(g.codepoint).removeprefix("piece_"): p
                for g, p in zip(buf.glyph_infos, buf.glyph_positions)}

    for path, text, slot, scale in STYLES.values():
        with TTFont(path) as original:
            advance = original["hmtx"][original.getBestCmap()[ord("H")]][0]
            expected = round(advance * scale * font.face.upem / original["head"].unitsPerEm)
        assert shape(text)[slot].x_advance == expected, text
    fraction = shape("$a/b$")
    assert fraction["g1_a"].y_offset > 0 > fraction["g1_b"].y_offset
    assert any(name.startswith("bar_") for name in fraction)


def check_guardrails(page):
    regular = page.locator("#regular")
    license_input = page.locator("#license")
    submit = page.locator("#build")

    def required(field):
        submit.click()
        assert field.evaluate("input => input.validity.valueMissing")
        assert page.locator("#result").is_hidden() and submit.is_enabled()

    def rejected(reason=None):
        submit.click()
        page.wait_for_selector("#build:enabled", timeout=90000)
        status = page.get_by_role("status").inner_text()
        assert status and page.locator("#status.error").is_visible(), status
        if reason:
            assert reason.lower() in status.lower(), status
        assert page.locator("#result").is_hidden()

    required(regular)
    regular.set_input_files(STYLES["regular"][0])
    required(license_input)
    license_input.set_input_files({"name": "large.txt", "mimeType": "text/plain", "buffer": b"x" * 48001})
    required(page.locator("#rights"))
    page.locator("#rights").check()
    rejected("48 KB")
    # TextDecoder's error message varies between browsers.
    for data, reason in ((b"\xff\xfe", None), (b" \n", "UTF-8")):
        license_input.set_input_files({"name": "bad.txt", "mimeType": "text/plain", "buffer": data})
        rejected(reason)
    license_input.set_input_files(LICENSES)
    # Exercise the Python checks inside the real worker as well as HTML validation.
    with TTFont(STYLES["code"][0]) as restricted:
        restricted["OS/2"].fsType = 2
        data = BytesIO()
        restricted.save(data)
    regular.set_input_files({"name": "restricted.ttf", "mimeType": "font/ttf", "buffer": data.getvalue()})
    rejected("fsType")
    regular.set_input_files(STYLES["regular"][0])
    page.locator("#family").fill("TypFont Classic")
    rejected("reserved")
    page.locator("#family").fill(FAMILY)
    submit.click()
    page.locator("#cancel").click()
    assert submit.is_enabled() and page.locator("#result").is_hidden()
    assert "cancelled" in page.get_by_role("status").inner_text()


def run(browser, folder):
    # Copy just the HTML out of the distribution, without any sibling assets.
    standalone = Path(shutil.copy("dist/typfont-custom.html", folder))
    with ZipFile("dist/typfont-demo.zip") as demo:
        assert demo.read("custom.html") == standalone.read_bytes() == Path("_site/custom.html").read_bytes()
    url = standalone.as_uri()
    context = browser.new_context(offline=True, accept_downloads=True)
    requests, errors = [], []
    context.on("request", lambda request: requests.append(request.url))
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    assert not page.evaluate("navigator.onLine")
    csp = page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content")
    assert "connect-src 'none'" in csp
    check_guardrails(page)
    page.locator("#settings summary").click()
    for role, (path, *_) in STYLES.items():
        page.locator("#" + role).set_input_files(path)
    page.locator("#headings").fill("1.3, 1.1, 1")
    page.locator("#text_scale").fill("1.125")
    page.locator("#code_scale").fill("0.75")
    page.locator("#build").click()
    page.locator("#status.error, #preview:not([hidden])").first.wait_for(timeout=240000)
    assert page.locator("#preview").is_visible(), page.get_by_role("status").inner_text()
    assert page.locator("#title").inner_text() == FAMILY
    assert page.evaluate("document.fonts.check('28px LocalPreview')")
    downloads = {"otf": "typfont-custom.otf", "woff2": "typfont-custom.woff2", "notice": "NOTICE.txt"}
    for key, filename in downloads.items():
        with page.expect_download() as event:
            page.locator("#" + key).click()
        assert event.value.suggested_filename == filename
        event.value.save_as(folder / filename)
    page.locator("#family").fill("Another family")
    assert page.locator("#result").is_hidden()
    assert not errors, errors
    external = [u for u in requests if urlsplit(u).scheme not in {"data", "blob"}]
    assert external == [url], external
    context.close()
    check_downloads(folder)


if __name__ == "__main__":
    with sync_playwright() as playwright, TemporaryDirectory() as directory:
        chromium = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        try:
            run(chromium, Path(directory))
            print(f"Offline custom generator passed in Chromium {chromium.version}")
        finally:
            chromium.close()
