"""The lights of fb2: a neon tube round a box, and a light that circles in it.  Also run(), the build.

A box with a light is a "lane".  Lane() describes one; pages collect them in pl.lanes.  The border of the
box is the tube, in its own colour, with a hot, nearly white line in its middle.  The light runs round
it: a bright head and a tail all the way round that gets darker, so the head meets the end of its tail.
The tube shines on what is beside it, inside and outside the box.  That halo goes with the light, so it
is strongest at the head.  trial_txneon.py is where the look was tried out, on the TX box alone.
A lane takes TURN ticks of fxtimer for a lap, whatever its size.  It can have a lap of its own, which
must divide LAP, the ticks the panel counts, a place to start other than the top left corner, and run
counter-clockwise.  Of the top boxes only that of the home page has a light.

A lane without `gate` runs all the time.  One with a gate runs while that text field shows
something; when the field goes quiet the panel paints the border at rest once, and takes the halo away.
At rest it is a plain line, or with `rest` a tube that is lit evenly all the way round.

Still() is such a tube without a light: the tiles of the modes and the frames round them.  It is on the
plate, so it moves nothing and costs the panel nothing.  With a gate it is brighter while the field shows
something, and that is painted once, when it changes.

xpic knows no transparency, so what a tick paints is tube, halo and the plate below them in one.  See
Lane.prepare() for how that stays small, and make_room() for how far a halo may go.

Nothing here changes the kit in fb1/tools, which fb1 needs as it is.
"""
import itertools
import json
import math
import multiprocessing
import os
import shutil
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import fb2_clock
import fb2_fonts
import fb2_host
import fb2_restart
import fb2_scroll
import fb2_select
import fb2_temp
import fb_plate as F
import size_cfg
import panel_font
from fb_plate import DH, DW, K, OUT, P, PREVIEWS, S, lw, mix, rgb

LAP = len(F.lane(*F.LANES["bar"]))      # 88 ticks, 17.6 s: a lap round the top box, as it was
TURN = LAP // 2                         # ticks of a lap of a light, whatever the size of its box
LIGHT_DIM = 0.68                        # how much of the light is gone at the end of the tail
REST, FULL = 0.65, 1.0                  # how bright a tube without a light is, and one round a mode that is linked or in use
# The halo of a tube, in design units: two blurs of it, the width and the strength of each; how much of
# the full colour it has at most; and how far it goes from the border if nothing is in its way.
NEAR, FAR = (1.3, 0.75), (3.6, 1.0)
HALO_MAX = 0.8
REACH = 7
PAD = lw(14)                            # room round a picture for the blurs
MIN_RUN = lw(20)                        # pixels of a side that are worth a piece of their own
SHEET = min(1600, 1024, 622592 // DW)  # rows of the atlas that become one picture of the panel, see Atlas.
                                        # The Nextion Editor refuses a picture whose area is over 622592 px
                                        # (its resolution limit): 800 wide gives 778 rows; capped at 1024.
SEAM = 8                                # levels two pieces of a halo may differ by where they meet: one of the panel's
GIFS = os.path.expanduser("~/downloads/theme-previews/" + size_cfg.RENDER)

# What the host writes into a caller field when nobody is talking (Display-Driver, Nextion.cpp:
# clear...Int).  It never empties these fields.  On POCSAG it writes "Waiting" into t0 and empties
# the message, t1.
IDLE = ("Listening", "1 Listening", "2 Listening", "Waiting")

# Pages the base does not have, and the components the patcher makes them with, buttons and flags.  They
# come after WPSD, because the order of the pages is their number.
NEW_PAGES = {"Callers": {"b0", "f1", "f2", "f3", "f4"},
             **{page: {"b0", "b1", "b2"} for page in fb2_select.PAGE.values()}}
# Buttons of ours on pages the base does have.
NEW_BUTTONS = {fb2_restart.PAGE: {one.button for one in fb2_restart.BUTTONS}}
F.HOST.update({page: fb2_select.fields(key) for key, page in fb2_select.PAGE.items()})
F.HOST["Callers"] = {f"{name}{n}": f"{shows}, row {n}" for n in range(1, 5) for name, shows in (
    ("c", "callsign"), ("k", "country"), ("a", "age"), ("m", "mode"), ("r", "reflector or talkgroup"), ("n", "name"))}
for _page in fb2_select.SELECT:
    F.HOST[_page][fb2_select.UNLINK_ANSWER] = "answer to Unlink (helper)"
# The last caller on the home page, also for a feeder of our own: the most recent one that is not the
# owner's own call.
F.HOST["MMDVM"].update(lc1="last caller, not the owner: callsign (feeder)",
                       lc2="last caller: name (feeder)", lc3="last caller: country (feeder)",
                       **{fb2_temp.SHOWN: "CPU temperature, from t20"},
                       own="owner call, from t4", rxf="RX frequency, from t30", txf="TX frequency, from t32",
                       **{fb2_select.HOME_ANSWER: "answer to Unlink Reflector (helper)"},
                       **{field: f"whether {key} is linked (helper)" for key, field in fb2_select.LINK_FIELD.items()})
F.HOST["Info"] = {fb2_host.CREDIT: "hotspot software and its maker (from the helper, by way of the boot page)"}


# ------------------------------------------------------------------- atlas ----
class Atlas:
    """The one picture xpic cuts from.  The RSSI bars stay where the kit has them (METER_Y); the
    pieces of the lanes are packed around them.  Equal pieces are stored once.

    It is several thousand rows high.  Nobody has tried a picture like that on a real panel; 480x1600 is known to
    work, Nextion-Matrix has one.  So the patcher cuts it into sheets of SHEET rows, and no piece lies on two of them."""

    def __init__(self):
        self.ids, self.pieces = {}, []

    def add(self, im):
        key = im.size, im.tobytes()
        if key not in self.ids:
            self.ids[key] = len(self.pieces)
            self.pieces.append(im)
        return self.ids[key]

    def pack(self):
        """Lay the pieces out in shelves, the highest first, each in the first shelf with room for it.  A new shelf
        comes into the first gap with room: above the bars, below them, or on one of the sheets after that."""
        kit = F.fx_atlas()
        bars = kit.crop((0, F.METER_Y, kit.width, kit.height))
        width = max([kit.width, DW] + [im.width for im in self.pieces])
        gaps, shelves = [[0, F.METER_Y], [F.METER_Y + bars.height, SHEET]], []      # from, to; y, height, end
        self.at = {}
        for n in sorted(range(len(self.pieces)), key=lambda n: self.pieces[n].size[::-1], reverse=True):
            w, h = self.pieces[n].size
            shelf = next((s for s in shelves if s[2] + w <= width and s[1] >= h), None)
            if not shelf:
                assert h <= SHEET, f"a piece of the atlas is {h} rows high"
                gap = next((gap for gap in gaps if gap[1] - gap[0] >= h), None)
                if not gap:
                    gap = [gaps[-1][1], gaps[-1][1] + SHEET]
                    gaps.append(gap)
                shelf = [gap[0], h, 0]
                gap[0] += h
                shelves.append(shelf)
            self.at[n] = shelf[2], shelf[0]
            shelf[2] += w
        self.im = Image.new("RGB", (width, gaps[-1][0]), rgb(P["bg"]))
        self.im.paste(bars, (0, F.METER_Y))
        for n, at in self.at.items():
            self.im.paste(self.pieces[n], at)
        return self.im

    def crop(self, piece):
        """x, y, w, h, piece, x and y in it -> what xpic wants, but for the picture's number."""
        x, y, w, h, n, dx, dy = piece
        return ",".join(map(str, (x, y, w, h, self.at[n][0] + dx, self.at[n][1] + dy)))


# -------------------------------------------------------------------- neon ----
def c565(c):
    """The nearest colour the panel has exactly, not lighter in any channel."""
    r, g, b = rgb(c)
    return "#%02X%02X%02X" % (r & ~7, g & ~3, b & ~7)


def fade(far, room):
    """How much is left of a halo `far` pixels from the tube, if it has to end after `room` pixels."""
    return min(1, max(0, (room + 0.5 - far) / (0.6 * room))) if room else 0


def neon(ground, shine, cover, core, window, color, hot):
    """A picture with a neon tube on it.  ground: what is there without the tube.  The others say for every
    pixel: shine, how bright the tube is there; cover, how much of the pixel it takes; core, the same
    for its hot middle; window, how much of the halo gets through.  The light is added to the ground, so
    lettering in it stays as bright as it was."""
    level, full = ImageChops.multiply(shine, cover), Image.new("L", ground.size, 255)
    near, far = (level.filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v, k=k: min(255, round(v * k)))
                 for blur, k in (NEAR, FAR))
    halo = ImageChops.add(near, far).point(lambda v: min(v, round(255 * HALO_MAX)))
    halo = ImageChops.multiply(halo, window)
    middle = ImageChops.multiply(core, shine.point(lambda v: round(255 * (v / 255) ** 1.3)))
    bands = []
    for under, tint, white in zip(ground.split(), rgb(color), rgb(hot)):
        lit = Image.composite(full, under, halo.point(lambda v, c=tint: round(v * c / 255)))
        glass = shine.point(lambda v, c=tint: round(c * min(1, 0.25 + 0.75 * v / 255)))
        glass = Image.composite(Image.new("L", ground.size, white), glass, middle)
        bands.append(Image.composite(glass, lit, cover))
    return Image.merge("RGB", bands)


def without(box, holes, upright=False):
    """A box less some others, as boxes.  upright: rather cut from top to bottom than from side to side.
    All boxes here are left, top, right, bottom."""
    rest = [box]
    for hole in holes:
        out = []
        for x0, y0, x1, y1 in rest:
            if not F.overlap((x0, y0, x1, y1), hole):
                out.append((x0, y0, x1, y1))
                continue
            a0, b0, a1, b1 = max(x0, hole[0]), max(y0, hole[1]), min(x1, hole[2]), min(y1, hole[3])
            out += ([(x0, y0, a0, y1), (a1, y0, x1, y1), (a0, y0, a1, b0), (a0, b1, a1, y1)] if upright
                    else [(x0, y0, x1, b0), (x0, b1, x1, y1), (x0, b0, a0, b1), (a1, b0, x1, b1)])
        rest = [(x0, y0, x1, y1) for x0, y0, x1, y1 in out if x0 < x1 and y0 < y1]
    return rest


def turned(im, side):
    """A piece from side `side` of a box, seen as if it were from the top one: from left to right along
    the side, the outer end above.  back() does the opposite."""
    im = im.transpose(Image.Transpose.TRANSPOSE) if side in (1, 3) else im
    return im.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if side in (1, 2) else im


def back(im, side):
    im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if side in (1, 2) else im
    return im.transpose(Image.Transpose.TRANSPOSE) if side in (1, 3) else im


# ------------------------------------------------------------------- lanes ----
class Lane:
    """The border of a box as a neon tube, the way of a light.  The box in design units, as it was drawn.
    gate: the field that switches the light on, or several of them, then one is enough.
    start: "right" or "left", the light starts in the middle of that edge.  hot: the colour of the middle
    of the tube at the head, by default a very light one of `color`.  reach: how far the halo goes, in
    design units.  outside: whether it goes beyond the box as well.  rest: how bright the tube is while no light runs;
    None: the plain border the page has."""

    def __init__(self, name, x, y, w, h, color, width, r, gate=None, lap=TURN, start=None, ccw=False,
                 hot=None, reach=REACH, outside=True, rest=None):
        assert LAP % lap == 0, f"{name}: a lap of {lap} ticks does not divide {LAP}"
        self.name, self.color, self.gate, self.lap, self.rest = name, color, gate, lap, rest
        self.outside = outside
        self.hot, self.reach = hot or c565(mix(color, "#FFFFFF", 0.65)), lw(reach)
        self.room, self.fields = (0, 0, 0, 0), []       # what make_room() finds out
        self.signs = []         # Frames of fb2_trials.py, lettering in neon inside the box: their light
        #                         and that of the tube fall on the same pixels, so the lane paints both
        self.turn = -1 if ccw else 1
        self.box = F.rect(x, y, w, h)
        self.t, self.sub = F.lw(width), min(int(r * K * S + 0.5), min(self.box[2:]) * S // 2 - 1)
        self.r = max(self.t, -(-self.sub // S))         # side of a corner, in whole pixels
        _, _, w, h = self.box
        self.bend = round(math.pi / 2 * (self.r - self.t / 2))      # way through a corner
        self.way = 2 * (w - 2 * self.r) + 2 * (h - 2 * self.r) + 4 * self.bend
        first = next((at + side / 2 for at, side, heading, _ in self.straights()
                      if heading == {"right": "down", "left": "up"}.get(start)), 0)
        self.heads = [round(first + self.turn * n * self.way / lap) % self.way for n in range(lap)]

    def behind(self, head, at):
        """How far a place on the way is behind the head."""
        return self.turn * (head - at) % self.way

    def step(self, tick):
        """What a tick paints.  The panel counts LAP ticks."""
        return self.steps[tick % self.lap]

    def light(self, behind):
        """How bright the tube is at a distance behind the head: 1 at the head, evenly less down to the end
        of the tail, which is as long as the ring."""
        return 1 - LIGHT_DIM * behind / self.way

    def shades(self):
        """Colours the palette of the GIFs must have: the tube and its middle, from head to tail."""
        out = []
        for i in range(4):
            light = 1 - LIGHT_DIM * i / 3
            glass = mix("#000000", self.color, 0.25 + 0.75 * light)
            out += [rgb(glass), rgb(mix(glass, self.hot, light ** 1.3))]
        return out

    def ring(self, inset, width):
        """How much of every pixel of the box a line round it covers.  In parts of a pixel, S of them."""
        _, _, w, h = self.box
        big = Image.new("L", (w * S, h * S), 0)
        ImageDraw.Draw(big).rounded_rectangle((inset, inset, w * S - 1 - inset, h * S - 1 - inset),
                                              radius=max(0, self.sub - inset), outline=255, width=width)
        return big.resize((w, h), Image.BOX)

    def mask(self):
        """The border, drawn as Plate.dbox() draws it."""
        return self.ring(0, self.t * S)

    def core(self):
        """The hot middle of the tube, a pixel wide if the border is three."""
        wide = max(1, round(self.t / 3))
        return self.ring((self.t - wide) * S // 2, wide * S)

    def area(self):
        """The box with its halo outside."""
        (x, y, w, h), (left, top, right, low) = self.box, self.room
        return x - left, y - top, x + w + right, y + h + low

    @lru_cache(maxsize=None)
    def window(self):
        """How much of the halo gets through, for every pixel of area(): it fades where its room ends, on
        both sides of the tube, and along a side before a field."""
        (x, y, w, h), (left, top, right, low), soft = self.box, self.room, lw(6)
        across, down = Image.new("L", (left + w + right, 1)), Image.new("L", (1, top + h + low))
        for line, before, size, after in ((across, left, w, right), (down, top, h, low)):
            line.putdata([round(255 * v) for v in (*(fade(before - i - 0.5, before) for i in range(before)),
                                                   *[1] * size, *(fade(i + 0.5, after) for i in range(after)))])
        size = across.width, down.height
        im = ImageChops.multiply(across.resize(size), down.resize(size))
        d = ImageDraw.Draw(im)
        for n in range(self.reach + 1):         # the last one is all the rest of the box: no halo there
            inset = self.t + n
            if 2 * inset < min(w, h):
                d.rectangle((left + inset, top + inset, left + w - 1 - inset, top + h - 1 - inset),
                            fill=round(255 * fade(n + 0.5, self.reach)))
        px = im.load()
        for x0, y0, x1, y1 in self.fields:
            for n, k in itertools.product(range(self.t, self.t + self.reach), range(soft)):
                # n: how deep in the box, k: how far from the field, on the two sides it stands in the way
                beside = [(i, j) for j in (n, h - 1 - n) if y0 <= y + j < y1
                          for i in (x0 - x - 1 - k, x1 - x + k) if n < min(i, w - 1 - i)]
                beside += [(i, j) for i in (n, w - 1 - n) if x0 <= x + i < x1
                           for j in (y0 - y - 1 - k, y1 - y + k) if n < min(j, h - 1 - j)]
                for i, j in beside:
                    px[left + i, top + j] = round(px[left + i, top + j] * (k + 1) / (soft + 1))
        return im

    def straights(self):
        """The four sides: where on the way they begin, and x, y, w, h on the screen."""
        x, y, w, h = self.box
        r, t, along, up = self.r, self.t, w - 2 * self.r, h - 2 * self.r
        side, down = along + self.bend, along + up + 2 * self.bend
        return ((0, along, "right", (x + r, y, along, t)),
                (side, up, "down", (x + w - t, y + r, t, up)),
                (down, along, "left", (x + r, y + h - t, along, t)),
                (down + side, up, "up", (x, y + r, t, up)))

    def corners(self):
        """The four corners: where they begin on the way, their place in the box, and the pixel
        of the box where their circle has its centre, with the angle the light enters at."""
        _, _, w, h = self.box
        r, along, up, b = self.r, w - 2 * self.r, h - 2 * self.r, self.bend
        return ((along, w - r, 0, w - r, r, 270), (along + b + up, w - r, h - r, w - r, h - r, 0),
                (2 * along + 2 * b + up, 0, h - r, r, h - r, 90),
                (2 * along + 3 * b + 2 * up, 0, 0, r, r, 180))

    def end(self):
        """How much of the box a corner takes: its curve, and as far as the halo of one side reaches into that
        of the other."""
        return max(self.r + lw(5), self.t + self.reach + 1)

    def middle(self):
        """The box between the ends, without the border: where lettering in neon goes."""
        x, y, w, h = self.box
        return x + self.end(), y + self.t, w - 2 * self.end(), h - 2 * self.t

    def spots(self):
        """The pixels of the border: x and y in the box, and their place on the way."""
        left, top, _, _ = self.box
        for start, length, heading, (x, y, w, h) in self.straights():
            for i, j in itertools.product(range(w), range(h)):
                on = i if heading in ("left", "right") else j
                yield x - left + i, y - top + j, start + (length - on if heading in ("left", "up") else on + 1) - 0.5
        cover = self.mask().load()
        for start, cx, cy, ox, oy, enter in self.corners():
            for i, j in itertools.product(range(self.r), repeat=2):
                if cover[cx + i, cy + j]:
                    angle = math.degrees(math.atan2(cy + j + 0.5 - oy, cx + i + 0.5 - ox))
                    way = ((angle - enter + 180) % 360 - 180) / 90
                    yield cx + i, cy + j, start + self.bend * min(1, max(0, way))

    def padded(self, im):
        """A picture of the box or of area() with PAD pixels of nothing round area()."""
        x0, y0, x1, y1 = self.area()
        out, inner = Image.new(im.mode, (x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD)), im.size == self.box[2:]
        out.paste(im, (PAD + self.room[0] * inner, PAD + self.room[1] * inner))
        return out

    def painter(self, plate):
        """What draws the area of the tube on this plate, which does not have the tube yet.  It takes the light, a
        function of the place on the way, and the tick for the lettering in the box."""
        left, top, _, _ = self.room
        cover, core, window = map(self.padded, (self.mask(), self.core(), self.window()))
        ground, base = self.padded(plate.crop(self.area())), rgb(self.color)
        px, part = ground.load(), cover.load()
        spots = [(PAD + left + i, PAD + top + j, at) for i, j, at in self.spots()]
        for i, j, _ in spots if self.rest is None else ():
            c = part[i, j]              # what is beside the tube in its pixels: the plate has mixed it with the plain border
            if c < 255:
                px[i, j] = tuple(min(255, max(0, round((255 * p - c * b) / (255 - c)))) for p, b in zip(px[i, j], base))
        wide, high = ground.size

        def paint(light, tick=0):
            shine = bytearray(wide * high)
            for i, j, at in spots:
                shine[j * wide + i] = round(255 * light(at))
            under = ground
            for sign in self.signs:
                under = under.copy() if under is ground else under
                x, y, _, _ = sign.box
                under.paste(sign.look(tick % sign.lap, None), (PAD + left + x - self.box[0], PAD + top + y - self.box[1]))
            im = neon(under, Image.frombytes("L", ground.size, bytes(shine)), cover, core, window, self.color, self.hot)
            return im.crop((PAD, PAD, wide - PAD, high - PAD))
        return paint

    def settle(self, plate):
        """Take the plate as it is without the tube, to draw that on it later.  A tube that is lit at rest goes on
        the plate then, over the border the page has."""
        self.covered = [f"{sx},{sy}" for _, _, _, (sx, sy, sw, sh) in self.straights() if self.rest is None
                        and plate.crop((sx, sy, sx + sw, sy + sh)).getcolors(1) != [(sw * sh, rgb(self.color))]]
        self.bare, self.paint = plate.copy(), self.painter(plate)
        if self.rest is not None:
            for x, y, w, h, im in self.pieces(self.paint(lambda at: self.rest)):
                plate.paste(im, (x, y))

    def pieces(self, look, boxes=None):
        """The parts of a picture of area() that the tube may change: x, y, w, h on the screen, and the picture."""
        ax, ay, _, _ = self.area()
        for x0, y0, x1, y1 in boxes or [box for _, box in self.places()]:
            yield x0, y0, x1 - x0, y1 - y0, look.crop((x0 - ax, y0 - ay, x1 - ax, y1 - ay))

    def looks(self):
        """The area of the light at every tick."""
        return [self.paint(lambda at, head=head: self.light(self.behind(head, at)), n) for n, head in enumerate(self.heads)]

    def places(self):
        """What a tick paints: boxes, each with the number of the side it is on, or None."""
        x, y, w, h = self.box
        x0, y0, x1, y1 = self.area()
        deep, turn = self.t + self.reach, self.end()
        right, low, high = x + w - turn, y + h - turn, h - 2 * turn >= lw(16)
        if high:
            boxes = [(None, (x0, y0, x + turn, y + turn)), (None, (right, y0, x1, y + turn)),
                     (None, (x0, low, x + turn, y1)), (None, (right, low, x1, y1)),
                     (1, (x + w - deep, y + turn, x1, low)), (3, (x0, y + turn, x + deep, low))]
        else:                                   # a low box: its ends whole, no sides between corners
            boxes = [(None, (x0, y0, x + turn, y1)), (None, (right, y0, x1, y1))]
        boxes += [(0, (x + turn, y0, right, y + min(deep, (h + 1) // 2))),
                  (2, (x + turn, y + h - min(deep, h // 2), right, y1))]
        inner = x + self.t, y + self.t, x + w - self.t, y + h - self.t
        signs = [(left, top, left + wide, top + tall) for sign in self.signs for left, top, wide, tall in [sign.box]]
        for side, box in boxes:
            for part in without(box, self.fields + signs, side in (1, 3)):
                wide, tall = part[2] - part[0], part[3] - part[1]
                long = max(wide, tall) >= lw(8) if side is None else (tall if side in (1, 3) else wide) >= MIN_RUN
                # what does not touch the tube is a gap between fields: a short one stays dark like them
                if long or not (inner[0] <= part[0] and inner[1] <= part[1] and part[2] <= inner[2] and part[3] <= inner[3]):
                    yield side, part
        yield from ((None, box) for box in signs)

    def parts(self, side, box):
        """A box on a side in parts: those where the plate without the tube and the window are the same all along,
        with what they are there from the outer end inwards, and the others, with None."""
        x0, y0, x1, y1 = box
        if side is None:
            yield box, None
            return
        (ax, ay, _, _), at, done, cuts = self.area(), 0, 0, []

        def lines(im):                          # one per pixel of the side
            im = turned(im, side).transpose(Image.Transpose.TRANSPOSE)
            data, size = im.tobytes(), im.width * len(im.getbands())
            return [data[i:i + size] for i in range(0, len(data), size)]
        for look, run in itertools.groupby(zip(lines(self.bare.crop(box)), lines(self.window().crop(
                (x0 - ax, y0 - ay, x1 - ax, y1 - ay))))):
            run = len(list(run))
            if run >= MIN_RUN:
                cuts += [(done, at, None), (at, at + run, look)]
                done = at + run
            at += run
        for first, end, look in (*cuts, (done, at, None)):
            if first < end:
                yield ((x0, y0 + first, x1, y0 + end) if side in (1, 3) else (x0 + first, y0, x0 + end, y1)), look

    @lru_cache(maxsize=None)
    def strip(self, side, forth, first, look):
        """The tube with its halo on a side that has the same look all along, see parts(): once round the ring,
        read from left to right or from top to bottom.  forth: the light runs that way.  first: the row of
        the side, counted from the outer end of the halo, where the look begins.  Returns how long a piece may
        be, no longer than the screen; how long all of it is, more than the ring if that fits into one
        piece, so that a side seldom needs two; and the pieces."""
        size = DH if side in (1, 3) else DW
        long = max(self.way, min(size, self.way + max(self.box[2:])))
        (under, through), deep = look, self.room[(1, 2, 3, 0)[side]] + self.t + self.reach
        rows, wide, high = len(through), long + 2 * PAD, deep + 2 * PAD
        # across the side, in its middle
        x0, y0, x1, y1 = self.area()
        mx, my = PAD + (x1 - x0) // 2, PAD + (y1 - y0) // 2
        cut = {0: (mx, PAD, mx + 1, PAD + deep), 2: (mx, PAD + y1 - y0 - deep, mx + 1, PAD + y1 - y0),
               1: (PAD + x1 - x0 - deep, my, PAD + x1 - x0, my + 1), 3: (PAD, my, PAD + deep, my + 1)}[side]

        def along(im, top=PAD):
            column = Image.new(im.mode, (1, high))
            column.paste(im, (0, top))
            return column.resize((wide, high))
        cover, core = (along(turned(self.padded(im).crop(cut), side)) for im in (self.mask(), self.core()))
        window = along(Image.frombytes("L", (1, rows), through), PAD + first)
        shine = Image.new("L", (wide, 1))
        places = [(i - PAD) % self.way + 0.5 for i in range(wide)]
        shine.putdata([round(255 * self.light(self.way - at if forth else at)) for at in places])
        im = neon(along(Image.frombytes("RGB", (1, rows), under), PAD + first), shine.resize((wide, high)),
                  cover, core, window, self.color, self.hot)
        im = im.crop((PAD, PAD + first, PAD + long, PAD + first + rows))
        return size, long, [back(im.crop((at, 0, min(at + size, long), rows)), side)
                            for at in range(0, long, size)]

    def slide(self, atlas, head, side, part, look):
        """The pieces of the strip that show the light on a part of a side, for a place of the head."""
        start, length, heading, (sx, sy, _, _) = self.straights()[side]
        x0, y0, x1, y1 = part
        ax, ay, bx, by = self.area()
        upright, against = side in (1, 3), heading in ("left", "up")
        first, count = (y0 - sy, y1 - y0) if upright else (x0 - sx, x1 - x0)
        far = self.behind(head, start + (length - first if against else first + 1) - 0.5)
        forth = against == (self.turn < 0)
        size, long, strips = self.strip(side, forth, (y0 - ay, bx - x1, by - y1, x0 - ax)[side], look)
        at, done = int(self.way - far if forth else far), 0
        while done < count:
            # The light is as long as the ring, so somewhere the head follows the end of its own tail.  There
            # the side goes on at the other end of the strip, as it does from one piece to the next.
            n, skip = min(count - done, size - at % size, long - at), at % size
            piece = atlas.add(strips[at // size])
            yield (x0, y0 + done, x1 - x0, n, piece, 0, skip) if upright else (x0 + done, y0, n, y1 - y0, piece, skip, 0)
            at, done = (at + n) % self.way, done + n

    def prepare(self, plate, atlas):
        """Put what the ticks paint into the atlas, as little as it takes.  Along a side where the plate looks
        the same from end to end one picture does for all ticks: the light as long as the ring, and a tick
        paints the part that is on the side then.  The corners, and places with lettering in the light, have a
        picture per tick."""
        looks, (ax, ay, _, _) = self.looks(), self.area()
        self.steps, self.plain, self.seam = [[] for _ in self.heads], [], 0
        for side, box in self.places():
            for part, look in self.parts(side, box):
                x0, y0, x1, y1 = part
                self.plain.append((x0, y0, x1 - x0, y1 - y0, atlas.add(plate.crop(part)), 0, 0))
                for n, head in enumerate(self.heads):
                    im = looks[n].crop((x0 - ax, y0 - ay, x1 - ax, y1 - ay))
                    if look is None:
                        self.steps[n].append((x0, y0, x1 - x0, y1 - y0, atlas.add(im), 0, 0))
                        continue
                    pieces = list(self.slide(atlas, head, side, part, look))
                    self.steps[n] += pieces
                    for x, y, w, h, piece, dx, dy in pieces:        # it must go with what is beside it
                        off = ImageChops.difference(im.crop((x - x0, y - y0, x - x0 + w, y - y0 + h)),
                                                    atlas.pieces[piece].crop((dx, dy, dx + w, dy + h)))
                        self.seam = max(self.seam, *(high for _, high in off.getextrema()))

    def tube(self):
        """What the tests want to know of the tube.  room: how far its halo goes outside, left, top, right, bottom."""
        return {"box": self.box, "width": self.t, "reach": self.reach, "room": self.room, "color": self.color,
                "hot": self.hot}

    def layout(self):
        """The same with a light.  start: tick 0 has the head there, in the middle of a pixel of the border; next: the
        same for tick 1."""
        spots = {}
        for i, j, at in self.spots():
            spots.setdefault(int(at) % self.way, []).append((self.box[0] + i, self.box[1] + j))
        core, (x, y, _, _) = self.core().load(), self.box
        at = [max(spots[(head - (self.turn > 0)) % self.way], key=lambda p: core[p[0] - x, p[1] - y]) for head in self.heads[:2]]
        return {**self.tube(), "ccw": self.turn < 0, "start": at[0], "next": at[1]}

    def finish(self, atlas):
        self.steps = [[atlas.crop(p) for p in pieces] for pieces in self.steps]
        self.plain = [atlas.crop(p) for p in self.plain]

    def runs(self, texts):
        """Whether the light circles while the fields show these texts, as the panel decides."""
        return not self.gate or any(texts.get(field, "") not in ("", *IDLE) for field in F.many(self.gate))


class Still(Lane):
    """A tube without a light: as bright all the way round, and on the plate.  With a gate it is brighter, FULL instead
    of `rest`, while that field shows something; the panel paints that only when it changes.  Lettering in the box
    (signs) flickers as everywhere, and then that is all a tick paints."""

    def __init__(self, name, x, y, w, h, color, width, r, gate=None, hot=None, reach=REACH, rest=REST):
        super().__init__(name, x, y, w, h, color, width, r, gate, lap=1, hot=hot, reach=reach, rest=rest)

    def prepare(self, plate, atlas):
        def crops(look, boxes=None):
            return [(x, y, w, h, atlas.add(im), 0, 0) for x, y, w, h, im in self.pieces(look, boxes)]
        assert not (self.gate and self.signs), f"{self.name}: a field to follow and lettering that flickers"
        self.steps, self.plain = [], crops(plate.crop(self.area()))
        if self.gate:
            self.steps = [crops(self.paint(lambda at: FULL))]
        if self.signs:
            words = [(x, y, x + w, y + h) for x, y, w, h in (sign.box for sign in self.signs)]
            self.lap = max(sign.lap for sign in self.signs)
            self.steps = [crops(self.paint(lambda at: self.rest, n), words) for n in range(self.lap)]

    def step(self, tick):
        return super().step(tick) if self.steps else []

    def empty(self, fill):
        """The box without its lettering: the tube and its halo on the plain `fill`.  After settle()."""
        ground, (x, y, w, h), (ax, ay, _, _) = self.bare.copy(), self.box, self.area()
        left, top, wide, high = self.middle()
        ground.paste(rgb(fill), (left, top, left + wide, top + high))
        return self.painter(ground)(lambda at: self.rest).crop((x - ax, y - ay, x - ax + w, y - ay + h))


def around(a, b):
    """Whether box a has all of box b in it."""
    return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]


def make_room(pl, plate):
    """How far the halo of every light on a page may go, and what it goes round.  Outside its box it ends
    before the next thing on the plate or a component, and halfway to the box of another light.  Inside it
    leaves the fields out: they fill their whole box with one colour when their text changes, so light in
    there would not last.  The same goes for the other things that move.
    A frame is a tube round other tubes.  It stands still, so what the others paint has its halo in it, and they need
    not keep away from that; it leaves their boxes out like fields."""
    rings = [lane for lane in pl.lanes if isinstance(lane, Lane)]
    edges = {lane: (x, y, x + w, y + h) for lane in pl.lanes for x, y, w, h in [lane.box]}
    things = [F.area(c) for c in pl.comps.values()] + [edges[lane] for lane in pl.lanes if lane not in rings]
    inside = {lane: [edges[other] for other in rings if other is not lane and around(edges[lane], edges[other])] for lane in rings}
    for lane in rings:
        assert not inside[lane] or isinstance(lane, Still) and not lane.gate, f"{lane.name}: a frame must stand still"
        (x0, y0, x1, y1), r, room = edges[lane], lane.r, []
        # a button or a badge is a picture of the plate, and the light runs on it
        lane.fields = [b for b in things if not around(b, edges[lane])] + inside[lane]
        beyond = (0, y0, x0, y1), (x0, 0, x1, y0), (x1, y0, DW, y1), (x0, y1, x1, DH)
        for side in range(4):                       # left, top, right, bottom
            limit = min([lane.reach * lane.outside] + [
                (x0 - b[2], y0 - b[3], b[0] - x1, b[1] - y1)[side] // 2 for b in
                (edges[other] for other in rings if other.outside and not inside[lane] + inside[other])
                if F.overlap(b, beyond[side])])
            free, ground = 0, None
            while free < limit:
                n = free + 1                        # the next line of pixels outside
                line = ((x0 - n, y0 + r, x0 - n + 1, y1 - r), (x0 + r, y0 - n, x1 - r, y0 - n + 1),
                        (x1 + n - 1, y0 + r, x1 + n, y1 - r), (x0 + r, y1 + n - 1, x1 - r, y1 + n))[side]
                if line[0] < 0 or line[1] < 0 or line[2] > DW or line[3] > DH:
                    break
                colours = plate.crop(line).getcolors(1)
                ground = ground or colours
                if not colours or colours != ground or any(F.overlap(line, field) for field in lane.fields):
                    break
                free = n
            room.append(free)
        lane.room = tuple(room)


def lay(pl, plate, atlas):
    """Put the tubes that are lit at rest on the plate of a page, and what the ticks paint into the atlas."""
    make_room(pl, plate)
    rings = [lane for lane in pl.lanes if isinstance(lane, Lane)]
    for lane in sorted(rings, key=lambda lane: lane.rest is None or bool(lane.gate or lane.signs)):
        lane.settle(plate)                      # first those that never change: they shine on what the others paint
    for lane in pl.lanes:
        lane.prepare(plate, atlas)


class Player:
    """Plays the lights and the running texts of a page on a picture of it, as fxtimer does.
    neon: the fields in neon as well."""

    def __init__(self, pl, view, atlas, neon=True):
        self.pl, self.now, self.atlas, self.neon = pl, view.copy(), atlas, pl.neon if neon else ()
        self.lit = dict.fromkeys(pl.lanes, False)
        self.count = 0
        self.texts = {n: fb2_scroll.Marquee(at) for n, at in pl.scroll.items()}
        self.windows = {}               # field -> what its running text shows now

    def scroll(self, texts):
        self.count += 1
        if self.count < fb2_scroll.EVERY:
            return
        self.count = 0
        for name, marquee in self.texts.items():
            window = marquee.step(texts.get(name, ""))
            if not marquee.round:
                self.windows.pop(name, None)
            if window is not None:
                self.windows[name] = window
                c = {**self.pl.comps[name], "xcen": 0}
                panel_font.draw(self.now, F.pfont(c["font"]), c, window)

    def tick(self, n, texts):
        for lane in self.pl.lanes:
            on = lane.runs(texts)
            if on or self.lit[lane]:
                F.fx_paint(self.now, lane.step(n) if on else lane.plain, self.atlas)
            self.lit[lane] = on
        self.scroll(texts)
        for neon in self.neon:
            neon.paint(self.now, n, texts.get(neon.field), self.windows.get(neon.field))
        return self.now.copy()


# ------------------------------------------------------------------ checks ----
# Calls of real people.  None may stand in a sample, on a plate or in a GIF, for whatever is beside it is made up.  The
# designer's own is in the two credits, F.CREDIT and F.BOOT_CREDIT, their old one in CONTACT, the address on Info, and
# neither is anywhere else.
REAL = "SP2EOE", "KF0BBG", "K9POP", "9V1PL", "VA3XYZ", "KR4FOF"
CONTACT = "KF0BBG@gmail.com"


def check_people(where, texts):
    """No real call in these texts, but for the credits and, on Info, the address."""
    return [f"{where}: '{text}' has the call of a real person" for text in texts
            if text not in (F.CREDIT, F.BOOT_CREDIT) and (where, text) != ("Info", CONTACT)
            and any(call in str(text).upper() for call in REAL)]


def texts_of(pl):
    """Every text the generator puts on a page: lettering, samples, the longest ones tested, and first texts."""
    given = [text for part in (pl.sample, pl.worst, pl.long) for texts in part.values() for text in F.many(texts)]
    return [*pl.words, *given, *(c["txt"] for c in pl.comps.values() if c.get("txt"))]


def check_content(pl, base):
    """F.check_content() for a page with parked fields: the host sends them, the page has them, but
    hidden.  They stay in F.HOST, by which the patcher makes the fields of MMDVM global.  The kit knows nothing of the
    address on Info, so it does not get to see that; check_people() looks at it."""
    parked, sent, words = getattr(pl, "parked", ()), F.HOST[pl.name], pl.words
    probs = [f"{pl.name}.{n}: parked, but not hidden on the page" for n in parked
             if not pl.comps.get(n, {}).get("hidden")]
    only = {neon.field: {*map(ord, neon.only)} for neon in pl.neon if neon.only}        # what the panel itself writes there
    for name, c in pl.comps.items():
        texts = [*F.must_show(pl, name), *F.many(pl.long.get(name, ()))] if c["type"] == "text" and not c.get("hidden") else ()
        probs += [f"{pl.name}.{name}: '{text}' has more bytes than txt_maxl" for text in texts
                  if len(text.encode()) > c.get("txt_maxl", 10)]
        font = F.pfont(c["font"]) if texts else None
        if texts and not (only[name] | {*map(ord, "".join(texts))} <= {*font.entries} if name in only else fb2_fonts.complete(font)):
            probs.append(f"{pl.name}.{name}: {c['font']} does not have all letters")
    F.HOST[pl.name] = {n: shows for n, shows in sent.items() if n not in parked}
    pl.words = [word for word in words if (pl.name, word) != ("Info", CONTACT)]
    try:
        return probs + F.check_content(pl, base)
    finally:
        F.HOST[pl.name], pl.words = sent, words


def check_lanes(pl, plate, atlas):
    """Borders flat and free, halos that touch neither a field nor each other and have no seams, no trace
    behind a light, and a clean border when a gate closes."""
    probs, areas = [], {}
    for lane in pl.lanes:
        probs += [f"{pl.name}: the border of {lane.name} is not plain at {at}" for at in getattr(lane, "covered", ())]
        areas[lane] = {(x, y, x + w, y + h) for step in lane.steps for crop in step
                       for x, y, w, h in [map(int, crop.split(",")[:4])]}
        for name, c in pl.comps.items():
            if not c.keys() & {"replaces", "own"} and any(F.overlap(F.area(c), box) for box in areas[lane]):
                probs.append(f"{pl.name}.{name}: lies in the light of {lane.name}")
        for other, boxes in areas.items():
            if other is not lane and any(F.overlap(a, b) for a in areas[lane] for b in boxes):
                probs.append(f"{pl.name}: {lane.name} and {other.name} paint the same pixels")
        if getattr(lane, "seam", 0) > SEAM:
            probs.append(f"{pl.name}: the light of {lane.name} has a seam of {lane.seam} levels")
        if F.fx_paint(plate.copy(), lane.plain, atlas).tobytes() != plate.tobytes():
            probs.append(f"{pl.name}: the plain border of {lane.name} differs from the plate")
    on = {field: "a call" for lane in pl.lanes for field in F.many(lane.gate or ())}
    player = Player(pl, plate, atlas, neon=False)     # it stays in its own box
    for n in range(2 * LAP):
        want = plate.copy()
        for lane in pl.lanes:
            F.fx_paint(want, lane.step(n), atlas)
        if player.tick(n, on).tobytes() != want.tobytes():
            probs.append(f"{pl.name}: a light leaves a trace at tick {n}")
            break
        # where only the reflections of the steel move, they rest for some ticks
        if want.tobytes() == plate.tobytes() and any(isinstance(lane, Lane) for lane in pl.lanes):
            probs.append(f"{pl.name}: no light to be seen at tick {n}")
    for n in range(LAP):                    # the call ends at any moment of the lap
        player = Player(pl, plate, atlas, neon=False)
        player.tick(n, on)
        off, want = player.tick(n + 1, {}), plate.copy()
        for lane in pl.lanes:
            if not lane.gate:
                for step in (n, n + 1):
                    F.fx_paint(want, lane.step(step), atlas)
        if off.tobytes() != want.tobytes():
            probs.append(f"{pl.name}: something of the light stays when the call ends at tick {n}")
            break
    return probs


# ---------------------------------------------------------------- previews ----
F.COUNTRY.setdefault("", "picture-0019")        # no caller, no flag
# The countries of the made-up callers, as the helper writes them; the numbers are those of FLAG_LIST in ../host/neon-ultra.
F.COUNTRY.update({"POLAND": "picture-0187", "SINGAPORE": "picture-0208", "UNITED STATES": "picture-0246"})


def view_with(pl, plate, atlas, texts):
    """The page with other texts than its samples."""
    kept, pl.sample = pl.sample, {**pl.sample, **texts}
    try:
        return F.preview(pl, plate, atlas)
    finally:
        pl.sample = kept


def rare_shades(pl, view):
    """Colours a palette made by area would lose: the lights, the neon, and strong ones of small
    details."""
    lights = [shade for moving in (*pl.lanes, *pl.neon) for shade in moving.shades()]
    seen = sorted(view.getcolors(DW * DH), reverse=True)
    return lights + [c for _, c in seen if max(c) - min(c) > 150][:60]


def motion(parts, name):
    """GIF at the real speed, looped, in previews/ and in GIFS.  parts: page, picture of it, texts,
    atlas and number of ticks, one after the other.  All frames share one palette, made from some of
    them, in which the lights and small bright details have a fixed share."""
    frames, colours = [], Image.new("RGB", (DW, 4 * DH * len(parts)), rgb(P["bg"]))
    clock = 0                                       # the panel counts on when the page changes
    spots = [(x, y) for y in range(0, DH, 4) for x in range(0, DW, 4)]
    for i, (pl, view, texts, atlas, ticks) in enumerate(parts):
        player, top = Player(pl, view, atlas), 4 * DH * i
        player.tick((clock - 1) % LAP, texts)       # the first frame follows the last one
        part = [player.tick(n % LAP, texts) for n in range(clock, clock + ticks)]
        frames, clock = frames + part, clock + ticks
        for n in range(3):                          # the halos are only in the frames
            colours.paste(part[n * ticks // 3], (0, top + n * DH))
        for (x, y), shade in zip(spots[:len(spots) // 2], itertools.cycle(rare_shades(pl, view))):
            colours.paste(shade, (x, top + 3 * DH + y, x + 4, top + 3 * DH + y + 4))
    colours = colours.quantize(255, kmeans=2)
    frames = [im.quantize(palette=colours, dither=0) for im in frames]
    path = os.path.join(PREVIEWS, name)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=F.FX_MS, loop=0)
    os.makedirs(GIFS, exist_ok=True)
    shutil.copy(path, GIFS)


def movies(jobs):
    """motion() for several GIFs, each in a process of its own: they share nothing."""
    fork = multiprocessing.get_context("fork")      # the pages hold functions, which cannot be sent to a process
    running = [fork.Process(target=motion, args=job) for job in jobs]
    for process in running:
        process.start()
    for process in running:
        process.join()
    if any(process.exitcode for process in running):
        raise SystemExit("a GIF could not be drawn, see above")


CLOCKS = [(fb2_clock.Zone(off, source, order, abbr), clock) for off, source, order, abbr, clocks in (
    # utc-check.png: MMDVM-Display as WPSD ships it, which sends UTC; the 24 hours of MMDVMHost; the day first, and a
    # half hour; and both before the helper has written.
    (-420, fb2_clock.IS_UTC, fb2_clock.MDY, "MST", ("12/30/2026 11:59:59 PM", "12/31/2026 12:00:00 AM", "01/01/2027 06:59:59 AM")),
    (-360, fb2_clock.IS_LOCAL, fb2_clock.MDY, "MDT", ("07/04/26 17:59:59", "07/04/26 18:00:00", "12/31/26 23:30:00")),
    (330, fb2_clock.IS_UTC, fb2_clock.DMY, "IST", ("31/12/26 06:29:59 PM", "31/12/26 06:30:00 PM", "28/02/28 11:15:00 pm")),
    (0, 0, 0, "", ("12/30/2026 11:59:59 PM", "12/30/26 16:59:59", ""))) for clock in clocks]


def clock_sheet(pl, plate, atlas):
    """The local clock and the UTC row for some texts of the driver, enlarged."""
    zoom, cols = 2, 3
    w, h = max(at[2] for at in pl.clock), sum(at[3] for at in pl.clock)
    wide, high = w * zoom + 10, h * zoom + 32
    sheet = Image.new("RGB", (cols * wide + 10, -(-len(CLOCKS) // cols) * high + 8), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (zone, clock) in enumerate(CLOCKS):
        view = view_with(pl, plate, atlas, {"t2": clock, **fb2_clock.cells(clock, zone)})
        im, below = Image.new("RGB", (w, h), (40, 40, 40)), 0
        for x, y, part, tall in pl.clock:
            im.paste(view.crop((x, y, x + part, y + tall)), (0, below))
            below += tall
        left, top = 10 + i % cols * wide, 8 + i // cols * high
        kind = {fb2_clock.IS_UTC: "UTC", fb2_clock.IS_LOCAL: "local", 0: "?"}[zone.source]
        d.text((left, top), f't2 "{clock}" is {kind}, offset {zone.off:+d} min {zone.abbr or "not known"}', fill="white")
        sheet.paste(im.resize((w * zoom, h * zoom), Image.NEAREST), (left, top + 16))
    path = os.path.join(PREVIEWS, "utc-check.png")
    sheet.save(path)
    os.makedirs(GIFS, exist_ok=True)
    shutil.copy(path, GIFS)


# --------------------------------------------------------------------- run ----
def finish(pl):
    """Fonts and places of the components of a new page.  Returns the page."""
    fb2_scroll.widen(pl)
    F.fit(pl)
    for neon in pl.neon:
        neon.light()
    pl.bake()
    if "utc_mm" in pl.comps:
        fb2_clock.place_cells(pl)
    pl.scroll = fb2_scroll.scrollers(pl)
    return pl


def staged(pl):
    """A page by itself, for a trial: page, plate, atlas."""
    finish(pl)
    plate, pack = pl.image(), Atlas()
    lay(pl, plate, pack)
    atlas = pack.pack()
    for lane in pl.lanes:
        lane.finish(pack)
    return pl, plate, atlas


def scroll_rows(pl):
    """Rows of fields.md: the fields that can run."""
    for name, at in pl.scroll.items():
        rule = "count" if pl.comps[name]["face"] == "RM" else "width"
        yield (f"| {pl.name} | {name} | {F.HOST[pl.name][name]} | {at['limit']} | {rule} | "
               f"{pl.comps[name]['txt_maxl']} |")


def run(builders, layout_name, scenes):
    """fb_plate.run() for pages with lanes.  scenes: GIF name -> list of page, texts other than the
    samples, ticks.  Returns the problems."""
    for folder in (OUT, PREVIEWS):
        os.makedirs(folder, exist_ok=True)
    fb2_fonts.load(F)
    F.HOST["MMDVM"].update({cell: shows for cell, (_, _, shows) in fb2_clock.CELLS.items()})
    for page in ("MMDVM", *fb2_clock.CORNERS):
        F.HOST[page][fb2_clock.ZONE_CELL] = "local time zone"
        F.HOST[page].update({cell: shows for cell, (shows, _) in fb2_clock.LOCAL.items()})
    problems = [f"palette: {n} {c} is not exact RGB565" for n, c in P.items() if not F.is565(c)]
    with open(os.path.join(F.REPO, "fb1", "tools", "inventory_all.json"), encoding="utf-8") as fh:
        base = {page: {c["name"] for c in comps} for page, comps in json.load(fh).items()}
    base.update(NEW_PAGES)
    base.update({page: base[page] | names for page, names in NEW_BUTTONS.items()})

    pack, built = Atlas(), {}
    for page in [*F.PAGES, *NEW_PAGES]:
        pl = finish(builders[page]())
        for name, c in pl.comps.items():
            if name not in base[page]:
                c["new"] = True             # src35 lacks it, the patcher adds it
        built[page] = pl, pl.image()
        lay(*built[page], pack)
        if hasattr(pl, "answer"):               # a badge that shows an answer in the place of its lettering
            lane = next(lane for lane in pl.lanes if lane.name == pl.answer["badge"])
            pl.answer.update(box=lane.box, empty=(*lane.box, pack.add(lane.empty(pl.answer["fill"])), 0, 0))
    atlas = pack.pack()
    atlas.save(os.path.join(OUT, "pic-anim.png"))
    Image.new("RGB", F.FLAG, rgb(P["black"])).save(os.path.join(OUT, "pic-flag-blank.png"))

    pages, stills, rows, runs, cuts = {}, [], [], [], []
    for page, (pl, plate) in built.items():
        for lane in pl.lanes:
            lane.finish(pack)
        problems += pl.probs + F.check_places(pl, plate) + check_content(pl, base[page]) + fb2_host.check_plate(pl)
        problems += check_people(page, texts_of(pl))
        problems += fb2_select.check_touch(pl, F.area, F.overlap, K)
        problems += F.check_meters(pl, plate, atlas)
        if pl.lanes:
            problems += check_lanes(pl, plate, atlas)
        for folder in (OUT, PREVIEWS):
            plate.save(os.path.join(folder, f"plate-{page}.png"))
        replace, own = {}, {}
        for name, c in pl.comps.items():
            if "replaces" in c or "own" in c:   # the component's new picture is the plate under it
                png = f"pic-{page}-{name}.png"
                plate.crop(F.area(c)).save(os.path.join(OUT, png))
                if "own" in c:
                    own[name] = "out/" + png
                else:
                    replace[c["replaces"]] = "out/" + png
        again = {}
        if hasattr(pl, "again"):                # its own buttons look different after a tap: cut from a plate with that look
            other, rest = staged(pl.again())[1], plate.copy()
            for name in own:
                png, box = f"pic-{page}-{name}-again.png", F.area(pl.comps[name])
                other.crop(box).save(os.path.join(OUT, png))
                again[name] = "out/" + png
                rest.paste(other.crop(box), box[:2])
            if rest.tobytes() != other.tobytes():
                problems.append(f"{page}: more than its buttons changes with a tap")
        view = F.preview(pl, plate, atlas)
        stills.append((page, Player(pl, view, atlas).tick(LAP // 11, pl.sample)))
        stills[-1][1].save(os.path.join(PREVIEWS, f"preview-{page}.png"))
        ticks = [i * LAP // 6 for i in range(6)]
        F.sheet([(f"{page}   tick {t} of {LAP}   {t * F.FX_MS / 1000:.1f} s",
                  Player(pl, view, atlas).tick(t, pl.sample)) for t in ticks],
                os.path.join(PREVIEWS, f"preview-anim-{page}.png"), cols=3)
        if page == "MMDVM":
            clock_sheet(pl, plate, atlas)
        rows += F.field_rows(pl)
        runs += scroll_rows(pl)
        cuts += [f"- {page}: {txt}" for txt in pl.cut]
        pages[page] = {
            "bg": all((c["w"], c["h"]) != (DW, DH) for c in pl.comps.values()),
            "plate": f"out/plate-{page}.png", "replace": replace, "lap": page,
            "own": own, "again": again, "tints": getattr(pl, "tints", {}), "touch": getattr(pl, "touch", {}),
            **({"answer": {**pl.answer, "empty": pack.crop(pl.answer["empty"])}} if hasattr(pl, "answer") else {}),
            "meters": {field: {lit: F.meter_crops(*at, lit) for lit in sorted({0, *F.METER.values()})}
                       for field, at in pl.meters.items()},
            "components": {n: {k: v for k, v in c.items() if k not in F.META}
                           for n, c in pl.comps.items()}}
    F.sheet(stills, os.path.join(PREVIEWS, "preview-all.png"))
    jobs = []
    for name, parts in scenes.items():
        cast = []
        for page, texts, ticks in parts:
            problems += check_people(name, texts.values())
            pl, plate = built[page]
            cast.append((pl, view_with(pl, plate, atlas, texts), {**pl.sample, **texts}, atlas, ticks))
        jobs.append((cast, name))
    movies(jobs)
    shutil.copy(os.path.join(PREVIEWS, "home-anim.gif"),
                os.path.join(PREVIEWS, "preview-anim.gif"))             # its name in all themes

    with open(os.path.join(F.TOOLS, "fields.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {size_cfg.RENDER}: live fields on the {DW}x{DH} screen\n\n"
                 "Written by the generator, measured with the panel's own fonts.  Boxes are\n"
                 "x,y wxh in pixels; the last column is the longest text that was tested.\n\n"
                 "| Page | Field | Shows | Box | Font | Longest text tested |\n"
                 "|---|---|---|---|---|---|\n" + "\n".join(rows)
                 + "\n\n## Fields whose text runs when it is too long\n\n"
                 "Up to `Surely fits` characters it stands still whatever it says.  Above that it runs in\n"
                 "Roboto Mono (count); in Jost only if the width that the panel adds up is more than the\n"
                 "box (width).  The room is what the field takes; a letter that is not ASCII takes two bytes.  The other fields cannot get too long, see `FIXED` in fb2_scroll.py.\n\n"
                 "| Page | Field | Shows | Surely fits | Rule | Room, bytes |\n"
                 "|---|---|---|---|---|---|\n" + "\n".join(runs)
                 + "\n\n## Lettering left out because it would be too small to read\n\n"
                 + ("\n".join(cuts) or "None.") + "\n")
    neons = {page: [neon.layout() for neon in pl.neon] for page, (pl, _) in built.items() if pl.neon}
    doc = {
        "name": size_cfg.RENDER, "model": size_cfg.MODEL, "rotation": size_cfg.ROTATION,
        "size": [DW, DH], "flag": list(F.FLAG), "palette": P,
        "notes": [
            "Generated; read by apply_fb2.py.  Paths are relative to this folder.",
            "bg=true: insert the plate as a full-page picture, first (bottom) component.  MMDVM",
            "and WPSD have p0 for that.  replace: overwrite these pictures in place.  New ones go",
            "to the end of the list, the flag code uses raw picture indexes.  own: new pictures",
            "too, of the buttons on pages that src35 does not have, and of new ones on Info.  again: what",
            "those wear after a first tap, see fb2_restart.py.",
            "tints: text fields whose colour goes with what they say: text -> colour.",
            "touch: places that open a page or turn a wheel, x, y, w, h; see fb2_select.py.",
            "answer: a badge in the footer that shows the text of a hidden field in the place of its lettering: the",
            "field, the box of the badge, the crop of the atlas with nothing in it, font and colours of the text.",
            "new=true components do not exist in src35.  hidden ones have pco == bco.",
            "laps: per page its lanes.  steps: per tick of fxtimer the crops xpic paints; `lap` ticks",
            "are counted, a lane with fewer steps goes round more often.  Crops are",
            "x,y,w,h,source x,source y in `atlas`, which the panel has in sheets of `sheet` rows, one",
            "picture each.  gate: the light runs while this field shows",
            "something other than `idle`, or while one of several fields shows anything; plain: the crops",
            "that put the border back afterwards.  A lane with a gate and only one step does not move: the",
            "border is painted when the gate opens and when it closes.",
            "tube: a light on the border of a box; where it is at the first two ticks, for the tests.",
            "still: per page the tubes without a light.  They are on the plate, for the tests as well.",
            "meters: per RSSI field and number of lit segments the crops of its bar.  meter: first",
            "digits of the RSSI text -> lit segments.",
            "neon: per page the fields in neon.  fonts: from the weakest glow to the strongest; hot: the",
            "font of the hot middle; color, hot_color: of the tube and of that middle.  They all breathe",
            "in step, but for the steady ones, which have one font.  The `fonts` of the whole file: all of the project, with the letters of fb2_fonts.py.",
            "scroll: per page the fields whose text runs if it has more characters than `limit` and",
            "is wider than `w` in `font`;",
            "room: length of the text component that runs, in characters."],
        "blank_flag": "out/pic-flag-blank.png",
        "fonts": fb2_fonts.files_for(
            {c["font"] for pl, _ in built.values() for c in pl.comps.values() if "font" in c}
            | {pl.answer["font"] for pl, _ in built.values() if hasattr(pl, "answer")}
            | {name for fields in neons.values() for neon in fields for name in (*neon["fonts"], neon["hot"])}),
        "anim": {"atlas": "out/pic-anim.png", "sheet": SHEET, "ms": F.FX_MS, "lap": LAP, "idle": IDLE, "meter": F.METER,
                 "laps": {page: [{"name": lane.name, "gate": lane.gate, "steps": lane.steps,
                                  "plain": lane.plain if lane.gate else [],
                                  **({"tube": lane.layout()} if isinstance(lane, Lane) and not isinstance(lane, Still) else {})}
                                 for lane in pl.lanes if lane.steps] for page, (pl, _) in built.items()},
                 "still": {page: {lane.name: lane.tube() for lane in pl.lanes if isinstance(lane, Still)}
                           for page, (pl, _) in built.items()},
                 "scroll": {page: pl.scroll for page, (pl, _) in built.items()}, "neon": neons},
        "pages": pages,
    }
    with open(os.path.join(F.TOOLS, layout_name), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
    print(f"{size_cfg.RENDER}: wrote {layout_name}, fields.md, out/ and ../previews/")
    print(f"atlas: {atlas.width}x{atlas.height}, {len(pack.pieces)} pieces")
    for line in cuts:
        print("note: left out", line[2:])
    for p in problems:
        print("WARN", p)
    print("checks:", "OK" if not problems else f"{len(problems)} warning(s)")
    return problems
