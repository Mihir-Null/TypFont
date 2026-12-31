"""Build any or all TypFont families from a shared Classic engine."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys

from variants import PRESETS, SOURCES, TEMPLATE, preset


def verify_sources():
    for line in (SOURCES / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if sha256((SOURCES / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected source font or license contents: {name}")


def engine(force=False):
    verify_sources()
    inputs = [*Path("src").glob("*.py"), Path("src/cm.json"), Path("uv.lock"),
              *SOURCES.glob("newcm/*.otf"), *SOURCES.glob("lm/*.otf")]
    inputs = [p for p in inputs if p.name not in ("build.py", "variants.py")]
    if force or any(not path.is_file() or any(p.stat().st_mtime_ns > path.stat().st_mtime_ns
                                                for p in inputs)
                    for path in [TEMPLATE, TEMPLATE.with_suffix(".woff2")]):
        subprocess.run([sys.executable, "src/core.py"], check=True,
                       env={**os.environ, "PYTHONHASHSEED": "0"})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prefix", nargs="?", type=Path, help="also copy this family to PREFIX.otf and PREFIX.woff2")
    ap.add_argument("--variant", choices=["all", "classic", "libertinus", "inter", "jetbrains-mono"],
                    default="libertinus")
    ap.add_argument("--recompile", action="store_true", help="regenerate the math tables")
    args = ap.parse_args()
    if args.prefix and args.variant == "all":
        ap.error("prefix applies to one variant only")
    engine(args.recompile)
    if args.variant == "all":
        with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 1, len(PRESETS))) as pool:
            list(pool.map(preset, PRESETS))
        return
    key = args.variant.removesuffix("-mono")
    if key != "classic":
        preset(key)
    if args.prefix:
        args.prefix.parent.mkdir(parents=True, exist_ok=True)
        for suffix in (".otf", ".woff2"):
            src = TEMPLATE if key == "classic" else Path("dist") / PRESETS[key][-1]
            src, dst = src.with_suffix(suffix), Path(str(args.prefix) + suffix)
            if src.resolve() != dst.resolve():
                shutil.copyfile(src, dst)


if __name__ == "__main__":
    main()
