# TypFont

**Type `$(a+b)/sqrt(c)$` in a text field set in TypFont.** The closing dollar sign turns it into a stacked fraction. Delete that sign to edit the expression, or copy the formula to get your original Typst source.

TypFont is an experimental OpenType font for a subset of [Typst math](https://typst.app/docs/reference/math/). The font does all the shaping locally. It needs no editor plugin, JavaScript renderer, or custom HarfBuzz build.

**Based on [TexFont](https://github.com/theblazehen/texfont) by Jasmin Le Roux (theblazehen).** Its [original LaTeX demo](https://theblazehen.github.io/texfont/) inspired this project and its layout engine powers TypFont.

[Try the live playground](https://mihir-null.github.io/TypFont/) · [Download fonts and licenses](https://mihir-null.github.io/TypFont/typfont.zip) · [Download the offline playground](https://mihir-null.github.io/TypFont/typfont-demo.zip) · [Compare with Typst](https://mihir-null.github.io/TypFont/comparison.png)

These links follow the latest tested Pages build. The [v0.3.0 release](https://github.com/Mihir-Null/TypFont/releases/tag/v0.3.0) includes aligned rows, expanded accents, and a smaller, faster font.

![TypFont rendering the quadratic formula above the original Typst source](docs/editor.png)

## Try it

Open the [playground](https://mihir-null.github.io/TypFont/) or extract the offline ZIP and open `index.html`. Click an example to try it. Open **Find a symbol** to search by name, shorthand or character. Try pasting `→` or `ℝ` and pick a spelling to see it in the editor. **Restore draft** brings back your last edit after browsing examples or resetting. The draft lives in this tab until you reload or close it. Switch to **Source** to see the same text in a plain font.

For desktop use, install `typfont.otf`, select **TypFont** in an application with OpenType shaping, and type the dollar signs too. For a website, put `typfont.woff2` next to your stylesheet and apply it to the field.

```html
<style>
  @font-face {
    font-family: TypFont;
    src: url("./typfont.woff2") format("woff2");
  }
  textarea {
    font: 24px/3 TypFont, serif;
    text-rendering: geometricPrecision;
  }
</style>
<textarea wrap="off">$x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)$</textarea>
```

## What to type

| Input | Result |
| --- | --- |
| `$x_i^2$`, `$x^(n+1)$`, `$x^-12$` | Subscripts and superscripts |
| `$(a+b)/sqrt(c)$`, `$frac(a+b, sqrt(c))$` | The same stacked fraction |
| `$((x+1))/y$` | A fraction that keeps parentheses around the numerator |
| `$root(3, x)$`, `$root(j, x)$`, `$binom(n,k)$` | Indexed root and binomial coefficient |
| `$alpha + beta != gamma$`, `$x in RR => x^2 >= 0$` | Named symbols and arrow shorthands |
| `$α^2 + β^2 = γ^2$`, `$x ∈ ℝ$`, `$a±b$` | Direct Unicode equivalents |
| `$display(sum_(i=1)^n i)$`, `$script(x)$` | Local style with `display`, `inline`, `script` or `sscript` |
| `$ sum_(i=1)^n i = (n (n+1))/2 $` | Display-size summation with limits above and below |
| `$ integral_0^1 x^2 dif x = 1/3 $` | Integral with scripts |
| `$mat(1,2;3,4)$`, `$vec(x,y,z)$` | Matrix or column vector |
| `$mat(delim: "[", 1,2;3,4)$`, `$vec(delim: "\|", x,y)$` | Choose the opening fence first, using `"("`, `"["`, `"{"` or `"\|"` |
| `$cases(x "if" x >= 0, -x "otherwise")$` | Piecewise expression with quoted text |
| `$floor(x) + ceil(y)$`, `$abs(x)$`, `$norm(v)$` | Sized delimiters |
| `$ 2 x + 1 &= 5 \ x &= 2 $` | Two rows aligned at the equals signs |
| `$ a + b \ c $` | Two centered rows |
| `$hat(a+b) + tilde(x+y)$` | Wide accents on compound expressions |
| `$arrow.l(x)$`, `$arrow.l.r(v)$`, `$dot.quad(z)$`, `$acute.double(a)$` | Directional arrows, four dots and double acute |
| `$accent(x, harpoon)$`, `$accent(x, <-)$` | Explicit accent symbol |
| `$underbrace(a+b+c, "sum")$`, `$overbrace(1 + dots.c + n, n)$` | Braces with optional text or math labels |
| `$bb(R)$`, `$cal(A)$`, `$frak(g)$`, `$bold(x)$` | Math alphabets |
| `*bold*`, `_italic_`, `` `code` `` | Single-line text styles |
| `= Title`, `== Section`, `=== Subsection` | Headings at the start of a shaping run |

The font recognizes 546 symbol names, operators and shorthands. Use spaces between variables, as in `$a b$`. Several letters together denote a name, such as `alpha` or `sin`. Quote words inside an equation. Use matching spaces at both dollar signs for display style, or leave both spaces out for inline math. See [symbol names](src/typst_symbols.py) and [recognized calls](src/frontend.py).

### Aligning a derivation

Use a single backslash followed by a space for each row break. Put `&` before the point to align. An omitted left side continues the previous step. Without alignment points the rows are centered.

```typst
$ 2 x + 1 &= 5 \ 2 x &= 4 \ x &= 2 $
```

Keep this on **one source line** in a normal text field. The font stacks the rows within that line. Increase the line height for tall equations. Up to eight columns can alternate right and left alignment, and the table takes two levels of the layout budget. Use alignment points only at the top level of an equation.

In the playground you can also paste a single equation across physical lines. The editor shows the source above a preview that joins lines with spaces. The explicit backslash still determines the displayed rows. Copying keeps the original line breaks. The preview leaves multiple equations and strings containing line breaks alone.

## Limits

- A formula must fit in a single shaping run. Line breaks, font fallback, syntax highlighting and some editors split text into separate runs. If your app separates Greek and Latin runs, use `alpha` instead of `α` in mixed text. Allow enough line height for tall expressions. Tested with HarfBuzz and Chromium. Safari, Office and native platform text controls may behave differently. A font cannot create a block or move surrounding lines.
- The parser supports up to seven levels of layout groups. Each script and fraction argument uses a level, and a matrix uses three. Use parentheses for repeated powers. Up to three consecutive fraction slashes can be reduced at one level. Use small matrices with up to ten columns. Indexed roots accept one ASCII letter or a digit from 2 to 9. For `mat` and `vec`, put `delim:` first, with zero or one space after the colon.
- Incomplete formulas and many unsupported inputs stay as source. This is a finite grammar, so some unsupported expressions can still display incorrectly. It does not evaluate Typst code, resolve user-defined names, import packages, implement general named arguments or align separate shaping runs.
- The font uses Computer Modern metrics and TexFont's layout algorithms. Spacing, sizes and optical details can differ from Typst. Plain text and markup primarily support Latin characters. Selection and cursor behavior depend on the host application.
- The underlying text is the accessible source. For published documents that need semantic math, page layout or precise Typst output, use the Typst compiler.

## Build and test

Use [uv](https://docs.astral.sh/uv/), Python 3.12 or later and GNU Make 4.3 or later. The source outlines are included. The initial build takes several minutes and several GB of memory.

```sh
uv sync --frozen
make build        # dist/typfont.otf and dist/typfont.woff2
make test         # HarfBuzz layout, editing fallback, metadata and markup
make site         # _site/ plus both ZIP downloads in dist/
make serve        # http://127.0.0.1:8792/
```

Without Make, run `uv run --frozen src/build.py` and `uv run --frozen tools/package.py` from the repository root. For browser tests, install Chromium with `uv run --frozen playwright install chromium` or set `CHROMIUM` to an existing executable. Run `make check` to test the playground and generate `dist/comparison.png` with side-by-side TypFont and Typst renders. For individual glyph positions, run `uv run tests/shape.py '$a/b$'`.

### Measuring shaping performance

Extract [v0.2.0](https://github.com/Mihir-Null/TypFont/releases/tag/v0.2.0) into a separate directory, then run `uv run --frozen tests/benchmark.py /path/to/baseline` after `make build`. Both directories should contain `typfont.otf` and `typfont.woff2`. The benchmark checks that the two fonts produce the same glyphs and positions for seven shared examples. It then alternates between the fonts on the same machine and reports median HarfBuzz shaping time per example. Timings exclude loading the font and drawing the glyphs.

Main-branch [builds](https://github.com/Mihir-Null/TypFont/actions/workflows/build.yml) publish the size and timing table in the workflow summary. Treat small timing differences as estimates. Host load and HarfBuzz versions can affect the results.

## How the font works

1. The build compiles Typst spellings and syntax into OpenType glyph substitutions. Each math token retains a temporary copy of its spelling so malformed expressions can revert to source.
2. Contextual substitutions match nested groups, identify function arguments and mark operand boundaries. Scripts bind before fractions. A slash wraps its two operands as the numerator and denominator of a fraction.
3. TexFont's layout machinery measures each box using invisible digits, then positions glyphs with cursive attachments. The text field itself never changes.
4. Before writing the font, the generator tracks which glyphs can occur at each stage and drops unreachable substitutions. It retains marks that can block a match and follows contextual outputs until no new glyphs appear.

The build workflow tests pushes and pull requests. On a repository with GitHub Pages enabled and **GitHub Actions** selected as the source, the main branch publishes the playground. The workflow then downloads every published file and compares its SHA-256 digest with the tested build. A version tag such as `v0.1.0` publishes the tested downloads as a GitHub release.

## Credits and licenses

[TexFont](https://github.com/theblazehen/texfont) © 2026 Jasmin Le Roux. The generator, tests and site use the [MIT license](LICENSE). The source fonts and both generated font files use the [GUST Font License](sources/GUST-FONT-LICENSE.txt), incorporating [LPPL 1.3c](sources/LPPL-1.3c.txt) or later. New Computer Modern is by Antonis Tsolomitis and Latin Modern by Bogusław Jackowski and Janusz M. Nowacki. See [NOTICE.md](NOTICE.md) for provenance, changes and links to the original distributions.
