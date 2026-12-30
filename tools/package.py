"""Assemble the downloads and a portable playground with only local assets."""
from base64 import b64encode
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

out = Path("dist")
site = Path("_site")
fonts = [out / name for name in ("typfont.otf", "typfont.woff2")]
docs = [Path(name) for name in ("README.md", "LICENSE", "NOTICE.md",
                                "sources/GUST-FONT-LICENSE.txt", "sources/LPPL-1.3c.txt")]
bundle = out / "typfont.zip"
with ZipFile(bundle, "w", ZIP_DEFLATED) as archive:
    for path in fonts + docs:
        archive.write(path, path.name)
    # Include the inputs to the font build as well as the installation files.
    for pattern in ("src/*.py", "src/*.json", "sources/*/*.otf", "sources/README.md",
                    "sources/*.txt", "docs/editor.png", "pyproject.toml", "uv.lock"):
        for path in sorted(Path(".").glob(pattern)):
            archive.write(path)

# Copy a known list of files. Keep unrelated local files out of the demo zip.
assets = sorted(p for p in Path("site").iterdir() if p.suffix in {".html", ".js", ".css", ".svg"})
site.mkdir(exist_ok=True)
with ZipFile(out / "typfont-demo.zip", "w", ZIP_DEFLATED) as archive:
    for path in assets + fonts + docs + [bundle]:
        shutil.copyfile(path, site / path.name)
        if path.name == "style.css":
            # Some browsers restrict font requests between file: URLs.
            # Only the offline stylesheet needs a self-contained font.
            encoded = b64encode(fonts[1].read_bytes()).decode("ascii")
            css = path.read_text().replace("./typfont.woff2", "data:font/woff2;base64," + encoded)
            archive.writestr(path.name, css)
        elif path.name == "index.html":
            html = path.read_text()
            archive.writestr(path.name, "".join(line for line in html.splitlines(True) if 'rel="preload"' not in line))
        else:
            archive.write(path, path.name)
    archive.write("docs/editor.png")
print("Open _site/index.html or extract dist/typfont-demo.zip")
