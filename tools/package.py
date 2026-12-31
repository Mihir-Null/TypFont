"""Assemble the downloads and a portable playground with only local assets."""
from base64 import b64encode
import json
import os
import time
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

sys.path.insert(0, str(Path("src").resolve()))
from typst_symbols import symbol_index


class Archive(ZipFile):
    """For a given commit, package identical bytes for Pages and GitHub."""
    def add(self, path, name=None, data=None):
        epoch = int(os.getenv("SOURCE_DATE_EPOCH", time.time()))
        info = ZipInfo(name or path.as_posix(), time.gmtime(epoch)[:6])
        info.external_attr = 0o100644 << 16
        self.writestr(info, path.read_bytes() if data is None else data, compress_type=ZIP_DEFLATED)


out = Path("dist")
site = Path("_site")
fonts = [out / name for name in ("typfont.otf", "typfont.woff2")]
docs = [Path(name) for name in ("README.md", "LICENSE", "NOTICE.md",
                                "sources/GUST-FONT-LICENSE.txt", "sources/LPPL-1.3c.txt")]
bundle = out / "typfont.zip"
with Archive(bundle, "w", ZIP_DEFLATED) as archive:
    for path in fonts + docs:
        archive.add(path, path.name)
    # Include the inputs to the font build as well as the installation files.
    for pattern in ("src/*.py", "src/*.json", "sources/*/*.otf", "sources/README.md",
                    "sources/*.txt", "docs/editor.png", "docs/*.md", "docs/releases/*.md",
                    "tools/*.py", "tests/*.py", "site/*.html", "site/*.css", "site/*.js",
                    "site/*.svg", "Makefile", "pyproject.toml", "uv.lock"):
        for path in sorted(Path(".").glob(pattern)):
            archive.add(path)

# Copy a known list of files. Keep unrelated local files out of the demo zip.
assets = sorted(p for p in Path("site").iterdir() if p.suffix in {".html", ".js", ".css", ".svg"})
site.mkdir(exist_ok=True)
with Archive(out / "typfont-demo.zip", "w", ZIP_DEFLATED) as archive:
    for path in assets + fonts + docs + [bundle]:
        shutil.copyfile(path, site / path.name)
        if path.name == "style.css":
            # Some browsers restrict font requests between file: URLs.
            # Only the offline stylesheet needs a self-contained font.
            encoded = b64encode(fonts[1].read_bytes()).decode("ascii")
            css = path.read_text().replace("./typfont.woff2", "data:font/woff2;base64," + encoded)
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
