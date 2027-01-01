"""Compile a line-local subset of Typst math into OpenType substitutions.

The only parser at runtime is the text shaper. Intermediate glyphs are marks.
Each pass sees just the marks named in its rules, so e.g. a fraction can see
a pair of operand boundaries while skipping the entire contents of a root.
"""
import string

from typst_symbols import symbols


# Each function supplies material before its first argument and after its
# last one. A comma inside a binary call closes one group and opens the next.
ACCENTS = {
    "hat": "acc_hat", "tilde": "acc_tilde", "macron": "acc_bar", "dash": "overline",
    "dot": "acc_dot", "dot.double": "acc_ddot", "diaer": "acc_ddot",
    "dot.triple": "acc_dddot", "dot.quad": "acc_ddddot",
    "caron": "acc_check", "breve": "acc_breve", "circle": "acc_mathring",
    "acute": "acc_acute", "acute.double": "acc_doubleacute", "grave": "acc_grave",
    "arrow": "acc_vec", "arrow.r": "acc_vec", "->": "acc_vec",
    "arrow.l": "acc_vecleft", "<-": "acc_vecleft",
    "arrow.l.r": "acc_vecboth", "<->": "acc_vecboth",
    "harpoon": "acc_harpoon", "harpoon.rt": "acc_harpoon", "harpoon.lt": "acc_harpoonleft",
}
BRACES = {"overbrace": "M_sup", "underbrace": "M_sub"}
UNARY = {
    **ACCENTS,
    "sqrt": "sqrt", "overline": "overline", "underline": "underline",
    "bold": "F_bf", "upright": "F_rm", "italic": "F_it", "bb": "F_bb",
    "cal": "F_cal", "scr": "F_scr", "frak": "F_frak", "sans": "F_sf",
    "mono": "F_tt", "op": "ar_operatorname",
}
BINARY = {"frac": "frac", "binom": "binom"}
STYLES = {"display": "disp", "inline": "styT", "script": "styS", "sscript": "styU"}
ROOT_INDICES = "23456789" + string.ascii_letters
# Delimiter symbols are callable in Typst. Keep their names as ordinary
# symbols too, for instance in a standalone "chevron.l" or "bracket.r".
FENCES = {
    "paren": "()", "bracket": "[]", "brace": "{}", "bar": "||",
    "bar.v.double": "‖‖", "chevron": "⟨⟩", "bracket.l.stroked": "⟦⟧",
    "floor": "⌊⌋", "ceil": "⌈⌉",
}
PAIRS = {
    "(": "()", "[": "[]", "{": "{}", "abs": "||", "norm": "‖‖", "round": "⌊⌉",
    **FENCES,
    "bar.v": "||", "bar.double": "‖‖", "chevron.l": "⟨⟩",
    "paren.l": "()", "bracket.l": "[]", "brace.l": "{}",
}
# Limit named options to a fixed set of literal values. They become scoped
# tokens, so a nested matrix or a comma in a quoted cell cannot steal one.
TABLES = {"mat": ("c", "()"), "vec": ("c", "()"), "cases": ("l", "{ ")}
OPTIONS = {"no_delim": ("#none",), "reverse": ("#true",), "normal": ("#false",)}
for key, pair in FENCES.items():
    OPTIONS[key] = (key, *(f'"{ch}"' for ch in dict.fromkeys(pair)))
OPTIONS["bar"] += ("bar.v",)
OPTIONS["bar.v.double"] += ("bar.double",)
TABLE_VARIANTS = {
    f"{fn}_{key}": (style, pair if fn != "cases" else pair[0] + " ")
    for fn, (style, _) in TABLES.items()
    for key, pair in (FENCES | {"no_delim": "  "}).items()
}
TABLE_VARIANTS.update({"cases_reverse": ("l", " }"), "cases_normal": TABLES["cases"]})
MID = {"mid(|)": "|", "mid(‖)": "‖", "mid(||)": "‖", "mid(bar.v)": "|", "mid(bar.v.double)": "‖"}
START = {"ok_T", "ok_D"}
END = "c0_d"
BAD, IGNORE = "syntax_error", "skip"
A, Z, P, Q = "atom_start", "atom_end", "paren_start", "paren_end"
UP, DOWN, DIV = "up", "down", "divide"
COMMA, SEMI, WALL = "comma", "semicolon", "boundary"
ALIGN, BREAK = "alignment_point", "line_break"
OPTION = {key: "opt_" + key for key in OPTIONS}
MIDDLES = {ch: f"middle_{ord(ch):04X}" for ch in MID.values()}
EDGES = {A, Z, UP, DOWN, DIV, COMMA, SEMI, ALIGN, BREAK, *OPTION.values(), *MIDDLES.values()}


def _lex(e, cmap, char_tok, cmd_tok, alph, cname):
    """Keep a reversible spelling beside each token until syntax checks pass."""
    mark = e.mark
    dollar = cmap[36]
    space = cmap[32]
    opening, closing, padded, display, esc = [
        mark("dollar_" + x) for x in ("open", "close", "padded", "display", "escape")
    ]
    e.ctx([([cmap[92], cmap[92]], {dollar: dollar}, []),
           ([cmap[92]], {dollar: esc}, [])], see={esc}, base=True, tag="escaped dollar")
    delim = mark("dollar")
    e.simple({dollar: delim})
    e.ctx([([opening], {delim: closing}, []), ([], {delim: opening}, [])],
          see={closing}, tag="pair dollars")
    e.ctx([([], {opening: display}, [space]), ([space], {closing: padded}, [])],
          base=True, tag="display spaces")
    # Do not replace a half-typed formula or treat "$5 and $6" as math.
    e.ctx([([], {opening: "ok_T"}, [closing]), ([], {display: "ok_D"}, [padded])],
          tag="complete formulas")
    e.ctx([([START], {closing: END, padded: END}, [])],
          see={opening, display, END}, tag="closing dollar")
    e.simple(dict.fromkeys((opening, display, closing, padded), dollar))

    raw = {chr(cp): e.base(f"src_{cp:04X}") for cp in cmap if cp != 36}
    lex = {cmap[ord(c)]: g for c, g in raw.items()}
    # A literal dollar inside math should not interrupt the run of src_ glyphs.
    raw["$"] = lex[esc] = e.base("src_0024")
    e.ctx([([START | set(lex.values())], lex, [])], see={END}, base=True, tag="enter math")
    e.simple({esc: dollar}, "escaped dollars outside math")

    # Quoted text is an opaque operand, including commas and slash signs.
    quote = raw['"']
    qo, qc = mark("quote_open"), mark("quote_close")
    e.simple({quote: qo})
    e.ctx([([qo], {qo: qc}, [])], see=START | {END, qc}, tag="pair quotes")
    quoted = {raw[c]: mark("quoted_" + g) for c, g in alph["rm"].items() if c in raw}
    extra_fences = sorted(set("".join(FENCES.values())) - alph["rm"].keys())
    for ch in extra_fences:
        quoted[raw[ch]] = mark(f"quoted_fence_{ord(ch):04X}")
    e.ctx([([qo], quoted, [])], see={qc, END}, base=True, tag="quoted text")
    e.ctx([([], {qo: [BAD, qo]}, [END])], see={qc}, tag="unclosed quote")

    words = symbols(cmd_tok, alph)
    # Backslash + punctuation is one literal atom. The slash, comma,
    # semicolon and ampersand must never trigger parser actions here.
    for ch in "/,;:_^&$#@()[]{}|+-=<>.*!?%":
        words["\\" + ch] = cmd_tok[ch] if ch in "%&#_{}$" else char_tok[cmap[ord(ch)]]
    words["\\\\"] = words["backslash"]
    options = {}
    for key, values in OPTIONS.items():
        name = "reverse" if key in ("normal", "reverse") else "delim"
        for value in values:
            for space in ("", " "):
                options[f"{name}:{space}{value}"] = OPTION[key]
    for name, width in {"thin": ",", "med": "medspace", "thick": "thickspace",
                        "quad": "quad", "wide": "qquad"}.items():
        words[name] = "sp_" + cname(width)
    calls = {name + "(": name for name in (*UNARY, *BRACES, *BINARY, *STYLES, *PAIRS, *TABLES, "accent", "lr")
             if len(name) > 1}
    for space in ("", " "):
        for index in ROOT_INDICES:
            for pad in ("", " "):
                calls[f"root({space}{index}{pad},"] = "root_" + index
    spell = {g: c for c, g in raw.items() if g != quote}
    ligatures = {}
    for i, word in enumerate(sorted(set(words) | set(calls) | set(ACCENTS) | set(options) | set(MID))):
        assert len(word) > 1, word
        if '"' in word:
            # Quoted characters have already become protected marks.
            prefix, fence, suffix = word.split('"')
            key = (*(raw[c] for c in prefix), qo, quoted[raw[fence]], qc, *(raw[c] for c in suffix))
        else:
            key = tuple(raw[c] for c in word)
        glyph = e.base(f"word_{i}")
        ligatures[key] = glyph
        spell[glyph] = word
    # A Typst line break is a single backslash followed by whitespace.
    line_break = e.base("word_line_break")
    ligatures[raw["\\"], raw[" "]] = line_break
    spell[line_break] = "\\ "
    e.liga(ligatures, "Typst names and shorthands")
    # A matched prefix inside a longer identifier must not render by itself.
    left = {g for g, w in spell.items() if w[-1].isalpha()}
    right = {g for g, w in spell.items() if w[0].isalnum()}
    e.ctx([([left], {g: [BAD, g] for g in right}, [])],
          see=START | {END, qo, qc} | set(quoted.values()), base=True, tag="unknown identifier")

    # A source space next to quoted text counts as one word space when
    # followed or preceded by an ordinary operand. Keep relation, operator
    # and punctuation spacing under the control of the math layout rules.
    alnum = {raw[ch] for ch in raw if ch.isalnum()}
    letters = {char_tok[cmap[ord(ch)]] for ch in raw if ch.isalnum()}
    letters.update(alph["bb"].values())
    alnum.update(g for g, w in spell.items() if words.get(w) in letters)
    starts = alnum | {qo, raw["("], raw["["], raw["{"]} | {
        g for g, w in spell.items() if w in calls and calls[w] != "op"
    }
    ends = alnum | {qc, raw[")"], raw["]"], raw["}"]}
    # Ignore extra spaces during the boundary check, then restore them
    # for the usual reversible expansion in case the formula is invalid.
    extra = mark("extra_gap")
    visible = START | {END, qo, qc} | set(quoted.values())
    gap = raw[" "]
    e.ctx([([gap], {gap: extra}, [])], see=visible, base=True, tag="repeated spaces")
    word_gap = {gap: quoted[gap]}
    e.ctx([([qc], word_gap, [starts]), ([ends], word_gap, [qo])],
          see=visible, base=True, tag="quoted word boundaries")
    e.simple({extra: gap})

    expansion, saved = {}, {}
    # Keep accent names distinct until the parser knows if they are the
    # second argument of accent(...). Elsewhere, "arrow" is still →.
    selectors = {name: mark(f"selector_{i}") for i, name in enumerate(ACCENTS)}

    def emit(glyph, spelling, *values):
        backup = mark("save_" + glyph)
        saved[backup] = [cmap[ord(ch)] for ch in spelling]
        expansion[glyph] = [backup, *values]

    emit(qo, '"', A)
    emit(qc, '"', Z)
    for c, n in alph["rm"].items():
        if c in raw:
            emit(quoted[raw[c]], c, "M_" + n if c != " " else "M_sp_" + cname(" "))

    for ch in extra_fences:
        emit(quoted[raw[ch]], ch, "M_" + char_tok[cmap[ord(ch)]])

    for g, w in spell.items():
        if w in calls or w in ("(", "[", "{"):
            name = calls.get(w, w)
            emit(g, w, "group_open", mark("fn_" + name))
        elif w in (")", "]", "}"):
            emit(g, w, "group_close", mark("end_" + w))
        elif w in ("^", "_", "/", ",", ";"):
            emit(g, w, {"^": UP, "_": DOWN, "/": DIV, ",": COMMA, ";": SEMI}[w])
        elif w in options:
            emit(g, w, options[w])
        elif w in MID:
            emit(g, w, A, MIDDLES[MID[w]], Z)
        elif w in selectors:
            emit(g, w, A, selectors[w], Z)
        elif w in words:
            emit(g, w, A, "M_" + words[w], Z)
        elif w in string.digits:
            emit(g, w, mark("number_start"), "M_n" + w, mark("number_end"))
        elif w == " ":
            emit(g, w, mark("gap"))
        elif w == "&" or g == line_break:
            emit(g, w, ALIGN if w == "&" else BREAK)
        elif w in ("#", "\\", "$", "`", "@"):
            emit(g, w, BAD)
        elif w == "'":
            emit(g, w, "M_prime")
        else:
            atom = cmd_tok["sim"] if w == "~" else char_tok[cmap[ord(w)]]
            emit(g, w, A, "M_" + atom, Z)
    # Decimal points between digits belong to the number.
    decimal = mark("decimal")
    digits = {raw[c] for c in string.digits}
    e.ctx([([digits], {raw["."]: decimal}, [digits])], base=True,
          see=START | {END, qo, qc}, tag="decimal point")
    emit(decimal, ".", "number_start", "M_s2E", "number_end")
    # Bind a prefixed sign to a numeric script argument (x^-12).
    signed = {}
    for ch in "+-−":
        sign = mark(f"sign_{ord(ch):04X}")
        signed[raw[ch]] = sign
        emit(sign, ch, A, "M_" + char_tok[cmap[ord(ch)]], mark("signed"))
    e.ctx([([{raw["^"], raw["_"]}], signed, [digits])], base=True, tag="signed script")
    e.simple(expansion, "remember source")
    # Neighbouring digits belong to one operand even in scripts and fractions.
    cuts = {"gap", "group_open", "group_close", END} | START | EDGES
    e.ctx([([], {"number_end": mark("more_digits")}, ["number_start"])],
          see=cuts, tag="multi-digit numbers")
    e.ctx([(["more_digits"], {"number_start": IGNORE}, [])], see=cuts)
    e.ctx([(["signed"], {"number_start": IGNORE}, [])], see=cuts | {"number_end"})
    e.simple({"number_start": A, "number_end": Z, "more_digits": IGNORE})
    ordinary = {g: "M_" + words[name] if name in words else BAD for name, g in selectors.items()}
    # In lr(...), choose the two outermost atoms as potential fences.
    fence_tokens = {"M_" + char_tok[cmap[ord(ch)]]: ch for ch in "|‖⟨⟩⟦⟧⌊⌋⌈⌉"}
    fence_tokens.update({"M_" + words["\\" + ch]: ch for ch in "()[]{}"})
    for name, pair in FENCES.items():
        if name in words:
            fence_tokens["M_" + words[name]] = pair[0]
    return saved, selectors, ordinary, fence_tokens


def _depth(e, depth, opens, close, tag):
    """Number group boundaries in one left-to-right walk, failing on overflow."""
    rules = []
    for d in range(depth + 1):
        prev = START if d == 0 else set(opens[d].values())
        if d < depth:
            prev = prev | {close[d + 1]}
        change = {g: opens[d + 1][g] if d < depth else BAD for g in opens[1]}
        change["group_close"] = close[d] if d else BAD
        if d:
            change[END] = [BAD, END]
        rules.append(([prev], change, []))
    e.ctx(rules, see={END, BAD}, tag=tag)


def _operands(e):
    """Reduce one nesting level. Only A/Z and operator marks are visible here."""
    mark = e.mark
    starts, ends = {A, P}, {Z, Q}
    scripts = {UP, DOWN}
    ops = scripts | {DIV}
    view = starts | ends | ops | {WALL, COMMA, SEMI}
    # Invalid operators must not silently consume a neighbour.
    # Repeated superscripts/subscripts require grouping in this subset.
    e.ctx([([side, starts, ends], {side: BAD}, []) for side in scripts],
          see=view, tag="ambiguous scripts")
    e.ctx([([ends], {g: g for g in ops}, [starts]),
           ([], dict.fromkeys(ops, BAD), [])], see=view, tag="operator operands")

    # Parentheses around a script or a whole operand of / are grouping only.
    # Preserve them in (x+y)^2/z, where the power applies to the group.
    bare = mark("bare")
    e.ctx([([scripts], {P: bare}, []), ([], {P: bare}, [Q, DIV]),
           ([DIV], {P: P}, [Q, scripts]), ([DIV], {P: bare}, [])],
          see=view, tag="strip grouping")
    e.ctx([([bare], {Q: Z}, [])], see=view)
    e.simple({bare: A, P: [A, "group_lr", "L_0028"], Q: ["R_0029", "group_close", Z]})

    # Close scripts before looking for /, so x_i^2/y includes both attachments.
    sub = mark("script_arg")
    e.ctx([([scripts], {A: sub}, [])], see=view)
    e.ctx([([sub], {Z: ["group_close", Z]}, [])], see=view)
    e.ctx([([], {Z: IGNORE}, [scripts])], see=view)
    e.simple({sub: "group_open", UP: "M_sup", DOWN: "M_sub"}, "scripts")

    # Start with the leftmost slash in each chain. Re-expose the fraction as
    # one atom for the next pass, making a/b/c equivalent to (a/b)/c.
    head, tail = mark("numerator"), mark("denominator")
    layers = {A, Z, DIV, WALL, COMMA, SEMI}
    for _ in range(3):
        e.ctx([([DIV], {A: A}, []), ([], {A: head}, [Z, DIV])], see=layers, tag="numerators")
        e.ctx([([head, Z], {DIV: tail}, [])], see=layers)
        e.ctx([([head], {Z: IGNORE}, []), ([tail], {A: IGNORE}, []), ([tail], {Z: ["group_close", Z]}, [])],
              see=layers | {head}, tag="denominators")
        e.simple({head: [A, "M_frac", "group_open"], tail: ["group_close", "group_open"]})
    e.simple({DIV: BAD, A: IGNORE, Z: IGNORE, WALL: IGNORE}, "finished operands")


def _equations(e):
    """Turn top-level Typst row breaks and alignment points into a table.

    This runs after inner scopes have reduced to atoms. Leave the two
    dollars in place so the normal layout-depth and recovery passes can
    still reject the entire expression.
    """
    centered, aligned, finish = [e.mark("lines_" + kind) for kind in ("g", "a", "end")]
    # Continuations like "&= 2" and skipped columns ("&&") are useful.
    # Ignore alignment points when checking for truly empty rows.
    e.ctx([([START | {BREAK}], {BREAK: [BAD, BREAK], END: [BAD, END]}, [])],
          see={A, Z, P, Q}, tag="nonempty lines")
    # The alternating right/left layout has eight columns per row.
    e.ctx([([ALIGN] * 7, {ALIGN: BAD}, [])], see=START | {END, BREAK},
          tag="alignment capacity")
    e.ctx([([], {s: [s, centered] for s in START}, [{BREAK, ALIGN}])],
          see={END}, tag="equation table")
    e.ctx([([], {centered: aligned}, [ALIGN])], see={END}, tag="align columns")
    e.ctx([([{aligned, centered}], {END: [finish, END]}, [])],
          see=START, tag="close equation table")
    # A script or a fraction cannot consume an operand in another cell.
    e.simple({g: [g, WALL] for g in START | {END, ALIGN, BREAK}})
    return {
        centered: ["MK_g", "group_matrix", "group_open"],
        aligned: ["MK_a", "group_matrix", "group_open"],
        ALIGN: ["group_close", "AMPv", "group_open"],
        BREAK: ["group_close", "CRv", "group_open"],
        finish: ["group_close", "group_close"],
    }


def _table_options(e, active, cl):
    """Read an optional first or last named argument of mat, vec or cases.

    Run after scope activation. Checking the closing edge as well as the
    comma keeps e.g. delim: bar + x from swallowing an expression.
    """
    calls = set(active.values()) | {cl}
    edges = calls | EDGES | {P, Q}
    named = {g: e.mark("table_" + g) for g in OPTION.values()}
    # Move the argument separator out of the table's cell stream.
    e.ctx([([{active[k] for k in TABLES}], named, [COMMA])],
          see=edges, tag="leading table option")
    e.ctx([([set(named.values())], {COMMA: IGNORE}, [])], see=edges)
    e.ctx([([COMMA], named, [cl])], see=edges, tag="trailing table option")
    e.ctx([([], {COMMA: IGNORE}, [set(named.values())])], see=edges)
    selected = {}
    for key, opt in OPTION.items():
        selected[named[opt]] = {
            active[k]: active[f"{k}_{key}"] for k in TABLES if f"{k}_{key}" in active
        }
    e.ctx([([], change, [g]) for g, change in selected.items()], see=calls, tag="table variant")
    # Consume the option exactly once and only in the right kind of call.
    consumed = e.mark("used_option")
    e.ctx([([set(change.values())], {g: consumed}, []) for g, change in selected.items()],
          see=calls | {consumed}, tag="check table option")
    e.simple({consumed: IGNORE, **dict.fromkeys([*OPTION.values(), *named.values()], BAD)})


def _lr(e, active, done, kinds, fence_tokens):
    """Split off boundary atoms in lr(...), including escaped interval ends."""
    edges = EDGES | {P, Q, "group_open", "group_close", "group_lr", "M_prime"}
    sides = {}
    for side in "LR":
        sides[side] = {src: e.mark(f"outer_{side}_{kinds[ch]}") for src, ch in fence_tokens.items()}
    left, right = sides["L"], sides["R"]
    e.ctx([([active["lr"], A], left, [Z]), ([A], right, [Z, done["lr"]])],
          see=edges, tag="lr boundary delimiters")
    fences = set(left.values()) | set(right.values())
    e.ctx([([], {A: IGNORE}, [fences]), ([fences], {Z: IGNORE}, [])],
          see=edges, tag="exclude lr fences from operands")
    # A left or right delimiter may be absent, e.g. lr(\{ x/y).
    e.ctx([([], {active["lr"]: e.mark("lr_open")}, [fences]),
           ([fences], {done["lr"]: e.mark("lr_close")}, [])],
          see=set(active.values()) | set(done.values()), tag="delimited lr")
    a, z = e.mark("outer_atom"), e.mark("outer_end")
    e.ctx([([], {"lr_open": [a, "group_lr"]}, [set(left.values())]),
           ([], {"lr_open": [a, "group_lr", "L_none"]}, []),
           ([set(right.values())], {"lr_close": ["group_close", z]}, []),
           ([], {"lr_close": ["R_none", "group_close", z]}, [])],
          see=set(active.values()) | set(done.values()), tag="lr sides")
    e.simple({g: g.removeprefix("outer_") for g in fences})


def _groups(e, depth, kinds, selectors, fence_tokens):
    """Resolve calls and reduce from inner parentheses to outer expressions."""
    mark = e.mark
    levels = range(1, depth + 1)
    opens = {d: {"group_open": mark(f"open_{d}")} for d in levels}
    close = {d: mark(f"close_{d}") for d in levels}
    _depth(e, depth, opens, close, "source depth")
    # Label each operand boundary by the containing group. Group content at
    # other levels then disappears from the mark filter during a reduction.
    by_level = {d: {k: mark(f"level{d}_{k}") for k in sorted(EDGES)} for d in range(depth + 1)}
    rules = []
    for d, change in by_level.items():
        prev = START if not d else set(opens[d].values())
        if d < depth:
            prev = prev | {close[d + 1]}
        rules.append(([prev], change, []))
    e.ctx(rules, see={END}, tag="scope")

    begin, finish = {}, {}
    for name, token in (UNARY | BINARY).items():
        begin[name] = [A, "M_" + token, "group_open"]
        finish[name] = ["group_close", Z]
    for name in BRACES:
        begin[name] = [A, "M_" + name, "group_open"]
        finish[name] = ["group_close", Z]
    # Only a recognized selector changes active_accent into a normal call.
    begin["accent"] = [A, BAD, "group_open"]
    finish["accent"] = ["group_close", Z]
    for name, token in STYLES.items():
        begin[name] = [A, "group_open", "M_" + token]
        finish[name] = ["group_close", Z]
    for i in ROOT_INDICES:
        begin["root_" + i] = [A, f"M_ix{ord(i):02X}", "M_sqrt", "group_open"]
        finish["root_" + i] = ["group_close", Z]
    for name, (left, right) in PAIRS.items():
        begin[name] = [A, "group_lr", "L_" + kinds[left]]
        finish[name] = ["R_" + kinds[right], "group_close", Z]
    begin["("], finish["("] = [P], [Q]
    tables = TABLES | TABLE_VARIANTS
    for name, (table, pair) in tables.items():
        left, right = pair
        prefix = ["group_lr", "L_" + kinds.get(left, "none")] if pair.strip() else []
        suffix = ["R_" + kinds.get(right, "none"), mark("table_fence"), "group_close"] if pair.strip() else []
        begin[name] = [A, *prefix, "MK_" + table, "group_matrix", "group_open"]
        finish[name] = ["group_close", "group_close", *suffix, Z]

    # The lr(...) wrapper is an atom even when it has no fences.
    begin["lr"], finish["lr"] = [A], [Z]
    start = {name: "fn_" + name for name in begin if name not in TABLE_VARIANTS}
    # An interval may mix round and square endpoints. Parentheses in
    # (a,b] must remain visible even if the interval is a fraction operand.
    mixed = {"(": ("open_closed", "(]"), "[": ("closed_open", "[)")}
    for name, (left, right) in mixed.values():
        begin[name] = [A, "group_lr", "L_" + kinds[left]]
        finish[name] = ["R_" + kinds[right], "group_close", Z]
    closing = dict.fromkeys(begin, "end_)")
    closing.update({"[": "end_]", "{": "end_}", "open_closed": "end_]"})
    # The lexer puts the function kind after its opening marker.
    active = {name: mark("active_" + name) for name in begin}
    done = {name: mark("done_" + name) for name in begin}
    binary = {active[name] for name in BINARY}
    matrices = {active[k] for k in tables if k.startswith("mat")}
    vertical = {active[k] for k in tables} - matrices
    single = {active[k] for k in begin if k in UNARY or k in STYLES or k.startswith("root_")}
    matched = mark("argument_separator")
    annotations = {name: mark(name + "_label") for name in BRACES}
    accent_sep = mark("accent_separator")
    chosen = {name: mark("chosen_" + g) for name, g in selectors.items()}
    breaks = {matched, accent_sep, *annotations.values()}
    col, row = mark("column"), mark("row")
    for d in reversed(range(depth + 1)):
        e.simple({v: k for k, v in by_level[d].items()}, "activate scope")
        if d:
            e.simple({BREAK: BAD, ALIGN: BAD}, "reject nested alignment")
            op, cl = opens[d]["group_open"], close[d]
            e.ctx([([op], {start[k]: active[k] for k in start}, [])],
                  see=set(close.values()) | {v["group_open"] for v in opens.values()} | START | {END},
                  tag="activate call")
            _table_options(e, active, cl)
            e.ctx([([], {active[k]: active[name]}, [cl, closing[name]])
                   for k, (name, _) in mixed.items()],
                  see=set(active.values()) | set(close.values()), tag="mixed interval")
            e.ctx([([active[k]], {cl: done[k]}, []) for k in begin], tag="match call")
            e.ctx([([done[k]], {closing[k]: IGNORE}, [])
                   for k in begin] + [([set(done.values())], {"end_" + c: BAD for c in ")]}"}, [])],
                  see=set(close.values()), tag="delimiter type")
            e.ctx([([binary], {COMMA: matched, SEMI: BAD}, []),
                   ([active["accent"]], {COMMA: accent_sep, SEMI: BAD}, []),
                   *[([active[k]], {COMMA: g, SEMI: BAD}, []) for k, g in annotations.items()],
                   ([single], {COMMA: BAD, SEMI: BAD}, []),
                   ([matrices], {COMMA: col, SEMI: row}, []),
                   ([vertical], {COMMA: row, SEMI: BAD}, [])],
                  see=set(active.values()) | set(done.values()) | breaks, tag="arguments")
            e.ctx([([binary], {done[k]: BAD for k in BINARY}, []),
                   ([breaks], {COMMA: BAD, SEMI: BAD}, [])],
                  see=set(active.values()) | set(done.values()), tag="argument count")
            # Only a single bare accent symbol may stand after this comma.
            # Outer calls see inner calls as groups and cannot take their names.
            e.ctx([([accent_sep, A], {g: chosen[k] for k, g in selectors.items()},
                    [Z, done["accent"]])],
                  see=EDGES | {P, Q, "M_prime", "group_open", "group_close", "group_lr"},
                  tag="accent selector")
            e.ctx([([], {active["accent"]: active[k]}, [g]) for k, g in chosen.items()],
                  see=set(active.values()) | set(done.values()), tag="resolve accent")
            e.simple(dict.fromkeys(chosen.values(), IGNORE))
            e.ctx([([col] * 9, {col: BAD}, [])],
                  see=set(active.values()) | set(done.values()) | {row}, tag="matrix capacity")
            # The empty space between two calls is fine. Inside a call, each
            # argument must have content between its opening and closing edges.
            sep = breaks | {col, row}
            e.ctx([([set(active.values()) | sep],
                    {g: [BAD, g] for g in set(done.values()) | sep}, [])],
                  see=EDGES | {P, Q}, tag="empty argument")
            e.simple({op: WALL, **{g: [g, WALL] for g in done.values()},
                      **{g: [g, WALL] for g in sorted(sep)}}, "scope walls")
            _lr(e, active, done, kinds, fence_tokens)
        else:
            e.simple(dict.fromkeys(OPTION.values(), BAD))
            lines = _equations(e)
        e.simple({COMMA: [WALL, "M_s2C", WALL], SEMI: [WALL, "M_s3B", WALL]})
        _operands(e)
        if not d:
            e.simple(lines, "emit equation table")
        else:
            e.simple({**{active[k]: begin[k] for k in begin},
                      **{done[k]: finish[k] for k in begin},
                      # The layout engine pairs a brace with its script.
                      **{g: ["group_close", BRACES[k], "group_open"] for k, g in annotations.items()},
                      "outer_atom": A, "outer_end": Z,
                      accent_sep: IGNORE, matched: ["group_close", "group_open"],
                      col: ["group_close", "AMPv", "group_open"],
                      row: ["group_close", "CRv", "group_open"]}, "emit call")


def install(e, cmap, char_tok, cmd_tok, alph, kinds, depth, cname):
    mark = e.mark
    mark(BAD, IGNORE, P, Q, WALL, "group_open", "group_close", "group_lr", "group_matrix", *sorted(EDGES))
    saved, selectors, ordinary, fence_tokens = _lex(e, cmap, char_tok, cmd_tok, alph, cname)
    _groups(e, depth, kinds, selectors, fence_tokens)
    e.simple(ordinary, "ordinary symbols outside accent calls")

    # Single glyphs use the small accent with italic correction. For a
    # compound base, let the existing width registers choose a wider form.
    wide = {"M_acc_hat": "M_acc_widehat", "M_acc_tilde": "M_acc_widetilde"}
    atoms = {g for g in e.kind if g.startswith("M_")}
    e.ctx([([], {g: g for g in wide}, ["group_open", atoms, "group_close"]),
           ([], wide, [])], see={"group_lr", "group_matrix"}, tag="compound accents")
    # Number the *layout* groups, including implicit groups for scripts, the
    # two halves of fractions and individual matrix cells.
    opens = {d: {"group_open": f"vo_{d}_g", "group_lr": f"vo_{d}_l",
                 "group_matrix": f"vo_{d}_m"} for d in range(1, depth + 1)}
    close = {d: f"vc_{d}" for d in opens}
    _depth(e, depth, opens, close, "layout depth")

    # Only an actual delimiter group can size a middle bar. Resolve the
    # innermost groups first, after stripping grouping parentheses from
    # scripts and fractions. Otherwise x/(a mid(|) b) loses its bar.
    fixed = {g: "M_" + char_tok[cmap[ord(ch)]] for ch, g in MIDDLES.items()}
    stretch = {g: f"M_B{kinds[ch]}4cm" for ch, g in MIDDLES.items()}
    for d in reversed(opens):
        e.ctx([([opens[d]["group_lr"]], stretch, []),
               ([{opens[d]["group_open"], opens[d]["group_matrix"]}], fixed, [])],
              see={close[d]}, tag="middle delimiter")
    e.simple(fixed, "unpaired middle delimiter")

    # A single error invalidates the whole formula. Drop layout markers and
    # restore the original glyphs, including every typed space and delimiter.
    fail = mark("restore")
    e.ctx([([], dict.fromkeys(START, fail), [BAD])], see={END}, tag="fallback")
    discard = {g: [] for g, kind in e.kind.items() if kind == 3 and g not in START | {END, fail}}
    e.ctx([([fail], {**discard, **saved}, [])], see=START | {END}, tag="restore source")
    e.ctx([([fail], {END: cmap[36]}, [])], see=START, tag="restore closing dollar")
    e.simple({fail: cmap[36], **{g: [] for g in saved}}, "drop backups")
