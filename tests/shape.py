"""Shape strings and print what the font draws: glyph @ x,y. For debugging."""
import sys, time
import uharfbuzz as hb

face = hb.Face(hb.Blob.from_file_path("dist/typfont.otf"))
font = hb.Font(face)


def names(s):
    return [name for name, _, _ in shape(s)[0]]


def shape(s, features=None):
    b = hb.Buffer()
    b.add_str(s)
    b.guess_segment_properties()
    if not s:
        return [], 0, 0, 0, 0.0
    t = time.perf_counter()
    hb.shape(font, b, features or {})
    dt = time.perf_counter() - t
    x, end, out = 0, 0, []
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        n = font.glyph_to_string(i.codepoint).removeprefix("piece_")
        # The final advance glyphs are blank and carry no vertical move.
        if n != "pad" and not n.startswith("pay_"):
            end = p.y_offset + (int(n[2:]) if n.startswith("v_") else 0)
        if n.startswith(("g", "t_", "dl_", "rad", "acc", "bar", "h", ".")) or n.startswith(("tbf_", "tit_", "tt_")):
            out.append((n, x + p.x_offset, p.y_offset))
        x += p.x_advance
    return out, x, end, len(b.glyph_infos), dt


if __name__ == "__main__":
    for s in sys.argv[1:]:
        out, x, end, n, dt = shape(s)
        print(f"{s}\n  width {x}, final y {end}, {n} glyphs, {dt*1000:.1f} ms")
        print("  " + " ".join(f"{g}@{a},{b}" for g, a, b in out))
