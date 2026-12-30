"""Typst math spellings for the atoms built by build.py.

Compare https://typst.app/docs/reference/symbols/sym/ and
https://typst.app/docs/reference/math/op/. The lexer handles single characters
and function calls separately. No Typst compiler is needed at build time.
"""

from string import ascii_uppercase
from unicodedata import decomposition

from symbols import ASCII, BIGOPS, SYMBOLS


BB_HOLES = dict(zip("CHNPQRZ", "ℂℍℕℙℚℝℤ"))

# Keys are the characters in the math font. In particular, the Greek forms are
# mathematical italic characters. Typst's epsilon and phi are TeX's *var* forms.
# Dotted aliases are explicit so an unknown modifier can't silently disappear.
_NAMES = {
    "𝛼": "alpha", "𝛽": "beta", "ϐ": "beta.alt", "𝛾": "gamma", "𝛿": "delta", "ϝ": "digamma",
    "𝜀": "epsilon", "𝜖": "epsilon.alt", "𝜁": "zeta", "𝜂": "eta", "𝜃": "theta", "𝜗": "theta.alt",
    "𝜄": "iota", "𝜅": "kappa", "𝜘": "kappa.alt", "𝜆": "lambda", "𝜇": "mu", "𝜈": "nu", "𝜉": "xi",
    "𝜊": "omicron", "𝜋": "pi", "𝜛": "pi.alt", "𝜌": "rho", "𝜚": "rho.alt", "𝜎": "sigma",
    "𝜍": "sigma.alt", "𝜏": "tau", "𝜐": "upsilon", "𝜑": "phi", "𝜙": "phi.alt",
    "𝜒": "chi", "𝜓": "psi", "𝜔": "omega",
    "Α": "Alpha", "Β": "Beta", "Γ": "Gamma", "Δ": "Delta", "Ϝ": "Digamma", "Ε": "Epsilon",
    "Ζ": "Zeta", "Η": "Eta", "Θ": "Theta", "ϴ": "Theta.alt", "Ι": "Iota", "Κ": "Kappa",
    "Λ": "Lambda", "Μ": "Mu", "Ν": "Nu", "Ξ": "Xi", "Ο": "Omicron", "Π": "Pi", "Ρ": "Rho",
    "Σ": "Sigma", "Τ": "Tau", "Υ": "Upsilon", "Φ": "Phi", "Χ": "Chi", "Ψ": "Psi", "Ω": "Omega",
    "℧": "Omega.inv", "ℵ": "aleph", "ℶ": "beth", "ℷ": "gimel", "ℸ": "daleth",
    "ℓ": "ell", "℘": "pee", "ℏ": "planck", "ℜ": "Re", "ℑ": "Im", "𝚤": "dotless dotless.i", "𝚥": "dotless.j",

    # Arithmetic, calculus and operators.
    "+": "plus", "−": "minus", "±": "plus.minus", "∓": "minus.plus", "÷": "div", "×": "times",
    "⋅": "dot dot.op", "∗": "ast ast.op convolve", "⋆": "star star.op", "∘": "compose circle.tiny circle.stroked.tiny",
    "⊕": "plus.o xor", "⊖": "minus.o", "⊙": "dot.o", "⊗": "times.o", "⊘": "slash.o",
    "⊛": "ast.o ast.op.o convolve.o", "⊚": "compose.o", "⊝": "dash.o",
    "⊞": "plus.square", "⊟": "minus.square", "⊠": "times.square", "⊡": "dot.square",
    "⋉": "times.l", "⋊": "times.r", "⋋": "times.three.l", "⋌": "times.three.r",
    "⋇": "times.div", "∔": "plus.dot", "⋈": "bowtie bowtie.stroked", "≀": "wreath",
    "⨁": "plus.o.big xor.big", "⨂": "times.o.big", "⨀": "dot.o.big",
    "∞": "oo infinity", "𝜕": "partial", "∇": "nabla gradient", "∆": "laplace",
    "∑": "sum", "∏": "product", "∐": "product.co", "∫": "integral",
    "∬": "integral.double", "∭": "integral.triple", "⨌": "integral.quad",
    "∮": "integral.cont", "∯": "integral.surf",

    # Relations.
    "=": "eq", "≠": "eq.not !=", "≡": "equiv eq.triple", "≢": "equiv.not eq.triple.not",
    "≔": "colon.eq :=", "⩴": "colon.double.eq ::=", "≕": "eq.colon =:",
    "≐": "eq.dot", "≑": "eq.dots", "≒": "eq.dots.down", "≓": "eq.dots.up", "≜": "eq.delta",
    "∼": "tilde tilde.op", "≁": "tilde.not", "∽": "tilde.rev", "≃": "tilde.eq",
    "≅": "tilde.equiv", "≇": "tilde.equiv.not", "≈": "approx", "≉": "approx.not",
    "≊": "approx.eq", "∝": "prop", "≍": "asymp",
    "<": "lt", ">": "gt", "≤": "lt.eq <=", "≥": "gt.eq >=", "≪": "lt.double <<", "≫": "gt.double >>",
    "⋘": "lt.triple <<<", "⋙": "gt.triple >>>", "≮": "lt.not", "≯": "gt.not",
    "≰": "lt.eq.not", "≱": "gt.eq.not", "⪇": "lt.neq", "⪈": "gt.neq",
    "⩽": "lt.eq.slant", "⩾": "gt.eq.slant", "≦": "lt.equiv", "≧": "gt.equiv",
    "≲": "lt.tilde", "≳": "gt.tilde", "⋦": "lt.ntilde", "⋧": "gt.ntilde",
    "⪅": "lt.approx", "⪆": "gt.approx", "≶": "lt.gt", "≷": "gt.lt",
    "⋚": "lt.eq.gt", "⋛": "gt.eq.lt", "⊲": "lt.closed", "⊳": "gt.closed",
    "⊴": "lt.closed.eq", "⊵": "gt.closed.eq",
    "≺": "prec", "≻": "succ", "⊀": "prec.not", "⊁": "succ.not",
    "⪯": "prec.eq", "⪰": "succ.eq", "≼": "prec.curly.eq", "≽": "succ.curly.eq",
    "≾": "prec.tilde", "≿": "succ.tilde", "∣": "divides", "∤": "divides.not",

    # Sets and logic.
    "∅": "emptyset nothing", "∖": "without", "∁": "complement",
    "∈": "in", "∉": "in.not", "∋": "in.rev", "∌": "in.rev.not",
    "⊂": "subset", "⊃": "supset", "⊆": "subset.eq", "⊇": "supset.eq",
    "⊄": "subset.not", "⊅": "supset.not", "⊈": "subset.eq.not", "⊉": "supset.eq.not",
    "⊊": "subset.neq", "⊋": "supset.neq", "⊏": "subset.sq", "⊐": "supset.sq",
    "⊑": "subset.eq.sq subset.sq.eq", "⊒": "supset.eq.sq supset.sq.eq",
    "⋐": "subset.double", "⋑": "supset.double", "∩": "inter", "∪": "union",
    "⋂": "inter.big", "⋃": "union.big", "⊓": "inter.sq", "⊔": "union.sq",
    "⋒": "inter.double", "⋓": "union.double", "⊎": "union.plus", "⨄": "union.plus.big", "⨆": "union.sq.big",
    "∀": "forall", "∃": "exists", "∄": "exists.not", "⊤": "top tack.b", "⊥": "bot tack.t",
    "¬": "not", "∧": "and", "∨": "or", "⋀": "and.big", "⋁": "or.big", "⋏": "and.curly", "⋎": "or.curly",
    "⊢": "tack tack.r", "⊣": "tack.l", "⊨": "tack.rr", "⊭": "tack.rr.not", "⊬": "tack.r.not",
    "⊧": "models", "⊩": "forces", "∴": "therefore", "∵": "because", "∎": "qed",

    # Arrows and their ASCII shorthands.
    "→": "arrow arrow.r ->", "←": "arrow.l <-", "↔": "arrow.l.r <->",
    "⇒": "arrow.double arrow.r.double =>", "⇐": "arrow.l.double", "⇔": "arrow.l.r.double <=>",
    "⟶": "arrow.long arrow.r.long -->", "⟵": "arrow.l.long <--", "⟷": "arrow.l.r.long <-->",
    "⟹": "arrow.double.long arrow.r.double.long ==>", "⟸": "arrow.l.double.long <==", "⟺": "arrow.l.r.double.long <==>",
    "↛": "arrow.r.not", "↚": "arrow.l.not", "⇏": "arrow.r.double.not", "⇍": "arrow.l.double.not", "⇎": "arrow.l.r.double.not",
    "↦": "mapsto arrow.r.bar |->", "⟼": "mapsto.long arrow.r.long.bar", "⤇": "arrow.r.double.bar |=>",
    "↣": "arrow.r.tail >->", "↢": "arrow.l.tail <-<", "↠": "arrow.r.twohead ->>", "↞": "arrow.l.twohead <<-",
    "⇝": "arrow.r.squiggly ~>", "⟿": "arrow.r.long.squiggly ~~>", "⇜": "arrow.l.squiggly <~", "⬳": "arrow.l.long.squiggly <~~",
    "↭": "arrow.l.r.wave", "↪": "arrow.r.hook", "↩": "arrow.l.hook", "↬": "arrow.r.loop", "⊸": "multimap",
    "⇢": "arrow.r.dashed", "⇠": "arrow.l.dashed", "⇛": "arrow.r.triple", "⇚": "arrow.l.triple",
    "↑": "arrow.t", "↓": "arrow.b", "↕": "arrow.t.b", "⇑": "arrow.t.double", "⇓": "arrow.b.double", "⇕": "arrow.t.b.double",
    "↗": "arrow.tr", "↘": "arrow.br", "↙": "arrow.bl", "↖": "arrow.tl",
    "↻": "arrow.cw", "↺": "arrow.ccw", "↷": "arrow.cw.half", "↶": "arrow.ccw.half",
    "⇉": "arrows arrows.rr", "⇇": "arrows.ll", "⇈": "arrows.tt", "⇊": "arrows.bb", "⇆": "arrows.lr", "⇄": "arrows.rl",
    "⇀": "harpoon harpoon.rt", "⇁": "harpoon.rb", "↼": "harpoon.lt", "↽": "harpoon.lb",
    "↿": "harpoon.tl", "↾": "harpoon.tr", "⇃": "harpoon.bl", "⇂": "harpoon.br",
    "⇌": "harpoons.rtlb", "⇋": "harpoons.ltrb",

    # Delimiters and punctuation.
    "(": "paren paren.l", ")": "paren.r", "{": "brace brace.l", "}": "brace.r",
    "[": "bracket bracket.l", "]": "bracket.r", "⟦": "bracket.l.stroked [|", "⟧": "bracket.r.stroked |]",
    "⟨": "chevron chevron.l", "⟩": "chevron.r", "|": "bar bar.v", "‖": "bar.v.double bar.double ||",
    "⌊": "floor floor.l", "⌋": "floor.r", "⌈": "ceil ceil.l", "⌉": "ceil.r",
    "⌜": "corner corner.l.t", "⌝": "corner.r.t", "⌞": "corner.l.b", "⌟": "corner.r.b",
    "…": "dots dots.h ...", "⋯": "dots.c dots.h.c", "⋮": "dots.v", "⋱": "dots.down",
    "/": "slash", "\\": "backslash", ",": "comma", ";": "semi", ":": "colon", ".": "dot.basic",
    "!": "excl", "?": "quest", "′": "prime", "‵": "prime.rev", "†": "dagger", "‡": "dagger.double",

    # Geometry and miscellaneous symbols.
    "∠": "angle", "∡": "angle.arc", "∢": "angle.spheric", "∥": "parallel", "∦": "parallel.not", "⟂": "perp",
    "°": "degree", "△": "triangle triangle.t triangle.stroked triangle.stroked.t", "▽": "triangle.b triangle.stroked.b",
    "◁": "triangle.l triangle.stroked.l", "▷": "triangle.r triangle.stroked.r", "★": "star.filled",
    "□": "square square.stroked", "■": "square.filled", "○": "circle circle.stroked", "◯": "circle.big circle.stroked.big",
    "◇": "diamond diamond.stroked", "⋄": "diamond.small diamond.stroked.small", "◊": "lozenge lozenge.stroked", "⧫": "lozenge.filled",
    "•": "bullet", "∙": "bullet.op circle.filled.small", "✓": "checkmark", "⌣": "smile", "⌢": "frown",
    "♣": "suit suit.club suit.club.filled", "♢": "suit.diamond.stroked", "♡": "suit.heart.stroked", "♠": "suit.spade suit.spade.filled",
    "♮": "natural", "♭": "flat", "♯": "sharp", "♀": "gender.female venus", "♂": "gender.male mars",
    "§": "section", "¶": "pilcrow", "©": "copyright", "£": "pound",
}

_OPERATORS = """
    arccos arcsin arctan arg cos cosh cot coth csc csch ctg deg det dim exp gcd
    lcm hom id im inf ker lg lim liminf limsup ln log max min Pr sec sech sin sinc
    sinh sup tan tanh tg tr
""".split()


def symbols(cmd_tok, alph):
    """Map Typst identifiers and multi-character shorthands to math tokens."""
    glyphs = {ch: cmd_tok[name] for name, (ch, _) in (SYMBOLS | BIGOPS).items() if name in cmd_tok}
    glyphs.update({ch: f"s{ord(c):02X}" for c, (ch, _) in ASCII.items()})
    # Some glyphs occur in multiple TeX classes. Pick the plain forms, e.g.
    # neither an opening nor a closing delimiter for a standalone double bar.
    for name in ("Vert", "triangle", "ldots", "Longrightarrow", "Longleftarrow", "Longleftrightarrow"):
        if name in cmd_tok:
            glyphs[SYMBOLS[name][0]] = cmd_tok[name]
    result = {name: glyphs[ch] for ch, names in _NAMES.items() if ch in glyphs for name in names.split()}
    result.update({name: cmd_tok[name] for name in _OPERATORS if name in cmd_tok})
    result.update({c * 2: alph["bb"][c] for c in ascii_uppercase if c in alph["bb"]})
    result.update({"mod": cmd_tok["bmod"], "dif": alph["rm"]["d"], "Dif": alph["rm"]["D"]})
    return result


def _upright(ch):
    # Remove the italic font variant only. Full compatibility normalization
    # would conflate e.g. epsilon and epsilon.alt.
    if 0x1D6FC <= ord(ch) <= 0x1D71B:
        _, base = decomposition(ch).split()
        return chr(int(base, 16))
    return ch


def symbol_index():
    """Search by any spelling, glyph, or upright Greek character."""
    index = {name: ch + _upright(ch) + " " + group
             for ch, group in _NAMES.items() for name in group.split()}
    index.update({c * 2: BB_HOLES.get(c, chr(0x1D538 + i)) for i, c in enumerate(ascii_uppercase)})
    index.update(dict.fromkeys([*_OPERATORS, "mod", "dif", "Dif"], ""))
    return index


def direct_symbols(cmd_tok, alph):
    """Use the same atom, including its spacing class, for pasted symbols."""
    names = symbols(cmd_tok, alph)
    direct = {}
    for ch, aliases in _NAMES.items():
        if ch.isascii():
            continue
        atom = names[aliases.split()[0]]
        direct[ch] = atom
        direct[_upright(ch)] = atom
    return direct
