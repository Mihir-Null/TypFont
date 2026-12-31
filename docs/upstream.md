# Adapting TexFont 2 to TypFont

TypFont began with Jasmin Le Roux’s [TexFont at 6275b4a][base]. This review covers the [12 subsequent commits through 52778d4][range], including the three merges. The table records the choices behind the port. Upstream application tests and LaTeX corpus counts apply only to TexFont.

| TexFont changes | TypFont decision |
| --- | --- |
| [09c1538] and [a46eb48] · Safari line widths, spaces and clipping | Probe layout with a Typst fraction. When the browser measures the source width, fit a separate preview. Keep shaping hints out of the editable text, clipboard and shared links. If the engine draws a fraction on one line, warn the user and show editable source. |
| [d7f325a] and [52778d4] · Windows positioning and Latin font selection | Expose positioning through the OpenType `mark` feature and calculate code-page coverage from the generated character map. Keep TypFont’s own version and family. |
| [b98c577] · Aligned columns and embedding | Measure Typst’s column spacing directly. Retain editable embedding (`fsType=8`), which all eight source fonts allow. |
| [556df1e] · Layout metrics and matrix size | Split matrix centering into smaller passes and position root indices relative to each radical. Use Typst measurements for spacing and strokes. The TeX-specific `\cfrac` change has no corresponding TypFont command. |
| [4189159] · GTK positioning and outline sharing | Attach zero-width pieces to each other, then advance by the total width. Keep cursive positioning for overflow. Store repeated CFF outlines once. |
| [8f50090] · Selection and quoted spaces | Merge formula pieces into a cluster and preserve the width of spaces in quoted Typst text. |
| [44d5157], [0a4bf30] and [225a25c] · Merge, corrected counts and tracing | Keep the playground fixes. Use TypFont’s own comparisons and named positioning glyphs so the shaping inspector can identify each piece directly. |
| [ef5b7f6] · Accessibility | Screen readers encounter the source. Supply a semantic representation such as MathML when publishing accessible math. |

## Additional browser checks

Two engines accepted the web font and still produced incorrect results in testing.

- Linux WebKit 27.2 reported a tall fraction while painting its pieces on one baseline. The playground checks the actual ink of a fixed fraction. The browser test independently checks a screenshot for three distinct horizontal bands or an explicit warning.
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

The [license and source manifest](../NOTICE.md) lists the original font distributions. These upstream changes retain the MIT license for the code and the GUST Font License for the generated fonts.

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
