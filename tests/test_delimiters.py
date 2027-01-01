"""Shaping behavior of math fences, table options and escaped punctuation."""
import unittest

from shape import font, names, shape


class DelimiterTests(unittest.TestCase):
    def fences(self, source):
        glyphs, width, end, *_ = shape(source)
        self.assertEqual(end, 0)
        self.assertGreater(width, 0)
        self.assertFalse(any(g.startswith(("t_", ".")) for g, _, _ in glyphs))
        return [g.split("_")[1] for g, _, _ in glyphs if g.startswith("dl_")]

    def test_lr_and_callable_symbols(self):
        for body, func in (
            ("|a/b|", "abs"), ("||a/b||", "norm"), ("[|a/b|]", "bracket.l.stroked"),
            ("chevron.l a/b chevron.r", "chevron"), (r"\[a/b\]", "bracket"),
        ):
            with self.subTest(body=body):
                left, right = f"$lr({body})$", f"${func}(a/b)$"
                self.assertEqual(len(self.fences(left)), 2)
                self.assertEqual(shape(left)[:3], shape(right)[:3])
        self.assertEqual(self.fences("$round(a/b)$"), ["230A", "2309"])
        self.assertEqual(shape("$bar(a/b)$")[:3], shape("$abs(a/b)$")[:3])

    def test_mixed_and_single_endpoints(self):
        for body, pair in (
            ("[0,1)", ["005B", "0029"]), ("(0,1]", ["0028", "005D"]),
            (r"\{x/y", ["007B", "none"]), (r"x/y\}", ["none", "007D"]),
        ):
            with self.subTest(body=body):
                self.assertEqual(self.fences(f"$lr({body})$"), pair)

    def test_middle_tracks_the_size_of_the_enclosing_pair(self):
        source = r"$lr(\{x mid(|) x/2 \})$"
        self.assertEqual(self.fences(source), ["007B", "007C", "007D"])
        sizes = {g.split("_")[-1] for g in names(source) if g.startswith("dl_")}
        self.assertEqual(len(sizes), 1)
        self.assertEqual(shape(source)[:3], shape("$lr({x mid(|) x/2})$")[:3])

    def test_fixed_middle_outside_a_delimiter_group(self):
        self.assertEqual(shape("$x/(a mid(|) b)$")[:3], shape("$x/(a|b)$")[:3])
        self.assertEqual(shape("$a mid(||) b$")[:3], shape("$a||b$")[:3])

    def test_table_options(self):
        vector = '$vec(delim: "[", x,y)$'
        self.assertEqual(self.fences(vector), ["005B", "005D"])
        for value in ('"]"', '"["', 'bracket'):
            self.assertEqual(shape(vector)[:3], shape(f"$vec(x,y,delim:{value})$")[:3])
        self.assertEqual(self.fences('$cases(delim: "[", x,y)$'), ["005B", "none"])
        self.assertEqual(self.fences("$cases(x,y,reverse: #true)$"), ["none", "007D"])
        self.assertEqual(shape("$cases(reverse:#false, x,y)$")[:3], shape("$cases(x,y)$")[:3])

    def test_no_delimiters_and_nested_matrix(self):
        matrix = "mat(1,2;3,4,delim: #none)"
        self.assertEqual(self.fences(f"${matrix}$"), [])
        self.assertEqual(shape(f"${matrix}$")[:3], shape("$mat(delim:#none,1,2;3,4)$")[:3])
        nested = f"$vec(delim: chevron, {matrix}, y)$"
        self.assertEqual(self.fences(nested), ["27E8", "27E9"])
        self.assertEqual([g for g in names(nested) if g.startswith(("g0_", "g1_", "g2_"))],
                         ["g2_n1", "g2_n2", "g2_n3", "g2_n4", "g1_y"])

    def test_actual_fence_geometry(self):
        for rows in (3, 4, 6, 8, 10):
            for template, axis in (("$vec({})$", 250), ("$ vec({}) $", 250),
                                   ("$script(vec({}))$", 175), ("$sscript(vec({}))$", 125)):
                source = template.format(",".join("x" * rows))
                with self.subTest(source=source):
                    glyphs = shape(source)[0]
                    self.assertEqual(self.fences(source), ["0028", "0029"])
                    self.assertEqual(len({x for g, x, _ in glyphs if g.endswith("_x")}), 1)
                    cells = [y for g, _, y in glyphs if g.endswith("_x")]
                    self.assertEqual(len(cells), rows)
                    self.assertEqual(len({a - b for a, b in zip(cells, cells[1:])}), 1)
                    for name, _, y in (glyphs[0], glyphs[-1]):
                        bounds = font.get_glyph_extents(font.glyph_from_string(name))
                        top = y + bounds.y_bearing
                        bottom = top + bounds.height
                        self.assertAlmostEqual((top + bottom) / 2, axis, delta=1)
                        self.assertGreater(top, max(cells) + 215)
                        self.assertLess(bottom, min(cells))

    def test_adaptive_binomials_and_one_sided_widths(self):
        small = shape("$binom(n,k)$")
        large = shape("$binom(n/2,k/3)$")
        self.assertEqual(small[1], 1540)
        self.assertNotEqual(small[0][0][0], large[0][0][0])
        self.assertEqual(shape("$norm(x)$")[1], 1368)
        left, right = shape("$cases(x,y)$"), shape("$cases(reverse:#true,x,y)$")
        self.assertEqual(left[1], right[1])
        self.assertEqual(left[0][-1][1], left[1])
        self.assertEqual(right[0][1][1], 0)

    def test_escaped_math_punctuation(self):
        self.assertEqual(names(r"$a\/b$"), ["g0_a", "g0_s2F", "g0_b"])
        self.assertEqual(names(r"$a\&b\$$"), ["g0_a", "g0_e26", "g0_b", "g0_e24"])
        fraction = names(r"$frac(a\,b,c\;d)$")
        self.assertIn("g1_s2C", fraction)
        self.assertIn("g1_s3B", fraction)
        self.assertTrue(any(g.startswith("bar_") for g in fraction))

    def test_malformed_input_restores_every_character(self):
        for source in (
            "$sqrt(x]$", "$frac(x;y)$", "$lr(|x/|)$",
            '$vec(x,delim:"[",y)$', '$vec(delim:"[",x,y,delim:"[")$',
            "$vec(reverse:#true,x,y)$", "$mat(delim: #none,)$",
            "$mat(1,2,3,4,5,6,7,8,9,0,1)$", r"$frac(a\,b)$",
        ):
            with self.subTest(source=source):
                self.assertEqual(names(source), [f"t_{ord(c):04X}" for c in source])


if __name__ == "__main__":
    unittest.main()
