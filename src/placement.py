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
    e.ctx([([to, k], {"nul": "nul"}, []) for to in moved.values() for k in closer] +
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
    places = range(5)
    digit = {(j, v): e.mark(f"width_{j}_{v}") for j in places for v in digits}
    total = {(j, v, c): e.mark(f"sum_{j}_{v}_{c}")
             for j in places for v in digits for c in (0, 1)}
    sign = [e.mark("positive"), e.mark("negative")]
    fits, below, over = (e.mark("width_" + k) for k in ("fits", "below", "over"))
    hung = {g: e.mark("piece_" + g) for g in pieces}
    for g, h in hung.items():
        outline[h] = outline[g]

    e.simple({g: [hung[g], *(digit[j, (x >> (4 * j)) & 15] for j in places), sign[x < 0]]
              for g, (x, _) in moves.items()}, "hang")
    for j in places:
        rules = []
        for p in [*digits, None]:
            for carry in ((0, 1) if j else (0,)):
                before = [] if p is None else [{total[j, p, c] for c in (0, 1)}]
                if j:
                    before.append({total[j - 1, v, carry] for v in digits})
                change = {}
                for v in digits:
                    high, low = divmod((p or 0) + v + carry, 16)
                    change[digit[j, v]] = total[j, low, high]
                rules.append((before, change, []))
        e.ctx(rules, base=True, tag="add widths")

    # Intermediate negative offsets are common, e.g. under a fraction.
    # Once out of range, revert the entire run to cursive positioning.
    states = {fits: 0, below: -1, over: None, None: 0}
    e.ctx([(([was] if was else []) + [{total[4, v, c] for v in digits}],
            {sign[neg]: over if value is None else {0: fits, -1: below}.get(value + c - neg, over)
             for neg in (0, 1)}, [])
           for was, value in states.items() for c in (0, 1)], base=True, tag="width in range")
    e.reverse([({fits: over, below: over}, [over])], base=True, tag="width in range")
    for j in places:
        keep = {total[j, v, c]: digit[j, v] for v in digits for c in (0, 1)}
        drop = dict.fromkeys(keep, pad)
        e.ctx([([], drop, [{below, over}]), ([], drop, [set(keep)]), ([], keep, [])],
              base=True, tag="last width")

    def pay(units):
        big, rest = divmod(units, 1 << 14)
        widths = [1 << 14] * big + ([rest] if rest else [])
        for w in set(widths):
            if f"pay_{w}" not in e.kind:
                draw(f"pay_{w}", [], w)
        return [f"pay_{w}" for w in widths] or [pad]

    e.simple({digit[j, v]: pay(v << (4 * j)) for j in places for v in digits}, "pay")
    e.simple({fits: pad, below: pad}, "pay")
    e.liga({(pad,) * 5 + (over,): over, (pad,) * 6: pad}, "tidy")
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


def share_outlines(subrs, charstrings):
    """Factor duplicate Type 2 programs, retaining each glyph's own width."""
    same = {}
    for c in charstrings:
        same.setdefault(tuple(c.program[1:-1]), []).append(c)
    shared = [(body, cs) for body, cs in same.items() if len(cs) > 1 and len(body) > 8]
    bias = calcSubrBias(shared)
    for i, (body, cs) in enumerate(shared):
        subrs.append(T2CharString(program=[*body, "return"], globalSubrs=subrs))
        for c in cs:
            c.program[1:-1] = [i - bias, "callgsubr"]
