# How the offline compiler works

To build a font, open the standalone `typfont-custom.html` or the playground ZIP’s `custom.html` in a modern browser. You can disconnect before opening the file. If you open the hosted version, your browser first downloads the page from GitHub Pages. The page includes the compiler and all its dependencies, about 24 MB in total before HTTP compression. See the [generator guide](custom.md) for style controls and the [licensing guide](licenses.md) for permission checks.

## Data flow

- The page reads only the files you select. It sends their bytes and settings to a dedicated [Web Worker](../tools/custom-worker.js) created from the page itself. Filenames and local paths are unnecessary. The worker assigns fixed paths by role.
- Pyodide runs the same [Python generator](../src/variants.py) as the command line. It uses an in-memory filesystem containing the TypFont Classic engine, DejaVu Sans Mono, license texts and the selected files. The worker answers Pyodide’s internal requests for runtime assets from the embedded bytes. It rejects unknown requests. The page’s Content Security Policy also blocks network connections with `connect-src 'none'`.
- The worker transfers the generated OTF, WOFF2 and notices to the page and exits. The page uses local blob URLs for downloads and normally previews the generated WOFF2 directly. If the browser flattens stacked math, [a local HarfBuzz preview](webkit.md) draws the generated OTF’s glyphs at their OpenType positions. A new build uses a fresh worker. Cancelling terminates the worker. Close the tab when finished.
- The builder has no upload endpoint, analytics, persistent project storage or service worker. The notices embed license text and credit information from your fonts. Review the downloaded files before sharing them. Links to documentation and source projects open external sites if you follow them.

Use a trusted copy of the page and trusted font files. The builder needs JavaScript, WebAssembly, blob workers and sufficient memory for the decompressed fonts and Python runtime. Browser restrictions or memory pressure can prevent a build. The [local command line](../tools/custom.py) provides the same style controls. The browser uses a faster Brotli compression setting so the resulting WOFF2 may be larger. Both versions use lossless font compression.

## Rebuilding the page

Run `make site` at the repository root to build `_site/custom.html`. The file in `site/` is a template. [The runtime packager](../tools/browser_runtime.py) inserts the worker, binary assets and license notices at the marked location. It uses Python’s standard library and needs network access on the first build. It checks the SHA-256 digest of every downloaded or cached dependency before use. After a successful build, keeping `dist/.runtime/` allows the same runtime to be packaged offline. If a cache file fails verification, remove that file and fetch it again with `make site`. Investigate any persistent mismatch before updating a digest.

| Component | Source and version | License |
| --- | --- | --- |
| Pyodide | [0.29.3 source](https://github.com/pyodide/pyodide/tree/0.29.3), [npm archive](https://registry.npmjs.org/pyodide/-/pyodide-0.29.3.tgz) | MPL 2.0 |
| Python runtime and standard library | [CPython 3.13.2](https://github.com/python/cpython/tree/v3.13.2) in Pyodide | Python license and included notices |
| WebAssembly toolchain | [Emscripten 4.0.9](https://github.com/emscripten-core/emscripten/tree/4.0.9) | MIT or University of Illinois/NCSA |
| Brotli | [1.2.0](https://github.com/google/brotli/tree/v1.2.0) WebAssembly wheel from jsDelivr, file and digest pinned by the Pyodide archive’s `pyodide-lock.json` | MIT |
| fontTools | [4.69.1](https://pypi.org/project/fonttools/4.69.1/) pure Python wheel from PyPI | MIT and included third-party notices |
| Preview engine | [HarfBuzz 15.0.0](https://github.com/harfbuzz/harfbuzz/tree/15.0.0) via [harfbuzzjs 1.6.4](https://www.npmjs.com/package/harfbuzzjs/v/1.6.4) | Old MIT and MIT |

The page’s **Preview licenses** section covers the optional renderer. Its **Offline compiler licenses** section includes the notices for the compiler, TypFont and the bundled font sources it uses. Those runtime licenses apply to the compiler components. The [font manifest](../NOTICE.md) and the terms for your selected fonts govern redistribution of the generated font.
