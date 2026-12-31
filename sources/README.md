# Source fonts and provenance

The 18 font files here are unchanged upstream binaries. The generator reads them locally. [SHA256SUMS](SHA256SUMS) pins every font and license notice in this directory. To check the files, run the following from the repository root.

```sh
(cd sources && sha256sum -c SHA256SUMS)
```

## Typst defaults

[Typst Assets at ab9eed7](https://github.com/typst/typst-assets/tree/ab9eed7b046c6a29f6cdb8566f4b44fb46a2f57f/files/fonts) supplies these files under `files/fonts/`. The four files below and `newcm/NewCMMath-Regular.otf` also match the bytes embedded in the Python `typst` 0.15.2 Linux x86-64 wheel used for the reference comparisons.

| Directory | File names | License and notices |
| --- | --- | --- |
| `libertinus/` | `LibertinusSerif-Regular.otf`, `LibertinusSerif-Bold.otf`, `LibertinusSerif-Italic.otf` (7.051) | [SIL OFL 1.1](libertinus/OFL.txt) from [Libertinus v7.051](https://github.com/alerque/libertinus/blob/v7.051/OFL.txt) |
| `dejavu/` | `DejaVuSansMono.ttf` (2.37) | [Bitstream Vera and Arev notices](dejavu/LICENSE.txt), reproduced from the [DejaVu section of Typst Assets’ NOTICE](https://github.com/typst/typst-assets/blob/ab9eed7b046c6a29f6cdb8566f4b44fb46a2f57f/NOTICE#L139-L236) |

## Alternate text designs

These files use the static faces in the official release archives. The archive digests are SHA-256. The [individual file digests](SHA256SUMS) refer to the extracted files.

| Directory | Release and archive paths | License |
| --- | --- | --- |
| `inter/` | [Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1), `Inter-4.1.zip`, `extras/otf/Inter-{Regular,Bold,Italic}.otf` (font version 4.001) | [SIL OFL 1.1](inter/OFL.txt), from the archive’s `LICENSE.txt` |
| `jetbrains/` | [JetBrains Mono 2.304](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304), `JetBrainsMono-2.304.zip`, `fonts/ttf/JetBrainsMono-{Regular,Bold,Italic}.ttf` | [SIL OFL 1.1](jetbrains/OFL.txt), from the archive’s `OFL.txt` with trailing whitespace removed |

```text
9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e  Inter-4.1.zip
6f6376c6ed2960ea8a963cd7387ec9d76e3f629125bc33d1fdcd7eb7012f7bbf  JetBrainsMono-2.304.zip
```

## Shared math and Classic

These eight files and the [GUST Font License](GUST-FONT-LICENSE.txt) and [LPPL 1.3c](LPPL-1.3c.txt) texts match [TexFont at 6275b4a](https://github.com/theblazehen/texfont/tree/6275b4aaebdd29e3e3352009fe4ec7af252eb5d5/sources). The CTAN links lead to the complete upstream packages.

| Directory | Files | Project |
| --- | --- | --- |
| `newcm/` | `NewCMMath-Regular.otf`, `NewCM08-Regular.otf`, `NewCM10-Bold.otf`, `NewCM10-Italic.otf`, `NewCMMono10-Regular.otf`, `NewCMSans10-Regular.otf` | [New Computer Modern](https://ctan.org/pkg/newcomputermodern) by Antonis Tsolomitis |
| `lm/` | `lmroman10-regular.otf`, `lmromancaps10-regular.otf` | [Latin Modern](https://ctan.org/pkg/lm) by B. Jackowski and J. M. Nowacki, on behalf of TeX users groups |

The separate GPL-licensed `NewCM10-Regular.otf` is excluded. Classic uses Latin Modern Roman for upright prose.

See [NOTICE.md](../NOTICE.md) for attribution and [font licensing](../docs/licenses.md) for generated files and custom builds.
