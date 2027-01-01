"""Final formula positioning, adapted from Jasmin Le Roux's TexFont v2 (MIT).

Some shapers reverse negative advances. Attach zero-width pieces to each
other instead, then advance once the whole formula has been measured.
"""
from fontTools.misc.psCharStrings import T2CharString, calcSubrBias
from fontTools.otlLib import builder as ob
from fontTools.ttLib.tables import otTables as ot


def cluster(e, shown, spaces, advance, draw):
    """Keep a formula together, even for spaces inside a quoted operand."""
    moved = {g: draw("k_w" + g, [], advance[g]) for g in spaces}
    shown.extend(moved.values())

    def merge():
        e.liga({("nul",) * n: "nul" for n in range(2, 5)}, "one cluster")
        e.liga({(g, "nul"): g for g in shown}, "one cluster")

    # A ligature inherits its first component's source. Give each piece an
    # extra join, then move quoted spaces off actual space characters so
    # WebKit doesn't replace their advances. Keep slant correction with them.
    e.simple({g: ["nul", g] for g in shown}, "one cluster")
    merge()
    closer = [f"k_{n}" for n in range(-20, 0) if f"k_{n}" in e.kind]
    e.simple({g: [g, "nul"] for g in shown}, "word spaces")
    e.ctx([([set(moved.values()), set(closer)], {"nul": "nul"}, [])] +
          [([], {"nul": ["nul", k, to]}, [k, "nul", g]) for g, to in moved.items() for k in closer] +
          [([], {"nul": ["nul", to]}, [g]) for g, to in moved.items()], base=True, tag="word spaces")
    e.ctx([([to], dict.fromkeys([g, *closer], "nul"), []) for g, to in moved.items()] +
          [([to, "nul", "nul"], {g: "nul"}, []) for g, to in moved.items()],
          base=True, tag="word spaces")
    merge()


def attach(e, shown, advance, exits, outline, draw):
    """Accumulate signed advances in five hexadecimal digits.

    A base glyph between formulas stops the carry. TypFont has room after
    pruning for named marks, so the shapes remain inspectable without a
    separate table mapping temporary registers to glyphs.
    """
    pieces = [*shown, "nul"]
    moves = {g: exits.get(g, (advance[g], 0)) for g in pieces}
    pad = e.mark("pad")
    digits = range(16)
    # Adapted from TexFont 2.2 (6dedcdd). The high digit also stores the
    # sign so a shaper needs fewer passes through the intermediate stream.
    places = range(4)
    digit = {(j, v): e.mark(f"width_{j}_{v}") for j in places for v in digits}
    total = {(j, v, c): e.mark(f"sum_{j}_{v}_{c}")
             for j in places for v in digits for c in (0, 1)}
    high = {(v, sign): e.mark(f"sum_4_{v}_{-sign}") for v in digits for sign in (0, -1)}
    over, early = e.mark("width_over"), e.mark("width_early")
    hung = {g: e.mark("piece_" + g) for g in pieces}
    for g, h in hung.items():
        outline[h] = outline[g]

    assert all(abs(x) < 1 << 19 for x, _ in moves.values())
    alone = {v: high[v, -(v >> 3)] for v in digits}
    # The trailing pad and subsequent merge keep a CoreText replacement
    # space from acquiring a regular space's advance.
    e.simple({g: [hung[g], *(total[j, (x >> (4 * j)) & 15, 0] for j in places),
                  alone[(x >> 16) & 15], pad] for g, (x, _) in moves.items()}, "hang")
    e.liga({(g, pad): g for g in alone.values()}, "hang")

    # Each piece starts out as its own total. Only subsequent pieces add
    # the previous total and carry. A visible text glyph breaks the chain.
    for j in places:
        rules = []
        for prev in digits:
            for carry in ((0, 1) if j else (0,)):
                before = [{total[j, prev, c] for c in (0, 1)}]
                if j:
                    before.append({total[j - 1, v, carry] for v in digits})
                change = {}
                for v in digits:
                    hi, lo = divmod(prev + v + carry, 16)
                    change[total[j, v, 0]] = total[j, lo, hi]
                rules.append((before, change, []))
        e.ctx(rules, base=True, tag="add widths")

    def highest(state, v, carry):
        if state == over:
            return over
        prev, sign = state
        hi, lo = divmod(prev + v + carry, 16)
        return high.get((lo, sign + hi - (v >> 3)), over)

    e.ctx([([g, {total[3, v, c] for v in digits}],
            {alone[v]: highest(state, v, c) for v in digits}, [])
           for c in (0, 1) for state, g in [*high.items(), (over, over)]],
          base=True, tag="add widths")
    e.reverse([(dict.fromkeys(high.values(), over), [over])], base=True, tag="width in range")

    # Detect the last piece once, then propagate that decision through
    # the four lower digits, looking just one digit ahead at each step.
    ends = {high[v, 0] for v in digits}
    def column(j):
        return {total[j, v, c] for v in digits for c in (0, 1)}
    e.ctx([([], dict.fromkeys(high.values(), early), [column(0)]),
           ([], {high[v, -1]: early for v in digits}, [])], base=True, tag="last width")
    for j in reversed(places):
        following = ends if j == 3 else {digit[j + 1, v] for v in digits}
        barriers = {over, early} if j == 3 else column(j + 1)
        keep = {total[j, v, c]: digit[j, v] for v in digits for c in (0, 1)}
        e.ctx([([], keep, [following])], see=barriers, base=True, tag="last width")

    def pay(units):
        big, rest = divmod(units, 1 << 14)
        widths = [1 << 14] * big + ([rest] if rest else [])
        for w in set(widths):
            if f"pay_{w}" not in e.kind:
                draw(f"pay_{w}", [], w)
        return [f"pay_{w}" for w in widths] or [pad]

    wide = {v: total[0, v, 0] for v in digits if v}
    e.simple({**{digit[j, v]: pay(v << (4 * j)) for j, v in digit},
              **{high[v, 0]: [wide.get(v, pad), pad] for v in digits},
              **dict.fromkeys(total.values(), pad)}, "pay")
    e.simple({g: pay(v << 16) for v, g in wide.items()}, "pay")
    e.liga({(pad,) * 4 + (over,): over, (pad,) * 4 + (early,): pad, (pad,) * 6: pad}, "tidy")
    e.liga({(hung[g], over): g for g in pieces}, "too wide")
    return moves


def lookups(font, moves):
    """GPOS attachments and the wide-formula fallback for retained glyphs."""
    ids = font.getReverseGlyphMap()
    hang = ob.MarkMarkPosBuilder(font, None)
    origin = ob.buildAnchor(0, 0)
    for name, (dx, dy) in [("pad", (0, 0)), *(("piece_" + g, v) for g, v in moves.items())]:
        if name in ids:
            hang.marks[name] = ("piece", origin)
            hang.baseMarks[name] = {"piece": ob.buildAnchor(int(dx), int(dy))}
    cur = ot.Lookup()
    cur.LookupType, cur.LookupFlag = 3, 0
    att = {g: (origin, ob.buildAnchor(int(dx), int(dy)))
           for g, (dx, dy) in moves.items() if g in ids}
    cur.SubTable = [ob.buildCursivePosSubtable(att, ids)]
    cur.SubTableCount = 1
    return hang.build(), cur


def share_outlines(subrs, charstrings, metrics):
    """Factor duplicate Type 2 programs, retaining each glyph's own width."""
    same = {}
    for name, c in charstrings.items():
        start = 1 if metrics[name][0] else 0  # zero is the CFF default and is omitted
        same.setdefault(tuple(c.program[start:-1]), []).append((c, start))
    shared = [(body, cs) for body, cs in same.items() if len(cs) > 1 and len(body) > 8]
    bias = calcSubrBias(shared)
    for i, (body, cs) in enumerate(shared):
        subrs.append(T2CharString(program=[*body, "return"], globalSubrs=subrs))
        for c, start in cs:
            c.program[start:-1] = [i - bias, "callgsubr"]
