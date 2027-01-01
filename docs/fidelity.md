# Rendering fidelity against Typst

`Office affinity` now occupies **5.586 em** in both TypFont Libertinus and native Typst 0.15.2. The previous release used 5.710 em. For `$vec(x,y,z)$`, the ink height rose from 2.400 em to Typst's **2.990 em**, and the width error fell from 12.552% to 0.163%.

[Text, ligatures and inline math](https://mihir-null.github.io/TypFont/variants.png) · [Math and tall delimiters](https://mihir-null.github.io/TypFont/comparison.png) · [Individual measurements](https://mihir-null.github.io/TypFont/fidelity.json)

## What changed in 2.1?

We shaped the same 80 strings in [v2.0.0](https://github.com/Mihir-Null/TypFont/releases/tag/v2.0.0) and v2.1.0. The first 56 strings are the full original benchmark. We added eight strings that exercise common Latin ligatures and 16 formulas that stress delimiter sizing. These two groups are reported separately to keep earlier results comparable.

Each number is a median **absolute error** for Libertinus against Typst's unmodified defaults. Advance measures how far the cursor moves. Ink height spans the highest and lowest visible points, including rules, marks and scripts. Here 1 em is 24 pt.

| Sample group | Strings | Advance, 2.0 | Advance, 2.1 | Ink height, 2.0 (em) | Ink height, 2.1 (em) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prose | 4 | 0.000% | 0.000% | 0.0000 | 0.0000 |
| Bold and italic | 3 | 0.000% | 0.000% | 0.0000 | 0.0000 |
| Headings | 3 | 0.005% | 0.005% | 0.0002 | 0.0002 |
| Code | 3 | 0.075% | 0.075% | 0.0005 | 0.0005 |
| Mixed text and math | 4 | 0.059% | 0.059% | 0.0022 | 0.0022 |
| Original math examples | 39 | 0.268% | 0.262% | 0.0030 | 0.0000 |
| Ligature samples | 8 | 2.379% | 0.000% | 0.0000 | 0.0000 |
| Tall delimiters | 16 | 2.825% | 0.111% | 0.5428 | 0.0000 |

### What the medians miss

- **Ligatures.** Three of four prose examples already matched the reference width in 2.0. All four now match. Six of the eight new examples also match exactly. The largest width error in this new group fell from 5.292% to 0.009%. The group covers `ff`, `fi`, `fl`, `ffi` and `ffl` in prose, emphasis, a heading and text around a fraction.
- **Tall delimiters.** The largest ink-height error fell from 0.744 em to 0.012 em, now on `$round((x/y)/(a/b))$`. The six-row `$vec(a,b,c,d,e,f)$` is 5.702 em tall versus 5.70152 em in Typst. Both edges are within 0.00024 em of their reference positions. The largest width error in this group fell from 14.743% to 0.322%. TypFont has a finite set of delimiter sizes. Unusually tall cells and deeply nested expressions can exceed its largest size.
- **Other math.** The ink-height error for `$root(3,x/y)$` dropped from 0.404 em to 0.004 em. Labeled braces remain the largest outliers among the original 39 formulas. The advance of `$overbrace(1 + dots.c + n, n)$` is 8.890% wider than the reference, and `$underbrace(a+b+c, "sum")$` is 0.299 em taller. Matching width and height alone cannot guarantee matching contours or internal placement.
- **Code.** Each DejaVu Sans Mono cell at Typst's default 80% scale has a width of 0.481640625 em. TypFont rounds this to 482 of its 1,000 units per em.

These short examples target specific features. They do not estimate accuracy over a representative collection of documents, full-page layout or arbitrary custom fonts. For the earlier v1.0 to v2.0 comparison, see the [previous report](https://github.com/Mihir-Null/TypFont/blob/v2.0.0/docs/fidelity.md).

## How do the other variants compare?

The benchmark compares 320 OTF renderings. For each design, Typst compiles all 80 samples using the corresponding [reference rules](../tests/fidelity.py). They select the original faces from Typst or the [source collection](../sources/README.md). The reference compiler ignores system fonts and never loads a generated TypFont file. All four references use New Computer Modern Math at 24 pt.

| Variant | Prose | Bold and italic | Code | Heading factors relative to prose |
| --- | --- | --- | --- | --- |
| Libertinus | Libertinus Serif at 24 pt | Same family | DejaVu Sans Mono at 19.2 pt | 1.4, 1.2, 1.0 |
| Classic | Latin Modern Roman at 24 pt | New Computer Modern | New Computer Modern Mono at 24 pt | 1.73, 1.44, 1.2 |
| Inter | Inter at 21.12 pt | Same family | DejaVu Sans Mono at 19.2 pt | 1.4, 1.2, 1.0 |
| JetBrains Mono | JetBrains Mono at 21.12 pt | Same family | JetBrains Mono at 21.12 pt | 1.4, 1.2, 1.0 |

The table shows median absolute advance errors in v2.1. Classic keeps the older spacing of styled text except for the new ligature pairs. In the bold sample `*Travel AV*`, its advance is 5.626% larger than native New Computer Modern's. The ligature group measures the same strings across all families. The available substitutions depend on the source typeface.

| Variant | Prose | Emphasis | Headings | Code | Mixed | Math | Ligatures | Tall delimiters |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Libertinus | 0.000% | 0.000% | 0.005% | 0.075% | 0.059% | 0.262% | 0.000% | 0.111% |
| Classic | 0.000% | 4.699% | 2.098% | 0.000% | 0.062% | 0.262% | 0.000% | 0.111% |
| Inter | 0.027% | 0.031% | 0.006% | 0.075% | 0.038% | 0.262% | 0.039% | 0.111% |
| JetBrains Mono | 0.000% | 0.000% | 0.027% | 0.000% | 0.053% | 0.262% | 0.000% | 0.111% |

## Reproduce the measurements

Run these commands from the repository root. The locked environment uses Typst 0.15.2 and HarfBuzz 15.0.0. The numerical check works without a browser.

```sh
uv sync --frozen
make build
uv run --frozen tests/fidelity.py
```

To include the previous default in the report, download the v2.0.0 release assets with the GitHub CLI. Passing its OTF to the same command records the SHA-256 digest and measurements under `baseline`.

```sh
gh release download v2.0.0 --pattern '*.otf' --pattern '*.woff2' --dir dist/v2.0.0
uv run --frozen tests/fidelity.py --baseline dist/v2.0.0/typfont.otf
```

Each run replaces `dist/fidelity.json`. Save a copy before running `make compare` if you want to retain the optional baseline. To generate both comparison sheets and repeat the numerical check, run the following commands.

```sh
uv run --frozen playwright install chromium
make compare
```

## What the tests check

1. [The benchmark](../tests/fidelity.py) compiles each snippet to an auto-sized SVG. It removes horizontal margins to obtain the native advance and measures vertical bounds from the positioned curves and strokes. Typst's line box can omit part of the ink. [Calibration tests](../tests/test_fidelity.py) check original font contours, actual ligature substitution, heading and code scales, and both individual and assembled delimiters.
2. HarfBuzz shapes the same source in each OTF. The benchmark sums advances and measures the bounds of all positioned glyphs, including zero-advance pieces. The JSON reports absolute advance errors in em and as percentages of native width, as well as ink-height errors in em.
3. On tall samples, the benchmark also checks vertical placement. It finds Typst's baseline by typesetting an extra `x` before the equation and verifying the measured ink bounds and formula width stay unchanged. The larger absolute difference between the top and bottom edges relative to this baseline is `edge_error_em`. This catches a vertical shift that would leave total height unchanged.
4. For each of 32 groups, `check_limits` enforces both median and maximum errors. The tall samples must stay within 0.35% of the native advance. Both the ink height and each edge relative to the baseline must stay within 0.015 em of Typst. For the ligature samples, Libertinus and Classic must stay within 0.02% of the native advance and 0.002 em of the ink height.
5. A separate test in `make test` compares the indexed radical `$root(3,x/y)$` and 27 vectors with Typst. The vectors contain two through ten rows of `x` in inline, display and script styles. Each advance and ink height must stay within 0.005 em of the native result. Repeating one letter exposes spacing errors that accumulate from row to row. A further 156 checks repeat a single letter from A–Z or a–z across six rows in each of the three styles. Both the advance and ink height must match within 0.006 em.
6. [The browser check](../tests/compare.py) loads the WOFF2 files in Chromium at 32 CSS pixels. It compares the width of 56 rows in `dist/comparison.png` and 52 rows in `dist/variants.png` with HarfBuzz, allowing one CSS pixel. The PNGs place each browser result beside the native SVG. A separate check reads actual painted pixels for all 16 tall formulas in each family at 100 CSS pixels per em. The top and bottom edges must agree with the desktop OTF within two pixels. This catches clipped or flattened output even when the advances agree.

## Compatibility and shaping speed

After downloading the eight v2.0.0 files as above, run the [compatibility benchmark](../tests/benchmark.py). It prints a Markdown table suitable for a GitHub Actions job summary.

```sh
uv run --frozen tests/benchmark.py dist/v2.0.0
```

The benchmark checks eleven inputs in each family against its own v2.0.0 file. It compares visible glyphs, contours, positions and total advances. Turning off `liga` should recover the old plain text for the ligature sample. Literal code retains separate letters with the default settings. For the two examples with parentheses, the test checks contours directly against New Computer Modern Math. It predicts the position changes in the matrix from the new parenthesis width, script-sized fraction padding, numerator shift and the rounding of each zero’s advance to the nearest 0.01 em.

The table reports OTF and WOFF2 file sizes and the median HarfBuzz time per input across nine interleaved batches of 50 shapes in each OTF. Timing uses default features in both versions, including v2.1 ligatures. It excludes loading fonts and drawing outlines. The last row sums the eleven medians. Timings vary with hardware and load, so the compatibility checks alone decide whether the test passes.
