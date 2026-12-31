"""Embed a self-contained custom font compiler in the standalone HTML page."""
from base64 import b64encode
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import tarfile
import time
from urllib.request import urlopen
from zipfile import ZipFile
import zlib


CACHE = Path("dist/.runtime")
PYODIDE = "0.29.3"
ARCHIVE = f"pyodide-{PYODIDE}.tgz"
# The Pyodide archive pins its own binary extension wheels in pyodide-lock.json.
DOWNLOADS = {
    ARCHIVE: (
        f"https://registry.npmjs.org/pyodide/-/{ARCHIVE}",
        "924f3167d6bf5e553bda392615eaa82edd82a9cffc32a1cc49853a926b148c5c",
    ),
    "fonttools.whl": (
        "https://files.pythonhosted.org/packages/43/ef/3575cacafe63d7d78b639e815bb3637cd0a66c6365efc5aed636a92cdb12/fonttools-4.69.1-py3-none-any.whl",
        "20e9dfac71694d9eeae48bb53c877bdf43b914794d69a769940728a1929cc835",
    ),
    "Pyodide-LICENSE": (
        f"https://raw.githubusercontent.com/pyodide/pyodide/{PYODIDE}/LICENSE",
        "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5",
    ),
    "CPython-LICENSE": (
        "https://raw.githubusercontent.com/python/cpython/v3.13.2/LICENSE",
        "78b12c3a81360b357002334f0e70ea0e92eebf7a9b358805c03c48484945f3bb",
    ),
    "Emscripten-LICENSE": (
        "https://raw.githubusercontent.com/emscripten-core/emscripten/4.0.9/LICENSE",
        "620a78084fc7ca97c0b5dea9abf891f3ffcadfdbf305276f099c9c4e12fc1d86",
    ),
}
INPUTS = (
    "src/variants.py",
    "sources/GUST-FONT-LICENSE.txt",
    "sources/LPPL-1.3c.txt",
    "sources/dejavu/DejaVuSansMono.ttf",
    "sources/dejavu/LICENSE.txt",
    "sources/libertinus/OFL.txt",
)
NOTICES = (
    "LICENSE",
    "NOTICE.md",
    "sources/GUST-FONT-LICENSE.txt",
    "sources/LPPL-1.3c.txt",
    "sources/dejavu/LICENSE.txt",
    "sources/libertinus/OFL.txt",
)


def cached(name, url, digest):
    """Authenticate every input, including during a network-free rebuild."""
    path = CACHE / name
    if path.exists():
        data = path.read_bytes()
    else:
        for attempt in range(3):
            try:
                with urlopen(url, timeout=60) as response:
                    data = response.read()
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {name}. Check {path} against {url}.")
    if not path.exists():
        path.write_bytes(data)
    return data


def render():
    """Return the license notices, worker and in-memory files for custom.html."""
    CACHE.mkdir(parents=True, exist_ok=True)
    downloads = {k: cached(k, *v) for k, v in DOWNLOADS.items()}
    with tarfile.open(fileobj=BytesIO(downloads[ARCHIVE]), mode="r:gz") as package:
        def read(name):
            return package.extractfile("package/" + name).read()

        # Concatenation avoids importing scripts from a file: or blob: base URL.
        worker = "\n".join([read("pyodide.js").decode(), read("pyodide.asm.js").decode(),
                            Path("tools/custom-worker.js").read_text(encoding="utf-8")])
        assets = {k: read(k) for k in ("pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")}
    brotli = json.loads(assets["pyodide-lock.json"])["packages"]["brotli"]
    wheel = brotli["file_name"]
    url = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/{wheel}"
    assets[wheel] = cached("brotli.whl", url, brotli["sha256"])
    assets["fonttools.whl"] = downloads["fonttools.whl"]
    assets.update({filename: Path(filename).read_bytes() for filename in INPUTS})
    assets["classic.zlib"] = zlib.compress(Path("dist/typfont-classic.otf").read_bytes(), level=9)

    notices = {name: Path(name).read_bytes() for name in NOTICES}
    notices.update({k: data for k, data in downloads.items() if k.endswith("-LICENSE")})
    for filename in ("fonttools.whl", wheel):
        with ZipFile(BytesIO(assets[filename])) as archive:
            for path in archive.namelist():
                if ".dist-info/licenses/" in path and not path.endswith("/"):
                    notices[path] = archive.read(path)
    details = ['<details><summary>Offline compiler licenses</summary>',
               f'<p>Pyodide {PYODIDE} is provided under MPL 2.0. '
               f'<a href="https://github.com/pyodide/pyodide/tree/{PYODIDE}">Pyodide source</a></p>']
    for name, data in notices.items():
        details.append(f"<h3>{escape(name)}</h3><pre>{escape(data.decode())}</pre>")
    details.append("</details>")
    payload = {"worker": worker, "assets": {k: b64encode(v).decode("ascii") for k, v in assets.items()}}
    safe = json.dumps(payload, separators=(",", ":")).replace("<", r"\u003c")
    details.append(f'<script id="runtime" type="application/json">{safe}</script>')
    return "\n".join(details)
