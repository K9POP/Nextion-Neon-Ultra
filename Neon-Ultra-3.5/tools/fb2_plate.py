#!/usr/bin/env python3
"""fb2 theme: the "Digital Hotspot" dashboard, for every screen size.  It has the ten pages of the
base and some of its own: Callers, who was heard last, and a selector for each mode with reflectors or
talkgroups, see fb2_select.py.

Usage:  python3 build.py       in tools/ of the folder to build: this script, then the patcher
        python3 fb2_plate.py   plates, previews and layout of the 3.5" build only
Writes the same files as fb1 (see fb_plate_all.py there); the layout is called fb2_layout.json.

What fb2 has in common with fb1 comes from fb1/tools: the kit (fb_plate.py), and the texts of the
host, the footers and the Info page (fb_plate_all.py).  Its own are the mode tiles, on the home page
with the logos of the modes, the MODE band under the top box, the titles in steel, the clock in the top
box, the callsigns in neon, the lights, the home page and the boot page.

All coordinates are design units, the pixels of the 3.5" build.
"""
import os
import sys
from functools import partial
from types import SimpleNamespace

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fb1", "tools"))

import fb2_clock                                                # noqa: E402
import fb2_fx                                                   # noqa: E402
import fb2_globe                                                # noqa: E402
import fb2_host                                                 # noqa: E402
import fb2_map                                                  # noqa: E402
import fb2_restart                                              # noqa: E402
import fb2_select                                               # noqa: E402
import fb2_temp                                                 # noqa: E402
import fb2_trials                                               # noqa: E402
import fb_plate as F                                            # noqa: E402
import fb_plate_all as A                                        # noqa: E402
from fb2_fx import Lane, Still, c565                            # noqa: E402
from fb2_sizes import LARGE, SMALL, above, legible, under       # noqa: E402
from fb_plate import C, HIDDEN, P, PIC, Pen, Plate, mix, rgb    # noqa: E402
from PIL import Image, ImageDraw                                # noqa: E402

LAYOUT = "fb2_layout.json"
# The only two places where the callsign may stand, on Info and on the boot page, see F.check_content()
F.CREDIT, F.BOOT_CREDIT = "Designed by K9POP", "a design by K9POP"
THEME = "Neon Ultra"            # the name of the theme, on the boot page
NOTICE = "WORK IN PROGRESS — some features may or may not work"     # there as well, on the plate
INK = A.INK                     # the colour of a mode is mixed into this
ACC = {"DMR": "#38B4F8", "DStar": "#B878F8", "YSF": "#F8A838", "P25": "#F85050",
       "NXDN": "#38D8C8", "POCSAG": "#F8D838", "M17": "#F83030"}
# Colours of fb2 in the palette of the kit: the brightest tint of the RX and TX boxes.
P.update(rx_glow="#107030", tx_glow="#981818")
# The hot middle of the neon texts and of the RX and TX boxes, by the colour of their tube.
HOT = {"rx": "#B0F8B8", "tx": "#F8B0A8", "yellow": "#F8FCC8"}
HOT_PILL = {A.PILLS["Unlink Reflector"]: "#F8E0B0", A.PILLS["Last Heard"]: "#F8FCC8",
            A.PILLS["Info"]: "#C8ECF8", F.BUTTONS["home"]: "#C8ECF8", P["rx"]: HOT["rx"]}
SUB = {"DMR": "TIER II", "DStar": "ICOM DV", "YSF": "C4FM", "P25": "PHASE 1", "NXDN": "6.25 kHz",
       "POCSAG": "DAPNET", "M17": "OPEN"}       # facts about the mode, not readings
# Official logos for the tiles of the home page, see logos/SOURCES.md; prepare.py there makes them
# ready.  D-STAR, P25 and POCSAG have none and keep their lettering.
LOGOS = {key: os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos", f"tile-{key}.png")
         for key in ("DMR", "YSF", "NXDN", "M17")}
# A logo that does not say how the mode is called gets its name as well: x and y of its middle on the
# tile, in the place the logo leaves free, and its size.
LOGO_NAME = {"YSF": (69.5, 14.5, 19)}
BLUE = P["blue"]                # the tubes round MMDVM and round the tiles of the home page
BORDER = 3                      # width of every tube
SHINE = 5                       # how far the halo goes round a tile: they are small and close together
BADGE_PX = 14.5                 # size of the name of the mode in the footer
SMALL_BADGE, UNLINK_BADGE = A.BADGE, (5, 287, 118, 31)      # POCSAG; pages with a caller
RX_W, RX_H = 188, 80            # the RX and TX boxes, as wide as the longest frequency needs
# Rows of the home page: top of RX and TX, top of the panels below them, and height of their title strips; that of
# DIGITAL MODES is higher, because its frame is wider.
RX_Y, LOW, HEAD, MODES_HEAD = 47, 130, 17, 20
# Fields the host sends to MMDVM that the page does not show: owner call with ID, CPU clock, load
# average, disk free and location.  They stay on the page, hidden, so the host can go on writing them.
# So does the clock t2, which the panel shows in parts, see fb2_clock.py; the temperature, see fb2_temp.py; and the owner's
# call and the frequencies, t4, t30 and t32, which it shows in fields that are drawn only when they change, see fb2_trials.py.
PARKED = ("t0", "t2", "t21", "t22", "t23", "t31", *fb2_trials.STEADY.values())
UNREAD = ("t0", "t21", "t22", "t23", "t31")     # the panel does not read these either: no room for them where memory is short


# ------------------------------------------------------------------- icons ----
def mic(pen, col):
    pen.box(-3, -7, 6, 9, col, r=3)
    pen.arc(0, -2, 6, 15, 165, col, 1.3)
    pen.line([(0, 4), (0, 7)], col, 1.3)
    pen.line([(-3.5, 7), (3.5, 7)], col, 1.3)


# ------------------------------------------------------------------ pieces ----
def logo(pl, key, x, y, w, h):
    """The logo of a mode, as large as it goes into a box, in the middle of it, with the halo of neon in the colour of the
    mode behind it.  The logo itself is not changed."""
    left, top, wide, high = (v * F.S for v in F.rect(x, y, w, h))
    with Image.open(LOGOS[key]) as art:
        scale = min(wide / art.width, high / art.height)
        art = art.convert("RGBA").resize((round(art.width * scale), round(art.height * scale)),
                                         Image.LANCZOS)
    at = left + (wide - art.width) // 2, top + (high - art.height) // 2
    shape = Image.new("L", pl.im.size)
    shape.paste(art.getchannel("A"), at)
    pl.im.paste(rgb(ACC[key]), (0, 0, *pl.im.size), fb2_trials.halo(shape, F.K * F.S))
    pl.im.paste(art, at, art)


def tile_box(pl, x, y, w, h, col, edge=1.4, light=False):
    """The box of a tile that is on.  light: its border is a tube, which needs no line of shine below it."""
    pl.box(x, y, w, h, mix(col, INK, 0.84), col, edge, 6)
    if not light:
        pl.hline(x + 5, y + edge + 1.2, w - 10, mix(col, INK, 0.5))


def lit_tile(pl, name, x, y, w, h, col):
    """The same with a light on its border.  Returns the lane."""
    tile_box(pl, x, y, w, h, col, BORDER, light=True)
    pl.lanes.append(Lane(name, x, y, w, h, col, BORDER, 6, reach=SHINE))
    return pl.lanes[-1]


def neon_tile(pl, name, x, y, w, h, col, rest, gate=None):
    """The same with a tube that stands still, see Still for `rest` and `gate`.  Returns the tube."""
    pl.box(x, y, w, h, mix(col, INK, 0.84), None, 0, 6)
    pl.lanes.append(Still(name, x, y, w, h, col, BORDER, 6, gate=gate, reach=SHINE, rest=rest))
    return pl.lanes[-1]


def neon_frame(pl, name, x, y, w, h, col):
    """A tube that stands still on the border of a panel that is there already."""
    pl.lanes.append(Still(name, x, y, w, h, col, BORDER, 6, reach=SHINE))


def neon_name(pl, word, x, y, w, px, tube):
    """The name of a mode in neon that does not flicker, with its middle on x, y, in the colours of the tube round it."""
    fb2_trials.neon_sign(pl, word, word, (x - w / 2, y - 0.75 * px, w, 1.5 * px), px * F.CAP, tube.color, tube.hot,
                         track=0.4, weight="button", still=True)


def tile(pl, x, y, w, h, key, px=None, on=True, sub=False, neon=False, sub_px=6.5, tall=False, badge=False,
         gate=None):
    """Mode tile, tinted with the colour of the mode, or grey.  sub: a second, small line, if
    this screen has room for it, sub_px high.  neon: name and border are neon, and stand still.  tall: a tile of the
    home page, with the logo of the mode if it has one, and the second line at its lower end.  A logo that does not
    name the mode has the name beside it, see LOGO_NAME.  gate: the field that makes its border as bright as that of
    the mode in use on the other pages.
    badge: the one in the footer of a mode page, which is the button UNLINK."""
    label, col, mid = A.LABEL[key], ACC[key], x + w / 2
    edge = BORDER if neon else 1.4
    room = w - 2 * edge - 3.2
    if not on:
        ink, faint = "#4A5468", "#2E3646"
        pl.box(x, y, w, h, P["dim_fill"], P["dim_bd"], 1, 6)
    else:
        ink, faint = col, mix(col, "#8890A0", 0.45)
        if neon:
            tube = neon_tile(pl, key + (" badge" if badge else " tile"), x, y, w, h, col,
                             fb2_fx.REST if tall else fb2_fx.FULL, gate)
        else:
            tile_box(pl, x, y, w, h, col, edge)
    if sub:
        sub = pl.text(mid, y + (h - 10 if tall else h * 0.77), SUB[key], sub_px, faint, "m",
                      track=0.6, max_w=room, opt=True)
    if not px:
        px = (13 if len(label) < 5 else 10.5) - (0 if w >= 56 else 0.7)
    middle = y + ((h - 9) / 2 if tall and sub else h * 0.4 if sub else h / 2 + 0.5)
    if badge:
        unlink = key in fb2_select.SELECT
        fb2_trials.neon_sign(pl, key, f"UNLINK\n{label}" if unlink else label, None,
                             (12 if unlink else BADGE_PX) * F.CAP, col, tube.hot, track=0.4 if unlink else 0.8,
                             weight="button", pitch=12 if unlink else 0, ring=tube, still=True)
    elif tall and key in LOGOS:
        logo(pl, key, x + edge + 3, middle - 14, w - 2 * edge - 6, 28)
        if key in LOGO_NAME:
            right, down, size = LOGO_NAME[key]
            neon_name(pl, label, x + right, y + down, room / 2, size, tube)
    elif neon and on:
        neon_name(pl, label, mid, middle, room, px, tube)
    else:
        pl.text(mid, middle, label, px, ink, "m", max_w=room)


def home_bar(pl, live):
    """Top box of MMDVM: F.bar() with the logo in steel, the owner's call in neon in the middle, the
    local date and time on the right.  A call of up to 8 characters fits; a longer one runs, see
    fb2_scroll.py.
    Its border is a blue tube, and a light circles in it while at least one mode is linked.  The fields go up to the
    border, so its halo is where they leave room, round the logo above all; the gap below belongs to RX and TX.  The
    tube is wider than the border on the other pages, and the box is as much higher: the clock needs all of its rows."""
    x, y, w, h = F.LANES["bar"]
    h += F.lw(BORDER) - F.lw(2)
    pl.dbox(x, y, w, h, P["bar"])
    pl.lanes.append(Lane("MMDVM box", x / F.SX, y / F.SY, w / F.SX, h / F.SY, BLUE, BORDER, 0, outside=False,
                         gate=tuple(fb2_select.LINK_FIELD.values()), rest=fb2_fx.REST))
    fb2_trials.steel_logo(pl, tight=True)
    for x in (142, 315):
        pl.vline(x, 6, 32, P["line"])
    live("own", *fb2_trials.CALL_BOX, "Jost", 28, "tx", "bar", 1)
    fb2_trials.neon_call(pl)
    fb2_clock.add_clock(pl, pl.sample["t2"])


def lit_frame(pl, x, y, w, h, look, rule, title, sub, sub_w, field):
    """F.frame() with a tint that is brightest at the top and fades into the fill of the box.  It
    ends at `field`, the box of the text on it, which needs the plain fill under it."""
    fill, glow, edge = P[look + "_fill"], P[look + "_glow"], F.lw(BORDER)
    left, top, wide, high = F.rect(x, y, w, h)
    pl.box(x, y, w, h, fill, P[look], BORDER, 8)
    left, top, wide, high = left + edge, top + edge, wide - 2 * edge, high - 2 * edge
    x0, y0, x1, y1 = F.rect(*field)
    x0, y0, x1, y1 = x0 - left, y0 - top, x0 + x1 - left, y0 + y1 - top
    tint = Image.new("RGB", (wide, high))
    px = tint.load()
    for j in range(high):
        for i in range(wide):
            around = max(1 - i / max(1, x0), 1 - (wide - 1 - i) / max(1, wide - x1),
                         1 - (high - 1 - j) / (high - y1))
            at = max(1 - j / y0, 0.55 * around, 0)
            r, g, b = rgb(mix(fill, glow, at))
            px[i, j] = r & ~7, g & ~3, b & ~7           # the panel's own colours
    mask = Image.new("L", (wide * F.S, high * F.S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, wide * F.S - 1, high * F.S - 1), fill=255,
                                           radius=int(8 * F.K * F.S + 0.5) - edge * F.S)
    pl.im.paste(tint.resize(mask.size, Image.NEAREST), (left * F.S, top * F.S), mask)
    mid = y + rule / 2 + 1
    pl.text(x + 9, mid, title, 21, P[look])
    pl.text(x + 40, mid + 1, sub, 9, P["label"], track=1.2, max_w=sub_w)
    F.bars(pl, x + w - 36, mid - 7, P[look], P[look + "_dim"])
    pl.hline(x + 7, y + rule, w - 14, P[look + "_dim"])


def lamp(pl, x, y, col, on=True):
    """Dot under a mode tile."""
    pen = Pen(pl, x, y)
    if on:
        pen.dot(0, 0, 4.4, mix(col, INK, 0.62))
    pen.dot(0, 0, 3, col if on else "#353D4D")


# Instead of the blue chrome.  They shine together, one light falls on both at the same moment.
STEEL = {"logo": fb2_trials.steel_logo, "wordmark": fb2_trials.steel}


def title_bar(pl, title, sub, accent, px):
    """The top box of all pages but MMDVM and WPSD: steel, and the clock where the home page has it."""
    A.title_bar(pl, title, sub, accent, px, **STEEL,
                corner=partial(fb2_clock.add_clock, clock=A.HOME_SAMPLE["t2"]))


def mode_bar(pl, sub, accent):
    title_bar(pl, "DIGITAL HOTSPOT", sub, accent, 19)


def slogan(pl, top, earth):
    """F.tagline(), the right end of a footer, with its words in neon that flickers with the light of the globe beside
    them.  They end where that begins, 5 px further left than in the kit."""
    fb2_trials.neon_sign(pl, "slogan", "Ham Radio\nConnects the World", (328, top + 4, 117, 30), 11 * F.CAP, P["logo"],
                         c565(mix(P["logo"], "#FFFFFF", 0.65)), track=0.2, pen=-3, weight="button", pitch=14, italic=0.15)
    earth(pl, 465, top + 18)


F.tagline = slogan              # the kit draws the footers of the mode pages and of Info with it


def mode_footer(pl, key):
    """The footer of a mode page; its tile is neon that stands still."""
    A.BADGE = UNLINK_BADGE if key in fb2_select.SELECT else SMALL_BADGE
    A.mode_footer(pl, key, partial(tile, neon=True, badge=True), "SIGNAL", fb2_globe.globe)


def unlink_button(pl, field=None):
    """Touch area over the badge, larger than its picture, and the answer: in a field of its own, whose box is `field`; None:
    on the badge, in the place of its lettering, see badge_code() in fb2_select.py.  Then the field is hidden."""
    say = fb2_select.UNLINK_ANSWER
    pl.touch = {fb2_select.UNLINK_TOUCH: F.rect(0, 283, 126, 37)}
    if field:
        pl.comps[say] = C(*field, "Jost", 16, "amber", "panel", 2, txt_maxl=fb2_select.HOME_MAXL)
    else:
        pl.comps[say] = HIDDEN(157, 314, "panel", 6, txt_maxl=fb2_select.HOME_MAXL)
        pl.parked = (say,)
        x, y, w, h = UNLINK_BADGE       # the font is that of a field in there, 3 px from the tube on the left and on the right
        spot = SimpleNamespace(name=pl.name, sample={}, worst={say: fb2_select.UNLINK_WORST}, probs=pl.probs, comps={
            say: C(x + BORDER + 3, y + BORDER, w - 2 * BORDER - 6, h - 2 * BORDER, "Jost", 16, "amber", "panel", 1)})
        F.fit(spot)
        pl.answer = {"field": say, "badge": pl.name + " badge", "font": spot.comps[say]["font"], "color": P["amber"],
                     "fill": mix(ACC[pl.name], INK, 0.84)}
    pl.sample = {**pl.sample, say: ""}
    pl.worst = {**pl.worst, say: fb2_select.UNLINK_WORST}


def host_clock(pl, x, y):
    """A hidden t2 for the clock of the host, see HOST_WRITES in fb2_clock.py."""
    pl.comps["t2"] = HIDDEN(x, y, "panel", txt_maxl=A.HOME_MAXL["t2"])


def lit_box(pl, name, x, y, w, h, fill, color, gate=None, r=8):
    """A box with a light on its border, like RX and TX.  gate: the field that switches it on.  Smaller
    radius on the small screens: the corner would reach the fields in the box."""
    r = min(r, 7) if F.K < 0.8 else r
    edge = int(BORDER * F.K + 0.01) / F.K       # whole pixels, rounded down: fields are close to it
    pl.box(x, y, w, h, fill, color, edge, r)
    pl.lanes.append(Lane(name, x, y, w, h, color, edge, r, gate=gate))


def call_sign(pl, field):
    """A callsign in the yellow neon of the last caller on the home page."""
    fb2_trials.neon_text(pl, field, HOT["yellow"], track=2)


def neon_label(pl, word, box, px, col):
    """The words of a pill in neon.  Their weakest glow is in the picture of the button, so a press shows it
    until the next tick of fxtimer paints the right one over it."""
    fb2_trials.neon_sign(pl, word.replace("\n", " "), word, box, px * F.CAP, col, HOT_PILL[col], track=0.4,
                         weight="button", pitch=px)


def band(pl, key, divider):
    """Row under the top box: MODE: <name>, in neon that stands still, and right of the divider the destination."""
    pl.box(2, 48, 476, 36, P["panel"], P["line"], 1, 6)
    x = 48 if pl.text(10, 66, "MODE:", 9.5, P["label"], track=1, max_w=36, opt=True) else 10
    fb2_trials.neon_sign(pl, key, A.LABEL[key], (x - 6, 50, divider - x + 4, 32), 17 * F.CAP, ACC[key],
                         c565(mix(ACC[key], "#FFFFFF", 0.65)), pen=6, weight="button", italic=0.1, still=True)
    pl.vline(divider, 54, 24, P["rule"])


# ------------------------------------------------------------------- pages ----
def page_mmdvm():
    pl, live_host = A.home_page()
    c = pl.comps
    pl.sample = dict(pl.sample)
    pl.sample["t4"] = "N0CALL"      # short enough for the neon box, so the still and the panel agree
    pl.worst = {**pl.worst, "t4": "VA3ABCDE", "t3": "255.255.255.255", "t20": (pl.worst["t20"], "100.0 °C")}
    # With the name of the interface in front the address is too long for its place, so it runs.
    pl.long = {**pl.long, "t4": "VA3ABCDEFG", "t3": A.HOME_WORST["t3"]}
    for name, source in fb2_trials.STEADY.items():
        for texts in (pl.sample, pl.worst, pl.long):
            texts[name] = texts[source]

    def live(name, *box, **extra):
        """A field of the host, or the one that shows its text in its place, with the same room."""
        source = fb2_trials.STEADY.get(name)
        live_host(source or name, *box, **extra)
        if source:
            c[name] = c.pop(source)

    home_bar(pl, live)

    # The two lights start at the edges that face each other and mirror one another.
    for name, x, look, title, sub, start in (
            ("rxf", 2, "rx", "RX", "RECEIVE  ·  MHz", "right"),
            ("txf", 478 - RX_W, "tx", "TX", "TRANSMIT  ·  MHz", "left")):
        field = x + 4, RX_Y + 30, RX_W - 8, 41          # 439.987500 fills it
        lit_frame(pl, x, RX_Y, RX_W, RX_H, look, 22, title, sub, 106, field)
        pl.lanes.append(Lane(title, x, RX_Y, RX_W, RX_H, P[look], BORDER, 8, start=start,
                             ccw=start == "left", hot=HOT[look]))
        live(name, *field, "RM", 44, look, look + "_fill", 1, grp="freq")
        fb2_trials.neon_text(pl, name, HOT[look], "neon-freq")

    # Between them two buttons, together as high as the boxes.
    for name, y, word, pic in (("b0", RX_Y, "Unlink Reflector", "picture-0002"),
                               ("b1", RX_Y + 42, "Last Heard", "picture-0003")):
        A.pill(pl, name, 194, 92, word.replace(" ", "\n"), A.PILLS[word], y, 38, 15, neon_label,
               replaces=pic)

    F.panel(pl, 242, LOW, 236, 318 - LOW, "DIGITAL MODES", MODES_HEAD)
    neon_frame(pl, "DIGITAL MODES", 242, LOW, 236, 318 - LOW, BLUE)
    keys = iter(A.MODE_ORDER)
    pl.touch = {}
    for i, (n, w) in enumerate(((2, 108), (2, 108), (3, 70))):      # 4 px to the frame, 5 or 6 between them
        for col in range(n):
            key, box = next(keys), (249 + col * (w + 6), LOW + MODES_HEAD + 4 + i * 54, w, 49)
            # A brighter border says that the mode is linked.  POCSAG has nothing to link, so it stays as it is.
            tile(pl, *box, key, 20 if n == 2 else 13, sub=True, neon=True, sub_px=9 if SMALL else legible(9), tall=True,
                 gate=fb2_select.LINK_FIELD.get(key))
            if key in fb2_select.PAGE:              # it opens the selector of the mode
                pl.touch["go" + key] = F.rect(*box)
    pl.text(468, LOW + MODES_HEAD / 2 + 0.5, "TAP TO LINK", 9, P["label"], "r", track=0.8, max_w=102 if SMALL else 80)

    # The last caller: texts of a feeder of our own, like those of Callers.
    F.panel(pl, 2, LOW, 236, 66, "LAST CALLER", HEAD)
    first, middle, last = under(LOW + HEAD), LOW + (43 if LARGE else 44), above(LOW + 66)
    c["lc1"] = C(9, first, 222, middle - first, "RM", 32, "rx", "panel", 1, txt_maxl=14)
    fb2_trials.neon_text(pl, "lc1", HOT["rx"], "neon-last", track=2)
    c["lc2"] = C(11, middle, 93, last - middle, "Jost", 24, "white", "panel", txt_maxl=22, grp="last", tails=True)
    c["lc3"] = C(106, middle, 126, last - middle, "Jost", 24, "label", "panel", 2, txt_maxl=16, grp="last",
                 tails=True)
    pl.sample.update(lc1="SP0DEMO", lc2="Andrzej", lc3="POLAND")
    pl.worst.update(lc1="VA3ABCDEFG", lc2=("Christopher", "Świętosław"), lc3="UNITED STATES")
    pl.long["lc3"] = "UNITED KINGDOM"           # it runs

    # A font of 24 px needs 18 rows for capitals and digits and 21 with tails.  The temperature needs a
    # font with a degree sign, see fb_plate.FONT_FILES; it turns red above a limit, see fb2_temp.py.
    top = LOW + 69
    F.panel(pl, 2, top, 236, 318 - top, "SYSTEM STATUS", HEAD)
    first = under(top + HEAD) - top
    rows = [("IP", "t3", first, 36 - first, 187, 24, "white"), ("TEMP", fb2_temp.FIELD, 36, 20, 92, 28, fb2_temp.GOOD),
            ("DMR ID", "t5", 56, 18, 92, 24, "white"), ("STATUS", "t1", 74, 21, 187, 24, "white")]
    for word, name, y, h, w, size, ink in rows:
        if name in F.HOST["MMDVM"]:
            pl.text(11, top + y + (13 if size == 28 else 11.5), word, 9, P["cyan"], max_w=33)
            live(name, 47, top + y, w, h, "Jost", size, ink, "panel", tails=name == "t1")
    c[fb2_temp.SHOWN] = {**c[fb2_temp.FIELD], "txt_maxl": fb2_temp.SHOWN_MAXL}
    c[fb2_temp.FIELD] = HIDDEN(143, top + 37, "panel", 9, txt_maxl=A.HOME_MAXL[fb2_temp.FIELD])
    pl.sample[fb2_temp.SHOWN] = fb2_temp.shown(pl.sample[fb2_temp.FIELD])
    pl.worst[fb2_temp.SHOWN] = tuple(map(fb2_temp.shown, pl.worst[fb2_temp.FIELD]))
    # Info glows like the tiles beside it, the box and the word; the word breathes in step with those of the other two buttons.
    tube = neon_tile(pl, "Info", 160, top + 40, 56, 30, A.PILLS["Info"], fb2_fx.FULL)
    fb2_trials.neon_sign(pl, "Info", "Info", None, 13.5 * F.CAP, A.PILLS["Info"], tube.hot, track=0.4, weight="button",
                         ring=tube)
    c["b2"] = PIC(158, top + 36, 60, 38, "button", replaces="picture-0004")
    rule = top + 95
    pl.hline(11, rule, 221, P["rule"])
    pl.text(11, top + 108.5, "UTC", 9, P["yellow"], max_w=33)
    fb2_clock.add_utc(pl, 47, under(rule), 187)

    # In the title strips: the answer to Unlink Reflector, fields the page does not show, and captions of
    # src35 it does not need.
    c[fb2_select.HOME_ANSWER] = C(125, under(top), 103, top + 16 - under(top), "Jost", 16, "amber", "panel_hd", 2,
                                  txt_maxl=fb2_select.HOME_MAXL)
    pl.worst[fb2_select.HOME_ANSWER] = fb2_select.HOME_WORST
    pl.parked = (*PARKED, fb2_temp.FIELD, *fb2_select.LINK_FIELD.values())
    hidden = [*PARKED, *(f"t{200 + i}" for i in range(6))]
    step = 6 if SMALL else 8                    # there all stand in one strip, so that TAP TO LINK has room in the other one
    for i, (key, name) in enumerate(fb2_select.LINK_FIELD.items()):        # between the title and TAP TO LINK
        x, y, w = (102 + step * (len(hidden) + i), LOW + 4, 4) if SMALL else (359 + 7 * i, LOW + 9, 5)
        c[name] = C(x, y, w, 9, "Jost", 16, "panel_hd", "panel_hd", hidden=True, txt="",
                    txt_maxl=len(fb2_select.LINKED))
        pl.sample[name] = "" if fb2_select.SAMPLE_NOW[key] == fb2_select.NOT_LINKED else fb2_select.LINKED
    for i, name in enumerate(hidden):
        room = {"txt_maxl": 1 if SMALL and name in UNREAD else A.HOME_MAXL[name]} if name in PARKED else {}
        c[name] = {**HIDDEN(102 + step * i, LOW + 4, "panel_hd", 9, **room),
                   "w": F.X(102 + step * (i + 1)) - F.X(102 + step * i) - 1}
    c["p0"] = PIC(0, 0, 480, 320, replaces="picture-0000")
    return pl


def page_voice(key):
    source, (row1, row2), rssi, ber = A.VOICE[key]
    pl = Plate(key)
    A.voice_texts(pl, key)
    c = pl.comps
    mode_bar(pl, "MODE ACTIVE", P["green"])
    band(pl, key, 128)
    cap, word, field = row1
    c[cap] = C(134, 56, 62, 20, "Jost", 20, "label", "panel", txt=word, txt_maxl=6, grp="cap")
    c[field] = C(200, 50, 270, 32, "RM", 32, "white", "panel", txt_maxl=20)

    # the caller
    lit_box(pl, "caller", 2, 88, 476, 76, P["rx_fill"], P["rx"], gate="t0")
    mic(Pen(pl, 17, 98), P["green"])
    pl.text(27, 98, source, 9, P["green"], track=1.2, max_w=57)
    F.flag(pl, "p1", 10, 108, "t200")
    c["t0"] = C(90, 91, 380, 45, "RM", 44, "yellow", "rx_fill", txt_maxl=35)
    call_sign(pl, "t0")
    pl.hline(90, 137, 380, P["rx_dim"])
    c["t200"] = C(90, 139, 380, 22, "Jost", 24, "white", "rx_fill", txt_maxl=30, tails=True)

    # RSSI, BER, and via / origin, or the kind of mode where the host has no third value
    # smaller radius at 800x480: the corners would reach the boxes of the right column
    pl.box(2, 168, 476, 58, P["panel"], P["line"], 1, 5 if F.K > 1 else 6)
    for x in (149, 260):
        pl.vline(x, 174, 46, P["rule"])
    for x, w, (cap, field), word in ((8, 136, rssi, "RSSI"), (154, 100, ber, "BER")):
        c[cap] = C(x, 170, w, 20, "Jost", 20, "label", "panel", txt=word, txt_maxl=5, grp="cap")
        c[field] = C(x, 190, w, 34, "RM", 32, "green", "panel", txt_maxl=10, grp="signal")
    cap, word, field = row2
    c[cap or "caption"] = C(264, 170, 96, 20, "Jost", 20, "label", "panel", txt=word, txt_maxl=6,
                            grp="cap", art=not cap)
    if field:                   # 14 characters, "at AMERICALINK", need 210 px
        c[field] = C(264, 190, 211, 34, "RM", 32, "white", "panel", txt_maxl=20)
    else:
        pl.text(265, 207, A.MODE_FULL[key], 17, P["grey"], max_w=200)

    for i, mode in enumerate(A.MODE_ORDER):
        tile(pl, 5 + i * 68, 232, 62, 30, mode, on=mode == key, sub=True, neon=mode == key)
        lamp(pl, 36 + i * 68, 269, P["green"], mode == key)
    mode_footer(pl, key)
    unlink_button(pl, (364, 172, 108, 16))
    c["tolets0"] = HIDDEN(133, 314, "panel", 6)
    return pl


def page_dmr():
    pl = Plate("DMR")
    pl.sample, pl.worst, pl.long = A.DMR_SAMPLE, A.DMR_WORST, A.DMR_LONG
    c = pl.comps
    mode_bar(pl, "MODE ACTIVE", P["green"])
    band(pl, "DMR", 92)
    pl.vline(282, 54, 24, P["rule"])
    for n, (x, y, s) in enumerate(zip((96, 288), (88, 186), A.SLOTS), 1):
        look, fill, (dest, rssi, ber) = s["look"], s["fill"], s["caps"]
        # the band: destination of both slots
        c[s["ts"]] = C(x, 56, 30, 20, "Jost", 20, look, "panel", txt=f"TS{n}", txt_maxl=4, grp="cap")
        c[s["dest"]] = C(x + 33, 50, 146, 32, "RM", 32, "white", "panel", txt_maxl=16, grp="dest")
        # the card: talkgroup name and country above the rule, the caller below it
        lit_box(pl, f"slot {n}", 2, y, 476, 95, P[fill], P[look], gate=s["call"])
        Pen(pl, 13, y + 13).dot(0, 0, 3, P[look])
        pl.text(20, y + 13, f"SLOT {n}", 9, P[look], track=1.2, max_w=54)
        c[dest] = C(78, y + 3, 24, 20, "Jost", 20, "label", fill, txt="TG", txt_maxl=7, grp="cap")
        c[s["name"]] = C(104, y + 3, 172, 20, "Jost", 20, "cyan", fill, txt_maxl=30, grp="name",
                         tails=True)
        c[s["country"]] = C(282, y + 3, 188, 20, "Jost", 20, "white", fill, txt_maxl=30,
                            grp="country", tails=True)
        pl.hline(9, y + 24, 462, P[look + "_dim"])
        # the caller with RSSI beside it, the alias with BER: that value is short, the alias long
        F.flag(pl, s["flag"], 10, y + 32, s["country"])
        c[s["call"]] = C(88, y + 27, 254, 38, "RM", 32, "yellow", fill, txt_maxl=35, grp="call")
        call_sign(pl, s["call"])
        c[s["alias"]] = C(88, y + 66, 300, 24, "Jost", 24, "white", fill, txt_maxl=40, grp="alias",
                          tails=True)
        for top, cap, word, x1, field, x2 in ((y + 34, rssi, "RSSI", 348, s["rssi"], 382),
                                              (y + 66, ber, "BER", 391, s["ber"], 419)):
            c[cap] = C(x1, top + 2, x2 - x1, 20, "Jost", 20, "label", fill, txt=word, txt_maxl=5,
                       grp="cap")
            c[field] = C(x2, top, 474 - x2, 24, "RM", 24, "green", fill, 2, txt_maxl=8, grp="signal")
    mode_footer(pl, "DMR")
    unlink_button(pl)           # every other place on this page is taken
    c["tolets0"], c["tolets2"] = HIDDEN(133, 314, "panel", 6), HIDDEN(145, 314, "panel", 6)
    return pl


def page_pocsag():
    pl = Plate("POCSAG")
    pl.sample, pl.worst = A.POCSAG_SAMPLE, A.POCSAG_WORST
    c = pl.comps
    mode_bar(pl, "PAGER  ·  DAPNET", P["amber"])
    band(pl, "POCSAG", 128)
    c["t0"] = C(136, 50, 334, 32, "RM", 32, "yellow", "panel", txt_maxl=24)
    A.message(pl, 90, 190, ACC["POCSAG"])
    lit_box(pl, "message", 2, 90, 476, 190, None, P["line"], gate="t1", r=7)     # the corners of the panel
    mode_footer(pl, "POCSAG")
    # t0 says "RIC: <n>" itself and the panel has its title, so the captions stay empty
    c["t200"], c["t201"] = HIDDEN(0, 310, "panel"), HIDDEN(10, 310, "panel")
    return pl


def neon_credit(pl):
    """The first line of Credits, the pink one of the neon family."""
    fb2_trials.neon_sign(pl, "credit", F.CREDIT, (250, 210, 220, 19), 11, fb2_trials.PINK,
                         fb2_trials.PINK_HOT, track=0.6, pen=2)


def bent_glass(d, points, width):
    """A bent glass tube with round ends, for the icons of neon_sign()."""
    wide = round(width * F.K * fb2_trials.FINE)
    d.line(points, fill=255, width=wide, joint="curve")
    for i, j in (points[0], points[-1]):
        d.ellipse((i - wide / 2, j - wide / 2, i + wide / 2, j + wide / 2), fill=255)


def neon_house(d, at):
    """A house for neon_sign(): walls and roof in one, and the door."""
    for tube in (((-6.2, -1.5), (-6.2, 8), (6.2, 8), (6.2, -1.5)), ((-9, 0.2), (0, -8), (9, 0.2)),
                 ((-2, 8), (-2, 2.5), (2, 2.5), (2, 8))):
        bent_glass(d, [at(i - 29, j) for i, j in tube], 1.7)


def home_tile(pl, name="b0", **picture):
    """The button back to MMDVM, a box like the tiles of the modes, with a house.  The word is part of
    the picture.  A light circles on it, as on the tile in the footer of the mode pages, and word and house
    are in neon."""
    x, y, w, h, col = 5, 284, 104, 34, F.BUTTONS["home"]
    ring = lit_tile(pl, "HOME tile", x, y, w, h, col)
    fb2_trials.neon_sign(pl, "HOME", "HOME", None, 16 * F.CAP, col, ring.hot, track=0.8, pen=28, weight="button",
                         ring=ring, icon=neon_house)
    pl.comps[name] = PIC(x, y, w, h, "button", **picture)


def info_home(pl):
    """That button on Info.  The caption t200 of src35 is hidden, the word is in the picture."""
    home_tile(pl, replaces="picture-0005")
    pl.comps["t200"] = HIDDEN(452, 125, "panel")


def restart_pills(pl, again):
    """The two buttons beside HOME, see fb2_restart.py: a box like that one, border and words in neon, but both stand still.
    again: as they are after the first tap."""
    for one in fb2_restart.BUTTONS:
        box = one.x, fb2_restart.Y, fb2_restart.WIDE, fb2_restart.HIGH
        name, words = one.words.replace("\n", " "), fb2_restart.AGAIN if again else one.words
        tube = neon_tile(pl, name, *box, F.BUTTONS["home"], fb2_fx.FULL)
        fb2_trials.neon_sign(pl, name, words, None, 13.5 * F.CAP, F.BUTTONS["home"], tube.hot, track=0.4, weight="button",
                             pitch=13, ring=tube, still=True)
        pl.comps[one.button] = PIC(*box, "button", own=True)


# The first panel of Info.  It does not name WPSD or Pi-Star: that of this hotspot comes from fb2_host.py, into the gap between
# the design credit and the other two lines of Credits, CREDITS.  Below these lines stands how to reach the designer; the
# address has their old call, so it says that it is still good.
ABOUT = (("MMDVM Multi-Mode Digital Voice Modem", "white"),
         ("Web dashboard: browse to the IP shown on the Home page.", "label"),
         ("Mode pages open automatically when a call is received", "label"),
         ("and return to Home when the modem goes idle.", "label"))
CONTACT = "Contact the designer:", fb2_fx.CONTACT, "(old callsign, email still valid)"
CREDITS = "MMDVMHost by G4KLX  ·  Flags by PD0DIB", "Fonts: Jost, Roboto Mono"


def about(pl):
    """Everything below the top box on Info, as A.about(), but with the line CONTACT and the modes in neon."""
    F.panel(pl, 2, 47, 476, 108, "Digital Voice Hotspot")
    for i, (line, ink) in enumerate(ABOUT):
        pl.text(12, 77 + i * 17, line, 13.5, P[ink], bold=False, max_w=456)
    x = 12
    for words, ink in zip(CONTACT, ("label", "white", "label")):
        pl.text(x, 77 + len(ABOUT) * 17, words, 13.5, P[ink], bold=False, max_w=468 - x)
        x += F.ttf(13.5 * F.K, False).getlength(words) / F.S / F.SX + 6
    for i, key in enumerate(A.MODE_ORDER):
        tile(pl, 4 + i * 68, 159, 64, 26, key, neon=True)
    F.panel(pl, 2, 190, 236, 89, "Home page buttons")
    for i, (word, what) in enumerate((("Unlink Reflector", "disconnect"), ("Last Heard", "recent callers"),
                                      ("Info", "opens this page"))):
        y, col = 222 + i * 19, A.PILLS[word]
        Pen(pl, 17, y).box(-7, -5, 14, 10, mix(col, INK, 0.84), col, 1.6, 3)
        pl.text(28, y, word, 13.5, P["white"], bold=False, max_w=102)
        pl.text(134, y, what, 13.5, P["label"], bold=False, max_w=96)
    F.panel(pl, 242, 190, 236, 89, "Credits")
    neon_credit(pl)
    F.footer(pl, 282)
    info_home(pl)
    pl.vline(114, 288, 26, P["rule"])
    F.tagline(pl, 282, fb2_globe.globe)


def page_info(again=False):
    """again: with the restart buttons as they are after the first tap, for their second pictures."""
    pl = Plate("Info")
    mode_bar(pl, "ABOUT THIS HOTSPOT", P["cyan"])
    about(pl)
    neon_frame(pl, "credits", 242, 190, 236, 89, fb2_trials.PINK)
    pl.comps[fb2_host.CREDIT] = C(252, 229, 218, 17.5 if LARGE else 18, "Jost", 20, "white", "panel",
                                  txt_maxl=fb2_host.CREDIT_MAXL, tails=True)
    pl.comps[fb2_host.CREDIT]["pco"] = fb2_trials.PINK
    fb2_trials.neon_text(pl, fb2_host.CREDIT, fb2_trials.PINK_HOT)
    for y, line in zip((253, 266.5), CREDITS):
        fb2_trials.neon_sign(pl, line, line, (247, y - 6.5, 226, 13), 11 * F.CAP, P["label"], "#D8E8F8", pen=5, still=True)
    pl.sample = {**pl.sample, fb2_host.CREDIT: fb2_host.credit("WPSD Palisade")}
    pl.worst[fb2_host.CREDIT] = tuple(map(fb2_host.credit, fb2_host.MAKERS))
    host_clock(pl, 440, 125)        # the host writes it every second: away from the buttons and the lights
    restart_pills(pl, again)
    pl.again = partial(page_info, again=True)
    return pl


# Sample rows of Callers.  The calls are made up, and so are the names beside them: a real operator has found his call here
# with a name that was not his.  The generator refuses the calls in REAL of fb2_fx.py.
CALLERS = (
    {"c": "SP0DEMO", "k": "POLAND", "a": "5m ago", "m": "D-STAR", "r": "REF030 C", "n": "Andrzej Wólka"},
    {"c": "9V0DEMO", "k": "SINGAPORE", "a": "12m ago", "m": "DMR", "r": "TG 505", "n": "Mei Lin"},
    {"c": "VA0DEMO", "k": "CANADA", "a": "47m ago", "m": "YSF", "r": "AMERICALINK", "n": "Alexander"},
    {"c": "K0DEMO", "k": "UNITED STATES", "a": "1h ago", "m": "M17", "r": "M17-M17 C", "n": ""})


def page_callers():
    """The last four callers, each with the flag and the name of the country.  The host has no such page: the fields c, k, a,
    m, r and n and the flag f of every row are for a feeder of our own.  The panel gives m the colour of its mode."""
    pl = Plate("Callers")
    pl.tints = {}
    c, accent = pl.comps, A.CALLERS_INK
    title_bar(pl, "LAST CALLERS", "RECENTLY HEARD", accent, 25)
    lit_box(pl, "callers", 2, 48, 476, 230, P["panel"], accent)
    tints = {A.LABEL[key]: c565(col) for key, col in ACC.items()}
    for i, row in enumerate(CALLERS):
        n, y = i + 1, 51 + i * 56
        if i:
            pl.hline(12, y, 456, P["line"])
        F.flag(pl, f"f{n}", 13, y + 3, f"k{n}")
        c[f"c{n}"] = C(92, y + 2, 172, 31, "RM", 32, "yellow", "panel", txt_maxl=10, grp="call")
        call_sign(pl, f"c{n}")
        c[f"k{n}"] = C(267, y + 4, 126, 26, "Jost", 24, "label", "panel", txt_maxl=16, grp="country", tails=True)
        c[f"a{n}"] = C(396, y + 4, 72, 26, "Jost", 24, "cyan", "panel", 2, txt_maxl=8, grp="age", tails=True)
        for name, x, w, ink, maxl in (("m", 92, 72, "white", 8), ("r", 174, 116, "white", 20),
                                      ("n", 300, 168, "label", 22)):
            c[f"{name}{n}"] = C(x, y + 33, w, 22, "Jost", 24, ink, "panel", txt_maxl=maxl,
                                grp="line", tails=name != "m")
        for x in (168, 294):
            pl.vline(x, y + 36, 15, P["line"])
        c[f"m{n}"]["pco"] = tints[row["m"]]         # until the first text arrives
        pl.tints[f"m{n}"] = tints
        pl.sample.update({f"{name}{n}": txt for name, txt in row.items()})
        pl.worst.update({f"c{n}": "VA3ABCDEFG", f"a{n}": ("59m ago", "just now"),
                         f"m{n}": tuple(tints), f"n{n}": ("Christopher", "Żółć Gęślą Jaźń"),
                         f"r{n}": ("M17-M17 C", "AMERICALINK", "TG 3112345"), f"k{n}": "UNITED STATES"})
        pl.long[f"k{n}"] = "UNITED KINGDOM"         # it runs

    F.footer(pl, 282)
    A.pill(pl, "b0", 5, 104, "Home", F.BUTTONS["home"], label=neon_label, own=True)
    pl.vline(114, 288, 26, P["rule"])
    host_clock(pl, 120, 309)
    if fb2_map.made_for(F.DW, F.DH):
        pl.touch = {fb2_map.TOUCH.format(i + 1): F.rect(4, 51 + i * 56, 472, 56) for i in range(len(CALLERS))}
        for y, line in ((294, "Tap a caller to see"), (308, "where they are.")):
            pl.text(134, y, line, 11, P["label"], bold=False, max_w=186)
    F.tagline(pl, 282, fb2_globe.globe)
    return pl


# Rows of a selector: top and height of the box with the wheels, middle of the captions in it, tops of the
# arrows up, of the values and of the arrows down, and their heights.  A finger may miss an arrow by a bit:
# the place to touch goes from the border of the box to the values.
WHEELS, CAPTION_Y, UP_Y, VALUE_Y, DOWN_Y, ARROW_H, VALUE_H = (88, 148), 103.5, 110, 145, 186, 32, 38


def wheel_arrow(pl, x, y, w, col, up):
    """The button that turns a wheel: an arrow in neon that does not breathe, so there may be many of them."""
    def arrow(d, at):
        side = -1 if up else 1
        bent_glass(d, [at(i, side * j) for i, j in ((-8.5, -3.5), (0, 4.5), (8.5, -3.5))], 2.6)
    pl.box(x + 2, y, w - 4, ARROW_H, mix(col, INK, 0.84), mix(col, INK, 0.5), 1, 5)
    fb2_trials.neon_sign(pl, "arrow", "", (x + 3, y + 1, w - 6, ARROW_H - 2), 13, col,
                         c565(mix(col, "#FFFFFF", 0.65)), icon=arrow, still=True)


def page_select(key):
    """The selector of a mode: wheels to turn to a reflector or a talkgroup, LINK, UNLINK and HOME."""
    choice, col = fb2_select.SELECT[key], ACC[key]
    pl = Plate(fb2_select.PAGE[key])
    c, hot = pl.comps, c565(mix(col, "#FFFFFF", 0.65))
    title_bar(pl, choice.title, "CHOOSE AND LINK", col, 25)
    band(pl, key, 128)
    pl.text(136, 66, "NOW", 9.5, P["label"], track=1, max_w=28)
    c[fb2_select.NOW] = C(168, 50, 304, 32, "RM", 32, "white", "panel", txt_maxl=fb2_select.NOW_MAXL)
    pl.sample = {**pl.sample, fb2_select.NOW: fb2_select.SAMPLE_NOW[key], **fb2_select.start_texts(key)}
    pl.worst[fb2_select.NOW] = "0" * fb2_select.NOW_MAXL

    top, high = WHEELS
    lit_box(pl, "wheels", 2, top, 476, high, P["panel"], col)
    for column in choice.columns:
        x, w = column.x, column.pitch * column.wheels
        pl.text(x + w / 2, CAPTION_Y, column.caption, 9, P["label"], "m", track=1, max_w=w)
        pl.box(x - 3, VALUE_Y - 2, w + 6, VALUE_H + 4, P["well"], mix(col, INK, 0.5), 1, 3 if F.K < 1 else 5)
        c[column.field] = C(x, VALUE_Y, w, VALUE_H, "RM", 40, "white", "well", int(column.wheels == 1),
                            txt_maxl=len(max(F.many(fb2_select.longest(column)), key=len)))
        c[column.field]["pco"] = col
        pl.worst[column.field] = fb2_select.longest(column)
        fb2_trials.neon_text(pl, column.field, hot, track=2, spread=column.wheels > 1,
                             only=fb2_select.letters(column) if LARGE else "")
    pl.touch = {}
    for name, column, wheel, up in fb2_select.turns(key):
        x, w = column.x + wheel * column.pitch, column.pitch
        wheel_arrow(pl, x, UP_Y if up else DOWN_Y, w, col, up)
        first, last = (top + 4, VALUE_Y - 2) if up else (DOWN_Y - 2, top + high - 1)
        pl.touch[name] = F.rect(x, first, w, last - first)

    for name, x, word, ink in (("b1", 5, "LINK", P["rx"]), ("b2", 244, "UNLINK", A.PILLS["Unlink Reflector"])):
        A.pill(pl, name, x, 231, word, ink, 240, 38, 18, neon_label, own=True)
    F.footer(pl, 282)
    home_tile(pl, own=True)
    pl.vline(114, 288, 26, P["rule"])
    host_clock(pl, 120, 309)
    for y, line in ((294, "Tap an arrow, or hold it."), (308, "Then touch LINK.")):
        pl.text(134, y, line, 11, P["label"], bold=False, max_w=186)
    F.tagline(pl, 282, fb2_globe.globe)
    return pl


def page_wpsd():
    """The boot page: name and credit of the theme in pink neon, and below them what the hotspot runs, as soon as the
    helper has said so, see fb2_host.py, in neon too.  At the bottom all modes in a neon frame, and NOTICE.  Its light runs round the box of the logo, whose place is in device pixels."""
    pl = Plate("WPSD", "splash")
    for y in (0, F.DH - F.lw(3)):
        pl.dbox(0, y, F.DW, F.lw(3), P["line"])
    pl.dbox(*F.LANES["splash"], P["bar"])
    fb2_trials.steel_logo(pl, 240, 37.5)
    for name, txt, box, cap, track in ((THEME, THEME, (50, 69, 380, 76), 44, 2),
                                       ("boot credit", F.BOOT_CREDIT, (110, 146, 260, 32), 14, 1)):
        fb2_trials.neon_sign(pl, name, txt, box, cap, fb2_trials.PINK, fb2_trials.PINK_HOT, track=track)
    pl.hline(120, 180, 240, P["line"])
    pl.text(240, 191, "MMDVM Multi-Mode Digital Voice Modem", 12, P["label"], "m", bold=False, track=0.6, max_w=300)
    pl.comps["p0"] = PIC(0, 0, 480, 320, replaces="picture-0001")
    pl.comps[fb2_host.FIELD] = C(80, 200, 320, 44, "Jost", 40, "cyan", "bg", 1, txt=fb2_host.WAITING,
                                 txt_maxl=fb2_host.MAXL, tails=True)
    pl.sample = {**pl.sample, fb2_host.FIELD: fb2_host.WAITING}         # or the still has no hot middle and the weakest glow
    pl.worst[fb2_host.FIELD] = tuple(fb2_host.MAKERS)
    fb2_trials.neon_text(pl, fb2_host.FIELD, c565(mix(P["cyan"], "#FFFFFF", 0.65)), track=1)
    # All modes in one frame: a tube that stands still, so it is there without the helper and before the first tick.
    pl.box(12, 249, 456, 27, P["panel"], None, 0, 6)
    pl.lanes.append(Still("modes", 12, 249, 456, 27, BLUE, BORDER, 6, reach=SHINE))
    fb2_trials.neon_sign(pl, "modes", "   ".join(A.LABEL[key] for key in A.MODE_ORDER), None, 16 * F.CAP, fb2_trials.PINK,
                         fb2_trials.PINK_HOT, track=0.8, weight="button", ring=pl.lanes[-1])
    pl.text(240, 288, NOTICE, 12, P["amber"], "m", track=0.4, max_w=440)
    pl.text(240, 305, "Ham Radio Connects the World", 11, P["logo"], "m", italic=0.15, max_w=196)
    fb2_globe.globe(pl, 352, 305, 8 / 12)
    pl.dbox(*F.LANES["splash"], outline=P["line"], width=F.lw(BORDER))
    x, y, w, h = F.LANES["splash"]
    pl.lanes.append(Lane("splash", x / F.SX, y / F.SY, w / F.SX, h / F.SY, P["line"], BORDER, 0))
    return pl


BUILDERS = {"MMDVM": page_mmdvm, "DMR": page_dmr, "POCSAG": page_pocsag, "Info": page_info,
            "Callers": page_callers,
            "WPSD": page_wpsd, **{k: partial(page_voice, k) for k in A.VOICE},
            **{page: partial(page_select, key) for key, page in fb2_select.PAGE.items()}}


# The GIFs: pages one after the other, what their fields show instead of the samples, and ticks.
# Between two calls the host writes "Listening" into the caller field.
QUIET = {"t0": "Listening", "t1": "", "t2": "", "t3": "", "t200": ""}
LAP = fb2_fx.LAP
# 34 characters: one round of the running text takes as long as a lap, so the GIF closes
STATUS = "Listening on DMR, D-STAR, YSF, M17"
# From the home page to a reflector: a tap on D-STAR, the wheels turn from 001 to 030, and LINK.
TURNED = [({"now": "NOT LINKED", "sb": n}, ticks) for n, ticks in (
    ("001", 8), ("011", 3), ("021", 3), ("031", 5), ("030", 6))]
LINKED = [({"now": now, "sb": "030"}, ticks) for now, ticks in (("LINKING...", 9), ("REF030 C", 14))]
SCENES = {
    "home-anim.gif": [("MMDVM", {}, LAP)],
    "m17-idle.gif": [("M17", QUIET, LAP)], "m17-call.gif": [("M17", {}, LAP)],
    "dmr-call.gif": [("DMR", {"t2": "2 Listening",
                              **dict.fromkeys(("t3", "t5", "t7", "t9", "t11", "t202"), "")}, LAP)],
    "pocsag-msg.gif": [("POCSAG", {}, LAP)], "callers.gif": [("Callers", {}, LAP)],
    "info.gif": [("Info", {}, LAP)], "wpsd-boot.gif": [("WPSD", {fb2_host.FIELD: name}, LAP // 4) for name in (
        fb2_host.WAITING, "WPSD Palisade", "Pi-Star", "Pi-Star OS")],
    "select-demo.gif": [("MMDVM", {}, 8)] + [("SelDStar", *part) for part in TURNED + LINKED],
    "select-pages.gif": [(page, {}, 11) for page in fb2_select.PAGE.values()],
    "scroll-demo.gif": [("MMDVM", {"t1": STATUS}, LAP), ("MMDVM", {}, 20),
                        ("M17", {"t0": "N N0CALL Alexander Portable"}, 76)]}


def main():
    return fb2_fx.run(BUILDERS, LAYOUT, SCENES)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
