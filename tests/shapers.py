"""Compare positions and advances across HarfBuzz releases, inspired by TexFont."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import uharfbuzz as hb


def layout(path, examples):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    result = []
    for source in examples:
        buf = hb.Buffer()
        buf.add_str(source)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        stream = [(g.codepoint, p.x_offset, p.y_offset, p.x_advance, p.y_advance)
                  for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]
        result.append(hashlib.sha256(json.dumps(stream).encode()).hexdigest())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--folder", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if args.worker:
        paths, examples = json.load(sys.stdin)
        print(json.dumps([hb.version_string(), [layout(p, examples) for p in paths]]))
        return

    from fidelity import GROUPS, REFERENCES

    paths = [str(args.folder / (stem + ".otf")) for stem in REFERENCES]
    texts = [item for group in GROUPS.values() for item in group]
    texts += ["$floor(x$", "cost $5 and $6", "Office `ff` *file* and _flight_", "$sqrt($",
              r"$lr(\{x mid(|) a/b mid(|) y \})$", "$vec(a,b,c,d,e,f,g,h)$"]
    reference = [layout(p, texts) for p in paths]
    for version in ("0.45.0", "0.52.0", "0.54.0"):
        command = ["uv", "run", "--no-project", "--python", "3.12", "--with",
                   f"uharfbuzz=={version}", "python", __file__, "--worker"]
        result = subprocess.run(command, input=json.dumps([paths, texts]),
                                text=True, stdout=subprocess.PIPE, check=True)
        release, observed = json.loads(result.stdout)
        failures = [(path, text) for path, ref, actual in zip(paths, reference, observed, strict=True)
                    for text, a, b in zip(texts, ref, actual, strict=True) if a != b]
        print(f"HarfBuzz {release} vs {hb.version_string()} · {len(texts)*len(paths)} runs · "
              f"{len(failures)} differences")
        if failures:
            raise SystemExit(f"Different shaping in {failures[:5]}")


if __name__ == "__main__":
    main()
