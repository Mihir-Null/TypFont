# Adapting TexFont 2 to TypFont

## TexFont 2.0.0 to 2.2.0

We reviewed [all 29 commits through 9d8691d](https://github.com/theblazehen/texfont/compare/v2.0.0...v2.2.0) by Jasmin Le Roux and PabloPC05, including the four pull-request merges. TypFont 2.1 adapts work that can operate on Typst input. The links below trace each group of changes.

| TexFont work | Decision in TypFont 2.1 |
| --- | --- |
| [Less work when adding widths](https://github.com/theblazehen/texfont/commit/6dedcdd) | [Positioning](../src/placement.py) carries the running sign in the top hexadecimal digit and uses short lookahead to determine the final advance. It shares the quoted-space context and preserves cursive overflow handling beyond the 20-bit counter. We retain named pieces for debugging. |
| [Zero-width glyphs](https://github.com/theblazehen/texfont/commit/75f0995) and [longer Brotli blocks](https://github.com/theblazehen/texfont/commit/2d5fc50) | Omit the default CFF width and share the same drawing instructions between zero-width and advancing glyphs. Use longer Brotli blocks for desktop-built WOFF2. The browser builder keeps its fast compression setting. Additional sizes and compatibility lookups increase the total file size despite these savings. |
| [Windows shaping](https://github.com/theblazehen/texfont/commit/57bbbe5), [larger formulas](https://github.com/theblazehen/texfont/commit/88c2a59) and [forward substitutes](https://github.com/theblazehen/texfont/commit/733ac87) | Retain the fast reverse-chaining instructions. Add a forward alternative for matrix columns up to nine rows and up to three middle delimiters. The [test](../tests/test_placement.py) suppresses every reverse GSUB lookup and compares glyph IDs, advances and offsets. Windows hosts can impose further limits. |
| [Optimization and testing](https://github.com/theblazehen/texfont/commit/db10aaa), [repeatable builds](https://github.com/theblazehen/texfont/commit/5573375), two updates to figures and tracing | [Compare](../tests/shapers.py) the actual glyph and position streams across four HarfBuzz releases. Keep the existing fixed Python hash seed, commit timestamps, pinned source files and build verification. Publish TypFont's own [measurements](fidelity.md). |
| Root sizes, reusable box registers, cell markers and [fraction height grouping](https://github.com/theblazehen/texfont/commit/c4fe840) | Share precomputed table sizes and binomial sizing lookups. Use New Computer Modern's intermediate variants, including the 1.4 em radical, and scale fraction padding with the style. Keep separate state for nested Typst groups. Broader changes to registers would need independent tests for malformed input and nested tables. |
| Macro scans, copying and [bare second arguments](https://github.com/theblazehen/texfont/commit/4b4cf8e) | TypFont has no TeX macro expansion. It uses comma-separated calls and precedence-aware slash fractions. The affected passes have no direct equivalent. |
| [Chemistry and TexFont 2.1](https://github.com/theblazehen/texfont/commit/7a511d1) | `\ce` belongs to LaTeX. In TypFont use `$upright(H)_2 upright(O)$` for a simple formula. A complete chemistry grammar or Typst package evaluator would be a separate feature. |
| [Page composition](https://github.com/theblazehen/texfont/commit/88f8b3e), [Safari](https://github.com/theblazehen/texfont/commit/4739c33) and [screen readers](https://github.com/theblazehen/texfont/commit/d20b653) | Load the selected face first, probe the painted fraction and defer comparisons. A [local HarfBuzz preview](webkit.md) repairs lost vertical offsets. Keep the source accessible and mark drawing paths as decorative. TexFont's paper view converts LaTeX to MathML. Feeding Typst into that converter could give readers incorrect semantics. |
| [TexFont Sans](https://github.com/theblazehen/texfont/commit/446bc1c) and [2.2 release](https://github.com/theblazehen/texfont/commit/9d8691d) | TypFont already has Inter and local custom faces. All families keep Typst's New Computer Modern Math. A separate math design would require new metrics and baselines for all sizes. |

The font uses the full measured table height before rounding its outer box, a 110% target for table fences and up to 0.1 em of shortfall for ready-made variants. Ordinary `lr` fences use the greater distance above or below the math axis. Binomials use the height of the stack. When a larger glyph is needed, the generator uses the font's MATH part connectors and minimum overlap. See [Typst’s math implementation](https://github.com/typst/typst/tree/v0.15.1/crates/typst-library/src/math) and the [native SVG benchmark](fidelity.md) for the reference.

## Earlier review through TexFont 2.0.0

TypFont began with Jasmin Le Roux’s [TexFont at 6275b4a][base]. This review covers the [12 subsequent commits through 52778d4][range], including the three merges. The table records the choices behind the port. Upstream application tests and LaTeX corpus counts apply only to TexFont.

| TexFont changes | TypFont decision |
| --- | --- |
| [09c1538] and [a46eb48] · Safari line widths, spaces and clipping | Probe layout with a Typst fraction. When the browser measures the source width, fit a separate preview. Keep shaping hints out of the editable text, clipboard and shared links. The original warning for single-line fractions now includes a local rendering fallback. |
| [d7f325a] and [52778d4] · Windows positioning and Latin font selection | Expose positioning through the OpenType `mark` feature and calculate code-page coverage from the generated character map. Keep TypFont’s own version and family. |
| [b98c577] · Aligned columns and embedding | Measure Typst’s column spacing directly. Retain editable embedding (`fsType=8`), which all eight source fonts allow. |
| [556df1e] · Layout metrics and matrix size | Split matrix centering into smaller passes and position root indices relative to each radical. Use Typst measurements for spacing and strokes. The TeX-specific `\cfrac` change has no corresponding TypFont command. |
| [4189159] · GTK positioning and outline sharing | Attach zero-width pieces to each other, then advance by the total width. Keep cursive positioning for overflow. Store repeated CFF outlines once. |
| [8f50090] · Selection and quoted spaces | Merge formula pieces into a cluster and preserve the width of spaces in quoted Typst text. |
| [44d5157], [0a4bf30] and [225a25c] · Merge, corrected counts and tracing | Keep the playground fixes. Use TypFont’s own comparisons and named positioning glyphs so the shaping inspector can identify each piece directly. |
| [ef5b7f6] · Accessibility | Screen readers encounter the source. Supply a semantic representation such as MathML when publishing accessible math. |

## Additional browser checks

Two engines accepted the web font and still produced incorrect results in testing.

- Linux WebKit 27.2 reported a tall fraction while painting its pieces on one baseline. The playground checks the actual ink of a fixed fraction. The browser test now requires three distinct horizontal bands in a screenshot. A separate test blocks the local shaper and confirms that the warning and editable source remain available.
- Chromium 161.0.8219.4 stopped partway through some matrices and sums with both the 0.3 and 1.0 fonts. Its [HarfBuzz revision](https://github.com/harfbuzz/harfbuzz/tree/c8f3caa93552614c7f2dac71d506671fbe07dacf) charged more for skipping intermediate glyphs than [HarfBuzz 15.2](https://github.com/harfbuzz/harfbuzz/tree/15.2.0). We reduced redundant searches in the font. The playground also compares the width of a known matrix with and without zero-width word joiners. If the widths differ, it adds the joiners to the rendered preview through CSS. The source field remains plain text. Chromium 156 and Firefox 162 did not need this adjustment.

## Native Typst measurements

Run `uv run --frozen tools/metrics.py` from the repository root. The [script](../tools/metrics.py) reads SVG geometry from Typst 0.15.2 with its bundled fonts at 100 pt. Values below are reference measurements in **1,000 units per em**. TypFont rounds widths and heights during shaping.

| Measurement | Display | Inline | Script | Scriptscript |
| --- | ---: | ---: | ---: | ---: |
| Stroke of a fraction, radical, overline or underline | 48 | 48 | 33.6 | 24 |
| Extra advance per additional integral sign | 420 | 370 | 259 | 185 |
| Width of a bare matrix containing `1,2;3,4` | 1,500 | 1,297 | 1,031 | 931 |
| Baseline separation of the matrix rows | 1,196 | 897.2 | 638 | 598 |
| Height of the index baseline above the main baseline in `root(3,x)` | 416 | 357.2 | 253.34 | 184.1 |
| Same measurement in `root(3,x/y)` | 294.2 | 227.54 | 164 | 140.6 |

In display math, `sum` and `product` both extend 950 units above and 450 below the baseline. Two identical rows of `x`, `1`, `y`, `sum` or `integral` leave a 650-unit gap. The paired alignment sample `x &= x & x &= x` repeated over two rows has the same width as `x=x x=x`, so there is no fixed extra gap between pairs.

The [license and source manifest](../NOTICE.md) lists the original font distributions. Code retains the MIT license. The generated families use the GUST Font License or SIL OFL 1.1 as specified in the manifest.

[base]: https://github.com/theblazehen/texfont/tree/6275b4aaebdd29e3e3352009fe4ec7af252eb5d5
[range]: https://github.com/theblazehen/texfont/compare/6275b4a...52778d4
[09c1538]: https://github.com/theblazehen/texfont/commit/09c153876e14a4adab8b18e0bc22a27a5da05537
[d7f325a]: https://github.com/theblazehen/texfont/commit/d7f325a45f84fcac443a577cffac982c73f30f97
[b98c577]: https://github.com/theblazehen/texfont/commit/b98c577e3309692c95429ba366ca06a4a1894a3e
[556df1e]: https://github.com/theblazehen/texfont/commit/556df1e5b85f1ac4e17de8c0aca259f520dfaa46
[a46eb48]: https://github.com/theblazehen/texfont/commit/a46eb480f80000f53dfdbb0ea2a7acbafc355601
[4189159]: https://github.com/theblazehen/texfont/commit/41891593ea8d64938c7d904b5a0df1795747816d
[8f50090]: https://github.com/theblazehen/texfont/commit/8f50090366fab6448e0a1c7240254d1bf6018e58
[44d5157]: https://github.com/theblazehen/texfont/commit/44d515764615ef923d786d01c4ed04162cf2214c
[0a4bf30]: https://github.com/theblazehen/texfont/commit/0a4bf30614933ea25c859fed1fe322541a4607ef
[225a25c]: https://github.com/theblazehen/texfont/commit/225a25c80467a96d1f8174fea5b3cfd19ad55cca
[ef5b7f6]: https://github.com/theblazehen/texfont/commit/ef5b7f6d303c97186abc7993f625417615f2bb3f
[52778d4]: https://github.com/theblazehen/texfont/commit/52778d4bea36003cf825ff27e2650d8ad2c769d5
