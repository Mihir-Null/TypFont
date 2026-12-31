# TypFont credits and font manifest

TypFont is an independent project built on [TexFont](https://github.com/theblazehen/texfont) by **Jasmin Le Roux (theblazehen)**. Try the [original LaTeX demo](https://theblazehen.github.io/texfont/).

## Code

We adapted the [TexFont source at 6275b4a](https://github.com/theblazehen/texfont/tree/6275b4aaebdd29e3e3352009fe4ec7af252eb5d5) under the MIT license. Its copyright and permission notice are in LICENSE. The OpenType assembler, glyph generation, Computer Modern measurements, math layout and shaping inspector come from that work. TypFont replaces the LaTeX frontend and macro system with Typst math and markup rules, adds symbols and error recovery, and provides its own tests, packaging and playground.

For TypFont 1.0, we reviewed [TexFont through v2.0.0](https://github.com/theblazehen/texfont/tree/52778d4bea36003cf825ff27e2650d8ad2c769d5). We adapted its mark attachment and width accumulation, cluster handling, CFF outline sharing, matrix centering and browser measurements. Our [review of the changes](https://github.com/Mihir-Null/TypFont/blob/main/docs/upstream.md) explains where we used Typst’s own measurements and syntax.

## Fonts

The derived family **TypFont Regular** consists of `typfont.otf` and its web version `typfont.woff2`. Both are distributed under the [GUST Font License](https://tug.org/fonts/licenses/GUST-FONT-LICENSE.txt), incorporating the LaTeX Project Public License version 1.3c or later. See GUST-FONT-LICENSE.txt and LPPL-1.3c.txt in the distribution or the repository's sources directory.

The outlines come from the following projects. The links provide access to complete, unmodified distributions.

- [New Computer Modern](https://ctan.org/pkg/newcomputermodern) by Antonis Tsolomitis. We use NewCMMath-Regular, NewCM08-Regular, NewCM10-Bold, NewCM10-Italic, NewCMMono10-Regular and NewCMSans10-Regular.
- [Latin Modern](https://ctan.org/pkg/lm) by Bogusław Jackowski and Janusz M. Nowacki on behalf of TeX users groups. We use lmroman10-regular and lmromancaps10-regular.
- Both families build on Donald Knuth's Computer Modern.

We use selected outlines, rescale and combine them, adjust metrics, assemble delimiters and radicals, add rules and movement glyphs, and generate new character maps, naming and OpenType layout tables. The generated files have their own names. The [input fonts](https://github.com/Mihir-Null/TypFont/tree/main/sources) are unchanged.

TypFont is maintained by the [TypFont contributors](https://github.com/Mihir-Null/TypFont). The [source and build instructions](https://github.com/Mihir-Null/TypFont) are available on GitHub. Please report issues with these files to the [TypFont issue tracker](https://github.com/Mihir-Null/TypFont/issues).
