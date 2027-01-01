"""Generate OpenType rules for single-run Typst text markup."""


def _text(e, cmap):
    # A temporary mark per character lets a lookup see the last delimiter
    # across any amount of ordinary text, code, or already laid-out math.
    return {chr(cp): e.mark(f"txt_{cp:04X}") for cp in cmap
            if f"tbf_{cp:04X}" in e.kind or f"tt_{cp:04X}" in e.kind}


def _enter(e, cmap, text):
    e.simple({cmap[ord(ch)]: g for ch, g in text.items()}, "markup text")


def _leave(e, cmap, text):
    e.simple({g: cmap[ord(ch)] for ch, g in text.items()}, "literal text")


def _style(e, text, style):
    return {g: f"{style}_{ord(ch):04X}" for ch, g in text.items()
            if f"{style}_{ord(ch):04X}" in e.kind}


def raw(e, cmap):
    """Protect paired inline backticks from both math and emphasis."""
    # A closing delimiter can restyle the whole run. Mark every split as
    # unsafe so incremental shapers invalidate the preceding text too.
    glyphs = set(cmap.values())
    e.ctx([([glyphs], {g: g for g in glyphs}, [])], base=True, tag="paragraph is one unit")

    text = _text(e, cmap)
    _enter(e, cmap, text)
    tick = text["`"]
    skip, start, end = (e.mark("raw_" + x) for x in ("skip", "start", "end"))
    # Keep escaped and multi-backtick delimiters literal.
    e.ctx([([{text["\\"], tick, skip}], {tick: skip}, []),
           ([], {tick: skip}, [tick])], see=text.values(), base=True, tag="raw delimiters")
    e.ctx([([tick], {tick: end}, [])], see={end}, tag="raw close")
    e.ctx([([], {tick: start}, [end])], tag="raw open")
    e.simple({skip: tick}, "literal backtick")
    e.ctx([([start], _style(e, text, "tt"), [])], see={end}, tag="raw span")
    e.simple({start: "nul", end: "nul"}, "raw delimiters")
    _leave(e, cmap, text)


def _emphasis(e, text, delimiter, style, barriers, inline):
    marker = text[delimiter]
    left, right, either, start, end = (
        e.mark(f"{style}_{role}") for role in ("left", "right", "either", "start", "end")
    )
    word = {g for ch, g in text.items() if ch.isalnum()}
    ink = {g for ch, g in text.items() if not ch.isspace() and ch != delimiter}
    # A finished equation or a raw span can touch an emphasis delimiter.
    # Treat the boundary as content without restyling its glyphs.
    ink.update(inline)
    # Word-internal markers and spaces on both sides stay literal.
    e.ctx([([text["\\"]], {marker: marker}, []),
           ([word], {marker: marker}, [word]),
           ([word], {marker: right}, []),
           ([], {marker: left}, [word]),
           ([ink], {marker: either}, [ink]),
           ([ink], {marker: right}, []),
           ([], {marker: left}, [ink])],
          see=set(text.values()) | barriers, base=True, tag=f"{style} boundaries")
    # Match adjacent candidates before changing any visible text. An
    # incomplete opener or a stray closer is ordinary punctuation.
    e.ctx([([{left, either}], {right: end, either: end}, [])],
          see=barriers | {end}, tag=f"{style} close")
    e.ctx([([], {left: start, either: start}, [end])],
          see=barriers | {right}, tag=f"{style} open")
    e.simple({left: marker, right: marker, either: marker}, "unpaired markers")
    e.ctx([([start], _style(e, text, style), [])], see={end}, tag=f"{style} span")
    e.simple({start: "nul", end: "nul"}, f"{style} delimiters")


def _headings(e, text):
    eq, space = text["="], text[" "]
    levels = [e.mark(f"title_{i}") for i in range(3)]
    # OpenType has no start anchor. Block a match after any preceding
    # glyph, including earlier '=' characters in an unsupported prefix.
    bases = {g for g, kind in e.kind.items() if kind == 1}
    chars = set(text.values())
    content = (chars - {space, text["$"]}) | {"nul"}
    content.update(g for g in bases if g.startswith(("g0_", "g3_", "k_", "v_")))
    e.ctx([([bases | chars | set(levels)], {eq: eq}, []),
           *[([], {eq: level}, [*[eq] * i, space, content]) for i, level in enumerate(levels)]],
          base=True, tag="heading start")
    e.liga({(level, *(eq,) * i, space): level for i, level in enumerate(levels)}, "heading prefix")
    title = {ch: g for ch, g in text.items() if ch != "$"}
    e.ctx([([level], _style(e, title, f"h{i}"), []) for i, level in enumerate(levels)],
          see={text["$"]}, tag="heading text")
    e.simple({level: "nul" for level in levels}, "heading markers")


def install(e, cmap, math_glyphs):
    """Apply text styles after math has been shaped and clustered."""
    text = _text(e, cmap)
    _enter(e, cmap, text)
    # A dollar still visible here belongs to incomplete or unsupported
    # math. Avoid turning its underscores and stars into markup.
    dollar = text["$"]
    escaped = e.mark("literal_dollar")
    e.ctx([([text["\\"]], {dollar: escaped}, [])], see=text.values(), base=True,
          tag="escaped dollar in markup")
    stop = e.mark("literal_math_end")
    letters = {g for ch, g in text.items() if ch.isalpha() and ord(ch) < 0x180}
    protected = {g: e.mark(f"literal_{ord(ch)}") for ch, g in text.items()
                 if ch in "_*" or g in letters}
    # Keep the previous protected letter visible so a long unfinished
    # formula never needs to scan all the way back to the opening dollar.
    e.ctx([([{dollar, *protected.values()}], {dollar: stop, **protected}, [])],
          see={stop}, tag="literal math")
    for delimiter, style in (("*", "tbf"), ("_", "tit")):
        _emphasis(e, text, delimiter, style, {dollar, stop}, {*math_glyphs, "nul", escaped})
    # A zero-width boundary keeps the final, optional text ligature pass
    # from joining letters in source like $floor(. Kerning ignores marks.
    boundary = e.mark("literal_liga_stop")
    restore = {v: [k, boundary] if k in letters else k for k, v in protected.items()}
    e.simple({stop: dollar, escaped: dollar, **restore}, "restore literal math")
    _headings(e, text)
    _leave(e, cmap, text)
