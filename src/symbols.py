"""TeX command names -> (character, atom class).

Classes: o ord, p op, b bin, r rel, O open, c close, u punct, i inner.
"""


def table(cls, text):
    out = {}
    for pair in text.split():
        name, ch = pair.split(":", 1)
        out[name] = (ch, cls)
    return out


SYMBOLS = {
    # lowercase greek is italic, uppercase upright, as in TeX
    **table("o", """
        alpha:𝛼 beta:𝛽 gamma:𝛾 delta:𝛿 epsilon:𝜖 varepsilon:𝜀 zeta:𝜁 eta:𝜂 theta:𝜃 vartheta:𝜗
        iota:𝜄 kappa:𝜅 lambda:𝜆 mu:𝜇 nu:𝜈 xi:𝜉 pi:𝜋 varpi:𝜛 rho:𝜌 varrho:𝜚 sigma:𝜎 varsigma:𝜍
        tau:𝜏 upsilon:𝜐 phi:𝜙 varphi:𝜑 chi:𝜒 psi:𝜓 omega:𝜔
        Gamma:Γ Delta:Δ Theta:Θ Lambda:Λ Xi:Ξ Pi:Π Sigma:Σ Upsilon:Υ Phi:Φ Psi:Ψ Omega:Ω
        infty:∞ partial:𝜕 nabla:∇ forall:∀ exists:∃ nexists:∄ emptyset:∅ varnothing:∅ ell:ℓ hbar:ℏ
        Re:ℜ Im:ℑ aleph:ℵ wp:℘ angle:∠ top:⊤ bot:⊥ neg:¬ lnot:¬ prime:′ dagger:† dag:† ddag:‡ degree:°
        imath:𝚤 jmath:𝚥 square:□ Box:□ clubsuit:♣ diamondsuit:♢ heartsuit:♡ spadesuit:♠ sharp:♯ flat:♭ natural:♮
        vert:| Vert:‖ backslash:\\ surd:√ triangle:△ |:‖ ddagger:‡ S:§ P:¶ copyright:© pounds:£ checkmark:✓ complement:∁ mho:℧ eth:ð beth:ℶ gimel:ℷ
        daleth:ℸ digamma:ϝ varkappa:𝜘 blacksquare:■ blacklozenge:⧫ lozenge:◊ bigstar:★ backprime:‵ diagup:╱ measuredangle:∡ sphericalangle:∢ therefore:∴ because:∵
        varGamma:𝛤 varDelta:𝛥 varTheta:𝛩 varLambda:𝛬 varXi:𝛯 varPi:𝛱 varSigma:𝛴 varPhi:𝛷 varPsi:𝛹 varOmega:𝛺 hslash:ℏ Finv:Ⅎ female:♀ male:♂
        ulcorner:⌜ urcorner:⌝ llcorner:⌞ lrcorner:⌟"""),
    **table("b", """
        pm:± mp:∓ times:× div:÷ cdot:⋅ ast:∗ star:⋆ circ:∘ bullet:∙ cap:∩ cup:∪ uplus:⊎ sqcap:⊓ sqcup:⊔
        vee:∨ lor:∨ wedge:∧ land:∧ setminus:∖ oplus:⊕ ominus:⊖ otimes:⊗ oslash:⊘ odot:⊙ wr:≀ amalg:⨿
        diamond:⋄ triangleleft:◁ triangleright:▷ ltimes:⋉ rtimes:⋊ dotplus:∔ boxplus:⊞ boxminus:⊟ boxtimes:⊠ boxdot:⊡ barwedge:⊼ veebar:⊻ curlyvee:⋎ curlywedge:⋏ Cap:⋒ Cup:⋓
        intercal:⊺ bigtriangleup:△ bigtriangledown:▽ bigcirc:◯ circledast:⊛ circledcirc:⊚ circleddash:⊝ divideontimes:⋇ smallsetminus:∖
        trianglelefteq:⊴ trianglerighteq:⊵ centerdot:⋅ leftthreetimes:⋋ rightthreetimes:⋌ lhd:⊲ rhd:⊳"""),
    **table("r", """
        le:≤ leq:≤ ge:≥ geq:≥ ne:≠ neq:≠ ll:≪ gg:≫ equiv:≡ sim:∼ simeq:≃ approx:≈ cong:≅ propto:∝ asymp:≍ doteq:≐
        prec:≺ succ:≻ preceq:⪯ succeq:⪰ subset:⊂ supset:⊃ subseteq:⊆ supseteq:⊇ subsetneq:⊊ supsetneq:⊋
        sqsubseteq:⊑ sqsupseteq:⊒ in:∈ notin:∉ ni:∋ vdash:⊢ dashv:⊣ models:⊧ vDash:⊨ perp:⟂ mid:∣ nmid:∤ parallel:∥
        leqslant:⩽ geqslant:⩾ lesssim:≲ gtrsim:≳ triangleq:≜ coloneqq:≔
        to:→ rightarrow:→ gets:← leftarrow:← leftrightarrow:↔ Rightarrow:⇒ Leftarrow:⇐ Leftrightarrow:⇔
        longrightarrow:⟶ longleftarrow:⟵ longleftrightarrow:⟷ Longrightarrow:⟹ Longleftarrow:⟸ iff:⟺ implies:⟹ impliedby:⟸
        mapsto:↦ longmapsto:⟼ hookrightarrow:↪ hookleftarrow:↩ uparrow:↑ downarrow:↓ updownarrow:↕ Uparrow:⇑ Downarrow:⇓
        nearrow:↗ searrow:↘ swarrow:↙ nwarrow:↖ rightharpoonup:⇀ rightharpoondown:⇁ rightleftharpoons:⇌ leadsto:⇝
        smile:⌣ frown:⌢ bowtie:⋈ nleq:≰ ngeq:≱ nless:≮ ngtr:≯ lneq:⪇ gneq:⪈ lnsim:⋦ gnsim:⋧ nsim:≁ ncong:≇ nequiv:≢ nsubseteq:⊈ nsupseteq:⊉
        nsubset:⊄ nsupset:⊅ sqsubset:⊏ sqsupset:⊐ Subset:⋐ Supset:⋑ nprec:⊀ nsucc:⊁ preccurlyeq:≼ succcurlyeq:≽ precsim:≾ succsim:≿ lessapprox:⪅ gtrapprox:⪆
        lessgtr:≶ gtrless:≷ lesseqgtr:⋚ gtreqless:⋛ leqq:≦ geqq:≧ lll:⋘ ggg:⋙ nparallel:∦ nvdash:⊬ nvDash:⊭ Vdash:⊩ vartriangleleft:⊲ vartriangleright:⊳
        pitchfork:⋔ between:≬ multimap:⊸ approxeq:≊ backsim:∽ thicksim:∼ thickapprox:≈ risingdotseq:≓ fallingdotseq:≒ Doteq:≑ eqqcolon:≕ coloneq:≔ eqcirc:≖ circeq:≗
        nrightarrow:↛ nleftarrow:↚ nRightarrow:⇏ nLeftarrow:⇍ nLeftrightarrow:⇎ Updownarrow:⇕ Longleftrightarrow:⟺ leftharpoonup:↼ leftharpoondown:↽
        upharpoonright:↾ upharpoonleft:↿ downharpoonright:⇂ downharpoonleft:⇃ leftrightharpoons:⇋ leftleftarrows:⇇ rightrightarrows:⇉ upuparrows:⇈ downdownarrows:⇊
        rightleftarrows:⇄ leftrightarrows:⇆ twoheadrightarrow:↠ twoheadleftarrow:↞ rightarrowtail:↣ leftarrowtail:↢ curvearrowright:↷ curvearrowleft:↶
        circlearrowright:↻ circlearrowleft:↺ rightsquigarrow:⇝ leftrightsquigarrow:↭ dashrightarrow:⇢ dashleftarrow:⇠ Rrightarrow:⇛ Lleftarrow:⇚ looparrowright:↬"""),
    **table("O", "langle:⟨ lfloor:⌊ lceil:⌈ lbrace:{ lbrack:[ lVert:‖ lvert:| llbracket:⟦"),
    **table("c", "rangle:⟩ rfloor:⌋ rceil:⌉ rbrace:} rbrack:] rVert:‖ rvert:| rrbracket:⟧"),
    **table("u", "colon::"),
    **table("i", "dots:… ldots:… dotsc:… dotso:… cdots:⋯ dotsb:⋯ dotsm:⋯ dotsi:⋯ vdots:⋮ ddots:⋱"),
    **table("p", "int:∫ iint:∬ iiint:∭ oint:∮ smallint:∫ iiiint:⨌ oiint:∯"),
}

# Limits go above and below in display style.
BIGOPS = table("p", """
    sum:∑ prod:∏ coprod:∐ bigcup:⋃ bigcap:⋂ bigvee:⋁ bigwedge:⋀ bigoplus:⨁ bigotimes:⨂ bigodot:⨀ biguplus:⨄ bigsqcup:⨆""")

FUNCS = """ctg im sinc tg sin cos tan cot sec csc sinh cosh tanh coth arcsin arccos arctan log ln lg exp
    ker dim deg hom arg csch sech arccot arctanh arcsinh arccosh tr Tr rank diag sgn sign supp Var Cov erf Hom End Aut Spec Id id Im
    """.replace(" Im", "").split()
LIMFUNCS = "lcm lim max min sup inf det gcd Pr limsup liminf argmax argmin esssup essinf injlim projlim varinjlim varprojlim".split()

SPACED = ["limsup", "liminf", "injlim"]  # with a thin space after three letters

SPLIT = ["arg max", "arg min", "ess sup", "ess inf"]  # two words with a thin space, limits below

# ASCII in math mode: token character and class
ASCII = {
    "+": ("+", "b"), "-": ("−", "b"), "*": ("∗", "b"), "/": ("/", "o"), "=": ("=", "r"),
    "<": ("<", "r"), ">": (">", "r"), "(": ("(", "O"), ")": (")", "c"), "[": ("[", "O"), "]": ("]", "c"),
    ",": (",", "u"), ";": (";", "u"), ".": (".", "o"), ":": (":", "r"), "!": ("!", "c"), "?": ("?", "c"),
    "|": ("|", "o"),
}

# commands that insert horizontal space, in 1/100 em
SPACES = {",": 17, ":": 22, ">": 22, ";": 28, "!": -17, "quad": 100, "qquad": 200, " ": 33, "enspace": 50, "thinspace": 17, "medspace": 22, "thickspace": 28, "enskip": 50, "negthinspace": -17,
          "negmedspace": -22, "negthickspace": -28}

DELIMS = {  # \left / \right argument -> character
    "(": "(", ")": ")", "[": "[", "]": "]", "|": "|", ".": None, "/": "/", "<": "⟨", ">": "⟩",
}
DELIM_CMDS = {
    "{": "{", "}": "}", "|": "‖", "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋",
    "lceil": "⌈", "rceil": "⌉", "lbrace": "{", "rbrace": "}", "vert": "|", "Vert": "‖", "lvert": "|", "rvert": "|", "lVert": "‖", "rVert": "‖",
    "lbrack": "[", "rbrack": "]", "llbracket": "⟦", "rrbracket": "⟧", "backslash": "\\", "uparrow": "↑", "downarrow": "↓",
}

ACCENTS = {"hat": 0x302, "tilde": 0x303, "vec": 0x20D7, "dot": 0x307, "ddot": 0x308, "bar": 0x304,
           "check": 0x30C, "breve": 0x306, "acute": 0x301, "grave": 0x300, "mathring": 0x30A, "dddot": 0x20DB,
           "ddddot": 0x20DC, "doubleacute": 0x30B, "vecleft": 0x20D6, "vecboth": 0x20E1,
           "harpoon": 0x20D1, "harpoonleft": 0x20D0}
WIDE = {"widehat": 0x302, "widetilde": 0x303}  # these grow with what they cover
OVERLINES = ["overline"]

BIG = {c + side: (i, cls) for c, i in (("big", 3), ("Big", 4), ("bigg", 5), ("Bigg", 6))
       for side, cls in (("", "o"), ("l", "O"), ("r", "c"), ("m", "r"))}
BIG["middle"] = (4, "c")
# one-argument commands that put something around their argument: class, before, after
AROUND = {"operatorname": ("p", "", ""), "mathop": ("p", "", ""), "mathrel": ("r", "", ""), "mathbin": ("b", "", ""), "mathord": ("o", "", ""),
          "mathopen": ("O", "", ""), "mathclose": ("c", "", ""), "mathpunct": ("u", "", ""), "mathinner": ("i", "", ""), "ensuremath": ("o", "", ""),
          "boxed": ("o", "", ""), "smash": ("o", "", ""), "mathstrut": ("o", "", ""),
          "ket": ("o", "|", "⟩"), "bra": ("o", "⟨", "|"), "braket": ("o", "⟨", "⟩"), "expval": ("o", "⟨", "⟩"), "abs": ("o", "|", "|"), "norm": ("o", "‖", "‖"),
          "pmod": ("o", "\x08(mod\x06", ")"), "pod": ("o", "\x08(", ")"), "tag": ("o", "   (", ")"), "mod": ("o", "\x08mod\x06", "")}


# Additional symbols used in Typst, keyed by code point like the layout tokens.
for cls, chars in (("o", "𝜊ΑΒΧΕΗΙΚΜΝΟΡΤΖϜϴϐ∆∎○◇•"), ("r", "≉∌⇜⟿⬳⤇⩴")):
    for ch in chars:
        SYMBOLS[f"u{ord(ch):04X}"] = (ch, cls)
