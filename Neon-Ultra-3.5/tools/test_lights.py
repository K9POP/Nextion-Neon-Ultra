#!/usr/bin/env python3
"""The lights as the panel's own code paints them, on nxwright's simulator.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_lights.py

It runs the app in fb2-3.5/source, so build and copy first, or name the folder the build has written
in FB2_SOURCE.  The host's side is played with the texts
it sends (Display-Driver, Nextion.cpp).

One after the other they take more than an hour.  They do not depend on each other, and what goes for many pages is
one test per page, so run_tests.py runs many at the same time:
    ~/builds/nxvenv/bin/python fb2-3.5/tools/run_tests.py '*_M17'"""
import io
import itertools
import json
import math
import os
import sys
import tomllib
import unittest

from PIL import Image, ImageChops
from nxwright.testing import AppSimulation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fb2_host                                 # noqa: E402
import fb2_select                               # noqa: E402
import fb2_trials                               # noqa: E402

SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
with open(os.path.join(HERE, "fb2_layout.json"), encoding="utf-8") as fh:
    LAYOUT = json.load(fh)
LANES = LAYOUT["anim"]["laps"]
STILL = LAYOUT["anim"]["still"]                 # page -> name -> tube without a light, on the plate
TICK = LAYOUT["anim"]["ms"] / 1000
with open(os.path.join(SOURCE, "app.toml"), "rb") as fh:
    FONTS = tomllib.load(fh)["fonts"]           # their place in the list is their number
NEONS = {page: {neon["field"]: neon for neon in neons} for page, neons in LAYOUT["anim"]["neon"].items()}
NEON = NEONS["MMDVM"]
# What the fields in neon show in preview-MMDVM.png, and a text that is too long for each.
SHOWN = {"own": "N0CALL", "rxf": "445.0000", "txf": "440.0000", "lc1": "SP0DEMO"}
LONG = {"own": "VA3ABCDEFG", "rxf": "1296.000000", "txf": "1296.000000", "lc1": "VA3ABCDEFG/P12"}
STEADY = {field for field, neon in NEON.items() if neon["steady"]}      # these do not flicker
# The same for the callsigns of the other pages: as in their previews, and too long.  Those of Callers
# have ten characters at most and do not run.  Nor do the wheels of the selectors, which the panel turns.
# Info has the hotspot's software and its maker.  The panel makes that line of the name in another field, FED_BY.  And
# it takes the steady ones of the home page over from those of the driver.
FED_BY = {"hostby": "WPSD.host", **fb2_trials.STEADY}
CALLERS = {"c1": "SP0DEMO", "c2": "9V0DEMO", "c3": "VA0DEMO", "c4": "K0DEMO"}
PAGES = {"DStar": ({"t0": "N N0CALL  /ID51"}, {"t0": "N N0CALL Alexander Portable"}),
         **{page: ({"t0": "N N0CALL"}, {"t0": "N N0CALL Alexander Portable"})
            for page in ("YSF", "P25", "NXDN", "M17")},
         "DMR": ({"t0": "1 N N0CALL", "t2": "2 R N0CALL"},
                 {"t0": "1 N N0CALL Alexander", "t2": "2 R N0CALL Alexander"}),
         "Info": ({"hostby": "WPSD Palisade"}, {"hostby": "W" * 20}),
         "WPSD": ({fb2_host.FIELD: fb2_host.WAITING}, None),
         "Callers": (CALLERS, None),
         **{page: (fb2_select.start_texts(key), None) for key, page in fb2_select.PAGE.items()}}
PINK = ["#F838A8", "#F8C0E8"]   # tube and hot middle of the credits
LINKS = fb2_select.LINK_FIELD   # the gates of the home page: mode -> field
CALLS = {"t0": "N N0CALL", "t2": "2 R N0CALL", "t1": "A message",     # a text for each gate
         **dict.fromkeys(LINKS.values(), fb2_select.LINKED)}
TURN = 44                       # ticks a light needs for a lap
BREATH = 22                     # ticks of a breath of the neon
MODES = {"DMR", "DStar", "YSF", "P25", "NXDN", "POCSAG", "M17"}
# Where the globe is, middle and width: in the footer of the mode pages, but for these.
GLOBE, GLOBES = (465, 303, 24), {"WPSD": (352, 305, 16),
                                 **dict.fromkeys(("Info", "Callers", *fb2_select.PAGE.values()), (465, 300, 24))}
# Pages with a title in steel beside the logo, and what it says.
TITLES = {page: {"Callers": "LAST CALLERS", **{name: fb2_select.SELECT[key].title for key, name in fb2_select.PAGE.items()}}.get(
    page, "DIGITAL HOTSPOT") for page in LANES if page not in ("MMDVM", "WPSD")}


def shot(app):
    return Image.open(io.BytesIO(app.screen()["png"])).convert("RGB")


def box_of(field, page="MMDVM"):
    x, y, w, h = NEONS[page][field]["box"]
    return x, y, x + w, y + h


def button_box(name, page="MMDVM"):
    c = LAYOUT["pages"][page]["components"][name]
    return c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"]


def crops(lane, key):
    """Places on the screen that a lane paints."""
    return [tuple(map(int, c.split(",")[:4])) for c in
            (lane[key] if key == "plain" else [c for step in lane["steps"] for c in step])]


def reach(lane):
    """The box that holds everything a lane paints."""
    boxes = crops(lane, "steps")
    return (min(x for x, *_ in boxes), min(y for _, y, *_ in boxes),
            max(x + w for x, _, w, _ in boxes), max(y + h for _, y, _, h in boxes))


def lit(im, plate, lane):
    """The border of a lane is not the plain one."""
    return any(ImageChops.difference(im.crop(b), plate.crop(b)).getbbox()
               for x, y, w, h in set(crops(lane, "steps")) for b in [(x, y, x + w, y + h)])


def gates(lane):
    """The fields that switch a lane on.  One of them is enough."""
    return lane["gate"] if isinstance(lane["gate"], list) else [lane["gate"]] if lane["gate"] else []


def tubes(page):
    """The lanes of a page that are a light on the border of a box, not another thing that moves."""
    return [lane for lane in LANES[page] if "tube" in lane]


def inside(tube):
    """The part of its box that neither the tube nor its halo reaches."""
    (x, y, w, h), deep = tube["box"], tube["width"] + tube["reach"]
    return x + deep, y + deep, x + w - deep, y + h - deep


def ring(tube):
    """The rest of it, with the halo outside: four strips that go round."""
    (x, y, w, h), (left, top, right, low), (x0, y0, x1, y1) = tube["box"], tube["room"], inside(tube)
    x, y, right, low = x - left, y - top, x + w + right, y + h + low
    return (x, y, right, y0), (x, y1, right, low), (x, y0, x0, y1), (x1, y0, right, y1)


def colour(name):
    return Image.new("RGB", (1, 1), name).getpixel((0, 0))


def pages_with(having):
    return [page for page, lanes in LANES.items() if any(having(lane) for lane in lanes)]


def is_sign(lane):
    """A box with a light and a word in neon that breathes."""
    return lane["name"] == "HOME tile"


def picture(name):
    """One of the pictures the build has made."""
    with Image.open(os.path.join(HERE, "out", name + ".png")) as im:
        return im.convert("RGB")


def paint(im, step, atlas):
    """What a tick paints of a lane, on a picture."""
    for crop in step:
        x, y, w, h, left, top = map(int, crop.split(","))
        im.paste(atlas.crop((left, top, left + w, top + h)), (x, y))


def flicker(steps, im, atlas):
    """Which ticks of a breath look alike, by the first of them.  It paints on `im`, two breaths, the second like the first."""
    looks = []
    for n in (*range(BREATH), *range(BREATH)):
        paint(im, steps[n], atlas)
        looks.append(im.tobytes())
    assert looks[:BREATH] == looks[BREATH:]
    return [looks.index(look) for look in looks[:BREATH]]


def each(*cases):
    """Make a test one per case, a page as a rule: per_case() makes test_..._<case> of it."""
    def mark(test):
        test.cases = cases
        return test
    return mark


def per_case(cls):
    for name, test in list(vars(cls).items()):
        if not hasattr(test, "cases"):
            continue
        delattr(cls, name)
        assert test.cases, name
        for case in test.cases:
            def one(self, test=test, case=case):
                test(self, case)
            one.__doc__ = test.__doc__
            setattr(cls, f"{name}_{case}", one)
    return cls


@per_case
class Lights(unittest.TestCase):
    def open(self, page):
        """The app, and the page before the first tick: borders without a light."""
        app = AppSimulation(SOURCE, page=page)
        return app, shot(app)

    def at(self, app, tick):
        """The screen at a tick of the lap."""
        while app.value("fxs0") != tick:
            app.wait(TICK / 4)
        app.wait(TICK / 4)
        return shot(app)

    def call(self, app, page, but=()):
        """Somebody talks, or on the home page every mode is linked: every light of the page is on, `but` for these gates."""
        for gate in {gate for lane in LANES[page] for gate in gates(lane)} - {*but}:
            app.send(f'{gate}.txt="{CALLS[gate]}"')

    @each(*(page for page in pages_with(lambda lane: lane["gate"]) if page != "MMDVM"))
    def test_calls_come_and_go(self, page):
        app, plate = self.open(page)
        gated = [lane for lane in LANES[page] if lane["gate"]]
        free = [lane for lane in LANES[page] if not lane["gate"]]
        idle = {"POCSAG": ("Waiting", "")}.get(page, ("Listening", "1 Listening", ""))
        moved = set()
        for _ in range(TURN // 4):              # the light on the steel is away for a part of its round
            app.wait(4 * TICK)
            im = shot(app)
            for lane in gated:
                self.assertFalse(lit(im, plate, lane), f"{page} {lane['name']}: no call yet")
            moved |= {lane["name"] for lane in free if lit(im, plate, lane)}
        self.assertEqual(moved, {lane["name"] for lane in free}, f"{page}: something does not move")
        for turn in range(6):               # calls that end at different places of the lap
            lane = gated[turn % len(gated)]
            app.send(f'{lane["gate"]}.txt="{CALLS[lane["gate"]]}"')
            app.wait((9 + 4 * turn) * TICK)
            im = shot(app)
            for other in gated:
                self.assertEqual(lit(im, plate, other), other is lane, f"{page} {other['name']}")
            quiet = "" if lane["gate"] == "t1" else \
                "2 Listening" if lane["gate"] == "t2" else idle[turn % 2]
            app.send(f'{lane["gate"]}.txt="{quiet}"')
            app.wait(1.5 * TICK)
            self.assertFalse(lit(shot(app), plate, lane), f"{page} {lane['name']}: not clean")

    @each(*LANES)
    def test_previews_show_what_the_panel_paints(self, page):
        """Every light, and every tube without one, against the still picture of the page.  The panel has 5 or 6 bits a
        colour, so up to 8 levels of difference are rounding."""
        app, _ = self.open(page)
        self.call(app, page, but=[LINKS[key] for key, now in fb2_select.SAMPLE_NOW.items() if now == fb2_select.NOT_LINKED])
        panel = self.at(app, LAYOUT["anim"]["lap"] // 11)       # the moment of preview-<page>.png
        with Image.open(os.path.join(HERE, "..", "previews", f"preview-{page}.png")) as im:
            still = im.convert("RGB")
        places = [(lane["name"], (x, y, x + w, y + h)) for lane in LANES[page] for x, y, w, h in set(crops(lane, "steps"))]
        for name, at in places + [(name, box) for name, tube in STILL[page].items() for box in ring(tube)]:
            off = ImageChops.difference(panel.crop(at), still.crop(at)).getextrema()
            self.assertLessEqual(max(high for _, high in off), 8, f"{page} {name}")

    @each(*pages_with(lambda lane: "tube" in lane))
    def test_lights_are_neon_tubes(self, page):
        """Every light: it starts where it should and goes the right way, a lap in 44 ticks.  Its head has the hot
        middle, and what is right in front of it, the end of the tail, is much darker.  Beside the tube, outside
        the box, is a halo, and that is stronger at the head than in front of it.  That of the top box of the home
        page is inside; there the plate has the one of the tube at rest, so the colour of the box tells how strong it is."""
        app, plate = self.open(page)
        self.call(app, page)
        self.at(app, LAYOUT["anim"]["lap"] - 1)
        first, second = self.at(app, 0), self.at(app, 1)
        for lane in tubes(page):
            tube, name = lane["tube"], f"{page} {lane['name']}"
            (x, y, w, h), wide, (x0, y0), (x1, y1) = tube["box"], tube["width"], tube["start"], tube["next"]
            top_box = lane["name"] == "MMDVM box"
            self.assertEqual(any(tube["room"]), not top_box, name)
            beside, dark = (-wide, Image.new("RGB", plate.size, LAYOUT["palette"]["bar"])) if top_box else (1, plate)
            self.assertEqual(len(lane["steps"]), TURN, name)
            self.assertAlmostEqual(abs(x1 - x0) + abs(y1 - y0), 2 * (w + h) / TURN, delta=2, msg=name)
            dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
            self.assertEqual(abs(dx) + abs(dy), 1, f"{name}: not along a side")

            def shade(im, on, out=0):
                """A pixel of the screen: `on` pixels in front of where the head is at tick 1, in the middle of the
                border, or `out` pixels beside the box; the border and more below 0, inside."""
                i, j = x1 + on * dx, y1 + on * dy
                if out:
                    if dx:
                        j = y - out if y1 < y + wide else y + h - 1 + out
                    else:
                        i = x - out if x1 < x + wide else x + w - 1 + out
                return im.getpixel((i, j))
            head = shade(second, 0)
            self.assertLessEqual(max(abs(a - b) for a, b in zip(head, colour(tube["hot"]))), 16, f"{name}: no hot middle")
            self.assertGreater(sum(head), 1.6 * sum(shade(second, 3)), f"{name}: no head")
            self.assertGreater(sum(head), 1.6 * sum(shade(first, 0)), f"{name}: goes the wrong way")
            main = max(range(3), key=colour(tube["color"]).__getitem__)     # the channel its colour is strongest in
            near, far = (shade(second, on, beside)[main] - shade(dark, on, beside)[main] for on in (-3, 14))
            self.assertGreater(near, 0.25 * colour(tube["color"])[main], f"{name}: no halo")
            self.assertGreater(near, 1.5 * far, f"{name}: the halo does not go with the light")

    def test_home_and_the_top_box(self):
        app, plate = self.open("MMDVM")
        app.send('lc1.txt="SP0DEMO"')
        self.call(app, "MMDVM")
        app.wait(5 * TICK)
        one = shot(app)
        app.wait(20 * TICK)
        two = shot(app)
        for lane in LANES["MMDVM"]:
            self.assertTrue(lit(one, plate, lane) and lit(two, plate, lane), lane["name"])
        for im in (one, two):       # the last caller and the button Info breathe, nothing else there, nor on the tiles
            im.paste(0, box_of("lc1"))
            im.paste(0, button_box("b2"))
            for lane in tubes("MMDVM"):
                for x, y, w, h in set(crops(lane, "steps")):
                    im.paste(0, (x, y, x + w, y + h))
        for box in ((317, 0, 480, 44), (2, 130, 478, 318)):         # clock, everything below RX and TX
            self.assertIsNone(ImageChops.difference(one.crop(box), two.crop(box)).getbbox())

    def tiles(self):
        """The lanes of the tiles on the home page, those of the modes that can be linked: mode -> lane."""
        return {lane["name"].removesuffix(" tile"): lane for lane in LANES["MMDVM"] if lane["name"].endswith(" tile")}

    def test_tiles_of_the_home_page(self):
        """All seven modes have a tube of their own colour, in a blue frame.  None of them moves: every mode that can be linked
        has one picture of a brighter border and a field of its own that shows it, POCSAG has none.  The lights that go
        round on this page are those of the box with the logo, of RX and of TX.  With all modes linked, logos and words do
        not change: they look as on the plate at every tick."""
        tiles, tubes_there = self.tiles(), dict(STILL["MMDVM"])
        self.assertEqual({mode: lane["gate"] for mode, lane in tiles.items()}, LINKS)
        self.assertEqual({len(lane["steps"]) for lane in tiles.values()}, {1})
        self.assertEqual({lane["name"] for lane in tubes("MMDVM")}, {"MMDVM box", "RX", "TX"})
        frame = tubes_there.pop("DIGITAL MODES")
        self.assertEqual(frame["color"], next(lane["tube"]["color"] for lane in tubes("MMDVM") if lane["name"] == "MMDVM box"))
        self.assertEqual(tubes_there.pop("Info")["color"], tubes_there["DMR tile"]["color"])       # the button
        self.assertEqual(set(tubes_there), {mode + " tile" for mode in MODES})
        self.assertEqual(len({tube["color"] for tube in tubes_there.values()}), len(MODES))
        app, plate = self.open("MMDVM")
        self.call(app, "MMDVM")
        for _ in range(5):
            app.wait(9 * TICK)
            im = shot(app)
            for mode, lane in tiles.items():
                self.assertTrue(lit(im, plate, lane), mode)
                box = inside(tubes_there[mode + " tile"])
                self.assertIsNone(ImageChops.difference(im.crop(box), plate.crop(box)).getbbox(), mode)

    @each("MMDVM", *sorted(MODES))
    def test_nothing_moves_round_a_mode(self, page):
        """The tiles of the modes with all that is in them, and the frame round them, look the same at every tick of a lap: on
        the home page linked or not, on the page of a mode with a call or without, the button in the footer with the name of the
        mode too.  And the build has no picture that a tick would paint there, but for two, on the home page: the word on the
        button Info breathes in the halo inside its border, and the lights of RX and TX shine into the gap above the frame.
        Neither touches a border."""
        rings = {name: [*ring(tube), *([] if name in ("DIGITAL MODES", "Info") else [inside(tube)])]
                 for name, tube in STILL[page].items()}
        self.assertIn("DIGITAL MODES" if page == "MMDVM" else page + " badge", rings)
        others = {name: [] for name in rings}       # what those two paint
        for lane in LANES[page]:
            for x, y, w, h in set(crops(lane, "steps")) if len(lane["steps"]) > 1 else ():
                for name, boxes in rings.items():
                    if not any(x < x1 and x0 < x + w and y < y1 and y0 < y + h for x0, y0, x1, y1 in boxes):
                        continue
                    where, wide = f"{page}: {lane['name']} on {name}", STILL[page][name]["width"]
                    left, top, across, down = STILL[page][name]["box"]
                    if name == lane["name"] == "Info":
                        self.assertTrue(left + wide <= x and x + w <= left + across - wide
                                        and top + wide <= y and y + h <= top + down - wide, where)
                    else:
                        self.assertTrue(name == "DIGITAL MODES" and lane["name"] in ("RX", "TX") and y + h <= top, where)
                    others[name].append((x, y, x + w, y + h))
        app, _ = self.open(page)
        for busy in (False, True):
            if busy:
                self.call(app, page)
            app.wait(2 * TICK)
            looks = {name: set() for name in rings}
            for _ in range(TURN + 1):
                app.wait(TICK)
                im = shot(app)
                for name, boxes in rings.items():
                    rest = im.copy()
                    for box in others[name]:
                        rest.paste(0, box)
                    looks[name].add(b"".join(rest.crop(box).tobytes() for box in boxes))
            self.assertEqual({name: len(seen) for name, seen in looks.items()}, dict.fromkeys(rings, 1), busy)

    @each(*(page for page, there in STILL.items() if there))
    def test_tubes_without_a_light(self, page):
        """They are on the plate, so they are there before the first tick: all four sides equally bright, with a hot middle
        and in the colour they should have, and a halo that gets weaker inside and outside."""
        _, plate = self.open(page)
        for name, tube in STILL[page].items():
            (x, y, w, h), wide, reach, where = tube["box"], tube["width"], tube["reach"], f"{page} {name}"
            main = max(range(3), key=colour(tube["color"]).__getitem__)     # the channel its colour is strongest in

            def line(deep, sides=1):
                """What is on the upper side, or on all four, `deep` pixels from the outer edge of the border, without the
                corners.  Below 0 it is outside, where the other sides may be too close to the edge of the screen."""
                along, up = range(x + 12, x + w - 12), range(y + 12, y + h - 12)
                return [[plate.getpixel(at) for at in side] for side in (
                    [(i, y + deep) for i in along], [(i, y + h - 1 - deep) for i in along],
                    [(x + deep, j) for j in up], [(x + w - 1 - deep, j) for j in up])[:sides]]
            shades = {px for side in line(wide // 2, sides=4) for px in side}
            self.assertEqual(len(shades), 1, f"{where}: not the same all the way round")
            middle, edge = shades.pop(), line(0)[0][0]
            self.assertEqual(max(range(3), key=edge.__getitem__), main, f"{where}: another colour")
            self.assertGreater(sum(middle), sum(edge) + 60, f"{where}: no hot middle")
            # lettering and the next box may be in the halo, so it is measured where there is least light
            near, far = (min(px[main] for px in line(deep)[0]) for deep in (wide, wide + reach))
            self.assertGreater(near, far + 24, f"{where}: no halo inside")
            if tube["room"][1] > 1:
                near, far = (min(px[main] for px in line(-deep)[0]) for deep in (1, tube["room"][1]))
                self.assertGreater(near, far, f"{where}: no halo outside")

    def test_only_linked_modes_are_bright(self):
        """Without a word of the helper no tile is brighter than on the plate.  Then only those of the modes that are linked,
        one or more; none stays so when a mode is unlinked, and all is as it was after a visit to another page."""
        tiles = self.tiles()
        app, plate = self.open("MMDVM")

        def check(*linked):
            app.wait(1.5 * TICK)
            for _ in range(2):
                app.wait(7 * TICK)
                im = shot(app)
                self.assertEqual({mode for mode, lane in tiles.items() if lit(im, plate, lane)}, set(linked))
                for mode in linked:             # the middle of the tube, half way along the upper side
                    x, y, w, _ = STILL["MMDVM"][mode + " tile"]["box"]
                    now, rest = (sum(shown.getpixel((x + w // 2, y + 1))) for shown in (im, plate))
                    self.assertGreater(now, 1.15 * rest, mode)
        check()
        for mode, field in LINKS.items():
            app.send(f'MMDVM.{field}.txt="{fb2_select.LINKED}"')
            check(mode)
            app.send(f'MMDVM.{field}.txt=""')
        check()
        app.send("page Info")                       # the helper writes whatever page is open
        app.send(f'MMDVM.{LINKS["YSF"]}.txt="{fb2_select.LINKED}"')
        app.send(f'MMDVM.{LINKS["M17"]}.txt="{fb2_select.LINKED}"')
        app.wait(TICK)
        app.send("page MMDVM")
        check("YSF", "M17")
        app.send("page Info")                       # and unlinked while it is closed
        app.send(f'MMDVM.{LINKS["YSF"]}.txt=""')
        app.wait(TICK)
        app.send("page MMDVM")
        check("M17")

    def test_the_light_round_the_mmdvm_box(self):
        """The top box of the home page has a blue tube.  A light goes round in it while a mode is linked, whichever, or
        several.  Before that and afterwards the tube stands still and looks as on the plate."""
        lane = next(lane for lane in tubes("MMDVM") if lane["name"] == "MMDVM box")
        self.assertEqual(gates(lane), list(LINKS.values()))
        self.assertEqual(lane["tube"]["box"][:3], [0, 0, 480])
        red, green, blue = colour(lane["tube"]["color"])
        self.assertGreater(blue, 1.5 * max(red, green))
        app, plate = self.open("MMDVM")

        def link(mode, text):
            app.send(f'MMDVM.{LINKS[mode]}.txt="{text}"')

        def check(circles):
            app.wait(1.5 * TICK)
            looks = set()
            for _ in range(4):
                app.wait(5 * TICK)
                im = shot(app)
                self.assertEqual(lit(im, plate, lane), circles)
                looks.add(b"".join(im.crop((x, y, x + w, y + h)).tobytes() for x, y, w, h in sorted(set(crops(lane, "steps")))))
            self.assertEqual(len(looks), 4 if circles else 1)
        check(False)
        for mode in LINKS:
            link(mode, fb2_select.LINKED)
            check(True)
            link(mode, "")
            check(False)
        link("DMR", fb2_select.LINKED)
        link("M17", fb2_select.LINKED)
        check(True)
        link("DMR", "")
        check(True)                                 # one of them is still linked
        app.send("page Info")
        app.wait(TICK)
        app.send("page MMDVM")
        check(True)
        link("M17", "")
        check(False)

    def test_dmr_fields_are_on_the_card_of_their_slot(self):
        """The host's pairs, first slot 1, then slot 2: caller, RSSI, BER, talker alias, name of the talkgroup.  The slots were
        crossed once for the alias.  See writeDMRTAInt() in Nextion.cpp of Display-Driver."""
        cards = [next(lane["tube"]["box"] for lane in tubes("DMR") if lane["name"] == f"slot {n}") for n in (1, 2)]
        for pair in (("t0", "t2"), ("t4", "t5"), ("t6", "t7"), ("t8", "t9"), ("t10", "t11")):
            for field, (_, y, _, h) in zip(pair, cards):
                _, top, _, bottom = button_box(field, "DMR")
                self.assertTrue(y < top and bottom < y + h, field)

    def neon_page(self, texts, page="MMDVM"):
        app, _ = self.open(page)
        if page == "WPSD":
            app.wait(5)                             # it fades in for 3 s
        for field, text in texts.items():
            app.send(f'{FED_BY.get(field, field)}.txt="{text}"')
        return app

    def test_modes_on_the_boot_page(self):
        """All modes in one blue frame along the bottom.  The frame stands still, only the words in it flicker, and nothing
        there waits for a field, so it looks the same whether the helper runs or not, and whatever it writes."""
        self.assertEqual(set(STILL["WPSD"]), {"modes"})
        frame, lane = STILL["WPSD"]["modes"], next(lane for lane in LANES["WPSD"] if lane["name"] == "modes")
        self.assertEqual(frame["color"], STILL["MMDVM"]["DIGITAL MODES"]["color"])
        self.assertIsNone(lane["gate"])
        self.assertEqual(len(lane["steps"]), BREATH)
        (x, y, w, h), wide = frame["box"], frame["width"]
        for i, j, across, down in set(crops(lane, "steps")):
            self.assertTrue(x + wide <= i and y + wide <= j and i + across <= x + w - wide and j + down <= y + h - wide)
        self.assertGreater(y, button_box(fb2_host.FIELD, "WPSD")[3])        # below the name of the host
        app, looks = AppSimulation(SOURCE, page="WPSD"), {}
        app.wait(5)                                 # it fades in for 3 s
        for name in ("", *fb2_host.MAKERS):         # "": nothing written, the field says WAITING
            if name:
                app.send(f'WPSD.{fb2_host.FIELD}.txt="{name}"')
            for _ in range(BREATH):
                app.wait(TICK)
                im, step = shot(app).crop((x, y, x + w, y + h)), app.value("fxs0") % BREATH
                self.assertEqual(looks.setdefault(step, im.tobytes()), im.tobytes(), f"{name}, step {step}")
                pink = [px for px in im.getdata() if max(abs(a - b) for a, b in zip(px, colour(PINK[1]))) <= 48]
                self.assertGreater(len(pink), 50, f"{name}, step {step}: no words")
        self.assertEqual((len(looks), len(set(looks.values()))), (BREATH, 4))

    def runner(self, field):
        """The component that shows the text of a field while it runs, see tag() in fb2_scroll.py."""
        return "mq" + (field[1:] if field[0] == "t" else field)

    def glow(self, app, name, field, page="MMDVM"):
        """Strength of the glow a component has now, 0 to 3."""
        font = app.value(f"{name}.font")
        return NEONS[page][field]["fonts"].index(font if font in FONTS else FONTS[font])

    def breath(self):
        """Strength of the glow at every step of a breath, as the home page has it."""
        home, want = self.neon_page(SHOWN), {}
        for _ in range(BREATH + 2):
            home.wait(TICK)
            want[home.value("fxs0") % BREATH] = self.glow(home, "lc1", "lc1")
        self.assertEqual(len(want), BREATH)
        return want

    def test_neon_fields(self):
        self.assertEqual(set(NEON), set(SHOWN))
        self.assertEqual(STEADY, {"own", "rxf", "txf"})
        self.assertEqual({len(neon["fonts"]) for neons in NEONS.values() for field, neon in neons.items() if field not in STEADY}, {4})
        self.assertEqual({len(NEON[field]["fonts"]) for field in STEADY}, {1})
        self.assertEqual(len({neon["color"] for neon in NEON.values()}), 3)     # the last caller is green like RX
        self.assertEqual({page: set(neons) for page, neons in NEONS.items() if page != "MMDVM"},
                         {page: set(shown) for page, (shown, _) in PAGES.items()})
        looks = dict.fromkeys(PAGES, [LAYOUT["palette"]["yellow"], "#F8FCC8"])          # callsigns
        looks["Info"] = PINK                        # the host's software: like the design credit above it, and the frame
        looks["WPSD"] = [LAYOUT["palette"]["cyan"], NEONS["WPSD"][fb2_host.FIELD]["hot_color"]]      # there it is cyan
        self.assertEqual(STILL["Info"]["credits"]["color"], PINK[0])
        for key, page in fb2_select.PAGE.items():   # wheels: like the border of the tile that opens the page
            tube = STILL["MMDVM"][key + " tile"]
            looks[page] = [tube["color"], tube["hot"]]
        for page, look in looks.items():
            for neon in NEONS[page].values():
                self.assertEqual([neon[k] for k in ("color", "hot_color")], look, page)

    @each("MMDVM", *PAGES)
    def test_neon_fields_are_dark_on_the_plate(self, page):
        """The panel paints their tubes.  Nothing of them may be in the picture below as well, or it shines twice."""
        for field, neon in NEONS[page].items():
            ground = picture("plate-" + page).crop(box_of(field, page)).getcolors(1)
            self.assertIsNotNone(ground, f"{page} {field}: something is on the plate there")
            self.assertLess(sum(ground[0][1]), 0.25 * sum(colour(neon["color"])), f"{page} {field}")

    @each("MMDVM", *PAGES)
    def test_neon_against_the_still(self, page):
        """Every field in neon against the still picture, tubes with their hot middle."""
        app = self.neon_page(SHOWN if page == "MMDVM" else PAGES[page][0], page)
        panel = self.at(app, LAYOUT["anim"]["lap"] // 11)
        with Image.open(os.path.join(HERE, "..", "previews", f"preview-{page}.png")) as im:
            still = im.convert("RGB")
        for field, neon in NEONS[page].items():
            box = box_of(field, page)
            off = ImageChops.difference(panel.crop(box), still.crop(box)).getextrema()
            # 24, not 16: the hot-middle layer (xstr of the hot font) rounds a handful of edge pixels of
            # the tube colour by up to 24 in red - 5 pixels at tick 8, the rest of the box within 8.
            wrong = [(i, j, one, two) for j in range(box[1], box[3]) for i in range(box[0], box[2])
                     for one, two in [(panel.getpixel((i, j)), still.getpixel((i, j)))]
                     if max(abs(a - b) for a, b in zip(one, two)) > 24]
            self.assertLessEqual(max(high for _, high in off), 24, f"{page} {field}: {len(wrong)} pixels, x, y, panel, "
                                 f"still: {wrong[:6]}")
            # and the hot middle is there: pixels of nearly its colour
            near = [px for px in panel.crop(box).getdata()
                    if max(abs(a - b) for a, b in zip(px, colour(neon["hot_color"]))) <= 8]
            self.assertGreater(len(near), 20, f"{page} {field}")

    @each(*PAGES)
    def test_one_flicker_for_all_pages(self, page):
        """The callsigns of every page, standing and running, have the glow the home page has at the
        same tick.  So has the host's software on Info."""
        want = self.breath()
        for texts, runs in zip(PAGES[page], (False, True)):
            if not texts:
                continue
            app = self.neon_page(texts, page)
            app.wait(3 * TICK)                      # a running text begins on the second tick
            for _ in range(BREATH + 2):
                app.wait(TICK)
                step = app.value("fxs0") % BREATH
                for field in NEONS[page]:
                    name = self.runner(field) if runs else field
                    self.assertEqual(self.glow(app, name, field, page), want[step],
                                     f"{page} {name}, step {step}")

    @each(*pages_with(is_sign))
    def test_words_in_a_lit_box_are_neon(self, page):
        """HOME with its house: they breathe in step with the callsigns and with nothing else, so the middle of the box looks
        the same whenever the glow does."""
        want, app = self.breath(), self.open(page)[0]
        lane = next(lane for lane in LANES[page] if is_sign(lane))
        tube = lane.get("tube") or STILL[page][lane["name"]]
        x0, y0, x1, y1 = inside(tube)
        halves, looks = ((x0, y0, (x0 + x1) // 2, y1), ((x0 + x1) // 2, y0, x1, y1)), {}
        for _ in range(2 * BREATH + 2):
            app.wait(TICK)
            glow, im = want[app.value("fxs0") % BREATH], shot(app)
            for n, box in enumerate(halves):        # the house, and the word
                look = im.crop(box).tobytes()
                self.assertEqual(looks.setdefault((n, glow), look), look, f"{page}, glow {glow}")
        self.assertEqual(len(looks), 8, page)
        self.assertEqual(len(set(looks.values())), 8, f"{page}: another strength, another picture")
        for box in halves:
            hot = [px for px in im.crop(box).getdata()
                   if max(abs(a - b) for a, b in zip(px, colour(tube["hot"]))) <= 60]
            self.assertGreater(len(hot), 5, f"{page}: no hot middle")

    @each(*LANES)
    def test_all_words_flicker_in_step(self, page):
        """Lettering in neon that is not a text field and does not stand still: every one has the breath of ON THE AIR.  Every
        footer has the slogan; Callers has the way home in this neon too, Info the design credit, the home page its three
        buttons.  The names of the modes are not among them, they are steady.  From the pictures of the build."""
        atlas = picture("pic-anim")
        want = flicker(next(lane["steps"] for lane in LANES["MMDVM"] if lane["name"] == "on the air"), picture("plate-MMDVM"), atlas)
        steel = {"MMDVM", "DIGITAL HOTSPOT", "LAST CALLERS", *(choice.title for choice in fb2_select.SELECT.values())}
        words = {lane["name"]: lane["steps"] for lane in LANES[page] if len(lane["steps"]) == BREATH and lane["name"] not in steel}
        for name, steps in words.items():
            self.assertEqual(flicker(steps, picture("plate-" + page), atlas), want, name)
        self.assertLessEqual({"MMDVM": {"Unlink Reflector", "Last Heard", "Info"}, "WPSD": {"modes"}, "Callers": {"Home", "slogan"},
                              "Info": {"credit", "slogan"}}.get(page, {"slogan"}), set(words))
        self.assertFalse([name for name in words if name.endswith((" badge", " tile"))])
        home = any(lane["name"] == "HOME tile" for lane in LANES[page])     # it has a light, see the test above
        self.assertEqual(home, page == "Info" or page in fb2_select.PAGE.values())

    def test_neon_breathes_in_step(self):
        """One tick, one strength of the glow: standing texts, running ones, and ON THE AIR.  The steady fields keep theirs."""
        air = next(lane for lane in LANES["MMDVM"] if lane["name"] == "on the air")["steps"]
        for texts, runs in ((SHOWN, False), (LONG, True)):
            app = self.neon_page(texts)
            names = {field: self.runner(field) if runs else field for field in NEON if field not in STEADY}
            still = {field: self.runner(field) if runs else field for field in STEADY}
            app.wait(3 * TICK)                      # a running text begins on the second tick
            seen, pieces = {}, {}
            for _ in range(3 * len(air)):
                app.wait(TICK)
                step = app.value("fxs0") % len(air)
                glows = {self.glow(app, name, field) for field, name in names.items()}
                self.assertEqual(len(glows), 1, f"step {step}: {glows}")
                self.assertEqual({self.glow(app, name, field) for field, name in still.items()}, {0})      # the only one
                seen.setdefault(step, set()).update(glows)
                pieces.setdefault(glows.pop(), set()).add(air[step][0].split(",", 4)[4])
            self.assertEqual(set(seen), set(range(len(air))))
            self.assertTrue(all(len(glows) == 1 for glows in seen.values()))    # the same every round
            self.assertEqual(set(pieces), set(range(len(NEON["lc1"]["fonts"]))))
            for one, two in itertools.combinations(pieces, 2):      # another strength, another picture
                self.assertFalse(pieces[one] & pieces[two], "ON THE AIR")

    @each(3, 7, 12, 17)
    def test_neon_is_in_step_after_info_and_after_a_running_text(self, ticks):
        """The fields are global and keep their font while the page is closed; the clock goes on."""
        want, app = self.breath(), self.neon_page(SHOWN)
        app.wait(5 * TICK)
        app.send("page Info")
        app.wait(ticks * TICK)
        app.send("page MMDVM")
        app.wait(1.5 * TICK)
        app.send(f'lc1.txt="{LONG["lc1"]}"')          # it runs for a while
        app.wait((ticks + 4) * TICK)
        app.send(f'lc1.txt="{SHOWN["lc1"]}"')
        app.wait(3 * TICK)
        self.assertEqual(self.glow(app, "lc1", "lc1"), want[app.value("fxs0") % BREATH], ticks)

    @each("MMDVM", *PAGES)
    def test_neon_middle_is_not_painted_twice(self, page):
        """While text and glow stay the same, no pixel of a field changes: the soft edges of the hot
        middle would get brighter.  And a round later everything looks as it did."""
        app = self.neon_page(SHOWN if page == "MMDVM" else PAGES[page][0], page)
        app.wait(2 * TICK)
        last, rounds = {}, {}
        for _ in range(50):
            app.wait(TICK)
            im, step = shot(app), app.value("fxs0") % BREATH
            for field in NEONS[page]:
                glow, where = self.glow(app, field, field, page), f"{page} {field}, step {step}"
                look = im.crop(box_of(field, page)).tobytes()
                if field in last and last[field][0] == glow:
                    self.assertEqual(last[field][1], look, where)
                last[field] = glow, look
                self.assertEqual(rounds.setdefault((field, glow), look), look, where)

    @each(1, 2, 3, 4)
    def test_short_text_after_a_running_one(self, part):
        """Whenever it comes, it looks as if it had always been there: nothing of the old text.  Every moment
        of a breath, in four parts."""
        plain, looks = self.neon_page(SHOWN), {}
        for _ in range(2 * BREATH + 4):
            plain.wait(TICK)
            looks[plain.value("fxs0")] = shot(plain)
        for ticks in range(17 + part, 18 + BREATH, 4):
            app = self.neon_page(LONG)
            app.wait(ticks * TICK)
            for field, text in SHOWN.items():
                app.send(f'{FED_BY.get(field, field)}.txt="{text}"')
            for _ in range(4):
                app.wait(TICK)
                im, want = shot(app), looks[app.value("fxs0")]
                for field in NEON:
                    box = box_of(field)
                    self.assertIsNone(ImageChops.difference(im.crop(box), want.crop(box)).getbbox(),
                                      f"{field}, {ticks} ticks")

    def test_long_texts_run_and_glow(self):
        """A text that is too long runs, in neon, and the field of the host keeps it whole."""
        app = self.neon_page(LONG)
        seen = {field: set() for field in NEON}
        for _ in range(12):
            app.wait(5 * TICK)
            im = shot(app)
            for field in NEON:
                part = im.crop(box_of(field))
                seen[field].add(part.tobytes())
                self.assertEqual(app.value(f"{field}.txt"), LONG[field])
                self.assertTrue(any(max(abs(a - b) for a, b in zip(px, colour(NEON[field]["hot_color"]))) <= 8
                                    for px in part.getdata()), f"{field}: no hot middle")
        for field, looks in seen.items():           # a steady one looks different only because the text moves
            self.assertGreater(len(looks), 3 if field in STEADY else 6, field)
        for field in STEADY:                        # and it goes all the way through: every letter comes to the left edge
            starts = set()
            for _ in range(60):
                app.wait(2 * TICK)
                starts.add(app.value(self.runner(field) + ".txt")[:1])
            self.assertLessEqual(set(LONG[field]), starts, field)

    def test_rx_and_tx_start_side_by_side_and_part(self):
        """RX: from the middle of its right edge down.  TX: from the middle of its left edge down
        too, which is counter-clockwise.  They mirror each other, and a lap is half as long."""
        app, _ = self.open("MMDVM")

        def at(tick):
            app.wait(TICK / 4)
            return self.at(app, tick).crop((0, 46, 480, 129))

        def head(im, places):
            """Where a light has its head: the light is as long as the ring, so that is the one
            place where the nearly white head follows the end of its own tail."""
            shades = [sum(im.getpixel(place)) for place in places]
            jumps = [one - two for one, two in zip(shades, shades[1:])]
            self.assertGreater(max(jumps), 200)
            return places[jumps.index(max(jumps))]

        def down(x):
            return [(x, y) for y in range(10, 74)]

        at(43)                                      # 0 is also the value before the first tick
        first = at(88 - 44)
        self.assertEqual(at(0).tobytes(), first.tobytes())
        for x in (188, 291):                        # edges that face each other, rows 46..128
            self.assertAlmostEqual(head(first, down(x))[1] + 46, 87, delta=1)   # 48 + 80 / 2
        third = at(2)
        for x in (188, 291):
            self.assertGreater(head(third, down(x))[1] + 46, 100)
        later = at(11)                              # a quarter of a lap: both on the lower edge, in its middle row
        rx = head(later, [(x, 79) for x in range(180, 10, -1)])[0]
        tx = head(later, [(x, 79) for x in range(299, 469)])[0]
        self.assertAlmostEqual(rx + tx, 479, delta=1)

    @each(*LANES)
    def test_steel_shines(self, page):
        """The reflection comes over the logo and over the title, over both at the same moment.  The home page and the boot page
        have neon there, which flickers.  On Info and WPSD nothing but the lanes and the fields in neon moves."""
        named, plate = {lane["name"]: lane for lane in LANES[page]}, picture("plate-" + page)
        app = AppSimulation(SOURCE, page=page)
        app.wait(5)                                 # the boot page fades in for 3 s
        looks = {name: set() for name in ("MMDVM", {"MMDVM": "on the air", "WPSD": "Neon Ultra", **TITLES}[page])}
        rests, last = set(), fb2_trials.SWEEP - 1   # the tick at which the reflection leaves them
        faint = 0, 1, last - 1, last                # there it is only a shimmer at one end
        for _ in range(15):
            app.wait(3 * TICK)
            im, bright, tick = shot(app), [], app.value("fxs0") % BREATH
            for name, seen in looks.items():
                box = reach(named[name])
                seen.add(im.crop(box).tobytes())
                off = ImageChops.difference(im.crop(box), plate.crop(box)).getextrema()
                bright += [name] if max(high for _, high in off) > 16 else []       # the panel rounds, by less than that
            if page in TITLES and tick not in faint:
                self.assertEqual(bright, list(looks) if tick < last else [], f"{page}, tick {tick}")
            for lane in LANES[page]:
                for x, y, w, h in set(crops(lane, "steps")):
                    im.paste(0, (x, y, x + w, y + h))
            for field in NEONS.get(page, ()):
                im.paste(0, box_of(field, page))
            rests.add(im.tobytes())
        for name, seen in looks.items():
            self.assertGreater(len(seen), 3, f"{page} {name}")
        if page in ("Info", "WPSD"):
            self.assertEqual(len(rests), 1, page)

    @each(*TITLES)
    def test_one_light_on_the_steel(self, page):
        """Logo and title shine together: the reflection comes to both at the same moment, runs over each of them from left to
        right, and leaves both at the same moment.  Then a rest, and from the start.  From the pictures of the build."""
        plate, atlas = picture("plate-" + page), picture("pic-anim")
        lanes, seen = {lane["name"]: lane["steps"] for lane in LANES[page]}, []
        for name in ("MMDVM", TITLES[page]):
            self.assertEqual(len(lanes[name]), BREATH, name)
            im, places, strong = plate.copy(), {}, set()
            for tick, step in enumerate(lanes[name]):
                paint(im, step, atlas)
                off = ImageChops.difference(im, plate)
                light = off.getbbox()
                if light:
                    places[tick] = (light[0] + light[2]) / 2
                    strong |= {tick} if max(high for _, high in off.getextrema()) > 100 else set()
            self.assertEqual([*places.values()], sorted(places.values()), name)
            self.assertLess(max(places), fb2_trials.SWEEP, name)
            seen.append(strong)
        logo, title = seen
        self.assertGreater(len(logo & title), 0.7 * fb2_trials.SWEEP)
        self.assertLessEqual(len(logo ^ title), 2)      # as it comes and goes: the two are not equally wide

    def test_pages_with_a_globe(self):
        self.assertEqual(set(pages_with(lambda lane: lane["name"] == "globe")), set(LANES) - {"MMDVM"})

    @each(*pages_with(lambda lane: lane["name"] == "globe"))
    def test_the_globe_turns_in_its_light(self, page):
        """Another picture at every tick, and after a turn the first again.  The light behind the globe is bright at
        its edge and gone a few pixels further on, and it breathes with the neon."""
        want = self.breath()
        lane = next(lane for lane in LANES[page] if lane["name"] == "globe")
        turn, looks, lights = len(lane["steps"]), {}, {}
        box = reach(lane)
        x, y, size = GLOBES.get(page, GLOBE)
        dots = [(i, j, int(math.hypot(i + 0.5 - x, j + 0.5 - y) - size / 2)) for i in range(box[0], box[2])
                for j in range(box[1], box[3])]

        def light(im, far):
            """Brightness all round the globe, this far from its edge."""
            shades = [sum(im.getpixel((i, j))) for i, j, at in dots if at == far]
            return sum(shades) / len(shades)
        app = AppSimulation(SOURCE, page=page)
        app.wait(5)                                 # the boot page fades in for 3 s
        for _ in range(turn + 6):
            app.wait(TICK)
            im = shot(app)
            look, tick = im.crop(box).tobytes(), app.value("fxs0")
            self.assertEqual(looks.setdefault(tick % turn, look), look, page)
            self.assertGreater(light(im, 1), light(im, size // 4) + 60, f"{page}, tick {tick}")
            lights.setdefault(want[tick % BREATH], set()).add(light(im, 1))
        self.assertEqual(len(looks), turn, page)
        self.assertEqual(len(set(looks.values())), turn, page)
        self.assertEqual([len(lights[glow]) for glow in range(4)], [1] * 4, page)
        steps = [lights[glow].pop() for glow in range(4)]
        self.assertEqual(steps, sorted(set(steps)), page)

    @each("MMDVM", "Callers", *fb2_select.PAGE.values())
    def test_words_on_the_buttons_after_a_press(self, page):
        """A press or a release paints the picture of the button, with the weakest glow.  Whenever that is,
        the next tick makes it look as if nothing had happened, and never touches the border.  From the
        pictures of the build, without the simulator.  That the words are in step: test_all_words_flicker_in_step."""
        plate, atlas = picture("plate-" + page), picture("pic-anim")
        lanes = {lane["name"]: lane["steps"] for lane in LANES[page]}
        buttons = {"MMDVM": {"b0": "Unlink Reflector", "b1": "Last Heard", "b2": "Info"},
                   "Callers": {"b0": "Home"}}.get(page, {"b1": "LINK", "b2": "UNLINK"})
        for button, name in buttons.items():
            steps, box, running = lanes[name], button_box(button, page), plate.copy()
            self.assertEqual(picture(f"pic-{page}-{button}").tobytes(), plate.crop(box).tobytes(), name)
            for n in (*range(BREATH), *range(BREATH)):
                paint(running, steps[n], atlas)
                pressed = plate.copy()
                paint(pressed, steps[n], atlas)
                self.assertEqual(pressed.tobytes(), running.tobytes(), f"{name}, tick {n}")
                x0, y0, x1, y1 = ImageChops.difference(running, plate).getbbox() or (*box[:2], *box[:2])
                self.assertTrue(box[0] <= x0 and box[1] <= y0 and x1 <= box[2] and y1 <= box[3], name)
                edge = running.crop(box)
                edge.paste(0, (2, 2, box[2] - box[0] - 2, box[3] - box[1] - 2))
                rest = plate.crop(box)
                rest.paste(0, (2, 2, box[2] - box[0] - 2, box[3] - box[1] - 2))
                self.assertEqual(edge.tobytes(), rest.tobytes(), f"{name}: border, tick {n}")

    def test_home_button_has_a_light(self):
        """The light goes round the button of Info all the time."""
        lane = next(lane for lane in LANES["Info"] if lane["name"] == "HOME tile")
        self.assertIsNone(lane["gate"])
        app, plate = self.open("Info")
        seen = set()
        for _ in range(4):
            app.wait(11 * TICK)
            im = shot(app)
            self.assertTrue(lit(im, plate, lane))
            seen.add(im.crop((5, 284, 109, 318)).tobytes())
        self.assertEqual(len(seen), 4)

    @each(*LANES)
    def test_no_line_is_refused(self, page):
        app = AppSimulation(SOURCE, page=page)
        app.wait(20)
        self.assertEqual([entry["line"] for entry in app.log() if "refused" in entry["line"]], [])
        app.send("xpic 0,0,1,1,0,0,999")            # the log does tell
        self.assertTrue(any("refused" in entry["line"] for entry in app.log()))


if __name__ == "__main__":
    unittest.main()
