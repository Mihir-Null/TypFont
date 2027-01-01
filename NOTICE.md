# TypFont credits and font manifest

TypFont is an independent project built on [TexFont](https://github.com/theblazehen/texfont) by **Jasmin Le Roux (theblazehen)**. Try the [original LaTeX demo](https://theblazehen.github.io/texfont/).

## Code

We adapted the [TexFont source at 6275b4a](https://github.com/theblazehen/texfont/tree/6275b4aaebdd29e3e3352009fe4ec7af252eb5d5) under the MIT license. Its copyright and permission notice are in LICENSE. The OpenType assembler, glyph generation, Computer Modern measurements, math layout and shaping inspector come from that work. TypFont replaces the LaTeX frontend and macro system with Typst math and markup rules, adds symbols and error recovery, and provides its own tests, packaging and playground.

For TypFont 1.0, we reviewed [TexFont through v2.0.0](https://github.com/theblazehen/texfont/tree/52778d4bea36003cf825ff27e2650d8ad2c769d5). We adapted its mark attachment and width accumulation, cluster handling, CFF outline sharing, matrix centering and browser measurements. Our [review of the changes](https://github.com/Mihir-Null/TypFont/blob/main/docs/upstream.md) explains where we used Typst’s own measurements and syntax.

For TypFont 2.1 we reviewed [TexFont through v2.2.0](https://github.com/theblazehen/texfont/tree/9d8691dd15634a0a21b6a78e755526c8cc1635e6). We adapted work by Jasmin Le Roux and [PabloPC05](https://github.com/PabloPC05) on width calculation, forward lookup alternatives, CFF outlines, WOFF2 compression, cross-version tests and browser previews under the same MIT license.

The playground and custom generator include [harfbuzzjs and HarfBuzz](https://github.com/Mihir-Null/TypFont/blob/main/docs/webkit.md) for local preview. The downloads include `HarfBuzz-LICENSE.txt` and the standalone generator displays the notices under **Preview licenses**. Other embedded software has its own [runtime notices](https://github.com/Mihir-Null/TypFont/blob/main/docs/runtime.md).

## Font manifest

The following families are independent TypFont adaptations. Each listed filename stem covers both `.otf` and `.woff2`. The [source manifest](https://github.com/Mihir-Null/TypFont/blob/main/sources/README.md) identifies every original file, version and license.

| Family | Stem | Text and code | Generated font license |
| --- | --- | --- | --- |
| TypFont Libertinus | `typfont` | Libertinus Serif and DejaVu Sans Mono | SIL Open Font License 1.1 |
| TypFont Classic | `typfont-classic` | Latin Modern Roman with New Computer Modern styles | GUST Font License |
| TypFont Inter | `typfont-inter` | Inter and DejaVu Sans Mono | SIL Open Font License 1.1 |
| TypFont JetBrains Mono | `typfont-jetbrains-mono` | JetBrains Mono | SIL Open Font License 1.1 |

The original **TypFont Regular** in [v1.0.0](https://github.com/Mihir-Null/TypFont/releases/tag/v1.0.0) remains under the GUST Font License. Classic carries forward that design. The unqualified filenames now select Libertinus. The [licensing guide](https://github.com/Mihir-Null/TypFont/blob/main/docs/licenses.md) covers additional source notices and user-supplied fonts.

### Shared math and fallback outlines

All variants use **New Computer Modern Math**. Additional outlines for math, alternate alphabets and fallback characters come from the same sources as Classic. These source files are distributed under the [GUST Font License](https://tug.org/fonts/licenses/GUST-FONT-LICENSE.txt), incorporating [LPPL 1.3c](https://www.latex-project.org/lppl/lppl-1-3c/) or later. Complete original distributions are available from CTAN.

- [New Computer Modern](https://ctan.org/pkg/newcomputermodern) by Antonis Tsolomitis. TypFont uses NewCMMath-Regular, NewCM08-Regular, NewCM10-Bold, NewCM10-Italic, NewCMMono10-Regular and NewCMSans10-Regular.
- [Latin Modern](https://ctan.org/pkg/lm), copyright 2003, 2009 Bogusław Jackowski and Janusz M. Nowacki on behalf of TeX users groups. TypFont uses lmroman10-regular and lmromancaps10-regular.
- Both build on Donald Knuth’s Computer Modern.

### Additional text designs

- [Libertinus](https://github.com/alerque/libertinus/releases/tag/v7.051), copyright © 2012–2024 The Libertinus Project Authors, with Reserved Font Names “Linux Libertine”, “Biolinum” and “STIX Fonts”. SIL Open Font License 1.1.
- [Inter](https://github.com/rsms/inter/releases/tag/v4.1), copyright (c) 2016 The Inter Project Authors. SIL Open Font License 1.1. Inter is a trademark of Rasmus Andersson.
- [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304), copyright 2020 The JetBrains Mono Project Authors. SIL Open Font License 1.1. JetBrains Mono is a trademark of JetBrains s.r.o.
- [DejaVu Sans Mono](https://github.com/dejavu-fonts/dejavu-fonts/releases/tag/version_2_37), copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Bitstream Vera is a trademark of Bitstream, Inc. DejaVu changes are in the public domain. Imported Arev glyphs are copyright (c) 2006 by Tavmjong Bah. All Rights Reserved. See the [full permission notices](https://github.com/Mihir-Null/TypFont/blob/main/sources/dejavu/LICENSE.txt).

### Changes and maintenance

TypFont selects, transforms and combines outlines, adjusts metrics, assembles delimiters and radicals, adds rules and movement glyphs, and generates character maps, family names and OpenType layout tables. The configurable families replace text outlines and advances by style while retaining the shared math program. The [input font binaries](https://github.com/Mihir-Null/TypFont/tree/main/sources) are unchanged.

The design names identify the source typefaces. Their authors and trademark owners do not sponsor, endorse or maintain TypFont. The [TypFont contributors](https://github.com/Mihir-Null/TypFont) maintain the derived families. See the [source and build instructions](https://github.com/Mihir-Null/TypFont) and report issues to the [TypFont issue tracker](https://github.com/Mihir-Null/TypFont/issues).
