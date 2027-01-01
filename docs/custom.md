# TypFont Custom

Turn a local text font into a static OpenType font that understands TypFont's [math and markup](../README.md#what-to-type). You can choose separate regular, bold, italic, heading and code faces. All builds share the same New Computer Modern Math design. You need permission to modify, subset, combine and embed every face.

## Build in a browser

1. Open [TypFont Custom](https://mihir-null.github.io/TypFont/custom.html), open `custom.html` from the extracted offline playground, or download [the standalone HTML](https://github.com/Mihir-Null/TypFont/releases/download/v2.1.0/typfont-custom.html) and open it locally. You can disconnect before opening the downloaded file.
2. Choose a regular desktop OTF or TTF and a new family name. Expand **Text styles and sizing** to add companion faces or change scales. A regular face alone is enough.
3. Select the UTF-8 license files covering every face. Review the [permission checks](licenses.md#checking-a-custom-font) and confirm your rights.
4. Choose **Build my font**. Keep the tab open while the worker runs. Download the OTF, WOFF2 and **notices** before closing the tab or changing an input. The preview uses the generated WOFF2. If the browser flattens fractions, the [local preview](webkit.md) draws the generated OTF with HarfBuzz instead.

The page includes its own Python and WebAssembly compiler. All processing happens on your device. Each build starts a fresh worker and holds the input and output in memory. Cancelling stops that worker. The [runtime guide](runtime.md) covers privacy, dependencies and the compiler's licenses. Try the CLI if you run into browser memory limits.

## Build at the command line

Use [uv](https://docs.astral.sh/uv/) and Python 3.12 or later. Extract [typfont.zip](https://github.com/Mihir-Null/TypFont/releases/download/v2.1.0/typfont.zip) or clone the repository. Run the commands from its root. The ZIP includes a ready-made Classic engine. A source checkout builds that engine on first use. After dependency installation, the generator needs no network connection.

Inspect the bundled example without creating files. It uses Libertinus for prose, Inter for headings and JetBrains Mono for code.

```sh
uv sync --frozen
uv run --frozen tools/custom.py --config examples/custom.toml --inspect
```

Review the terms of those fonts. If your use is permitted, generate a family from the example.

```sh
uv run --frozen tools/custom.py --config examples/custom.toml \
  --confirm-rights --out dist/notebook
```

To start with your own regular face and automatic metrics, replace the paths below.

```sh
uv run --frozen tools/custom.py --regular /path/to/Regular.ttf \
  --license /path/to/LICENSE.txt --family "My Notebook" \
  --confirm-rights --out dist/mine
```

Install `typfont-custom.otf` and choose your new family name. For the web, substitute `typfont-custom.woff2` in the [CSS example](../README.md#try-it). Keep `NOTICE.txt` alongside them. It lists source credits, licenses, effective scales and the shared math notices. The browser uses a faster, lossless Brotli setting, so its WOFF2 may be larger.

Try this line in an application with OpenType shaping. Check that the denominator sits below the fraction bar, the code stays literal and both text styles are distinct.

```typst
The *ratio* of _x_ to _y_ is $x/y$. Type `$x/y$` to enter it.
```

## Configuration

Copy [examples/custom.toml](../examples/custom.toml) and edit it. File paths in TOML are relative to the configuration file. Command-line paths are relative to the working directory. Flags override individual TOML values, except that each `--license` adds a file. The rights confirmation must be given for each build. Unknown TOML keys are rejected.

| TOML key | Flag | Meaning and default |
| --- | --- | --- |
| `regular` | `--regular FONT` | Required text face |
| `bold` | `--bold FONT` | Strong emphasis. Defaults to a slightly offset second impression of regular |
| `italic` | `--italic FONT` | Emphasis. Defaults to a shear of 0.2 |
| `heading` | `--heading FONT` | One face for three heading levels. Defaults to the bold style |
| `code` | `--code FONT` | Backtick spans. Defaults to the bundled DejaVu Sans Mono |
| `family` | `--family NAME` | Defaults to TypFont Custom. Choose a distinct name for each installed build |
| `licenses` | `--license FILE` | Required list of license and copyright texts |
| `text_scale` | `--text-scale NUMBER` | Regular, bold and italic size relative to the math em. Automatic when omitted |
| `code_scale` | `--code-scale NUMBER` | Code size relative to the math em. Automatic when omitted |
| `headings` | `--headings H1 H2 H3` | Three multipliers relative to text size. Defaults to `[1.4, 1.2, 1.0]` |

Use a scale between 0.5 and 2 for each value. For example, a text scale of 0.9 and first heading multiplier of 1.4 produce a heading at 1.26 em. Separate companion faces usually give better italics, weight and spacing than synthesized styles. `--out DIR` defaults to `dist/custom`. Choose a fresh directory if any of the three outputs already exist. Use `--inspect` to report the source labels, copyrights, embedded terms, units per em, embedding flags and suggested text scales.

## Metrics and coverage

- The generator measures the actual upper bounds of **x** and **H** in em. It averages the ratios to New Computer Modern's 0.431 em x-height and 0.683 em cap height. It limits this adjustment to 0.88–1.12. Code follows the adjusted prose x-height, limited to 0.55–1.5. This keeps math at its designed size. A custom build can use different scales from the [published presets](fidelity.md#how-do-the-other-variants-compare).
- Each style's curves, widths, side bearings and horizontal kerning are converted into the engine's 1,000 units per em. The generator updates the font bounds, line metrics, cap height, x-height and average width. The math rules, script anchors and delimiter assemblies remain intact. Increase your application's line spacing for large headings and stacked constructs.
- Use trusted, individual outline fonts up to 32 MiB each with printable ASCII, measurable x and H, a Unicode character map and supported embedding flags. The generator reads TrueType and CFF outlines, including the default instance of variable fonts. Collections, web font inputs and bitmap-only fonts are unsupported. Use static instances for a particular weight or variable axis setting.
- The generator fills existing TypFont text slots. It preserves the math repertoire and leaves Classic fallback outlines where a face lacks a character. It does not add new scripts, import arbitrary complex shaping programs, or change the [parser limits](../README.md#limits). It reads default Latin horizontal pair kerning from GPOS or the legacy kern table. Code is fixed width when the selected face is monospaced. Equations have their own advances.
- Each prose, bold, italic and heading style can import standard Latin `liga` rules for two to four letters below U+0180 that have text slots. This includes chained substitutions such as `ff` followed by `i`. The generator accepts up to 1,024 rules across all styles. It skips punctuation, code, discretionary and contextual ligatures. A font without standard letter ligatures keeps separate letters. Turn off `liga` in the application for the older text spacing. The math engine and code spans work either way.
- Use 2–48 ASCII letters, numbers, spaces or hyphens in a family name. Start with a letter and include at least two letters or digits. Avoid existing family names and any reserved names. The generator checks common quoted reservations, selected family names and embedding flags. It cannot determine legal compatibility. Provide complete notices in UTF-8. Each file must fit in 48 KB, with a 48 KB combined input limit in the browser. Combined embedded notices must fit in 49,000 UTF-16 bytes. If the terms do not fit, avoid combining so many families. Never truncate a required notice.

## Implementation

[The CLI](../tools/custom.py) and [offline worker](../tools/custom-worker.js) use [the same generator](../src/variants.py). The Classic OTF contains the compiled math and markup program. Keeping its glyph order lets the generator reuse GDEF and the math and markup lookups in GSUB. It replaces the final text ligature lookup to match the chosen faces. It retains the existing mark and cursive positioning data and writes new kerning lookups per style. This also avoids rebuilding the large math anchor tables inside WebAssembly. The desktop font is generated first, and its OpenType tables are then compressed into WOFF2.
