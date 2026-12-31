// One job per dedicated worker. Pyodide and its module factory are prepended
// at build time. No runtime scripts, wheels or font files leave this document.
self.onmessage = async ({ data: { assets, files, config } }) => {
  self.onmessage = null;
  const report = status => self.postMessage({ status });
  function bytes(name) {
    if (!Object.hasOwn(assets, name)) throw Error("Missing embedded file: " + name);
    const encoded = assets[name];
    if (Uint8Array.fromBase64) return Uint8Array.fromBase64(encoded);
    const binary = atob(encoded);
    const buffer = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; ++i) buffer[i] = binary.charCodeAt(i);
    return buffer;
  }

  try {
    report("Starting the offline Python runtime…");
    // Pyodide expects a URL for its virtual directory. Serve known objects
    // in memory and reject every other request. Never call native fetch.
    const root = "https://typfont.invalid/";
    self.fetch = async resource => {
      const url = String(resource);
      if (!url.startsWith(root)) throw Error("Network access is disabled");
      const key = url.slice(root.length);
      const type = key.endsWith(".wasm") ? "application/wasm" : "application/octet-stream";
      return new Response(bytes(key), { headers: { "Content-Type": type } });
    };
    const py = await loadPyodide({ indexURL: root, packageBaseUrl: root });
    await py.loadPackage("brotli");
    py.unpackArchive(bytes("fonttools.whl"), "zip");
    const fs = py.FS;
    for (const dir of ["src", "input", "dist", "output", "sources/dejavu", "sources/libertinus"]) {
      fs.mkdirTree(dir);
    }
    for (const name of ["src/variants.py", "sources/dejavu/DejaVuSansMono.ttf",
                        "sources/dejavu/LICENSE.txt", "sources/libertinus/OFL.txt",
                        "sources/GUST-FONT-LICENSE.txt", "sources/LPPL-1.3c.txt", "classic.zlib"]) {
      fs.writeFile(name, bytes(name));
    }
    for (const role of ["regular", "bold", "italic", "heading", "code", "license"]) {
      if (files[role]) fs.writeFile("input/" + role, files[role]);
    }
    report("Checking font permissions and building OTF and WOFF2…");
    py.globals.set("config_json", JSON.stringify(config));
    py.runPython(`
import sys, json, zlib
from pathlib import Path
Path("dist/typfont-classic.otf").write_bytes(zlib.decompress(Path("classic.zlib").read_bytes()))
sys.path.insert(0, "src")
from variants import browser_build
browser_build(json.loads(config_json))
`);
    const result = {
      otf: fs.readFile("output/typfont-custom.otf"),
      woff2: fs.readFile("output/typfont-custom.woff2"),
      notice: fs.readFile("output/NOTICE.txt"),
    };
    self.postMessage({ result }, Object.values(result).map(v => v.buffer));
  } catch (error) {
    self.postMessage({ error: error.message || String(error) });
  } finally {
    self.close();
  }
};
