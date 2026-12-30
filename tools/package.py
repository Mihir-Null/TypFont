"""Assemble the downloads and a portable playground with only local assets."""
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
                    "sources/*.txt", "pyproject.toml", "uv.lock"):
        for path in sorted(Path(".").glob(pattern)):
            archive.write(path, "source/" + str(path))

# Copy a known list of files. Keep unrelated local files out of the demo zip.
assets = sorted(p for p in Path("site").iterdir() if p.suffix in {".html", ".js", ".css", ".svg"})
site.mkdir(exist_ok=True)
with ZipFile(out / "typfont-demo.zip", "w", ZIP_DEFLATED) as archive:
    for path in assets + fonts + docs + [bundle]:
        shutil.copyfile(path, site / path.name)
        archive.write(path, path.name)
print("Open _site/index.html or extract dist/typfont-demo.zip")
