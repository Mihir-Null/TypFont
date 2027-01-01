"""Package pinned HarfBuzz for browsers that ignore vertical glyph offsets."""

from base64 import b64encode
from io import BytesIO
import json
import tarfile
import zlib

from browser_runtime import cached, CACHE, DOWNLOADS

ARCHIVE = "harfbuzzjs-1.6.4.tgz"


def runtime():
    """Bundle the npm module for dynamic import over both HTTPS and file:."""
    CACHE.mkdir(parents=True, exist_ok=True)
    data = cached(ARCHIVE, f"https://registry.npmjs.org/harfbuzzjs/-/{ARCHIVE}",
                  "79451cab97566a87d0d9ed21127bea01e87361f8d8dbf76256cb018b05fdcfd0")
    copyright_hb = cached("HarfBuzz-COPYING",
                          "https://raw.githubusercontent.com/harfbuzz/harfbuzz/15.0.0/COPYING",
                          "ba8f810f2455c2f08e2d56bb49b72f37fcf68f1f4fade38977cfd7372050ad64")
    emscripten = cached("Emscripten-LICENSE", *DOWNLOADS["Emscripten-LICENSE"])
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        def read(name):
            return archive.extractfile("package/" + name).read()

        notices = b"\n\n".join([read("LICENSE"), copyright_hb, emscripten]).decode()
        loader = read("dist/harfbuzz.js").decode().removesuffix("\n").removesuffix("export default createHarfBuzz;")
        api = read("dist/index.mjs").decode()
        wasm = b64encode(read("dist/harfbuzz.wasm")).decode("ascii")

    # The blob module has no relative URL for a sibling JS or wasm file.
    api = api.replace('import createHarfBuzz from "./harfbuzz.js";', loader)
    api = api.replace("init(await createHarfBuzz());", """
        const wasmBinary = Uint8Array.from(atob('%s'), c => c.charCodeAt(0));
        init(await createHarfBuzz({ wasmBinary, locateFile: name => name }));
    """ % wasm)
    source = json.dumps(api).replace("<", r"\u003c")
    script = f"""/* harfbuzzjs 1.6.4 and HarfBuzz 15.0.0
{notices}
*/
window.TypFontLoadHarfBuzz = async () => {{
  const url = URL.createObjectURL(new Blob([{source}], {{type: 'text/javascript'}}));
  try {{ return await import(url); }} finally {{ URL.revokeObjectURL(url); }}
}};
"""
    return script, notices


def font_pack(otf):
    """A compressed local script avoids file: restrictions on fetching OTFs."""
    packed = b64encode(zlib.compress(otf.read_bytes(), level=6)).decode("ascii")
    return f'window.TypFontPreview.packs["{otf.stem}"] = "{packed}";\n'
