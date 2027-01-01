"""Regression tests against the actual OpenType files, not a parser simulation."""
import random
import unittest

from fontTools.ttLib import TTFont
from shape import names, shape


def raw(text):
    return [f"t_{ord(ch):04X}" for ch in text]


class FontTests(unittest.TestCase):
    def test_metadata_and_distribution(self):
        with TTFont("dist/typfont.otf") as otf, TTFont("dist/typfont.woff2") as web:
            for font in (otf, web):
                self.assertEqual(font["name"].getDebugName(1), "TypFont Libertinus")
                self.assertIn("TexFont", font["name"].getDebugName(10))
                self.assertIn("Open Font License", font["name"].getDebugName(13))
                self.assertEqual(font["OS/2"].fsType, 8)
                self.assertAlmostEqual(font["head"].fontRevision, 2.1, delta=1 / 65536)
                self.assertTrue(font["OS/2"].ulCodePageRange1 & 1)  # Latin 1
                self.assertGreater(len(font["CFF "].cff.GlobalSubrs), 0)
                self.assertNotIn("Wasm", font)
            for tag in ("GSUB", "GPOS", "GDEF", "CFF ", "cmap"):
                self.assertEqual(otf.getTableData(tag), web.getTableData(tag), tag)

    def test_source_recovery(self):
        for line in [
            "", "just text", "It costs $5 and $6", "x^2", "$x^", "$a/b", "$x^$",
            "$sqrt(x$", "$sqrt(x]$", "$x)$", "$alpha + #x$", "$unknown(x)$",
            "$alphabet$", "$alpha1$", "$frac(x)$", "$frac(1,)$", "$frac(,x)$",
            "$frac(x,y,z)$", "$mat(1,;2,3)$", "$x/$", "$/x$", "$x//y$",
            "$sqrt(a,b)$", "$root( 3 , x,y)$", "$bold(x,y)$", "$display(x,y)$",
            '$mat(delim: "[", 1,;2,3)$', '$vec(delim: "|",)$', '$mat(delim: "?", 1,2)$',
            "$α+ℝ/$", "$x^^2$", "$x^y^z$", '$"missing$', "$$", "$ $",
            "$" + "sqrt(" * 8 + "x" + ")" * 8 + "$",
        ]:
            with self.subTest(line=line):
                self.assertEqual(names(line), raw(line))

    def test_mixed_text(self):
        self.assertEqual(names("a $x$ b $y$ c"), raw("a ") + ["g0_x"] + raw(" b ") + ["g0_y"] + raw(" c"))
        self.assertEqual(names("$bad$ $x$ $unclosed"), raw("$bad$ ") + ["g0_x"] + raw(" $unclosed"))
        self.assertEqual(names('$"area"$'), [f"g0_rm{ord(ch):02X}" for ch in "area"])

    def test_fraction_geometry(self):
        out, width, end, *_ = shape("$a/b$")
        positions = {g: (x, y) for g, x, y in out}
        self.assertGreater(positions["g1_a"][1], 0)
        self.assertLess(positions["g1_b"][1], 0)
        self.assertTrue(any(g.startswith("bar_") for g in positions))
        self.assertLess(width, 1000)
        self.assertEqual(end, 0)

    def test_precedence(self):
        for short, explicit in [
            ("a/b", "frac(a,b)"), ("(a+b) / sqrt(c)", "frac(a+b,sqrt(c))"),
            ("a+b/c", "a+frac(b,c)"), ("x_i^2/y", "frac(x_i^2,y)"),
            ("1.25/12", "frac(1.25,12)"), ("(1+2)^2/x", "frac((1+2)^2,x)"),
            ("x/(y+1)^2", "frac(x,(y+1)^2)"), ("a/b/c", "frac(frac(a,b),c)"),
            ("x^(2/3)", "x^(frac(2,3))"), ("x^-12", "x^(-12)"),
            ("a/(b/c)", "frac(a,frac(b,c))"), ("x/2 + y/3", "frac(x,2)+frac(y,3)"),
        ]:
            with self.subTest(short=short):
                self.assertEqual(shape(f"${short}$")[:3], shape(f"${explicit}$")[:3])
                self.assertFalse(set(raw("$")) & set(names(f"${short}$")))

    def test_symbols_and_scripts(self):
        self.assertEqual(names("$alpha + beta$"), ["g0_x1D6FCo", "g0_s2B", "g0_x1D6FDo"])
        self.assertEqual(names("$x <= y => x != z$"),
                         ["g0_x", "g0_x2264r", "g0_y", "g0_x21D2r", "g0_x", "g0_x2260r", "g0_z"])
        self.assertEqual(names("$RR$"), names("$bb(R)$"))
        self.assertEqual(names("$x^12$"), ["g0_x", "g1_n1", "g1_n2"])
        positions = {g: y for g, _, y in shape("$x_i^2$")[0]}
        self.assertLess(positions["g1_i"], 0)
        self.assertGreater(positions["g1_n2"], 0)
        self.assertIn("g3_x2211p", names("$ sum_(i=1)^n i $"))
        self.assertIn("g0_x2211p", names("$sum_(i=1)^n i$"))

    def test_direct_input(self):
        for pasted, typed in [
            ("α^2 + β^2 = γ^2", "alpha^2 + beta^2 = gamma^2"),
            ("ε + ϵ + φ + ϕ", "epsilon + epsilon.alt + phi + phi.alt"),
            ("∂/∂x", "partial/partial x"), ("x ∈ ℝ", "x in RR"),
            ("ℕ ⊆ ℤ ⊆ ℚ ⊆ ℂ", "NN subset.eq ZZ subset.eq QQ subset.eq CC"),
            ("a±b×c÷d", "a plus.minus b times c div d"), ("x^−12", "x^-12"),
            ("𝑥 + ℎ", "x+h"), ("𝕒 + 𝟙", "bb(a) + bb(1)"),
        ]:
            with self.subTest(pasted=pasted):
                self.assertEqual(names(pasted), raw(pasted))
                self.assertEqual(shape(f"${pasted}$")[:3], shape(f"${typed}$")[:3])
                self.assertNotIn("t_0024", names(f"${pasted}$"))

    def test_styles_and_roots(self):
        self.assertIn("g3_x2211p", names("$display(sum_(i=1)^n i)$"))
        self.assertIn("g0_x2211p", names("$ inline(sum_(i=1)^n i) $"))
        self.assertEqual(names("$script(x)$"), ["g1_x"])
        self.assertEqual(names("$sscript(x)$"), ["g2_x"])
        for i in "3jNz":
            with self.subTest(index=i):
                short = f"$root({i},x)$"
                self.assertIn(f"g0_ix{ord(i):02X}", names(short))
                self.assertEqual(shape(short)[:3], shape(f"$root( {i} , x)$")[:3])

    def test_table_delimiters(self):
        for fn, cells in [("mat", "1,2;3,4"), ("vec", "1,2,3")]:
            for pair in ("()", "[]", "{}", "||"):
                with self.subTest(fn=fn, pair=pair):
                    source = f'${fn}(delim: "{pair[0]}", {cells})$'
                    glyphs, _, end, *_ = shape(source)
                    self.assertEqual(end, 0)
                    self.assertEqual([g[:7] for g, _, _ in glyphs if g.startswith("dl_")],
                                     [f"dl_{ord(c):04X}" for c in pair])
                    self.assertEqual(shape(source)[:3], shape(source.replace(": ", ":"))[:3])
                    if pair == "()":
                        self.assertEqual(shape(source)[:3], shape(f"${fn}({cells})$")[:3])

    def test_matrix(self):
        out, _, y, *_ = shape("$mat(1,2;3,4)$")
        self.assertEqual(y, 0)
        a, b, c, d = [(x, y) for name, x, y in out if name.startswith("g1_n")]
        # A one-unit adjustment reconciles the 399-unit script digits
        # with their 400-unit returns so columns stay exactly aligned.
        self.assertEqual(a[0], c[0])
        self.assertEqual(b[0], d[0])
        self.assertEqual(a[1], b[1])
        self.assertEqual(c[1], d[1])
        self.assertGreater(a[1], c[1])
        self.assertLess(a[0], b[0])

    def test_table_style_and_spacing(self):
        # Reference values from Typst's default math font (tools/metrics.py).
        for outer, size, width, pitch in [("{}", 1, 1297, 898), (" {} ", 0, 1500, 1196),
                                          ("script({})", 2, 1031, 638)]:
            text = "$" + outer.format("mat(delim:#none,1,2;3,4)") + "$"
            with self.subTest(text=text):
                ink, w, end, *_ = shape(text)
                self.assertEqual(end, 0)
                self.assertEqual([g for g, _, _ in ink], [f"g{size}_n{i}" for i in range(1, 5)])
                self.assertAlmostEqual(w, width, delta=35)
                self.assertAlmostEqual(ink[0][2] - ink[2][2], pitch, delta=35)
        ys = [y for g, _, y in shape("$vec(x,y,z)$")[0] if g.startswith("g1_")]
        self.assertEqual(len(ys), 3)
        self.assertEqual(ys[0] - ys[1], ys[1] - ys[2])

    def test_layout_returns_to_baseline(self):
        rng = random.Random(43)
        atoms = ["a", "2", "pi", "alpha", "x_i", "b^2", "RR", "sqrt(n)", "frac(x,2)"]
        cases = [
            "x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)",
            " sum_(i=1)^n i = (n (n+1))/2 ", " integral_0^1 x^2 dif x = 1/3 ",
            "vec(x,y,z)", "root(3,x)", "binom(n,k)", "hat(x) + arrow(v)", "cal(A) subset.eq RR",
            "abs(-x) = norm(y)", "lim_(x -> oo) 1/x = 0", "mat(1/2,0;0,1/2)",
            'cases(x "if" x >= 0, -x "otherwise")', "caron(a)", "floor(x)", "ceil(x)",
        ]
        for _ in range(64):
            a, b, c = rng.choices(atoms, k=3)
            cases.append(rng.choice([f"({a} + {b})/({c})", f"sqrt({a} + {b}) = {c}",
                                     f"{a} + {b} = {c}", f"mat({a},{b};{c},1)"]))
        for formula in cases:
            with self.subTest(formula=formula):
                out, width, end, *_ = shape(f"${formula}$")
                self.assertGreater(width, 0)
                self.assertEqual(end, 0)
                self.assertTrue(out)
                self.assertFalse(any(g.startswith(("t_", ".")) for g, _, _ in out))


if __name__ == "__main__":
    unittest.main()
