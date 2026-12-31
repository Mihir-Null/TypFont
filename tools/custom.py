"""Create a private TypFont family from local outline fonts."""
import argparse
import os
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from build import engine, verify_sources
from variants import custom, Face, ROLES, TEMPLATE


def configure(args):
    config = {}
    root = Path.cwd()
    if args.config:
        root = args.config.resolve().parent
        with args.config.open("rb") as stream:
            config = tomllib.load(stream)
    valid = {*ROLES, "family", "licenses", "headings", "text_scale", "code_scale"}
    if unknown := set(config) - valid:
        raise ValueError(f"Unknown setting(s): {', '.join(sorted(unknown))}")
    files = {}
    for role in ROLES:
        if path := getattr(args, role):
            files[role] = path.resolve()
        elif role in config:
            files[role] = (root / config[role]).resolve()
    if "regular" not in files:
        raise ValueError("Select --regular FONT or a configuration with a regular face")
    if not isinstance(config.get("licenses", []), list):
        raise ValueError("licenses must be an array of file paths")
    licenses = [*(root / p for p in config.get("licenses", [])), *args.license]
    options = {}
    for key in ("text_scale", "code_scale", "headings", "family"):
        value = getattr(args, key)
        if value is not None or key in config:
            options[key] = value if value is not None else config[key]
    return files, [p.resolve() for p in licenses], options


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="read a TOML preset (relative paths are local to the preset)")
    for name in ROLES:
        parser.add_argument("--" + name, type=Path, metavar="FONT", help=f"TTF/OTF face for {name}")
    parser.add_argument("--license", action="append", default=[], type=Path, metavar="FILE",
                        help="UTF-8 license text. Repeat for additional inputs")
    parser.add_argument("--confirm-rights", action="store_true",
                        help="I have permission to modify, subset, combine and embed every face")
    parser.add_argument("--inspect", action="store_true", help="report metadata and embedding flags without generating fonts")
    parser.add_argument("--text-scale", type=float)
    parser.add_argument("--code-scale", type=float)
    parser.add_argument("--headings", nargs=3, type=float, metavar=("H1", "H2", "H3"))
    parser.add_argument("--family", help="distinct family name (default: TypFont Custom)")
    parser.add_argument("--out", type=Path, default=Path("dist/custom"))
    args = parser.parse_args()
    try:
        files, licenses, options = configure(args)
        if args.inspect:
            for role, path in files.items():
                face = Face(path)
                print(f"{role}: {face.label}, fsType={face.font['OS/2'].fsType}, UPM={face.upm}, "
                      f"x-height={face.x_height:.3f} em, auto scale={face.scale():.4f}")
                print(face.copyright, face.terms, sep="\n")
            print("Embedding flags alone do not establish permission to modify a font.")
            return
        if not args.confirm_rights or not licenses:
            parser.error("provide --license FILE and --confirm-rights after reviewing the terms of every input")
        out = args.out.resolve()
        os.chdir(ROOT)
        verify_sources()
        # The release archive contains a ready-to-use engine. A fresh
        # checkout can generate it from source without a font installation.
        template = TEMPLATE if TEMPLATE.exists() else Path(TEMPLATE.name)
        if not template.exists():
            engine()
            template = TEMPLATE
        notice = custom(files, licenses, out, template=template, confirm_rights=True, **options)
    except Exception as exc:
        parser.error(str(exc) or type(exc).__name__)
    print("Wrote", out / "typfont-custom.otf", out / "typfont-custom.woff2", out / "NOTICE.txt", sep="\n")
    print("Style scales" + notice.rsplit("Style scales", 1)[1].split("\n\n", 1)[0])


if __name__ == "__main__":
    main()
