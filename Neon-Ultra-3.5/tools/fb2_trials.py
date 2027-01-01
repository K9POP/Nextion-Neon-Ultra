#!/usr/bin/env python3
"""The style of fb2: lettering in steel and texts in neon.  They began as two trials for the home page;
fb2_plate.py puts both on all pages now.

Usage:  python3 fb2_trials.py      close-ups of both: trial-logo and trial-neon (.gif, .png) in ../previews/

Both move like the lights, one step per tick of fxtimer.  A moving part is a `Frames`, which goes into
pl.lanes next to the Lanes: the atlas, the checks and the event code of apply_fb2.py take it as it is.

1. steel(), instead of Plate.chrome(): a wordmark in steel, and a reflection that runs over it.
   steel_logo(), instead of F.logo(): the logo that way.  On a page with both they shine together: one light
   falls on the logo and on the title at the same moment.
2. neon_call(): the owner's call as a neon tube, "ON THE AIR" below it.  neon_text(): the same for the
   frequencies of RX and TX, the last caller and the callsigns of all pages, each in its own colour.
   A text component has one colour and a flat box, but the pixels of a .zi font have eight levels
   between the two.  So the glow is in the font: 7 is the red tube, 1 the end of its halo.  t4 stays
   the text the host writes, and any call glows in its own shape.  There is one font per strength of
   the glow, with the same tubes and the same widths; the breathing changes the font of a field.  The hot middle
   of the tube has another colour, so it is another font, again with the same widths: xstr writes
   t4.txt in it over t4, without a background.  Without that the call is still lit, only plainer.
   "ON THE AIR" never changes, so it is on the plate, and pieces of the atlas breathe.  The
   credit on Info is made the same way, in pink, and so are the words on the buttons of the home page, each
   in the colour of its button: neon_sign().
   The levels of a font have no colour, so RX and TX share theirs.  All neon breathes in step: the
   panel looks up the strength of the glow once per tick (glow_code()) and gives it to every field.
   But for STEADY: the owner's call and both frequencies on the home page are lit and stand still.  A new font draws
   the whole field again, and on a real panel texts as large as these flash when that happens several times a second.

On the home page home_bar() calls steel_logo() and neon_call(), page_mmdvm() calls neon_text(); on the
others see STEEL and call_sign() in fb2_plate.py.  The fonts go into the font list of the project
("fonts" in the layout), and neon_code() to the end of fxtimer of each page with neon, after the running
texts.  It works on the field or, when a text is too long, on the one that runs in its place, mqlc1 for lc1.
All pages take the breath from fxs0, which is global, so they are in step with each other as well.
None of this has been on a panel yet.
"""
import math
import os
from functools import lru_cache
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fb1", "tools"))

import fb2_fonts                                                            # noqa: E402
import fb2_fx                                                               # noqa: E402
import fb2_scroll                                                           # noqa: E402
import fb2_temp                                                             # noqa: E402
import fb_plate as F                                                        # noqa: E402
import panel_font                                                           # noqa: E402
from fb_plate import DH, DW, K, P, S, SX, SY, C, Plate, mix, rgb            # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont        # noqa: E402

ROUND = fb2_fx.LAP // 4         # ticks of both animations, 4.4 s; it divides the lap of the lights


# ------------------------------------------------------------ a moving part ----
class Frames:
    """A box of the page that looks different at every tick, for pl.lanes.  look(tick, rest): the
    box at a tick, made from the box at rest.  A step paints only what the last one or this one
    changed, so it also erases."""
    gate = None

    def __init__(self, name, box, color, look, lap=ROUND):
        assert fb2_fx.LAP % lap == 0, f"{name}: {lap} ticks do not divide {fb2_fx.LAP}"
        self.name, self.box, self.color, self.look, self.lap = name, box, color, look, lap

    def prepare(self, plate, atlas):
        x, y, w, h = self.box
        rest = plate.crop((x, y, x + w, y + h))
        looks = [self.look(n, rest) for n in range(self.lap)]
        changed = [ImageChops.difference(im, rest).getbbox() for im in looks]
        self.steps, self.plain = [], [(x, y, w, h, atlas.add(rest), 0, 0)]
        for n, im in enumerate(looks):
            boxes = [b for b in (changed[n - 1], changed[n]) if b]
            # nothing to do: a small piece all the same, the event code has no empty steps
            left, top, right, low = (*(min(b[i] for b in boxes) for i in (0, 1)),
                                     *(max(b[i] for b in boxes) for i in (2, 3))) if boxes else (0, 0, 8, 8)
            piece = atlas.add(im.crop((left, top, right, low)))
            self.steps.append([(x + left, y + top, right - left, low - top, piece, 0, 0)])

    finish = fb2_fx.Lane.finish
    step = fb2_fx.Lane.step
    runs = fb2_fx.Lane.runs

    def shades(self):
        """Colours the palette of the GIFs must have."""
        return [rgb(mix(P["bar"], self.color, i / 7)) for i in range(8)]

    def straights(self):
        """Lanes have plain sides that are checked.  There are none here."""
        return ()


# ------------------------------------------------------------- 1. the logo ----
# Down the capitals, 0 = top: sky, horizon, ground, as polished steel mirrors them.
STEEL = [(0, "#F8FCFF"), (0.26, "#C4D0DC"), (0.46, "#708090"), (0.52, "#1C2834"), (0.62, "#50606F"),
         (0.82, "#C8D4E0"), (1, "#F8FCFF")]
RIM = [(0, "#B0C0D0"), (0.5, "#485868"), (1, "#202C38")]
LOGO_PX = 31                    # size of the logo, for which the bevel and the reflection are made
SWEEP = ROUND - 4               # ticks the reflection needs, then it is away for the rest.  It begins with the round on all steel
#                                 of a page and is over it in the same time, however long that is: logo and title shine together
SLANT, CORE, SHEEN = 0.45, 6.5, 17      # of the reflection: lean, half width of its middle and of its
#                                         soft light, in design units


def ramp(stops, at):
    at = min(1, max(0, at))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if at <= p1:
            return rgb(mix(c0, c1, (at - p0) / (p1 - p0)))


def steel(pl, x, y, txt, px, italic=0.2, track=0.0, rim=1.4, max_w=None, box=None):
    """Plate.chrome() in steel: the same letters in the same place, other colours, and a reflection that
    runs over them.  All reflections of a page start together.  box: where it runs, in device pixels; if
    None, that is as far as the letters go."""
    def letters(stroke):
        page = Plate("letters")
        page.d.rectangle((0, 0, *page.im.size), fill=0)
        page.letter(x, y, txt, px * K, "#FFFFFF", "m", True, italic, track * K, max_w and max_w * SX,
                    stroke * K)
        return page.im.convert("L")

    def column(stops):
        high = px * K * F.CAP * S
        im = Image.new("RGB", (1, pl.im.height))
        im.putdata([ramp(stops, (j + 0.5 - (y * SY * S - high / 2)) / high) for j in range(im.height)])
        return im.resize(pl.im.size)

    everywhere, face, edging = (0, 0, *pl.im.size), letters(0), letters(rim)
    pl.im.paste(rgb("#000818"), everywhere, letters(3))
    pl.im.paste(column(RIM), everywhere, edging)
    pl.im.paste(column(STEEL), everywhere, face)
    edge = max(1, round(0.8 * K * S * px / LOGO_PX))    # the light comes from the top left
    for shift, colour, strength in ((-edge, "#182430", 0.6), (edge, "#FFFFFF", 0.95)):
        part = ImageChops.subtract(face, ImageChops.offset(face, shift, shift))
        pl.im.paste(rgb(colour), everywhere, part.point(lambda v, k=strength: int(v * k)))
    pl.words.append(txt)

    # what mirrors the light: the letters, less so their rim
    shiny = ImageChops.lighter(face, edging.point(lambda v: v * 6 // 10)).resize((DW, DH), Image.BOX)
    if not box:
        left, top, right, low = shiny.getbbox()
        box = left, top, right - left, low - top
    left, top, wide, high = box
    shiny = shiny.crop((left, top, left + wide, top + high)).load()
    unit = K * max(1, px / LOGO_PX)         # on large letters the reflection is as much wider

    def look(tick, rest):
        im = rest.copy()
        if tick >= SWEEP:
            return im
        dots, reach = im.load(), 1.6 * SHEEN * unit
        at = -reach + (wide + 2 * reach) * (tick + 0.5) / SWEEP
        for j in range(high):
            for i in range(wide):
                if shiny[i, j]:
                    far = (i - at + SLANT * (j - high / 2)) / unit
                    light = math.exp(-(far / CORE) ** 2) + 0.3 * math.exp(-(far / SHEEN) ** 2)
                    light = min(0.92, light) * shiny[i, j] / 255
                    if light > 0.02:
                        dots[i, j] = tuple(round(p + (255 - p) * light) for p in dots[i, j])
        return im

    pl.lanes.append(Frames(txt, box, "#F8FCFF", look))


def steel_logo(pl, x=72, y=21.5, tight=False):
    """F.logo() in steel.  tight: the reflection runs on the letters only and leaves the room round them to the halo of
    the box.  Else it has a little more room, as much on every screen: where the letters are narrower than the screen is
    wide, it would run through the dark first and come to the logo later than to the title."""
    slim = K / SX
    steel(pl, x, y, "MMDVM", LOGO_PX, italic=0.22, track=-0.5, rim=1.6, max_w=132,
          box=None if tight else F.rect(x - 70 * slim, y - 16.5, 138 * slim, 30))
    pl.hline(x - 66, y + 11.5, 132, "#90A4B8")
    pl.text(x, y + 16.5, "MULTI MODE DIGITAL VOICE MODEM", 6.6, P["white"], "m", track=0.2,
            max_w=134, opt=True)


# ------------------------------------------------------------- 2. the neon ----
NEON, HOT = "#F81820", "#F8A898"        # the tube, its halo is this faded into the top box; its middle
PINK, PINK_HOT = "#F838A8", "#F8C0E8"   # the same for the credit on Info
GLOWS = (0.70, 0.85, 1.00, 1.15)        # strengths of the halo, one font each
# Which of them at each tick: a slow breath, with a small flutter near its end.
PULSE = (0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 2, 3, 2, 2, 1, 2, 1, 1, 0, 0, 0)
CALL_BOX = 144, 3, 170, 28      # the owner's call, above "ON THE AIR"
# Fields of the home page in neon that stands still -> the field of the driver with their text.  That one is hidden, like the
# clock t2 and the temperature t20, and the panel takes a text over only when it is another one: some drivers write the same
# frequency again every few seconds, and a field that is written is drawn anew.
STEADY = {"own": "t4", "rxf": "t30", "txf": "t32"}
STEADY_GLOW = 2                 # the strength they have, of GLOWS; as neon_sign() with `still`
CALL_CAP, AIR_CAP = 19, 7       # height of the capitals
TRACK = 3 if K > 0.7 else 2.5   # room for the halo between two letters of the call; 320 pixels are a bit narrow for it
FINE = 8                        # supersampling of the tubes
# The letters of a panel font are close together, and a glyph cannot shine beyond its cell.  So the
# halo fades in the outer columns, or the text would end in a straight edge of light.
RIMS = 0.35, 0.75
# The strokes of a small panel font are one pixel wide.  They never get as bright as wide ones when they are blurred,
# so less light is enough for their hot middle; then about as much of them is hot as of the large ones.
THIN = {"middle": 165}
WEIGHT = {"call": 600, "sign": 500, "button": 600}
# Variables of the page: tick of the breath; strength of the glow at this tick, 0 to 3; the font a
# field should have now.  LAST + tag, one per field: the text that got its hot middle last, of the
# field or its running text.
STEP, GLOW, FONT = "neonstep", "neonglow", "neonfont"
LAST = "neonlast"
assert len(PULSE) == ROUND


def neon_face(cap, weight):
    face = ImageFont.truetype(F.JOST_TTF, round(cap * K * FINE / F.CAP))
    face.set_variation_by_axes([weight])
    return face


def lettering(txt, face, size, pen, base, track=0):
    """Text in a cell of `size` pixels, FINE times as large.  pen, base: left end and base line."""
    big = Image.new("L", (size[0] * FINE, size[1] * FINE), 0)
    d = ImageDraw.Draw(big)
    for ch in txt:
        d.text((pen * FINE, base * FINE), ch, font=face, fill=255, anchor="ls")
        pen += face.getlength(ch) / FINE + track
    return big


def halo(shape, unit):
    """The halo of tube() round any shape, a mask, for what is not lettering.  unit: how many of its pixels make one of
    the design."""
    near, far = (shape.filter(ImageFilter.GaussianBlur(blur * unit)) for blur in (1.7, 2.6))
    return ImageChops.add(near.point(lambda v: v // 2), far).point(lambda v: min(v, round(0.55 * 255)))


def tube(big, cap, rims=(), middle=205):
    """Lettering FINE times as large -> neon, the light of every pixel from 0 to 1, row by row: a list
    with one entry per strength of the glow, and the hot middle.  cap: height of its capitals in
    pixels, the halo grows with it.  rims: how much of the halo is left in the outermost columns.
    middle: how much of the soft light a place needs to be hot, of 255.
    The tubes are the same at every strength."""
    size, unit = (big.width // FINE, big.height // FINE), cap / 19 * FINE
    cover = big.resize(size, Image.BOX).tobytes()
    soft = big.filter(ImageFilter.GaussianBlur(0.8 * unit))
    hot = soft.point(lambda v: 255 if v > middle else 0).resize(size, Image.BOX).tobytes()
    hot = [v / 255 if c >= 180 else 0 for v, c in zip(hot, cover)]      # only where the tube is
    near = big.filter(ImageFilter.GaussianBlur(1.7 * unit)).resize(size, Image.BOX).tobytes()
    far = big.filter(ImageFilter.GaussianBlur(2.6 * unit)).resize(size, Image.BOX).tobytes()
    fade = [1.0] * size[0]
    for i, left in enumerate(rims):
        fade[i], fade[-1 - i] = left, left
    out = []
    for glow in GLOWS:
        light = []
        for i, (c, n, f) in enumerate(zip(cover, near, far)):
            halo = glow * min(0.55, (0.5 * n + 1.0 * f) / 255) * fade[i % size[0]]
            light.append(min(1, c / 255 + halo * (1 - c / 255)))    # no halo on the tube itself
        out.append(light)
    return out, hot


def call_letters(high):
    """The letters of the owner's call, drawn with the outlines of Jost: code, advance and picture
    FINE times as large.  And the height of the capitals."""
    face, cap = neon_face(CALL_CAP, WEIGHT["call"]), CALL_CAP * K
    letters = []
    for code in fb2_fonts.CHARSET:
        wide = face.getlength(chr(code)) / FINE
        advance = max(1, round(wide + TRACK * K))
        letters.append((code, advance, lettering(chr(code), face, (advance, high), (advance - wide) / 2,
                                                 (high + cap) / 2)))
    return letters, cap


def panel_letters(font, high, track, only=""):
    """The same with the letters of a panel font, as it has them: the text looks as it did without
    the neon and is as wide, but for `track` pixels more per letter.  The capitals move to the middle
    of the cell, so that the halo has room above and below.  only: as for neon_fonts()."""
    rows = [y for _, y, _ in font.glyph(ord("E"))[1]]
    cap = max(rows) - min(rows) + 1
    down, right, letters = (high - cap) // 2 - min(rows), track // 2, []
    for code in sorted({ord(" "), *map(ord, only)}) if only else fb2_fonts.CHARSET:
        advance, dots = font.glyph(code)
        cell = Image.new("L", (advance + track, high), 0)
        for x, y, level in dots:
            if 0 <= x + right < cell.width and 0 <= y + down < high:
                cell.putpixel((x + right, y + down), round(level * 255 / 7))
        letters.append((code, cell.width, cell.resize((cell.width * FINE, high * FINE), Image.NEAREST)))
    return letters, cap


@lru_cache(maxsize=None)
def neon_fonts(family, source, high, track=0, only=""):
    """Write the fonts of a text, one per strength of the glow and one for the hot middle, and tell the
    kit about them.  source: the panel font the letters come from, None for those of call_letters().
    Returns the names of the first ones, and of the hot one.  They have the letters of fb2_fonts.CHARSET, or
    those in `only` and the blank."""
    model = F.pfont(source or "font-03")
    letters, cap = panel_letters(model, high, track, only) if source else call_letters(high)
    glyphs = []
    for code, advance, big in letters:
        shades, hot = tube(big, cap, RIMS if source else (), **THIN if source and cap < 12 else {})
        glyphs.append((code, advance, [[round(7 * v) for v in light] for light in (*shades, hot)]))
    for code, _, (*shades, hot) in glyphs[1:]:      # every letter is lit at every strength, no dot of it fades
        core = [i for i, v in enumerate(shades[0]) if v >= 5]
        # small panel fonts have an apostrophe that is fainter than that
        assert (core or source) and all(levels[i] >= shades[0][i] for levels in shades for i in core), chr(code)
        assert all(shades[0][i] >= 5 for i, v in enumerate(hot) if v), f"{chr(code)}: hot beside its tube"
    names, hot_name = [f"{family}-{n}" for n in range(len(GLOWS))], family + "-hot"
    for n, name in enumerate((*names, hot_name)):
        path = os.path.join(F.OUT, name + ".zi")
        with open(path, "wb") as fh:
            fh.write(fb2_fonts.zi_file(model, name, high, [
                (code, advance, 0, 0, fb2_fonts.stream_of(shades[n], advance, high, model.rotation))
                for code, advance, shades in glyphs]))
        font = F._zi[name] = panel_font.ZiFont(path)
        for code, advance, shades in glyphs:        # read it back
            want = {(i % advance, i // advance, v) for i, v in enumerate(shades[n]) if v}
            assert font.glyph(code)[0] == advance and set(font.glyph(code)[1]) == want, chr(code)
    return names, hot_name


class Neon:
    """A text field in neon.  color, hot: the tube, and its middle.  family: name of its fonts; None:
    named after what they are made of, so that fields with the same letters share them, on all pages.
    mint: whether they come from the panel font the field has; else they are those of the owner's call.
    track: pixels between two letters of such a font, for the halo; fewer if a text would not fit then.
    spread: as many as spread the letters over the whole box.  A field in STEADY has one font only.
    only: every character that can ever stand there, for a text no host sends but the panel makes itself: then its fonts have
    no others, which saves most of their flash.  Fields with the same letters share them here too, so name all of a kind."""

    def __init__(self, pl, field, family, color, hot, mint=True, track=0, spread=False, only=""):
        self.pl, self.field, self.family, self.color, self.hot = pl, field, family, color, hot
        self.steady = field in STEADY
        self.mint, self.track, self.spread, self.only = mint, track, spread, only
        assert F.is565(color) and F.is565(hot), field

    def light(self):
        """Give the field its neon fonts.  After fb_plate.fit(), which has found the panel font."""
        c = self.pl.comps[self.field]
        source = c["font"] if self.mint else None
        for txt in F.must_show(self.pl, self.field) if source else ():
            spare = (c["w"] - F.pfont(source).width(txt)) // len(txt)
            self.track = max(0, spare if self.spread else min(self.track, spare))
        kind = "call" if not self.only else "digits" if self.only.isdigit() else "signs"
        family = self.family or f"neon-{kind}-{source.removeprefix('font-')}-{c['h']}-{self.track}"
        self.fonts, self.hot_font = neon_fonts(family, source, c["h"], self.track, self.only)
        if self.steady:
            self.fonts = [self.fonts[STEADY_GLOW]]
        c.update(font=self.fonts[0], pco=self.color)
        for txt in F.must_show(self.pl, self.field):
            if not F.fits(c, self.fonts[0], txt):
                self.pl.probs.append(f"{self.pl.name}.{self.field}: '{txt}' in neon needs "
                                     f"{F.pfont(self.fonts[0]).width(txt)} px, box {c['w']}")

    def paint(self, im, tick, txt, window=None):
        """The field at a tick, as neon_code() paints it.  window: what a text too long for its box
        shows of itself now."""
        if txt:
            c = self.pl.comps[self.field]
            if window is not None:
                c, txt = {**c, "xcen": 0}, window
            panel_font.draw(im, F.pfont(self.fonts[0 if self.steady else PULSE[tick % ROUND]]), c, txt)
            draw_core(im, F.pfont(self.hot_font), c, txt, self.hot)

    def shades(self):
        """Colours the palette of the GIFs must have: the halo and the tube, then its hot middle."""
        ground = self.pl.comps[self.field]["bco"]
        return [rgb(mix(ground, self.color, v / 7)) for v in range(1, 8)] + [
            rgb(mix(self.color, self.hot, v / 7)) for v in (2, 4, 6, 7)]

    def layout(self):
        c = self.pl.comps[self.field]
        return {"field": self.field, "steady": self.steady, "box": [c[k] for k in "xywh"], "centred": c["xcen"],
                "fonts": self.fonts, "hot": self.hot_font, "color": self.color, "hot_color": self.hot}


def neon_text(pl, field, hot, family=None, track=0, spread=False, only=""):
    """Put a field of the page in neon.  It keeps its place, its letters and its colour."""
    pl.neon.append(Neon(pl, field, family, pl.comps[field]["pco"], hot, track=track, spread=spread, only=only))


def neon_call(pl):
    """Put the neon on the home page: the owner's call in the neon font, "ON THE AIR" on the plate below it."""
    pl.neon.append(Neon(pl, "own", "neon", NEON, HOT, mint=False))
    neon_sign(pl, "on the air", "ON THE AIR", (144, 31, 170, 10), AIR_CAP, NEON, HOT, track=2)


def neon_sign(pl, name, txt, box, cap, color, hot_color, track=0.0, pen=None, weight="sign", pitch=0.0,
              italic=0.0, ring=None, icon=None, still=False):
    """Neon lettering that never changes: on the plate, and in pieces of the atlas that breathe in step
    with the fields.  box: in design units; the light falls on what is drawn there already.  cap: height
    of the capitals.  pen: where the text begins in the box; below 0: how far before its right end it
    ends; None: in its middle.  A line break in txt begins a new line, `pitch` below the last one.
    italic: how far the letters lean, as in Plate.text().
    ring: the Lane round it, if it is in a box with a light: then the box is all the room in there, and
    the lane paints the lettering together with its own halo.  icon: draws more tubes, given the ImageDraw,
    and what turns design units, counted from the middle of the box, into its pixels.  still: it does not
    breathe, and costs the panel nothing."""
    box = ring.middle() if ring else F.rect(*box)
    left, top, wide, high = box
    face, track, lines = neon_face(cap, WEIGHT[weight]), track * K, txt.split("\n")
    big = Image.new("L", (wide * FINE, high * FINE), 0)
    for i, line in enumerate(lines):
        length = sum(face.getlength(ch) / FINE + track for ch in line) - track
        start = (wide - length) / 2 if pen is None else pen * K if pen >= 0 else wide - length + pen * K
        if start < 0 or start + length > wide:
            pl.probs.append(f"{pl.name}: '{line}' in neon needs {length:.0f} px, box {wide}")
        base = (high + cap * K) / 2 - 0.5 + (i - (len(lines) - 1) / 2) * pitch * K
        letters = lettering(line, face, (wide, high), start, base, track)
        if italic:                              # they lean about the middle of the capitals, so the text stays in its place
            letters = letters.transform(letters.size, Image.Transform.AFFINE,
                                        (1, italic, -italic * (base - cap * K / 2) * FINE, 0, 1, 0), Image.Resampling.BILINEAR)
        big = ImageChops.lighter(big, letters)
    if icon:
        icon(ImageDraw.Draw(big), lambda x, y: ((wide / 2 + x * K) * FINE, (high / 2 + y * K) * FINE))
    shades, hot = tube(big, cap * K)
    area = left * S, top * S, (left + wide) * S, (top + high) * S
    ground = list(pl.im.crop(area).resize((wide, high), Image.BOX).getdata())
    looks = []
    for light in shades:
        im = Image.new("RGB", (wide, high))
        im.putdata([rgb(mix(mix("#%02X%02X%02X" % g, color, v), hot_color, 0.75 * h))
                    for g, v, h in zip(ground, light, hot)])
        looks.append(im)
    pl.im.paste(looks[2 if still else 0].resize((wide * S, high * S), Image.NEAREST), area[:2])
    pl.words += lines
    if still:
        return
    sign = Frames(name, box, color, lambda tick, rest: looks[PULSE[tick]])
    (ring.signs if ring else pl.lanes).append(sign)


def glow_code():
    """Event code: the tick of the breath and the strength of the glow, for all neon of the page.  It
    is worked out anew at every tick, not changed step by step: so a field that comes back, from Info or
    from its running text, is in step with the others at once."""
    step, glow = STEP + ".val", GLOW + ".val"
    code = [f"{step}=fxs0%{ROUND}", f"{glow}={PULSE[0]}"]
    for n in range(1, ROUND):
        if PULSE[n] != PULSE[n - 1]:                # the last one that is true counts
            code += fb2_scroll.block(f"{step}>={n}", f"{glow}={PULSE[n]}")
    return code


def pulse_code(name, first, core):
    """Event code: the glow of a text component.  first: number of its weakest font in the project,
    the others follow it.  Only a change is written, because it draws the text again; so it is
    followed by core, the code of the hot middle."""
    font = FONT + ".val"
    return [f"{font}={GLOW}.val+{first}",
            *fb2_scroll.block(f"{name}.font!={font}", f"{name}.font={font}", *core)]


def steady_code():
    """Event code: take over the texts of STEADY, for the beginning of fxtimer.  The rooms are equal, or a text that was cut
    would be another one for ever."""
    return [line for field, source in STEADY.items()
            for line in fb2_scroll.block(f"{source}.txt!={field}.txt", f"{field}.txt={source}.txt")]


def core_code(name, neon, font, centred=1):
    """Event code: the hot middle over a text component.  Only for when that has just painted itself,
    because of a new text or font: the panel mixes the soft edges with what is on the screen, so a
    second time over the same text makes them brighter.  neon: the field, from the layout.  font: number
    of its hot font in the project.
    The background colour is that of the tube, for a panel that mixes them with that instead."""
    x, y, w, h = neon["box"]
    hot, tube_colour = (fb2_temp.panel_colour(neon[k]) for k in ("hot_color", "color"))
    return [f"xstr {x},{y},{w},{h},{font},{hot},{tube_colour},{centred},1,3,{name}.txt"]


def last_var(field):
    return LAST + fb2_scroll.tag(field)


def neon_code(neons, numbers, running):
    """Event code: glow and hot middle of the fields of a page, for the end of fxtimer.  neons: from the
    layout.  numbers: font name -> its number in the project.  running: fields that have a running
    text for what is too long, see fb2_scroll.py.
    A new text gets its hot middle first: if the glow changes at the same tick, the field paints
    itself again, and the middle is still drawn only once on it.  The scroller looks at a new text only
    every other tick.  Until then the field itself is on top, so the old running text must not be
    touched: a new font would draw it over the new text.
    A field that is steady gets its hot middle with every new text, and else nothing."""
    code = glow_code()
    for neon in neons:
        field, last = neon["field"], last_var(neon["field"]) + ".txt"
        fonts, centred = [numbers[name] for name in neon["fonts"]], neon["centred"]
        assert len(fonts) == (1 if neon["steady"] else len(GLOWS)), f"{field}: {len(fonts)} fonts"
        assert fonts == list(range(fonts[0], fonts[0] + len(fonts))), f"{field}: fonts not in a row"

        def both(name, xcen):
            core = core_code(name, neon, numbers[neon["hot"]], xcen)
            return (fb2_scroll.block(f"{name}.txt!={last}", f"{last}={name}.txt", *core)
                    + ([] if neon["steady"] else pulse_code(name, fonts[0], core)))
        if field not in running:
            code += both(field, centred)
            continue
        n = fb2_scroll.tag(field)
        end = f"{fb2_scroll.MARK}e{n}.val"          # 0: the text stands still
        known = f"{fb2_scroll.MARK}t{n}.txt"        # the text `end` belongs to
        code += fb2_scroll.block(f"{end}==0||{known}!={field}.txt", *both(field, centred))
        code += fb2_scroll.block(f"{end}>0&&{known}=={field}.txt", *both(fb2_scroll.MARK + n, 0))
    return code


def variables(neons, comps):
    """The components neon_code() needs.  comps: those of the page, with the running texts."""
    room = {c["name"]: c["txt_maxl"] for c in comps if "txt_maxl" in c}
    return [{"name": n, "type": "variable", "sta": 0, "val": 0} for n in (STEP, GLOW, FONT)] + [
        {"name": last_var(neon["field"]), "type": "variable", "sta": 1, "txt": "", "txt_maxl": max(
            room[neon["field"]], room.get(fb2_scroll.MARK + fb2_scroll.tag(neon["field"]), 0))}
        for neon in neons]


def draw_core(im, font, c, txt, hot):
    """What core_code() paints, over the text that is there."""
    px, ink = im.load(), rgb(hot)
    pen = c["x"] + panel_font.start(c["xcen"], c["w"], font.width(txt))
    for code in font.codes(txt):
        advance, dots = font.glyph(code)
        for x, y, level in dots:
            if pen + x < c["x"] + c["w"]:
                at = pen + x, c["y"] + y
                px[at] = tuple((b * (7 - level) + f * level) // 7 for b, f in zip(px[at], ink))
        pen += advance


# ----------------------------------------------------------------- the GIFs ----
def as_panel(im):
    """The colours the panel has: RGB565, spread over the full range again."""
    r, g, b = im.convert("RGB").split()
    five, six = (lambda v: (v >> 3) * 255 // 31), (lambda v: (v >> 2) * 255 // 63)
    return Image.merge("RGB", (r.point(five), g.point(six), b.point(five)))


def play(pl, plate, atlas, area):
    """One round of the page, cut to an area."""
    x, y, w, h = area
    player = fb2_fx.Player(pl, F.preview(pl, plate, atlas), atlas)
    frames = []
    for n in (ROUND - 1, *range(ROUND)):            # the first frame follows the last one
        frames.append(as_panel(player.tick(n, pl.sample).crop((x, y, x + w, y + h))))
    return frames[1:]


def save(frames, name, stills, zoom=3, cols=2):
    """GIF at the speed of the panel, and a sheet of some of its ticks, enlarged."""
    w, h = frames[0].size
    column = Image.new("RGB", (w, h * len(frames)))
    for n, im in enumerate(frames):
        column.paste(im, (0, n * h))
    palette = column.quantize(255, kmeans=2)        # one for all frames, or the parts at rest flicker
    flat = [im.quantize(palette=palette, dither=0) for im in frames]
    path = os.path.join(F.PREVIEWS, name)
    flat[0].save(path + ".gif", save_all=True, append_images=flat[1:], duration=F.FX_MS, loop=0)
    wide, high = w * zoom + 8, h * zoom + 22
    sheet = Image.new("RGB", (cols * wide + 8, -(-len(stills) // cols) * high + 6), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(stills):
        left, top = 8 + i % cols * wide, 4 + i // cols * high
        d.text((left, top), label, fill="white")
        sheet.paste(im.resize((w * zoom, h * zoom), Image.NEAREST), (left, top + 14))
    sheet.save(path + ".png")
    print(f"wrote {path}.gif: {w}x{h}, {len(frames)} frames of {F.FX_MS} ms; and .png")


def report(pl, plate, atlas):
    probs = pl.probs + F.check_places(pl, plate) + fb2_fx.check_lanes(pl, plate, atlas)
    for lane in pl.lanes:
        if isinstance(lane, Frames):
            pieces = {step[0].split(",", 4)[4] + "," + ",".join(step[0].split(",")[2:4]) for step in lane.steps}
            area = sum(int(p.split(",")[2]) * int(p.split(",")[3]) for p in pieces)
            print(f"  {lane.name}: {lane.lap} steps, {len(pieces)} pieces, {2 * area / 1024:.0f} KB of picture")
    return probs


def trial_logo(pl, plate, atlas):
    frames = play(pl, plate, atlas, (0, 0, F.X(150), F.BAR_H))
    save(frames, "trial-logo", [(f"tick {n}, {n * F.FX_MS / 1000:.1f} s", frames[n])
                                for n in (3, 6, 9, 12, 15, ROUND - 1)])


def trial_neon(pl, plate, atlas):
    for neon in pl.neon:
        name = neon.field
        font, room = F.pfont(neon.fonts[0]), pl.comps[name]["w"]
        for text in (pl.sample[name], *F.many(pl.worst.get(name, ())), *F.many(pl.long.get(name, ()))):
            wide = font.width(text)
            print(f"  {name} {text}: {wide} of {room} px,", "fits" if wide <= room else "runs")
    area = 0, 0, DW, max(F.area(pl.comps[neon.field])[3] for neon in pl.neon) + F.Y(24)
    frames = play(pl, plate, atlas, area)
    stills = [(f"{word}, tick {n}", frames[n]) for word, n in (("weakest glow", 0), ("strongest glow", 8))]
    pl.sample = {**pl.sample, **{neon.field: F.many(pl.worst[neon.field])[0] for neon in pl.neon
                                 if neon.field in pl.worst}}
    stills.append(("longest texts that fit, strongest glow", play(pl, plate, atlas, area)[8]))
    save(frames, "trial-neon", stills, cols=1)


def main():
    import fb2_plate                    # not above: it imports this file
    for folder in (F.OUT, F.PREVIEWS):
        os.makedirs(folder, exist_ok=True)
    fb2_fonts.load(F)
    page = fb2_fx.staged(fb2_plate.page_mmdvm())
    problems = report(*page)
    trial_logo(*page)
    trial_neon(*page)
    for p in problems:
        print("WARN", p)
    print("trial checks:", "OK" if not problems else f"{len(problems)} warning(s)")
    return problems


if __name__ == "__main__":
    import fb2_trials                   # the module the page uses, not a second copy of it
    sys.exit(1 if fb2_trials.main() else 0)
