# Font licensing and redistribution

The [MIT license](../LICENSE) covers the TypFont generator, tests and playground code. The source fonts and generated font files have separate terms. [NOTICE.md](../NOTICE.md) lists the generated families, changes, copyright holders, trademarks and sources. The [input manifest](../sources/README.md) identifies the exact files used.

The playground also bundles a local preview engine. Keep `HarfBuzz-LICENSE.txt` with the distributed preview files. See the [preview notices](webkit.md#packaging-and-tests) and the [custom generator runtime](runtime.md) for the embedded dependencies.

## Sharing a bundled family

Keep the font’s copyright, family, description and license metadata intact. For redistribution, the simplest option is to share the full TypFont ZIP. If you repackage fonts, include the manifest, original notices and corresponding licenses. This also applies when you serve a WOFF2 on a website.

| Family | License for the generated OTF and WOFF2 | Additional files to retain |
| --- | --- | --- |
| TypFont Libertinus | [SIL Open Font License 1.1](../sources/libertinus/OFL.txt) | [DejaVu notices](../sources/dejavu/LICENSE.txt) and shared math notices |
| TypFont Classic | [GUST Font License](../sources/GUST-FONT-LICENSE.txt) | Shared math notices |
| TypFont Inter | [SIL Open Font License 1.1](../sources/inter/OFL.txt) | [DejaVu notices](../sources/dejavu/LICENSE.txt) and shared math notices |
| TypFont JetBrains Mono | [SIL Open Font License 1.1](../sources/jetbrains/OFL.txt) | Shared math notices |

**Shared math notices.** All four families contain modified New Computer Modern and Latin Modern material. Keep [NOTICE.md](../NOTICE.md), [GUST-FONT-LICENSE.txt](../sources/GUST-FONT-LICENSE.txt) and [LPPL-1.3c.txt](../sources/LPPL-1.3c.txt) together. The GUST license incorporates LPPL 1.3c or later and asks for new names for derived fonts. TypFont uses distinct family and file names.

LPPL clauses 6 and 10 govern distribution of derivatives, including those under a different license. The three OFL families use OFL 1.1 for the combined font, as required by OFL condition 5. The GUST-licensed originals retain their terms. When redistributing a modified family, identify it as modified, document your changes, direct support requests to your own project and preserve access to the unmodified originals. The complete [New Computer Modern](https://ctan.org/pkg/newcomputermodern) and [Latin Modern](https://ctan.org/pkg/lm) packages are available on CTAN.

**Text sources.** The OFL allows use, modification and redistribution subject to its conditions, including retaining notices and the license, respecting Reserved Font Names and keeping modified font software under the OFL. Do not sell an OFL font on its own. The [OFL FAQ](https://openfontlicense.org/ofl-faq/) discusses web use and embedding in documents.

- The bundled Libertinus release reserves “Linux Libertine”, “Biolinum” and “STIX Fonts”.
- The bundled Inter and JetBrains Mono releases declare no Reserved Font Names in their OFL texts. Their trademarks remain with their respective owners. Avoid implying endorsement.
- For DejaVu Sans Mono, retain the Bitstream Vera and Arev copyright, trademark and permission notices. Modified font names must avoid “Bitstream”, “Vera”, “Tavmjong Bah” and “Arev”. The typeface cannot be sold on its own.

## Checking a custom font

A license to install a font or embed it in a PDF may exclude creating a derivative font. Read the terms for **each** input face, including separate styles. Before generating a font, confirm that you may extract, modify, subset and combine the outlines. For web use, also confirm permission to convert and distribute a web font. A local build does not grant permission to redistribute it.

1. Keep each source license and copyright statement. Provide the license text and confirm that your intended use is allowed. For your own original typeface, provide the terms under which you permit its use.
2. Check the [OpenType embedding flags](https://learn.microsoft.com/en-us/typography/opentype/spec/os2#fstype). The custom generator accepts installable embedding (`fsType=0`) and editable embedding (`fsType=8`). It rejects more restrictive settings, including preview and print only, no subsetting and bitmap-only embedding. Passing this check says nothing about permission to modify the design.
3. Choose a distinct name. Check each license for reserved names and trademark restrictions. Keep the TypFont and TexFont credits and the shared math notices above.
4. Before sharing, review the combined terms. An OFL input requires the modified font to remain under the OFL. A proprietary license may prohibit that combination. If the terms conflict or you cannot establish permission, choose a different face or obtain permission from the rights holder.

The generator checks technical flags and asks for confirmation. It cannot authenticate ownership, interpret a contract or guarantee license compatibility.
