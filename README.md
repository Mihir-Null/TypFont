# TypFont

**Type `$(a+b)/sqrt(c)$` in a text field set in TypFont.** The closing dollar sign turns it into a stacked fraction. Delete that sign to edit the expression, or copy the formula to get your original Typst source.

TypFont is a family of OpenType fonts for a subset of [Typst math](https://typst.app/docs/reference/math/). The font shapes the text locally in applications that support its OpenType features. The playground includes a [local fallback](docs/webkit.md) for browsers that draw fractions on a single baseline.

**Based on [TexFont](https://github.com/theblazehen/texfont) by Jasmin Le Roux (theblazehen).** Its [original LaTeX demo](https://theblazehen.github.io/texfont/) inspired this project and its layout engine powers TypFont.

[Try the live playground](https://mihir-null.github.io/TypFont/) · [Download fonts and licenses](https://mihir-null.github.io/TypFont/typfont.zip) · [Download the offline playground](https://mihir-null.github.io/TypFont/typfont-demo.zip) · [Compare with Typst](https://mihir-null.github.io/TypFont/comparison.png)

These links follow the latest tested Pages build. For a fixed version with SHA-256 checksums, use the [v2.1.0 release](https://github.com/Mihir-Null/TypFont/releases/tag/v2.1.0). See the [TexFont 2.2 review](docs/upstream.md) for the changes we adapted and the measurements behind them.

<img src="docs/editor.png" width="597" alt="TypFont rendering the quadratic formula above the original Typst source">

## What changed in 2.1?

- **Text** uses the selected face’s standard Latin ligatures in prose, emphasis and headings. Try `Office affinity` beside `` `Office affinity` ``. Code keeps separate letters. To disable text ligatures, turn off OpenType `liga` or use CSS `font-variant-ligatures: no-common-ligatures`. Math uses `ccmp` independently.
- **Math** uses more of New Computer Modern’s built-in sizes and assembles tall fences from connected pieces. Try `$vec(a,b,c,d,e,f)$`, `$cases(reverse: #true,x,y)$` and `$binom(n/2,k/3)$`. Existing family names and filenames stay the same. Documents with ligatures, fractions or resizable fences can reflow.
- **WebKit** can show stacked math in the playground and custom generator even when native shaping loses the vertical positions. The [preview](docs/webkit.md) keeps your original source editable.

## Choose a base font

TypFont Libertinus is the default. Its prose, math and code faces come from the same font files as Typst 0.15.2. Every family includes **New Computer Modern Math**, the same Typst syntax and the same recovery of unfinished input.

| Installed family | Prose | Inline code | Filenames, with `.otf` or `.woff2` |
| --- | --- | --- | --- |
| **TypFont Libertinus** | Libertinus Serif | DejaVu Sans Mono | `typfont` |
| **TypFont Classic** | Latin Modern Roman | New Computer Modern Mono | `typfont-classic` |
| **TypFont Inter** | Inter | DejaVu Sans Mono | `typfont-inter` |
| **TypFont JetBrains Mono** | JetBrains Mono | JetBrains Mono | `typfont-jetbrains-mono` |
| **TypFont Custom** | Your own faces | Your choice, default DejaVu Sans Mono | `typfont-custom` |

**Upgrading from 1.0** — Existing web links to `typfont.woff2` now load Libertinus. For the previous text design, change the URL to `typfont-classic.woff2` or install **TypFont Classic**. CSS aliases such as `TypFont` can stay the same. Desktop applications must select the new family name. The old TypFont Regular can remain installed. All four families reduce fraction padding from 0.12 to 0.10 em per side. Keep [v1.0.0](https://github.com/Mihir-Null/TypFont/releases/tag/v1.0.0) for exact historical layout.

**Bring your own typeface** — Use the [local browser generator](https://mihir-null.github.io/TypFont/custom.html) or [command-line guide](docs/custom.md). You can set regular, bold, italic, heading and code faces, or supply just a regular font and its license. Files stay on your device. Review [licensing](docs/licenses.md) first.

## Try it

Open the [playground](https://mihir-null.github.io/TypFont/) or extract the offline ZIP and open `index.html`. Pick a **Base font**, then choose **Compare all** to see the same source in each family as you type. The install links update with your selection. Choose **Try** beside an example to load it. Open **Find a symbol** to search by name, shorthand or character. Try pasting `→` or `ℝ` and pick a spelling to see it in the editor. **Restore draft** brings back your last edit after browsing examples or resetting. The draft lives in this tab until you reload or close it. Switch to **Source** to see the same text in a plain font.

On the web, **Copy link** puts the source and any non-default family in the URL fragment. Anyone with the link can read it. The editor limits the encoded fragment value to 4,096 characters. TypFont does not send it to a sharing service. The offline ZIP includes the same fonts and examples with sharing turned off.

For desktop use, install `typfont.otf`, select **TypFont Libertinus** in an application with OpenType shaping, and type the dollar signs too. For a website, put `typfont.woff2` next to your stylesheet and apply it to the field.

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
| `$mat(delim: "[", 1,2;3,4)$`, `$vec(x,y,delim: bracket)$` | Square brackets using a literal character or a named delimiter |
| `$mat(delim: #none,1,2;3,4)$`, `$cases(reverse: #true,x,y)$` | Bare matrix or right-hand brace |
| `$lr([0,1))$`, `$lr(\{x mid(\|) x/2 \})$` | A half-open interval and a set with a sized middle bar |
| `$round(a/b)$`, `$chevron(x)$`, `$bracket(a/b)$` | Callable delimiters that grow with the expression |
| `$a\/b$`, `$frac(a\,b,c)$` | Literal slash or comma inside a function argument |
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

### Choosing delimiters

Use one named option at the start or end of a `mat`, `vec` or `cases` call. For `delim:` use `#none`, a quoted endpoint such as `"["`, or a supported name such as `paren`, `brace`, `bracket`, `chevron`, `floor`, `ceil`, `bar` or `bar.v.double`. For `cases` you can choose `reverse: #true` or `reverse: #false`. Write the value immediately after the colon or leave one space.

**Upgrading from 0.3** — `bar(x)` now produces vertical bars like `abs(x)`, following Typst. Use `macron(x)` for the accent or `overline(x)` for a line over the whole expression.

### Aligning a derivation

Use a single backslash followed by a space for each row break. Put `&` before the point to align. An omitted left side continues the previous step. Without alignment points the rows are centered.

```typst
$ 2 x + 1 &= 5 \ 2 x &= 4 \ x &= 2 $
```

Keep this on **one source line** in a normal text field. The font stacks the rows within that line. Increase the line height for tall equations. Up to eight columns can alternate right and left alignment, and the table takes two levels of the layout budget. Use alignment points only at the top level of an equation.

In the playground you can also paste a single equation across physical lines. The editor shows the source above a preview that joins lines with spaces. The explicit backslash still determines the displayed rows. Copying keeps the original line breaks. The preview leaves multiple equations and strings containing line breaks alone.

## How closely does it match Typst?

We compared 80 strings in each of four families with native Typst 0.15.2. In Libertinus, `Office affinity` now matches Typst at **5.586 em**. Across eight examples with ligatures the median absolute width error fell from 2.379% in v2.0 to 0.000% in v2.1. Across 16 tall-delimiter examples it fell from 2.825% to 0.111%. The median ink-height error for those delimiters fell from 0.543 em to zero.

These figures describe the test strings. Individual samples still differ. The width of `$overbrace(1 + dots.c + n, n)$` differs by 8.89%, and very large or deeply nested expressions can exceed the available sizes.

[See all four families alongside Typst](https://mihir-null.github.io/TypFont/variants.png) · [Read the benchmark and limits](docs/fidelity.md) · [Download the measurements](https://mihir-null.github.io/TypFont/fidelity.json)

## Limits

- A formula must fit in a single shaping run. Line breaks, font fallback, syntax highlighting and some editors split text into separate runs. If your app separates Greek and Latin runs, use `alpha` instead of `α` in mixed text. Allow enough line height for tall expressions. A font cannot create a block or move surrounding lines.
- The parser supports up to seven levels of layout groups. Each script and fraction argument uses a level, and a matrix uses three. Use parentheses for repeated powers. Up to three consecutive fraction slashes can be reduced at one level. Use small matrices with up to ten columns. Fences have a finite set of sizes. Very tall cells or many rows can extend beyond the largest assembly. Angle brackets have no extensible pieces in the source font. Indexed roots accept one ASCII letter or a digit from 2 to 9.
- Incomplete formulas and many unsupported inputs stay as source. This is a finite grammar, so some unsupported expressions can still display incorrectly. It does not evaluate Typst code, resolve user-defined names, import packages, implement general named arguments or align separate shaping runs.
- The font uses Computer Modern metrics and TexFont's layout algorithms. Spacing, sizes and optical details can differ from Typst. Plain text and markup primarily support Latin characters. Selection and cursor behavior depend on the host application.
- The underlying text is the accessible source. For published documents that need semantic math, page layout or precise Typst output, use the Typst compiler.

### Application support

The tests cover HarfBuzz, Linux Pango and the online and offline playgrounds in Chromium, Firefox and WebKit on Linux. For a quick check, try `$a/b$`, `$mat(1,2;3,4)$` and a line of prose with an equation in the middle.

- The playground probes the browser after the font loads. When a browser reports source widths or stops shaping a matrix early, the playground keeps a separate preview. Its shaping hints stay out of the source, copy button and shared links. Chromium 161.0.8219.4 needed this for matrices and some sums. A plain text field in the same browser can still show incomplete math.
- In Linux WebKit 27.2, a fraction measured correctly but drew on one baseline. The playground and custom generator detect this in the painted pixels and [render the same font with local HarfBuzz and SVG](docs/webkit.md). If that preview is unavailable or too large, the source stays readable. A plain text field in the same browser can still flatten math.
- The font advertises Latin coverage and positioning through the OpenType `mark` feature for Windows applications. A forward lookup handles up to nine rows and three middle fences on engines that skip reverse chaining. Tests simulate this omission. Native Windows applications and Apple Safari remain unverified.

## Build and test

Use [uv](https://docs.astral.sh/uv/), Python 3.12 or later and GNU Make 4.3 or later. The source outlines are included. The initial build takes several minutes and several GB of memory.

```sh
uv sync --frozen
make build        # all four OTF and WOFF2 pairs in dist/
make test         # HarfBuzz layout, editing fallback, metadata and markup
make site         # _site/, both ZIP downloads and dist/typfont-custom.html
make serve        # http://127.0.0.1:8792/
```

Without Make, run `uv run --frozen src/build.py --variant all` and `uv run --frozen tools/package.py` from the repository root. To build one family, use `--variant libertinus`, `classic`, `inter` or `jetbrains-mono`. A plain `uv run --frozen src/build.py` builds the default and its shared Classic engine. The first site build downloads pinned [browser runtime dependencies](docs/runtime.md). Font generation alone works offline after the Python dependencies are installed.

Run `uv run --frozen playwright install chromium` and `make check` to test the playground and generate `dist/comparison.png`, `dist/variants.png` and `dist/fidelity.json`. The comparison sheets pair native Typst with WOFF2 samples. Tests check browser widths and the painted top and bottom edges of tall formulas against the desktop font. Set `CHROMIUM` to use an existing executable.

```sh
uv run --frozen playwright install --with-deps chromium firefox webkit
BROWSERS=chromium,firefox,webkit make check
uv run --frozen tests/shape.py '$a/b$'
uv run --frozen tools/metrics.py
uv run --frozen tests/shapers.py  # downloads three additional HarfBuzz versions
```

On Debian or Ubuntu, install `python3-gi`, `python3-gi-cairo` and `gir1.2-pango-1.0` and run `/usr/bin/python3 tests/pango.py` for a native desktop check. It loads all four OTFs for that process only.

### Measuring shaping performance

Download all eight OTF and WOFF2 files from [v2.0.0](https://github.com/Mihir-Null/TypFont/releases/tag/v2.0.0) into a separate directory. After `make build`, run `uv run --frozen tests/benchmark.py /path/to/baseline`. The [compatibility check](docs/fidelity.md#compatibility-and-shaping-speed) compares visible outlines and positions for eleven inputs in each family. It also reports file sizes and median HarfBuzz shaping times.

Main-branch [builds](https://github.com/Mihir-Null/TypFont/actions/workflows/build.yml) publish the size and timing table in the workflow summary. Treat small timing differences as estimates. Host load and HarfBuzz versions can affect the results.

## How the font works

1. The build compiles Typst spellings and syntax into OpenType glyph substitutions. Each math token retains a temporary copy of its spelling so malformed expressions can revert to source.
2. Contextual substitutions match nested groups, identify function arguments and mark operand boundaries. Scripts bind before fractions. A slash wraps its two operands as the numerator and denominator of a fraction.
3. The layout rules measure boxes using invisible digits. Adapting TexFont 2’s approach, the font attaches zero-width pieces to one another and advances by the width of the finished formula. This keeps platforms such as Pango from interpreting backwards moves as extra space. When a formula exceeds the five-digit hexadecimal width counter, the font falls back to cursive positioning.
4. Each formula forms a cluster. The glyphs share repeated outlines through CFF subroutines. The source in the text field stays intact.
5. Before writing the font, the generator tracks which glyphs can occur at each stage and drops unreachable substitutions. It retains marks that can block a match and follows contextual outputs until no new glyphs appear.
6. [The family generator](src/variants.py) fits each text face to the compiled Classic font, replaces its text advances, ligatures and kerning, and reuses the math substitution and positioning tables. The [custom generator](docs/custom.md) uses the same code locally and in the browser.

The build workflow tests pushes and pull requests. On a repository with GitHub Pages enabled and **GitHub Actions** selected as the source, the main branch publishes the playground. The workflow then downloads every published file and compares its SHA-256 digest with the tested build. A version tag such as `v2.1.0` publishes the tested files and `SHA256SUMS` as a GitHub release, then verifies the downloads.

## Credits and licenses

[TexFont](https://github.com/theblazehen/texfont) © 2026 Jasmin Le Roux, with contributions by PabloPC05. The generator, tests and site use the [MIT license](LICENSE). The generated Libertinus, Inter and JetBrains Mono fonts use the SIL Open Font License 1.1. Classic uses the [GUST Font License](sources/GUST-FONT-LICENSE.txt), incorporating [LPPL 1.3c](sources/LPPL-1.3c.txt) or later. All families include New Computer Modern by Antonis Tsolomitis and Latin Modern by Bogusław Jackowski and Janusz M. Nowacki. Keep the [notices](NOTICE.md) and [applicable licenses](docs/licenses.md) when sharing. See also the [source manifest](sources/README.md) and [browser compiler licenses](docs/runtime.md).
