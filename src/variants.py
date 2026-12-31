"""Fit text outlines to a compiled TypFont engine. Also runs in a Web Worker.

Text slots are the visible characters reached by markup GSUB. The separate
math slots, anchors, width registers and indices are shared by every build.
"""
from dataclasses import dataclass
from functools import partial
from io import BytesIO
from math import ceil, floor, isfinite
from pathlib import Path
import re

from fontTools.misc.transform import Transform
from fontTools.otlLib import builder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

SOURCES = Path("sources")
TEMPLATE = Path("dist/typfont-classic.otf")
DEJAVU = SOURCES / "dejavu/DejaVuSansMono.ttf"
ROLES = ("regular", "bold", "italic", "code", "heading")
PRESETS = {
    "libertinus": ("Libertinus", "LibertinusSerif", "otf", 1., "typfont"),
    "inter": ("Inter", "Inter", "otf", .88, "typfont-inter"),
    "jetbrains": ("JetBrains Mono", "JetBrainsMono", "ttf", .88, "typfont-jetbrains-mono"),
}
URL = "https://github.com/Mihir-Null/TypFont"
CREDITS = (
    "Typst math in OpenType. Based on TexFont by Jasmin Le Roux "
    "(https://github.com/theblazehen/texfont). Modified text and math outlines, "
    "metrics, character maps and layout tables. Original New Computer Modern "
    "(https://ctan.org/pkg/newcomputermodern) and Latin Modern (https://ctan.org/pkg/lm) "
    "under the GUST Font License and LPPL 1.3c or later. "
    f"No upstream endorsement. Changes and notices: {URL}/blob/main/NOTICE.md"
)
MATH_COPYRIGHT = ("New Computer Modern © Antonis Tsolomitis. Latin Modern © Bogusław "
                  "Jackowski and Janusz M. Nowacki on behalf of TeX users groups.")
ASCII = set(range(32, 127))


def _height(font, glyphs, letter):
    pen = BoundsPen(glyphs)
    glyphs[font.getBestCmap()[ord(letter)]].draw(pen)
    if not pen.bounds or pen.bounds[3] <= 0:
        raise ValueError(f"Cannot measure {letter!r} in the supplied font")
    return pen.bounds[3] / font["head"].unitsPerEm


class Face:
    """A single text face. Never evaluate input instructions or copy layout code."""
    def __init__(self, path):
        self.path = path = Path(path)
        if not 0 < path.stat().st_size <= 32 * 1024**2:
            raise ValueError(f"{path.name}: choose a non-empty font up to 32 MiB")
        # Only accept individual sfnt files, not collections or web wrappers.
        with path.open("rb") as stream:
            if stream.read(4) not in (b"OTTO", b"\0\1\0\0", b"true"):
                raise ValueError(f"{path.name}: expected a desktop TTF or OTF")
        font = self.font = TTFont(path)
        if "OS/2" not in font or font["OS/2"].fsType not in (0, 8):
            flags = f"{font['OS/2'].fsType:#06x}" if "OS/2" in font else "unknown"
            raise ValueError(f"{path.name}: cannot use these embedding flags (fsType={flags})")
        if not any(table in font for table in ("glyf", "CFF ", "CFF2")):
            raise ValueError(f"{path.name}: no supported outlines")
        self.cmap = font.getBestCmap() or {}
        missing = ASCII.difference(self.cmap)
        if missing:
            raise ValueError(f"{path.name}: missing printable ASCII {chr(min(missing))!r}")
        self.glyphs = font.getGlyphSet()  # default instance for variable fonts
        self.upm = font["head"].unitsPerEm
        self.x_height = _height(font, self.glyphs, "x")
        self.cap_height = _height(font, self.glyphs, "H")
        self.label = font["name"].getDebugName(4) or path.stem
        self.copyright = font["name"].getDebugName(0) or self.label
        self.terms = font["name"].getDebugName(13) or ""

    def scale(self):
        # Balance the x and H of prose against NewCM's x-height and capitals.
        # Bound the correction so display faces keep their own proportions.
        ratio = (.431 / self.x_height + .683 / self.cap_height) / 2
        return round(min(1.12, max(.88, ratio)), 4)


@dataclass(frozen=True)
class Style:
    face: Face
    scale: float
    slant: float = 0.
    weight: int = 0

    @property
    def factor(self):
        return self.scale * 1000 / self.face.upm

    def draw(self, cp, private, subrs):
        glyphs = self.face.glyphs
        glyph = glyphs[self.face.cmap[cp]]
        w = round(glyph.width * self.factor)
        extra = self.weight if w and not chr(cp).isspace() else 0
        w += extra
        if not 0 <= w <= 16384:
            raise ValueError(f"Unsupported advance for U+{cp:04X}")
        pen = T2CharStringPen(w, glyphs)
        # For a missing bold companion, overprint the same outline with
        # a small horizontal offset. A supplied bold face always wins.
        for dx in ((0, extra) if extra else (0,)):
            transform = Transform(self.factor, 0, self.factor * self.slant, self.factor, dx, 0)
            glyph.draw(TransformPen(pen, transform))
        cs = pen.getCharString(private=private, globalSubrs=subrs)
        box = cs.calcBounds(None)
        if box and any(abs(v) > 16000 for v in box):
            raise ValueError(f"Unsupported outline bounds for U+{cp:04X}")
        return cs, w, box


def _pair_tables(font):
    """Yield default Latin kerning lookups, not language-specific alternates."""
    if "GPOS" not in font:
        return
    table = font["GPOS"].table
    scripts = {r.ScriptTag: r.Script for r in table.ScriptList.ScriptRecord}
    script = scripts.get("latn") or scripts.get("DFLT")
    if not script or not script.DefaultLangSys:
        return
    for index in script.DefaultLangSys.FeatureIndex:
        feature = table.FeatureList.FeatureRecord[index]
        if feature.FeatureTag != "kern":
            continue
        for i in dict.fromkeys(feature.Feature.LookupListIndex):
            lookup = table.LookupList.Lookup[i]
            if lookup.LookupType not in (2, 9):
                continue
            pairs = [getattr(st, "ExtSubTable", st) for st in lookup.SubTable]
            yield [st for st in pairs if isinstance(st, ot.PairPos)]


def _kern(face, names):
    """Read horizontal pair adjustments for represented glyphs only."""
    pairs = {}
    for tables in _pair_tables(face.font):
        seen = set()
        for st in tables:
            for i, left in enumerate(st.Coverage.glyphs):
                if left not in names:
                    continue
                if st.Format == 1:
                    row = ((p.SecondGlyph, p) for p in st.PairSet[i].PairValueRecord)
                else:
                    record = st.Class1Record[st.ClassDef1.classDefs.get(left, 0)]
                    row = ((g, record.Class2Record[st.ClassDef2.classDefs.get(g, 0)]) for g in names)
                for right, p in row:
                    if right not in names or (left, right) in seen:
                        continue
                    seen.add((left, right))
                    value = getattr(getattr(p, "Value1", None), "XAdvance", 0)
                    if value:
                        key = (left, right)
                        pairs[key] = pairs.get(key, 0) + value
    if not pairs and "kern" in face.font:
        for st in face.font["kern"].kernTables:
            if st.coverage & 1:
                pairs.update({k: v for k, v in getattr(st, "kernTable", {}).items()
                              if k[0] in names and k[1] in names})
    return pairs


def _position(font, styles, slots):
    # Split pair tables by style and size to keep offsets within 16 bits.
    ids = font.getReverseGlyphMap()
    subtables = []
    cached = {}
    for prefix, style in styles.items():
        names = slots[prefix]
        key = style.face, frozenset(names)
        if key not in cached:
            cached[key] = _kern(*key)
        pairs = {}
        for (a, b), adjustment in cached[key].items():
            change = round(adjustment * style.factor)
            if change:
                for left in names[a]:
                    for right in names[b]:
                        pairs[left, right] = (builder.buildValue({"XAdvance": change}), None)
        # A PairPos row uses two bytes plus four per pair and must fit
        # 16-bit offsets. Keep complete rows when splitting dense styles.
        batch, previous = {}, None
        for left, right in sorted(pairs):
            if len(batch) >= 12_000 and left != previous:
                subtables.extend(builder.buildPairPosGlyphs(batch, ids))
                batch = {}
            batch[left, right] = pairs[left, right]
            previous = left
        if batch:
            subtables.extend(builder.buildPairPosGlyphs(batch, ids))
    if not subtables:
        # A monospaced family must not inherit Latin Modern pair kerning.
        subtables = builder.buildPairPosGlyphs({("t_0041", "t_0056"):
                       (builder.buildValue({"XAdvance": 0}), None)}, ids)
    _replace_kerning(font, subtables)


def _replace_kerning(font, subtables):
    # The engine's mark anchors need HarfBuzz's repacker to fit 16-bit
    # offsets. Keep both engine lookups byte-for-byte, even in WebAssembly.
    # Prepend a fresh GPOS header, directory and ExtensionPos lookup, then
    # append the per-style PairPos tables addressed by its 32-bit offsets.
    from struct import pack, unpack_from
    from fontTools.ttLib.tables.DefaultTable import DefaultTable
    from fontTools.ttLib.tables.otBase import CountReference, OTTableWriter

    raw = font.reader["GPOS"]
    version, script, feature, directory = unpack_from(">I3H", raw)
    count, mark, cursive, kern = unpack_from(">4H", raw, directory)
    if version != 0x10000 or count != 3 or unpack_from(">H", raw, directory + kern)[0] != 2:
        raise ValueError("Unexpected GPOS layout in TypFont Classic")
    n = len(subtables)
    base = 10 + 8 + 6 + n * (2 + 8)
    out = bytearray(pack(">I3H", version, base + script, base + feature, 10))
    delta = base + directory - 10
    out.extend(pack(">4H", 3, delta + mark, delta + cursive, 8))
    out.extend(pack(">3H", 9, 0, n))
    out.extend(pack(f">{n}H", *(6 + 2*n + 8*i for i in range(n))))
    payload = bytearray(raw)
    for pair in subtables:
        out.extend(pack(">2HI", 1, 2, base + len(payload) - len(out)))
        writer = OTTableWriter(tableTag="GPOS")
        writer["LookupType"] = CountReference({"type": 2}, "type")
        pair.compile(writer, font)
        payload.extend(writer.getAllData())
    table = DefaultTable("GPOS")
    table.data = bytes(out + payload)
    font["GPOS"] = table


def _fit(font, styles):
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    slots = {k: {} for k in styles}
    metrics = font["hmtx"].metrics
    xmin, ymin, xmax, ymax = top.FontBBox
    asc, desc = 1050, -550
    for name in font.getGlyphOrder():
        prefix, _, code = name.partition("_")
        if prefix not in styles or not re.fullmatch("[0-9A-F]{4,6}", code):
            continue
        cp = int(code, 16)
        style = styles[prefix]
        if cp not in style.face.cmap or (prefix == "t" and cp > 0x052F and cp not in range(0x2000, 0x2100)):
            continue  # preserve the engine's direct-input math repertoire
        cs, w, box = style.draw(cp, top.Private, cff.GlobalSubrs)
        top.CharStrings[name] = cs
        metrics[name] = (w, round(box[0]) if box else 0)
        slots[prefix].setdefault(style.face.cmap[cp], []).append(name)
        if box:
            xmin, ymin = min(xmin, box[0]), min(ymin, box[1])
            xmax, ymax = max(xmax, box[2]), max(ymax, box[3])
            if not prefix.startswith("h"):
                asc, desc = max(asc, box[3]), min(desc, box[1])
    head, hhea, os2 = font["head"], font["hhea"], font["OS/2"]
    head.xMin, head.yMin = floor(xmin), floor(ymin)
    head.xMax, head.yMax = ceil(xmax), ceil(ymax)
    top.FontBBox = [head.xMin, head.yMin, head.xMax, head.yMax]
    hhea.ascent, hhea.descent = ceil(asc), floor(desc)
    os2.sTypoAscender, os2.sTypoDescender = hhea.ascent, hhea.descent
    os2.usWinAscent, os2.usWinDescent = hhea.ascent, -hhea.descent
    main = styles["t"]
    os2.sxHeight = round(main.face.x_height * 1000 * main.scale)
    os2.sCapHeight = round(main.face.cap_height * 1000 * main.scale)
    os2.xAvgCharWidth = round(sum(metrics[f"t_{cp:04X}"][0] for cp in ASCII) / len(ASCII))
    _position(font, styles, slots)


def _metadata(font, family, styles, license_text, ofl):
    cff = font["CFF "].cff
    ps = family.replace(" ", "") + "-Regular"
    cff.fontNames[0] = ps
    top = cff.topDictIndex[0]
    top.FullName, top.FamilyName = family, family
    credit = "\n".join(dict.fromkeys([MATH_COPYRIGHT, *(s.face.copyright for s in styles.values())]))
    text = "Text faces: " + ", ".join(dict.fromkeys(s.face.label for s in styles.values()))
    names = {0: credit, 1: family, 3: f"{family} 2.0", 4: family, 6: ps,
             10: CREDITS + "\n" + text, 13: license_text,
             14: "https://openfontlicense.org/" if ofl else URL + "/blob/main/docs/licenses.md"}
    table = font["name"]
    for index, value in names.items():
        table.removeNames(nameID=index)
        table.setName(value, index, 3, 1, 0x409)
    return f"{family}\n{credit}\n{text}\n{CREDITS}\n\n{license_text}\n"


def build(styles, family, output, license_text, ofl, *, template=TEMPLATE, fast=False):
    """Retain the engine's original glyph order and raw GSUB/GDEF tables."""
    if len(license_text.encode("utf-16-be")) > 49000:
        raise ValueError("Combined notices exceed the OpenType name table limit")
    with TTFont(template, recalcBBoxes=False) as font:
        if font["name"].getDebugName(1) != "TypFont Classic" or font["head"].fontRevision != 2.0:
            raise ValueError("Expected the TypFont Classic 2.0 engine")
        _fit(font, styles)
        notice = _metadata(font, family, styles, license_text, ofl)
        notice += "\nStyle scales\n" + "\n".join(
            f"{role} {style.face.label} × {style.scale:.4g}" for role, style in styles.items()) + "\n"
        out = Path(output)
        out.parent.mkdir(parents=True, exist_ok=True)
        otf = BytesIO()
        font.save(otf)
        # Compress the exact bytes the desktop user receives.
        otf.seek(0)
        with TTFont(otf, recalcBBoxes=False, recalcTimestamp=False) as web:
            web.flavor = "woff2"
            woff = BytesIO()
            if fast:
                # The local worker trades a larger download for shorter build
                # time. Always restore the original Brotli function afterwards.
                from fontTools.ttLib.woff2 import brotli
                compress = brotli.compress
                try:
                    brotli.compress = partial(compress, quality=5)
                    web.save(woff)
                finally:
                    brotli.compress = compress
            else:
                web.save(woff)
        out.with_suffix(".otf").write_bytes(otf.getvalue())
        out.with_suffix(".woff2").write_bytes(woff.getvalue())
        return notice


def _styles(faces, size, code_size, headings):
    regular = faces["regular"]
    bold = Style(faces["bold"], size) if "bold" in faces else Style(regular, size, weight=round(size * 30))
    italic = Style(faces["italic"], size) if "italic" in faces else Style(regular, size, slant=.2)
    return {"t": Style(regular, size), "tbf": bold, "tit": italic,
            "tt": Style(faces["code"], code_size),
            **{f"h{i}": Style(faces.get("heading", bold.face), size * ratio,
                              weight=0 if "heading" in faces else round(bold.weight * ratio))
               for i, ratio in enumerate(headings)}}


def preset(key):
    label, stem, suffix, size, filename = PRESETS[key]
    root = SOURCES / key
    faces = {r.lower(): Face(root / f"{stem}-{r}.{suffix}") for r in ("Regular", "Bold", "Italic")}
    terms = (root / "OFL.txt").read_text(encoding="utf-8")
    if key == "jetbrains":
        faces["code"] = faces["regular"]
        code_size = size
    else:
        faces["code"] = Face(DEJAVU)
        code_size = .8
        terms += "\n" + (DEJAVU.parent / "LICENSE.txt").read_text(encoding="utf-8")
    styles = _styles(faces, size, code_size, (1.4, 1.2, 1))
    build(styles, "TypFont " + label, Path("dist") / filename, terms, True)
    print("Built", filename, flush=True)


def _scale(value, default, label):
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not .5 <= value <= 2:
        raise ValueError(f"{label} must be between 0.5 and 2")
    return value


def custom(files, licenses, folder, *, confirm_rights=False, family="TypFont Custom",
           text_scale=None, code_scale=None, headings=None, template=TEMPLATE, fast=False):
    """Shared permission, typography and output handling for local builds."""
    if confirm_rights is not True:
        raise ValueError("Confirm permission to modify, subset, embed and combine every input")
    if not licenses or not all(license_path.is_file() for license_path in licenses):
        raise ValueError("Supply the license text covering every input")
    if "regular" not in files or set(files) - set(ROLES):
        raise ValueError("Select a regular face and only supported text roles")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{0,47}", family) or not family.strip() == family:
        raise ValueError("Use a new family name of 1–48 ASCII letters, numbers, spaces or hyphens")
    texts = []
    for path in licenses:
        if path.stat().st_size > 48000:
            raise ValueError("License text too large. Supply a UTF-8 notice up to 48 KB")
        text = path.read_text(encoding="utf-8-sig").strip()
        if not text or "\0" in text or any(ord(c) < 32 and c not in "\r\n\t" for c in text):
            raise ValueError("Supply a non-empty UTF-8 license text")
        texts.append(text)
    faces = {role: Face(path) for role, path in files.items()}
    if "code" not in faces:
        faces["code"] = Face(DEJAVU)
        texts.append((DEJAVU.parent / "LICENSE.txt").read_text(encoding="utf-8"))
    terms = "\n\n".join(dict.fromkeys(texts))
    # Only the user can establish actual rights. Enforce explicit reservations
    # and common embedded flags as a second safeguard.
    protected = ["Bitstream", "Vera", "Tavmjong Bah", "Arev", "TypFont Classic",
                 "TypFont Libertinus", "TypFont Inter", "TypFont JetBrains Mono"]
    reservations = [terms, *(f.copyright + "\n" + f.terms for f in faces.values())]
    for line in "\n".join(reservations).splitlines():
        if re.search(r"\breserved font names?\b", line, re.I):
            protected.extend(re.findall(r'["“]([^"”]+)["”]', line))
    identifiers = [face.font["name"].getDebugName(1) or face.label for face in faces.values()]
    normalize = lambda s: re.sub("[^a-z0-9]", "", s.lower())
    if any(normalize(name) in normalize(family) for name in protected if normalize(name)) or \
            any(normalize(family) == normalize(name) for name in identifiers):
        raise ValueError("Choose a distinct family name without reserved or original names")
    if normalize(family) == "typfont":
        raise ValueError("Choose a name distinct from the original TypFont family")
    if len(normalize(family)) < 2:
        raise ValueError("Choose a longer family name")
    ofl = "open font license" in (terms + "".join(f.terms for f in faces.values())).lower()
    if ofl and "permission & conditions" not in terms.lower() and "permission and conditions" not in terms.lower():
        full = (SOURCES / "libertinus/OFL.txt").read_text(encoding="utf-8")
        terms += "\n\n" + full[full.index("This Font Software"):]
    size = _scale(text_scale, faces["regular"].scale(), "Text scale")
    code = _scale(code_scale, min(1.5, max(.55, faces["regular"].x_height * size /
                                          faces["code"].x_height)), "Code scale")
    if headings is None:
        headings = [1.4, 1.2, 1.]
    if not isinstance(headings, (list, tuple)) or len(headings) != 3:
        raise ValueError("Supply three heading scales")
    levels = [_scale(x, 1, "Heading scale") for x in headings]
    styles = _styles(faces, size, code, levels)
    folder = Path(folder)
    for name in ("typfont-custom.otf", "typfont-custom.woff2", "NOTICE.txt"):
        if (folder / name).exists():
            raise ValueError(f"{name} already exists. Choose an empty output directory")
    notice = build(styles, family, folder / "typfont-custom", terms, ofl, template=template, fast=fast)
    for name in ("GUST-FONT-LICENSE.txt", "LPPL-1.3c.txt"):
        notice += "\n" + (SOURCES / name).read_text(encoding="utf-8")
    (folder / "NOTICE.txt").write_text(notice, encoding="utf-8")
    return notice


def browser_build(config):
    """The worker accepts a fixed set of roles, never user-controlled paths."""
    if set(config) - {"family", "confirm_rights", "text_scale", "code_scale", "headings"}:
        raise ValueError("Unknown generator option")
    files = {role: Path("input") / role for role in ROLES if (Path("input") / role).is_file()}
    custom(files, [Path("input/license")], "output", fast=True, **config)
