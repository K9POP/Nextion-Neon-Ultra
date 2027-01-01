"""The globe of fb2: the Earth in the footer and on the boot page, turning, with a light behind it.

It takes the place of F.globe() of the kit, in the same size and colours.  The Earth is seen from a
little north of the equator; coarse outlines of the continents and some meridians go round with it, from
west to east.  A turn takes TURN ticks of fxtimer, like a lap of the lights, so it needs no counter of
its own.  The light behind it comes out all round its edge and fades; it breathes with the neon, which
goes round twice in a turn.  Globe and light are a `Frames` (fb2_trials.py) in pl.lanes: one piece of the
atlas per tick.
"""
import math
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw

import fb2_fx
import fb2_trials
import fb_plate as F
from fb_plate import DH, DW, S, lw, mix, rgb

TURN = fb2_fx.TURN              # ticks of a turn: 44, 8.8 s
SEA, LAND, ICE, GRID, RIM = "#1060C8", "#30B048", "#D8E8F8", "#5098E8", "#80C0F8"
VIEW = 18                       # latitude the Earth is seen from, degrees
START = -30                     # longitude in the middle at tick 0: the Atlantic, land on both sides
MERIDIANS = 45                  # degrees between two of them
FINE = 6                        # samples per pixel and direction
LIGHT, WHITE = "#48B0F8", "#D8F0F8"     # the light behind the globe, and at its edge, where it is strongest
SPREAD = 8                      # how far it goes, for a globe of 24 px

# Outlines as longitude, latitude; coarse, a pixel in the footer is five degrees wide or more.
CONTINENTS = (
    ((-166, 66), (-156, 71), (-125, 70), (-95, 72), (-80, 72), (-62, 58), (-55, 50), (-66, 44), (-75, 37),
     (-81, 26), (-85, 30), (-97, 26), (-95, 17), (-84, 10), (-79, 8), (-92, 14), (-105, 20), (-115, 31),
     (-124, 41), (-125, 49), (-138, 59), (-155, 58)),                                   # North America
    ((-79, 8), (-62, 10), (-50, 1), (-35, -6), (-39, -16), (-48, -27), (-58, -36), (-66, -47),
     (-70, -55), (-75, -48), (-71, -30), (-71, -17), (-81, -5)),                        # South America
    ((-17, 15), (-16, 24), (-6, 35), (10, 37), (20, 32), (32, 31), (43, 12), (51, 11), (40, -4),
     (40, -16), (33, -27), (20, -35), (13, -20), (9, 0), (8, 5), (-8, 5)),              # Africa
    ((-9, 37), (-9, 43), (-2, 48), (8, 54), (6, 60), (18, 69), (28, 71), (45, 67), (70, 73), (105, 77),
     (140, 73), (180, 68), (162, 58), (156, 52), (142, 59), (135, 45), (128, 36), (121, 30), (108, 20),
     (105, 9), (99, 12), (92, 22), (80, 8), (73, 19), (66, 25), (57, 26), (59, 22), (45, 13), (35, 28),
     (36, 36), (27, 37), (22, 37), (15, 41), (4, 43), (-1, 37)),                        # Europe, Asia
    ((96, 5), (106, -6), (118, -9), (140, -8), (150, -10), (132, 0), (118, 6), (108, 2)),   # Indonesia
    ((114, -22), (130, -12), (142, -11), (153, -27), (148, -38), (138, -34), (116, -35)))   # Australia
GREENLAND = (-55, 80), (-25, 82), (-22, 70), (-43, 60), (-53, 67)
ANTARCTICA = -70                # ice south of it


@lru_cache(maxsize=None)
def world():
    """The Earth as a flat map, two pixels per degree: 0 sea, 1 land, 2 ice."""
    im = Image.new("L", (720, 360), 0)
    d = ImageDraw.Draw(im)
    for value, shapes in ((1, CONTINENTS), (2, (GREENLAND,))):
        for shape in shapes:
            d.polygon([((lon + 180) * 2, (90 - lat) * 2) for lon, lat in shape], fill=value)
    d.rectangle((0, (90 - ANTARCTICA) * 2, 720, 360), fill=2)
    return im.load()


@lru_cache(maxsize=None)
def sphere(size):
    """The samples of a globe `size` pixels wide, row by row: None beside it, "rim", or the latitude, the
    longitude from the middle, and how squarely it is seen (1 in the middle)."""
    n, tilt, out = size * FINE, math.radians(VIEW), []
    edge = 1 - 2 * 0.9 / size               # the rim is 0.9 px wide
    for j in range(n):
        for i in range(n):
            x, y = (2 * i + 1) / n - 1, 1 - (2 * j + 1) / n
            far = math.hypot(x, y)
            if far >= 1:
                out.append(None)
            elif far > edge:
                out.append("rim")
            else:
                z = math.sqrt(1 - far * far)
                up, front = y * math.cos(tilt) + z * math.sin(tilt), z * math.cos(tilt) - y * math.sin(tilt)
                out.append((math.degrees(math.asin(max(-1, min(1, up)))),
                            math.degrees(math.atan2(x, front)), z))
    return out


@lru_cache(maxsize=None)
def disc(size):
    """How much of every pixel the globe covers."""
    n = size * FINE
    return Image.frombytes("L", (n, n), bytes(0 if at is None else 255 for at in sphere(size))).resize(
        (size, size), Image.BOX)


@lru_cache(maxsize=None)
def picture(size, tick):
    """The globe at a tick, on black."""
    middle, land, n = START - 360 * tick / TURN, world(), size * FINE
    sea, green, ice, grid, rim, back = map(rgb, (SEA, LAND, ICE, mix(SEA, GRID, 0.75), RIM, "#000000"))
    dots = []
    for at in sphere(size):
        if at is None:
            dots.append(back)
        elif at == "rim":
            dots.append(rim)
        else:
            lat, east, z = at
            lon = (middle + east) % 360
            kind = land[int(((lon + 180) % 360) * 2) % 720, min(359, int((90 - lat) * 2))]
            # a line is some 0.7 px wide in the middle of the globe, and like the land narrower at its side
            off = abs((lon + MERIDIANS / 2) % MERIDIANS - MERIDIANS / 2) * math.cos(math.radians(lat))
            colour = (green, ice)[kind - 1] if kind else grid if off < 40 / size else sea
            light = 0.72 + 0.28 * z                     # round: darker towards the edge
            dots.append(tuple(round(v * light) for v in colour))
    im = Image.new("RGB", (n, n))
    im.putdata(dots)
    return im.resize((size, size), Image.BOX)


def lit_ground(ground, x, y, size, strength):
    """What is behind the globe, in the light that comes from there.  x, y: its middle in the picture.  The
    light is added, so the slogan beside the globe stays as bright as it was."""
    out, px, spread = ground.copy(), ground.load(), SPREAD * size / 24
    dots = out.load()
    for j in range(ground.height):
        for i in range(ground.width):
            far = max(0, math.hypot(i + 0.5 - x, j + 0.5 - y) - size / 2) / spread     # 0 at the edge of the globe
            if far < 1:
                light = strength * (0.25 * math.exp(-(far / 0.25) ** 2) + 0.7 * (1 - far) ** 1.4)
                tint = rgb(mix(LIGHT, WHITE, max(0, 1 - 3 * far)))
                dots[i, j] = tuple(round(p + (255 - p) * light * t / 255) for p, t in zip(px[i, j], tint))
    return out


def globe(pl, x, y, k=1.0):
    """The turning globe, 24 px wide, with its middle on x, y, instead of F.globe(), and the light behind
    it, on what the plate has there."""
    left, top, wide, high = F.rect(x - 12 * k, y - 12 * k, 24 * k, 24 * k)
    size, spread = min(wide, high), lw(SPREAD * k)
    left, top = left + (wide - size) // 2, top + (high - size) // 2
    x0, y0, x1, y1 = max(0, left - spread), max(0, top - spread), min(DW, left + size + spread), min(DH, top + size + spread)
    ground = pl.im.crop((x0 * S, y0 * S, x1 * S, y1 * S)).resize((x1 - x0, y1 - y0), Image.BOX)
    at, strongest = (left - x0, top - y0), max(fb2_trials.GLOWS)
    lit = [lit_ground(ground, at[0] + size / 2, at[1] + size / 2, size, glow / strongest) for glow in fb2_trials.GLOWS]
    around = Image.new("L", ground.size, 255)
    around.paste(ImageChops.invert(disc(size)), at)

    def look(tick, rest=None):
        earth = Image.new("RGB", ground.size)
        earth.paste(picture(size, tick), at)
        behind = lit[fb2_trials.PULSE[tick % fb2_trials.ROUND]]
        return ImageChops.add(earth, ImageChops.multiply(behind, Image.merge("RGB", [around] * 3)))
    pl.im.paste(look(0).resize((ground.width * S, ground.height * S), Image.NEAREST), (x0 * S, y0 * S))
    pl.lanes.append(fb2_trials.Frames("globe", (x0, y0, x1 - x0, y1 - y0), RIM, look, lap=TURN))
