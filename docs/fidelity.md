# Rendering fidelity against Typst

TypFont Libertinus matched the advance of three of four prose samples and all three emphasis samples in native Typst 0.15.2. The fourth prose sample, `Office affinity`, was 2.220% wider. Math still has visible differences, especially in large delimiters and braces.

[Inspect text and inline math](https://mihir-null.github.io/TypFont/variants.png) · [Inspect all 40 original comparisons](https://mihir-null.github.io/TypFont/comparison.png) · [Download individual results](https://mihir-null.github.io/TypFont/fidelity.json)

## How much closer is the default?

We compared the [published v1.0.0 OTF](https://github.com/Mihir-Null/TypFont/releases/tag/v1.0.0) and the new default to the **same unmodified Typst font settings**. Each row shows the median absolute error across a small, fixed set of strings. Advance measures how far the cursor moves. Ink height spans the lowest and highest visible points, including marks, rules and scripts. Smaller values mean a closer fit. One em here is 24 pt.

| Sample group | Strings | v1.0.0 advance | Libertinus advance | v1.0.0 ink height (em) | Libertinus ink height (em) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prose | 4 | 8.047% | 0.000% | 0.0265 | 0.0000 |
| Bold and italic | 3 | 10.494% | 0.000% | 0.0060 | 0.0000 |
| Headings | 3 | 35.340% | 0.005% | 0.2092 | 0.0002 |
| Code | 3 | 9.002% | 0.075% | 0.0715 | 0.0005 |
| Mixed text and math | 4 | 7.103% | 0.059% | 0.0322 | 0.0022 |
| Math | 39 | 0.481% | 0.268% | 0.0030 | 0.0030 |

Several differences matter even when the median is small.

- Typst uses Libertinus `ffi` ligatures in `Office affinity`. TypFont uses separate letters. Total advance goes from 5.586 to 5.710 em.
- In raw code, a DejaVu Sans Mono cell is 0.481640625 em at Typst's default 80% scale. TypFont rounds that width to 482 of its 1,000 units per em.
- In all four variants, `$vec(x,y,z)$` is 12.552% narrower and 0.590 em shorter than the native vector. The right brace in `$cases(reverse: #true,x,y)$` contributes to a 10.744% wider result. TypFont chooses from a fixed set of delimiter sizes and approximates Typst's layout in OpenType.
- Equal advances and heights do not establish identical contours or placement. Use the visual comparisons to check spacing, alignment and individual glyphs. These samples cover short strings and selected math constructs. They do not measure document layout, arbitrary custom fonts or a representative distribution of Typst documents.

## How do the other variants compare?

For each design we typeset the same 56 strings again with its own native reference. The [reference rules](../tests/fidelity.py) select the original fonts from Typst or the [source collection](../sources/README.md). The reference compiler ignores system fonts and never loads a generated TypFont file. All four use native New Computer Modern Math at 24 pt.

| Variant | Prose | Bold and italic | Code | Heading factors relative to prose |
| --- | --- | --- | --- | --- |
| Libertinus | Libertinus Serif at 24 pt | Same family | DejaVu Sans Mono at 19.2 pt | 1.4, 1.2, 1.0 |
| Classic | Latin Modern Roman at 24 pt | New Computer Modern | New Computer Modern Mono at 24 pt | 1.73, 1.44, 1.2 |
| Inter | Inter at 21.12 pt | Same family | DejaVu Sans Mono at 19.2 pt | 1.4, 1.2, 1.0 |
| JetBrains Mono | JetBrains Mono at 21.12 pt | Same family | JetBrains Mono at 21.12 pt | 1.4, 1.2, 1.0 |

Median absolute advance errors follow. Classic retains the old text design, including kerning only in regular prose. In the bold sample `*Travel AV*`, its advance is 5.626% larger than native New Computer Modern's.

| Variant | Prose | Emphasis | Headings | Code | Mixed | Math |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Libertinus | 0.000% | 0.000% | 0.005% | 0.075% | 0.059% | 0.268% |
| Classic | 0.000% | 4.699% | 2.098% | 0.000% | 0.062% | 0.268% |
| Inter | 0.027% | 0.031% | 0.006% | 0.075% | 0.038% | 0.268% |
| JetBrains Mono | 0.000% | 0.000% | 0.027% | 0.000% | 0.053% | 0.268% |

## Reproduce the measurements

Run these commands at the repository root. The locked environment uses Typst 0.15.2 and HarfBuzz 15.0.0. The numerical check works without a browser.

```sh
uv sync --frozen
make build
uv run --frozen tests/fidelity.py
```

To include the previous default in the report, download the release fonts with the GitHub CLI and pass the file to the same command. The benchmark records its SHA-256 digest and measurements under `baseline`.

```sh
gh release download v1.0.0 --pattern typfont.otf --pattern typfont.woff2 --dir dist/v1.0.0
uv run --frozen tests/fidelity.py --baseline dist/v1.0.0/typfont.otf
```

Each run replaces `dist/fidelity.json`. Save a copy before running `make compare` if you want to retain the optional baseline. To generate both comparison sheets and repeat the numerical check, run the following commands.

```sh
uv run --frozen playwright install chromium
make compare
```

## What the tests check

1. [The benchmark](../tests/fidelity.py) compiles each snippet to an auto-sized SVG. It removes the horizontal margins to obtain the native advance and measures the vertical bounds of the actual positioned curves and strokes. Typst's line box can omit part of the ink. [Calibration tests](../tests/test_fidelity.py) check the method on the original Libertinus outlines, heading and code scales, and a fraction that extends below the line box.
2. HarfBuzz shapes the same source in each OTF. The benchmark sums advances and measures the bounds of all positioned glyphs, including zero-width pieces. Each advance error is the absolute difference divided by the native advance, expressed as a percentage. Each ink height error is the absolute difference in em.
3. For each of 24 groups, the benchmark checks both the median and maximum errors. Most text styles allow 0.1% median advance error and 0.15% maximum. The explicit exceptions in `check_limits` cover prose ligatures, Classic kerning, mixed text and math. Math allows 0.4% median and 13% maximum advance error, with ink height limits of 0.01 and 0.6 em respectively. The JSON includes each input and both measurements for investigating outliers.
4. [The browser check](../tests/compare.py) loads each WOFF2 in Chromium at 32 CSS pixels. It checks all 40 original examples in `dist/comparison.png` and five additional rows per variant in `dist/variants.png`. The browser must render each row within one CSS pixel of the corresponding HarfBuzz advance. The PNGs place each browser result beside the native SVG.

## Compatibility and shaping speed

After downloading the two v1.0.0 files as above, run the [compatibility benchmark](../tests/benchmark.py). It prints a Markdown table suitable for a GitHub Actions job summary.

```sh
uv run --frozen tests/benchmark.py dist/v1.0.0
```

The benchmark checks nine inputs in all four families, covering prose, inline math, scripts, radicals, limits, a matrix, unfinished input, text styles and a heading. Classic must preserve the visible glyphs, contours, positions and total advances of v1.0.0, accounting for one deliberate change. Padding on each side of a fraction decreased from 0.12 to 0.10 em. The test predicts the corresponding shifts, including the separate offsets of both matrix columns. Other variants can change text widths and outlines. The test still checks glyph selection, vertical positions, math contours, relative positions inside each inline formula and full layouts for standalone equations.

The table includes OTF and WOFF2 file sizes and the median HarfBuzz time per input across nine interleaved batches of 50 shapes in each OTF. Loading fonts and drawing outlines are outside the timed section. The last row sums the nine medians. Timings vary with hardware and load, so the compatibility checks alone decide whether the test passes.
