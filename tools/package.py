"""Assemble the downloads and a portable playground with only local assets."""
from base64 import b64encode
from html import escape
import json
import os
import time
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

sys.path.insert(0, str(Path("src").resolve()))
from typst_symbols import symbol_index
from browser_runtime import render
from preview_runtime import font_pack, runtime
from build import verify_sources


class Archive(ZipFile):
    """For a given commit, package identical bytes for Pages and GitHub."""
    def add(self, path, name=None, data=None):
        epoch = int(os.getenv("SOURCE_DATE_EPOCH", time.time()))
        info = ZipInfo(name or path.as_posix(), time.gmtime(epoch)[:6])
        info.external_attr = 0o100644 << 16
        self.writestr(info, path.read_bytes() if data is None else data, compress_type=ZIP_DEFLATED)


out = Path("dist")
site = Path("_site")
verify_sources()
stems = ("typfont", "typfont-classic", "typfont-inter", "typfont-jetbrains-mono")
fonts = [out / f"{stem}.{ext}" for stem in stems for ext in ("otf", "woff2")]
harfbuzz, notices = runtime()
custom = out / "typfont-custom.html"
custom.write_text(Path("site/custom.html").read_text()
                  .replace("/* shaping probe */", harfbuzz + Path("site/shaping.js").read_text())
                  .replace("<!-- preview notices -->", escape(notices))
                  .replace("<!-- runtime -->", render()))
licenses = {f"{p.parent.name}-{p.name}": p for p in sorted(Path("sources").glob("*/*.txt"))}
docs = [Path(name) for name in ("README.md", "LICENSE", "NOTICE.md",
                                "sources/GUST-FONT-LICENSE.txt", "sources/LPPL-1.3c.txt")]
bundle = out / "typfont.zip"
with Archive(bundle, "w", ZIP_DEFLATED) as archive:
    archive.add(Path("HarfBuzz-LICENSE.txt"), data=notices)
    for path in fonts + docs:
        archive.add(path, path.name)
    # Include the inputs to the font build as well as the installation files.
    for pattern in ("src/*.py", "src/*.json", "sources/*/*.otf", "sources/README.md",
                    "sources/*.txt", "sources/*/*.txt", "sources/*/*.ttf", "sources/SHA256SUMS",
                    "examples/*.toml", "tools/*.js", "docs/editor.png", "docs/*.md", "docs/releases/*.md",
                    "tools/*.py", "tests/*.py", "site/*.html", "site/*.css", "site/*.js",
                    "site/*.svg", "Makefile", "pyproject.toml", "uv.lock"):
        for path in sorted(Path(".").glob(pattern)):
            archive.add(path)

# Copy a known list of files. Keep unrelated local files out of the demo zip.
assets = sorted(p for p in Path("site").iterdir() if p.name != "custom.html" and p.suffix in {".html", ".js", ".css", ".svg"})
site.mkdir(exist_ok=True)
with Archive(out / "typfont-demo.zip", "w", ZIP_DEFLATED) as archive:
    for name, data in [("harfbuzz.js", harfbuzz), ("HarfBuzz-LICENSE.txt", notices)]:
        (site / name).write_text(data)
        archive.add(site / name, name, data)
    for font in fonts:
        if font.suffix == ".otf":
            path = site / (font.stem + "-preview.js")
            path.write_text(font_pack(font))
            archive.add(path, path.name)
    for name, path in {**licenses, "custom.html": custom}.items():
        shutil.copyfile(path, site / name)
        archive.add(path, name)
    for path in assets + fonts + docs + [bundle]:
        shutil.copyfile(path, site / path.name)
        if path.name == "style.css":
            # Some browsers restrict font requests between file: URLs.
            # Only the offline stylesheet needs a self-contained font.
            css = path.read_text()
            for web in fonts:
                if web.suffix == ".woff2":
                    encoded = b64encode(web.read_bytes()).decode("ascii")
                    css = css.replace("./" + web.name, "data:font/woff2;base64," + encoded)
            archive.add(path, path.name, css)
        elif path.name == "index.html":
            # Inline data works over file: URLs too. Escape HTML tag openers
            # in shorthands such as <=> inside the JSON script element.
            index = json.dumps(symbol_index(), ensure_ascii=False).replace("<", r"\u003c")
            html = path.read_text().replace("<!-- symbol index -->", index)
            (site / path.name).write_text(html)
            archive.add(path, path.name, "".join(line for line in html.splitlines(True) if 'rel="preload"' not in line))
        else:
            archive.add(path, path.name)
    archive.add(Path("docs/editor.png"))
print("Open _site/index.html or extract dist/typfont-demo.zip")
