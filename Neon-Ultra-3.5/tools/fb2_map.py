"""The page Map: where a caller is, seen from the hotspot, with an arc in neon between the two.  A tap on a row of Last
Callers opens it, a tap anywhere on it goes back.

The panel can look up nothing and knows no map.  It shows at once who it is about, from the row, and sends the helper of the
hotspot, ../host/neon-ultra, the command `caller`, with the number of the row and the callsign.  The helper finds out where the
caller is, chooses the map, and works out everything that needs an angle; it sends a few texts, because every command
takes time on the way:

    NUMS     all numbers, in fixed places, see NUMBERS: which map, both ends of the arc, places of the labels, colours
    LETTERS  the map itself: 24 letters of the map font (fb2_earth.py), four layers of 3 x 2
    SUN      where it is day: for every band of BAND rows from where to where, and the twilight there
    TOWN_A, TOWN_B, FAR   the labels
    GO       the number of the row: draw.  The number plus REFUSED: there is no map, SAY tells why

The panel draws it, in this order: the ground; land, borders and lights, as they are at night; over them the picture of the
day, band by band, with the twilight on its edges; the arc; the labels; the banner.  Nothing on it moves, as the neon on the
home page: the arc is painted once.  Only the two clocks are written again, once a minute.  A country alone has no picture:
its letters have the colours of the day, and a veil lies on the part where it is night.

All of it is painted with xstr on what is there, without a background: the fonts have eight levels, so what is painted
can be soft, or half transparent as the banner is.  small_fonts() draws the fonts for that.

This file has the facts and the panel's code.  The helper has the same numbers; test_map.py compares them.
"""
import os

import numpy as np

import fb2_clock
import fb2_driver
import fb2_fonts
import fb2_select

PAGE, CALLERS = "Map", "Callers"
DW, DH = 480, 320
ROWS = 4                                # of Last Callers
ROW_FIELDS = "ckamrn"                   # its text fields, one of each in every row, and the flag
FLAG = "f"
TOUCH = "see{}"                         # touch areas of the rows
COMMAND = "caller {} "                  # and what they send, with the callsign behind it

# ---------------------------------------------------------------- what the helper writes ----
NUMS, LETTERS, SUN, TOWN_A, TOWN_B, FAR, SAY, GO = (
    "mapnum", "mapabc", "mapsun", "mapta", "maptb", "mapfar", "mapsay", "mapgo")
REFUSED = 10                            # GO: so much more than the row if there is no map
GLOBE, STATES, DAY, NIGHT, BOTH = range(5)      # kinds of map; the last three: a country alone, by day, by night, or half
# The numbers and how many digits each has.
NUMBERS = {
    "build": 5,                         # of the maps, fb2_earth.py: panel and helper must have the same
    "kind": 1, "pic": 2,                # which of the pictures of the day, counted from the first
    "land": 5, "tone": 5,               # colours of a country by day
    "ax": 3, "ay": 3, "bx": 3, "by": 3,             # the ends of the arc: the hotspot, the caller
    "cx": 4, "cy": 4,                   # what it bends towards, CURVE more than it is
    "n": 3,                             # steps of the arc
    "sure": 1,                          # whether the place of the caller is known, or only the country or state
    "ban": 3,                           # top of the banner
    "tax": 3, "tay": 3, "taw": 3, "tbx": 3, "tby": 3, "tbw": 3,     # labels of both ends: left, top, width
    "tdx": 3, "tdy": 3, "tdw": 3,       # and that of the distance
    "off": 4}                           # minutes the caller's clock is ahead, LATER more; 0: no clocks
CURVE, LATER = 1000, 2880
LENGTH = sum(NUMBERS.values())
BAND = 5                                # rows of a band
BANDS = DH // BAND
# SUN is a text for each band, with a / behind its first part and behind its second one:
#   from, to     three digits each: where it is day.  If from is not less than to it is day on both sides, and night between them;
#                if to is 0 it is night everywhere
#   shades       the twilight that begins at from, a letter for every CELL pixels
#   at, shades   the same from another place on, where it is cut off at to; or nothing
# Such a letter gets darker or brighter from one side to the other, from 0 to DARKEST: it is SHADES[8 x that at its left + that at
# its right].
CELL, DARKEST = 16, 7
SHADES = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-"
SUN_ROOM = 1600
ALL_DAY, ALL_NIGHT = "D", "N"           # SUN if there is no night on the map, or no day
DUSK_HIDES, NIGHT_HIDES = 0.8, 5 / 7     # how much: the darkest of the twilight, and the night of a country alone
TOWN_LETTERS, FAR_LETTERS, SAY_LETTERS = 20, 12, 20

# --------------------------------------------------------------------- how it looks ----
TILE, FIRST_LAYERS = 160, ("land", "tone", "lines", "lights")
GLOBE_LEFT, GLOBE_RIGHT = 80, 400       # columns of a picture of the globe
NIGHT_SEA, NIGHT_LAND, NIGHT_LINE, NIGHT_LIGHT = "#000410", "#082048", "#2870B8", "#F8C868"
DUSK = "#000C30"                        # colour of the twilight: where it ends the day looks as dark as the map of the night
DAY_SEA, DAY_LINE, DAY_TOWN = "#082868", "#78D8F8", "#D0CC98"
ARC, ARC_HOT = "#F838A8", "#F8D0F0"     # as the credit on Info
MINE, THEIRS, CLOCK = "#28C8F8", "#F8E038", "#38F868"
CHIP, CHIP_FAR = "#001028", "#F8C0E8"
VEIL, FRAME = "#000818", "#2878C0"
CALL, CALL_HOT, CALL_BOX = "#C8B418", "#E8E0A0", "#A89010"      # the yellow of the callsigns, less bright than elsewhere
NAME, COUNTRY, HINT = "#F8F8F8", "#A0C0E0", "#80A8D0"

DOT = 23                                # the letters of the arc and its ends are square, their middle is here
CENTRE = DOT // 2
STEP = 2                                # pixels between two dots of the arc; its halo has one third of them
SUBPIXELS = 4                           # a dot can be at every quarter of a pixel, in both directions: so the arc is smooth
CORES, HOTS = "ABCDEFGHIJKLMNOP", "abcdefghijklmnop"    # the letters for that
HALO, SURE, NOT_SURE = "0", "1", "2"

BANNER = 6, 468, 62                     # left, width, height
BANNER_TOPS = 4, 129, 254
FLAG_AT = 8, 6                          # in the banner, 72 x 50 pixels
CALL_AT = 86, 190                       # the box of the callsign: left and width, with the room for its halo
TEXT_AT = 282, 178                      # name, country and distance: left and width in the banner
LONG_NAME = 15                          # letters; a longer name is written smaller
VEIL_LEFT, VEIL_RIGHT, FRAME_LEFT, FRAME_RIGHT, BOX = "ABCDE"

CHIP_HIGH, CLOCK_HIGH = 18, 20          # rows of a label: the town, the clock below it
FAR_HIGH = 24

LOOKING, NOBODY, OTHER_BUILD = "LOOKING...", "NO ANSWER", "UPDATE HELPER"
PATIENCE = fb2_select.PATIENCE           # ticks until NOBODY
BACK = "TAP: BACK"
FONTS = {"map": "the maps", "map-sun": "the twilight", "map-veil": "the night over a country", "map-glow": "the arc", "map-pane": "the banner"}
SMALL, MIDDLE, TITLE = "font-04", "font-05", "font-01"          # fixed width: labels; and clocks; names
PLAIN = "font-00"
CALL_FONT = "neon-call-06-31-2"         # that of Last Callers, with the weakest glow


def made_for(*screen):
    """Whether there is such a page for a screen: only for the one of 3.5" yet."""
    return screen == (DW, DH)


# ------------------------------------------------------------------------ the fonts ----
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def dithered(light):
    """Light from 0 to 1, rows and columns, as the levels of a font; mixed of two levels where it is in between."""
    rows, columns = np.indices(light.shape)
    return np.clip(np.floor(light * 7 + BAYER[rows % 4, columns % 4]), 0, 7).astype(int)


def plain(light):
    return np.clip(np.round(light * 7), 0, 7).astype(int)


def shade_letters(much=1):
    """The twilight.  much: how much the darkest one hides."""
    at = np.tile((np.arange(CELL) + 0.5) / CELL, (BAND, 1))
    return {letter: dithered(((n // 8) * (1 - at) + n % 8 * at) / DARKEST * much) for n, letter in enumerate(SHADES)}


def ring(far, radius, half):
    """A ring, or a disc if half is all of it, with soft edges.  far: how far away every place is from its middle."""
    return np.clip(half - np.abs(far - radius) + 0.5, 0, 1)


def glow_letters():
    fine = 8
    y, x = (np.indices((DOT * fine, DOT * fine)) + 0.5) / fine - 0.5

    def small(light):
        return light.reshape(DOT, fine, DOT, fine).mean(axis=(1, 3))
    out = {}
    for n, (core, hot) in enumerate(zip(CORES, HOTS)):
        far = np.hypot(x - CENTRE - n % SUBPIXELS / SUBPIXELS, y - CENTRE - n // SUBPIXELS / SUBPIXELS)
        out[core], out[hot] = (plain(small((far < radius).astype(float))) for radius in (2.1, 0.95))
    far = np.hypot(x - CENTRE, y - CENTRE)
    dice = np.random.RandomState(7)     # not a pattern: many of these lie on each other, a few pixels apart
    soft = small(0.21 * np.clip(1 - (far / (CENTRE + 0.5)) ** 2, 0, 1) ** 1.6)
    out[HALO] = np.clip(np.floor(soft * 7 + dice.uniform(0, 1, soft.shape)), 0, 7).astype(int)
    glow = 0.34 * np.clip(1 - far / (CENTRE + 0.5), 0, 1)
    out[SURE] = plain(np.maximum(small(np.maximum(ring(far, 0, 2.6), ring(far, 6.2, 0.9))), small(glow)))
    broken = (np.arctan2(y - CENTRE, x - CENTRE) / np.pi * 4) % 1 < 0.62
    out[NOT_SURE] = plain(np.maximum(small(np.maximum(ring(far, 8.4, 0.9) * broken, ring(far, 0, 1.4))), small(glow)))
    return out


def rounded(size, box, radius):
    """How far every pixel is from the edge of a box with round corners, below 0 inside of it."""
    rows, columns = np.indices((size[1], size[0])) + 0.5
    left, top, right, low = box
    x = np.maximum(np.maximum(left + radius - columns, columns - (right - radius)), 0)
    y = np.maximum(np.maximum(top + radius - rows, rows - (low - radius)), 0)
    inside = np.maximum(np.maximum(left - columns, columns - right), np.maximum(top - rows, rows - low))
    return np.where((x > 0) & (y > 0), np.hypot(x, y) - radius, np.maximum(inside, -radius * 1.0))


def pane_letters():
    """The banner: what it is made of, in halves; its edge; the box of the callsign, a dim tube with its light around it."""
    _, wide, high = BANNER
    far = rounded((wide, high), (0.5, 0.5, wide - 0.5, high - 0.5), 9)
    veil = plain(np.clip(0.5 - far, 0, 1) * 4 / 7)
    edge = plain(np.clip(1.1 - np.abs(far + 0.6), 0, 1) * 0.72)
    tube = rounded((CALL_AT[1], high), (9, 8, CALL_AT[1] - 9, high - 8), 7)
    near = np.clip(1.6 - np.abs(tube), 0, 1)
    box = np.maximum(near * 0.86, 0.40 * np.exp(-np.maximum(np.abs(tube) - 0.8, 0) / 2.6))
    half = wide // 2
    return {VEIL_LEFT: veil[:, :half], VEIL_RIGHT: veil[:, half:], FRAME_LEFT: edge[:, :half], FRAME_RIGHT: edge[:, half:],
            BOX: dithered(np.where(box < 0.07, 0, box))}


def small_fonts(model):
    """The fonts of this page but that of the maps: name -> file.  model: a panel font, for their heads."""
    out = {}
    for name, letters in (("map-sun", shade_letters(DUSK_HIDES)), ("map-veil", shade_letters(NIGHT_HIDES)), ("map-glow", glow_letters()),
                          ("map-pane", pane_letters())):
        high = len(next(iter(letters.values())))
        letters = {" ": np.zeros((high, 4), int), **letters}
        out[name] = fb2_fonts.zi_file(model, name, high, [
            (ord(ch), levels.shape[1], 0, 0, fb2_fonts.stream_of(levels.ravel().tolist(), levels.shape[1], high, model.rotation))
            for ch, levels in sorted(letters.items())])
    return out


# ----------------------------------------------------------------- the panel's code ----
block = fb2_select.block


def colour(hexa):
    """As the panel has it, RGB565."""
    red, green, blue = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return red >> 3 << 11 | green >> 2 << 5 | blue >> 3


def v(name):
    """A number of the page.  All names begin with map: the helper writes the rows of Last Callers to whatever page is open, so
    this one may have nothing that is called c1."""
    return f"map{name}.val"


SCRAP, STRIP, DOTS, CALLED, NAMED, FROM = "mapscr", "mapstr", "mapdot", "mapcal", "mapnam", "maplan"      # texts of the page
ROW, BACK_AGAIN = "maprow", 9           # integer of program.nx: the row that was tapped; or that the page goes back
WORK = ("draw", "ask", "i", "p", "x", "y", "w", "h", "fr", "to", "u", "l", "r", "q", "t", "nn", "f", "g", "e", "min", "flg", "long")


def digits(source, at, count, to):
    """A number in a text -> a number."""
    return [f"substr {source}.txt,{SCRAP}.txt,{at},{count}", f"covx {SCRAP}.txt,{to},0,0"]


def numbers_code():
    code, at = [], 0
    for name, count in NUMBERS.items():
        code += digits(NUMS, at, count, v(name))
        at += count
    return code + [f"{v('cx')}-={CURVE}", f"{v('cy')}-={CURVE}"]


def layer_code(layer, fonts, ink):
    """One layer of the map, 3 letters above and 3 below.  ink: a colour, or the number that has it."""
    return [line for low in (0, 1) for line in (
        f"substr {LETTERS}.txt,{SCRAP}.txt,{FIRST_LAYERS.index(layer) * 6 + low * 3},3",
        f"xstr 0,{low * TILE},{DW},{TILE},{fonts['map']},{ink},0,0,0,3,{SCRAP}.txt")]


def pieces_code(begin, end, paint):
    """Something from one column to another one, if there is anything between them: paint() with x and w."""
    return [f"{v('x')}={begin}", f"{v('w')}={end}-{begin}", *block(f"{v('w')}>0", *paint)] if paint else []


def sun_code(font, ink, paint):
    """What the sun does to the map, band by band.  font, ink: of the twilight.  paint: a function that gets what a part of the band
    has to be, "day" or "night", and returns the code for it, for w pixels from x on."""
    begin, end, left, right, at = v("fr"), v("to"), v("l"), v("r"), v("q")
    shade = f"xstr {v('x')},{v('y')},{v('w')},{BAND},{font},{colour(ink)},0,0,0,3,"
    day, night = paint("day"), paint("night")
    body = [f"{v('y')}={v('i')}*{BAND}", f"{at}={v('i')}*2", f'spstr {SUN}.txt,{STRIP}.txt,"/",{at}',
            *digits(STRIP, 0, 3, begin), *digits(STRIP, 3, 3, end),
            *block(f"{end}==0", *pieces_code(left, right, night)),
            *block(f"{end}>0&&{begin}<{end}", *pieces_code(left, begin, night), *pieces_code(begin, end, day), *pieces_code(end, right, night)),
            *block(f"{end}>0&&{begin}>={end}", *pieces_code(left, end, day), *pieces_code(end, begin, night), *pieces_code(begin, right, day)),
            f"{v('e')}={right}", *block(f"{begin}<{end}", f"{v('e')}={end}"),
            f"strlen {STRIP}.txt,{v('u')}", *block(
                f"{v('u')}>6", f"{v('u')}-=6", f"substr {STRIP}.txt,{STRIP}.txt,6,{v('u')}", *pieces_code(begin, v("e"), [shade + STRIP + ".txt"])),
            f"{at}++", f'spstr {SUN}.txt,{STRIP}.txt,"/",{at}', f"strlen {STRIP}.txt,{v('u')}", *block(
                f"{v('u')}>3", *digits(STRIP, 0, 3, v("e")), f"{v('u')}-=3", f"substr {STRIP}.txt,{STRIP}.txt,3,{v('u')}",
                *pieces_code(v("e"), end, [shade + STRIP + ".txt"])), f"{v('i')}++"]
    return [f"{v('i')}=0", f"while({v('i')}<{BANDS})", "{", *("  " + line for line in body), "}"]


def map_code(fonts, pictures):
    """The map with day and night.  pictures: numbers of that of the empty space, and of the first one of the day."""
    night = [line for layer, ink in (("land", NIGHT_LAND), ("lines", NIGHT_LINE), ("lights", NIGHT_LIGHT))
             for line in layer_code(layer, fonts, colour(ink))]

    def picture(what):
        """The picture of the day over the map of the night."""
        return [f"{v('t')}={v('x')}-{v('l')}", f"xpic {v('x')},{v('y')},{v('w')},{BAND},{v('t')},{v('y')},{v('p')}"] if what == "day" else []

    def veil(what):
        """The veil of the night over a country in the colours of the day."""
        return [f'xstr {v("x")},{v("y")},{v("w")},{BAND},{fonts["map-veil"]},{colour(NIGHT_SEA)},0,0,0,3,"{SHADES[-1] * (DW // CELL)}"'
                ] if what == "night" else []
    ends = [f"{v('l')}=0", f"{v('r')}={DW}", *block(f"{v('kind')}=={GLOBE}", f"{v('l')}={GLOBE_LEFT}", f"{v('r')}={GLOBE_RIGHT}")]
    return [
        *ends, f"strlen {SUN}.txt,{v('long')}",
        *block(f"{v('kind')}=={GLOBE}", f"pic 0,0,{pictures['space']}"),
        *block(f'{v("kind")}=={STATES}&&{SUN}.txt!="{ALL_DAY}"', f"fill 0,0,{DW},{DH},{colour(NIGHT_SEA)}"),
        *block(f'{v("kind")}=={STATES}&&{SUN}.txt=="{ALL_DAY}"', f"{v('p')}={v('pic')}+{pictures['day']}", f"pic 0,0,{v('p')}"),
        *block(f"{v('kind')}=={NIGHT}", f"fill 0,0,{DW},{DH},{colour(NIGHT_SEA)}", *night),
        *block(f'{v("kind")}<{DAY}&&{SUN}.txt!="{ALL_DAY}"', *night),
        *block(f"{v('kind')}<{DAY}&&{v('long')}>1", f"{v('p')}={v('pic')}+{pictures['day']}", *sun_code(fonts["map-sun"], DUSK, picture)),
        *block(f"{v('kind')}=={DAY}||{v('kind')}=={BOTH}",
               f"fill 0,0,{DW},{DH},{colour(DAY_SEA)}", *layer_code("land", fonts, v("land")), *layer_code("tone", fonts, v("tone")),
               *block(f"{v('kind')}=={DAY}", *layer_code("lines", fonts, colour(DAY_LINE)), *layer_code("lights", fonts, colour(DAY_TOWN))),
               *block(f"{v('kind')}=={BOTH}", *sun_code(fonts["map-veil"], NIGHT_SEA, veil),
                      *layer_code("lines", fonts, colour(DAY_LINE)), *layer_code("lights", fonts, colour(NIGHT_LIGHT))))]


def arc_code(fonts):
    """The arc: soft dots along a curve through three points, first all of the halo, then the tube, then its hot middle.  t runs
    from 0 to n; a place is ((n-t)^2 A + 2t(n-t) C + t^2 B) / n^2, here in quarters of a pixel."""
    def along(axis, to):
        return [f"{to}={v('a' + axis)}*{v('f')}", f"{v('w')}={v('c' + axis)}*{v('g')}", f"{to}+={v('w')}",
                f"{v('w')}={v('b' + axis)}*{v('e')}", f"{to}+={v('w')}", f"{to}={to}*{SUBPIXELS}", f"{to}={to}/{v('nn')}"]

    def walk(step, *paint):
        body = [f"{v('q')}={v('n')}-{v('t')}", f"{v('f')}={v('q')}*{v('q')}", f"{v('g')}={v('q')}*{v('t')}", f"{v('g')}={v('g')}*2",
                f"{v('e')}={v('t')}*{v('t')}", *along("x", v("x")), *along("y", v("y")), *paint, f"{v('t')}+={step}"]
        return [f"{v('t')}=0", f"while({v('t')}<={v('n')})", "{", *("  " + line for line in body), "}"]
    corner = [line for axis in "xy" for line in (f"{v(axis)}={v(axis)}/{SUBPIXELS}", f"{v(axis)}-={CENTRE}")]
    place = f"xstr {v('x')},{v('y')},{DOT},{DOT},{fonts['map-glow']}"
    which = [f"{v('w')}={v('x')}%{SUBPIXELS}", f"{v('h')}={v('y')}%{SUBPIXELS}", f"{v('h')}={v('h')}*{SUBPIXELS}", f"{v('w')}+={v('h')}",
             f"substr {DOTS}.txt,{SCRAP}.txt,{v('w')},1"]
    code = [f"{v('nn')}={v('n')}*{v('n')}", *walk(3, *corner, f'{place},{colour(ARC)},0,0,0,3,"{HALO}"')]
    for letters, ink in ((CORES, ARC), (HOTS, ARC_HOT)):
        code += [f'{DOTS}.txt="{letters}"', *walk(1, *which, *corner, f"{place},{colour(ink)},0,0,0,3,{SCRAP}.txt")]
    ends = [(v("bx"), v("by"), THEIRS, NOT_SURE, f"{v('sure')}==0"), (v("bx"), v("by"), THEIRS, SURE, f"{v('sure')}==1"),
            (v("ax"), v("ay"), MINE, SURE, "")]
    for x, y, ink, letter, when in ends:
        paint = [f"{v('x')}={x}-{CENTRE}", f"{v('y')}={y}-{CENTRE}", f'{place},{colour(ink)},0,0,0,3,"{letter}"']
        code += block(when, *paint) if when else paint
    return code


def chip_code(fonts):
    """The labels: town and clock of both ends, and the distance.  They are not transparent, so a clock can be written again."""
    chip = colour(CHIP)

    def framed(x, y, wide, high, ink):
        return [f"{v('x')}={x}+{wide}", f"{v('x')}--", f"{v('y')}={y}+{high}", f"{v('y')}--", f"draw {x},{y},{v('x')},{v('y')},{ink}"]
    code = []
    for end, town, ink in (("ta", TOWN_A, MINE), ("tb", TOWN_B, THEIRS)):
        x, y, wide = v(end + "x"), v(end + "y"), v(end + "w")
        code += block(f"{wide}>0", f"{v('h')}={CHIP_HIGH}", *block(f"{v('off')}>0", f"{v('h')}+={CLOCK_HIGH}"),
                      f"fill {x},{y},{wide},{v('h')},{chip}",
                      f"xstr {x},{y},{wide},{CHIP_HIGH},{fonts[SMALL]},{colour(ink)},{chip},1,1,1,{town}.txt",
                      *framed(x, y, wide, v("h"), half(ink)))
    x, y, wide = v("tdx"), v("tdy"), v("tdw")
    return code + block(
        f"{wide}>0", f"xstr {x},{y},{wide},{FAR_HIGH},{fonts[MIDDLE]},{colour(CHIP_FAR)},{chip},1,1,1,{FAR}.txt",
        *framed(x, y, wide, FAR_HIGH, half(ARC)))


def half(ink):
    """A colour for the edge of a label: half as bright."""
    return colour("#" + "".join(f"{int(ink[i:i + 2], 16) * 5 // 9:02X}" for i in (1, 3, 5)))


def clock_code(fonts):
    """Both clocks, when the minute is another one.  The caller's is the local one of the hotspot, moved."""
    def write(end, hour, minute):
        x, y, wide = v(end + "x"), v(end + "y"), v(end + "w")
        return [f"un.val={hour}", f"covx un.val,{SCRAP}.txt,2,0", f'{SCRAP}.txt+=":"', f"un.val={minute}",
                "covx un.val,two.txt,2,0", f"{SCRAP}.txt+=two.txt",
                f"{v('x')}={x}+1", f"{v('y')}={y}+{CHIP_HIGH - 2}", f"{v('w')}={wide}-2", *block(
                    # the cell of these letters is higher than its place: it begins above that, but nothing of it is painted there
                    f"{wide}>0", f"fill {v('x')},{v('y')},{v('w')},{CLOCK_HIGH + 1},{colour(CHIP)}", f"{v('y')}-=2",
                    f"xstr {v('x')},{v('y')},{v('w')},24,{fonts[MIDDLE]},{colour(CLOCK)},0,1,1,3,{SCRAP}.txt")]
    return block(f"{v('off')}>0&&clkmo>0", *block(
        f"{v('min')}!=clkmi", f"{v('min')}=clkmi", *write("ta", "clkhh", "clkmi"),
        f"{v('q')}=clkhh*60", f"{v('q')}+=clkmi", f"{v('q')}+={v('off')}", f"{v('q')}={v('q')}%1440",
        f"{v('t')}={v('q')}/60", f"{v('u')}={v('q')}%60", *write("tb", v("t"), v("u"))))


def banner_code(fonts, blank, last):
    """The banner at ban.  blank: number of the picture that is no flag.  last: its last line, a text."""
    left, wide, high = BANNER
    y, call = v("y"), left + CALL_AT[0]
    pane = fonts["map-pane"]
    text, room = left + TEXT_AT[0], TEXT_AT[1]

    def line(down, tall, font, ink, what, align=0):
        """A text, and its shadow first: there may be snow under the banner, or a border across it."""
        return [f"{y}={v('ban')}+{down + 1}", f"xstr {text + 1},{y},{room},{tall},{font},{colour(VEIL)},0,{align},1,3,{what}",
                f"{y}--", f"xstr {text},{y},{room},{tall},{font},{colour(ink)},0,{align},1,3,{what}"]
    code = [f'xstr {left},{v("ban")},{wide},{high},{pane},{colour(VEIL)},0,0,0,3,"{VEIL_LEFT}{VEIL_RIGHT}"',
            f'xstr {left},{v("ban")},{wide},{high},{pane},{colour(FRAME)},0,0,0,3,"{FRAME_LEFT}{FRAME_RIGHT}"',
            f'xstr {call},{v("ban")},{CALL_AT[1]},{high},{pane},{colour(CALL_BOX)},0,0,0,3,"{BOX}"',
            *block(f"{v('flg')}!={blank}", f"{y}={v('ban')}+{FLAG_AT[1]}", f"pic {left + FLAG_AT[0]},{y},{v('flg')}"),
            f"{y}={v('ban')}+{(high - 31) // 2}"]
    code += [f"xstr {call},{y},{CALL_AT[1]},31,{fonts[name]},{colour(ink)},0,1,1,3,{CALLED}.txt"
             for name, ink in ((CALL_FONT + "-0", CALL), (CALL_FONT + "-hot", CALL_HOT))]
    code += [f"strlen {NAMED}.txt,{v('w')}",
             *block(f"{v('w')}<={LONG_NAME}", *line(2, 24, fonts[TITLE], NAME, NAMED + ".txt")),
             *block(f"{v('w')}>{LONG_NAME}", *line(6, 16, fonts[PLAIN], NAME, NAMED + ".txt")),
             *line(26, 16, fonts[PLAIN], COUNTRY, FROM + ".txt"), *line(43, 16, fonts[PLAIN], MINE, last + ".txt"),
             *line(43, 16, fonts[PLAIN], HINT, f'"{BACK}"', 2)]
    return code


def events(fonts, pictures, blank, build):
    """The events of the page: name -> code.  fonts: name -> number.  pictures: numbers of space and of the first day.
    blank: number of the empty flag.  build: number of the maps."""
    load = [f"{v('ask')}={PATIENCE}", f'{SAY}.txt="{LOOKING}"', f"{v('ban')}={BANNER_TOPS[2]}", f"{v('draw')}=1"]
    for row in range(1, ROWS + 1):
        load += block(f"{ROW}=={row}", f"{CALLED}.txt={CALLERS}.c{row}.txt", f"{NAMED}.txt={CALLERS}.n{row}.txt",
                      f"{FROM}.txt={CALLERS}.k{row}.txt", f"{v('flg')}={CALLERS}.{FLAG}{row}.pic")
    answer = block(
        f"{GO}.val>0", f"{v('q')}={GO}.val", f"{GO}.val=0",
        *block(f"{v('q')}=={ROW}", f"{v('ask')}=0", *digits(NUMS, 0, NUMBERS["build"], v("build")), f"{v('draw')}=2",
               *block(f"{v('build')}!={build}", f'{SAY}.txt="{OTHER_BUILD}"', f"{v('ban')}={BANNER_TOPS[2]}", f"{v('draw')}=1")),
        f"{v('q')}-={REFUSED}", *block(f"{v('q')}=={ROW}", f"{v('ask')}=0", f"{v('ban')}={BANNER_TOPS[2]}", f"{v('draw')}=1"))
    wait = block(f"{v('ask')}>0", f"{v('ask')}--", *block(f"{v('ask')}==0", f'{SAY}.txt="{NOBODY}"', f"{v('draw')}=1"))
    draw = [*block(f"{v('draw')}==1", f"{v('draw')}=0", f"{v('off')}=0", f"pic 0,0,{pictures['space']}", *banner_code(fonts, blank, SAY)),
            *block(f"{v('draw')}==2", f"{v('draw')}=0", *numbers_code(), *map_code(fonts, pictures), *arc_code(fonts),
                   *chip_code(fonts), *banner_code(fonts, blank, FAR), f"{v('min')}=99")]
    return {f"{PAGE}.load": ["fxtimer.tim=200", *load],
            "fxtimer.timer": [*fb2_clock.hidden_code(), *answer, *wait, *draw, *clock_code(fonts)],
            "mapback.up": [f"{ROW}={BACK_AGAIN}", f"page {CALLERS}"]}


def components(space):
    """The components of the page.  space: name of the picture on it before anything is drawn."""
    def text(name, maxl):
        return {"name": name, "type": "variable", "sta": 1, "txt": "", "txt_maxl": maxl}
    room = {NUMS: LENGTH, LETTERS: 24 * 3, SUN: SUN_ROOM, TOWN_A: TOWN_LETTERS * 2, TOWN_B: TOWN_LETTERS * 2, FAR: FAR_LETTERS,
            SAY: SAY_LETTERS, SCRAP: 12, STRIP: 6 + DW // CELL, DOTS: len(CORES), CALLED: 10, NAMED: 44, FROM: 16}
    numbers = [GO, *(f"map{name}" for name in (*NUMBERS, *WORK))]
    return [{"name": "bg", "type": "picture", "x": 0, "y": 0, "w": DW, "h": DH, "pic": space},
            {"name": "fxtimer", "type": "timer"},
            *(text(name, maxl) for name, maxl in room.items()),
            *({"name": name, "type": "variable", "sta": 0, "val": 0} for name in numbers),
            *fb2_clock.hidden_variables(), *fb2_driver.variables(),
            *fb2_select.touch_areas({"mapback": (0, 0, DW, DH)}), fb2_driver.touch_area()]


# ------------------------------------------------------------------- on Last Callers ----
def row_fields(row):
    return [f"{field}{row}" for field in ROW_FIELDS]


def callers_events(blank):
    """What is new on Last Callers.  Its rows are global now, so that this page can read them, and so that they are there again
    when it goes back; whenever else that page opens they are empty at first, as before."""
    clear = [line for row in range(1, ROWS + 1) for line in (*(f'{name}.txt=""' for name in row_fields(row)), f"{FLAG}{row}.pic={blank}")]
    out = {f"{CALLERS}.load": [*block(f"{ROW}!={BACK_AGAIN}", *clear), f"{ROW}=0"]}
    for row in range(1, ROWS + 1):
        out[TOUCH.format(row) + ".up"] = block(
            f'c{row}.txt!=""', f"{ROW}={row}", *fb2_select.command_code(COMMAND.format(row) + f"{{c{row}}}"), f"page {PAGE}")
    return out


def program_line():
    return f"int {ROW}=0"


def write_fonts(model, folder):
    """Write the small fonts.  Returns the files of all fonts of the page, that of the maps too: name -> path."""
    for name, data in small_fonts(model).items():
        with open(os.path.join(folder, name + ".zi"), "wb") as fh:
            fh.write(data)
    return {name: os.path.join(folder, name + ".zi") for name in FONTS}
