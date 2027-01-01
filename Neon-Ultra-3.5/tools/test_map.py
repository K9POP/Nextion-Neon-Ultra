#!/usr/bin/env python3
"""The page Map, on nxwright's simulator: a finger on a row of Last Callers, what the panel sends, and what it draws from the
answer of the helper, ../host/neon-ultra.  The first class needs no simulator: the facts the two have in common.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_map.py

It runs the app in fb2-3.5/source, so build and copy first, or name the folder the build has written in FB2_SOURCE.
run_tests.py runs it and all others, many at the same time.  Where a caller is, and which map that needs, is in
../host/test_fb2_panel.py."""
import ast
import calendar
import os
import random
import re
import sys
import time
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "host"), os.path.join(HERE, "..", "..", "fb1", "tools")]

import numpy as np                                              # noqa: E402

import fb2_map as M                                             # noqa: E402
import panel_font                                               # noqa: E402
from nxwright.testing import AppSimulation                      # noqa: E402
from PIL import ImageChops                                      # noqa: E402
import test_fb2_panel as helper                                 # noqa: E402
from test_driver import ROUND                                   # noqa: E402
from test_lights import LAYOUT, colour, each, per_case, shot    # noqa: E402
from test_select import frame                                   # noqa: E402

panel, MAPS, TOWNS, values = helper.panel, helper.MAPS, helper.TOWNS, helper.values
PAGE = LAYOUT["pages"]["Callers"]
ROWS = {1: ("SP0DEMO", "Andrzej Wólka", "POLAND", 187), 2: ("9V0DEMO", "Wei", "SINGAPORE", 208), 3: ("K0DEMO", "", "UNITED STATES", 246),
        4: ("VA0DEMOABC", "Alexander of Nowhere", "CANADA", 59)}
DAYS = len(MAPS["sides"]) + len(MAPS["states"])                 # pictures
NOON = calendar.timegm((2026, 6, 21, 18, 0, 0))                 # in Denver
NIGHT = calendar.timegm((2026, 12, 31, 6, 0, 0))
DUSK = calendar.timegm((2026, 12, 31, 23, 52, 0))
# A contact for every kind of map: both ends, and when.
CONTACTS = {"globe": ("Denver", "Warszawa", DUSK), "states": ("Denver", "Raleigh", DUSK), "states_day": ("Denver", "Raleigh", NOON),
            "states_night": ("Denver", "Raleigh", NIGHT), "state": ("Denver", "Grand Junction", DUSK), "state_day": ("Denver", "Grand Junction", NOON),
            "state_night": ("Denver", "Grand Junction", NIGHT), "province": ("Toronto", "Ottawa", NOON), "country": ("Warszawa", "Kraków", NOON)}


def answer(contact, row=1, **more):
    """What the helper writes for one of these contacts: the commands, as they come over the line."""
    mine, theirs, now = CONTACTS[contact]
    fields, _ = panel.between(helper.Plain(), MAPS, "SP0DEMO", TOWNS[mine], TOWNS[theirs]._replace(**more), now)
    return commands(fields, row)


def commands(fields, row):
    sent, out = (panel.send, panel.PAUSE), []
    panel.send, panel.PAUSE = (lambda _, command, *__, **___: out.append(command)), 0
    try:
        panel.show_contact(helper.Plain(), fields)
    finally:
        panel.send, panel.PAUSE = sent
    return out + [f"{M.PAGE}.{M.GO}.val={row}"]


class Agreement(unittest.TestCase):
    """The panel, the helper and the file with the maps."""

    def test_the_numbers_of_the_helper(self):
        self.assertEqual(panel.MAP_PAGE, M.PAGE)
        self.assertEqual(panel.MAP_FIELDS, {"numbers": M.NUMS, "letters": M.LETTERS, "sun": M.SUN, "mine": M.TOWN_A, "theirs": M.TOWN_B,
                                            "far": M.FAR, "say": M.SAY, "go": M.GO})
        self.assertEqual(list(panel.MAP_NUMBERS.items()), list(M.NUMBERS.items()))
        for names, theirs in ((("GLOBE", "STATES", "DAY", "NIGHT", "BOTH", "REFUSED", "CURVE", "LATER", "GLOBE_LEFT", "BAND", "CELL", "DARKEST", "SHADES",
                                "ALL_DAY", "ALL_NIGHT", "BANNER", "CHIP_HIGH", "CLOCK_HIGH", "FAR_HIGH", "ROWS"),) * 2,
                              (("WIDE", "HIGH", "TOWN_ROOM", "FAR_ROOM", "SAY_ROOM"), ("DW", "DH", "TOWN_LETTERS", "FAR_LETTERS", "SAY_LETTERS"))):
            for name, other in zip(names, theirs):
                self.assertEqual(getattr(panel, name), getattr(M, other), name)
        self.assertLessEqual(set(M.BANNER_TOPS), set(panel.BANNER_TOPS))
        self.assertTrue(all(0 <= top <= M.DH - M.BANNER[2] for top in panel.BANNER_TOPS))
        self.assertLess(panel.BUDGET, M.PATIENCE * 0.2)         # the panel waits for longer than the helper may take

    def test_the_command(self):
        for row, (call, *_) in ROWS.items():
            self.assertEqual(panel.understand((M.COMMAND.format(row) + call[:10]).split()), ("caller", row, call[:10]))

    def test_the_build_number(self):
        """The page, the file beside the helper, and nothing else: an old helper does not draw nonsense."""
        with open(os.path.join(SOURCE, "pages", M.PAGE + ".nx"), encoding="utf-8") as fh:
            self.assertEqual(re.findall(r"if\(mapbuild\.val!=(\d+)\)", fh.read()), [str(MAPS["number"])])
        self.assertEqual(len(str(MAPS["number"])), M.NUMBERS["build"])

    def test_the_formulas_of_the_maps(self):
        """Where the helper puts a place is where it has been drawn.  fb2_earth.py itself needs scipy, which this Python may lack."""
        with open(os.path.join(HERE, "fb2_earth.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        wanted = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Chart" or isinstance(node, ast.Assign)
                  and {getattr(name, "id", "") for name in ast.walk(node.targets[0])} & {"DW", "REACH", "RADIUS", "MIDDLE", "FINE", "VIEWS"}]
        drawn = {"np": np, "math": panel.math, "lru_cache": lambda **_: lambda work: work}
        exec(compile(ast.Module(wanted, []), "fb2_earth.py", "exec"), drawn)
        self.assertEqual(MAPS["globe"], [drawn["REACH"], drawn["RADIUS"], *drawn["MIDDLE"]])
        self.assertEqual([tuple(side[:2]) for side in MAPS["sides"]], drawn["VIEWS"])
        reach, radius, x0, y0 = MAPS["globe"]
        charts = [(panel.Chart(lat, lon, radius, x0, y0, reach), drawn["Chart"](lat, lon, radius, globe=True)) for lat, lon, _ in MAPS["sides"]]
        charts += [(panel.Chart(*at), drawn["Chart"](*at[:3], tuple(at[3:]))) for kind in ("states", "alone")
                   for *at, _ in ([*chart[:5], None] for chart in MAPS[kind].values())]
        random.seed(1)
        for ours, theirs in charts:
            for _ in range(20):
                lat, lon = panel.math.degrees(panel.math.asin(random.uniform(-1, 1))), random.uniform(-180, 180)
                if not ours.reach:
                    lat, lon = ours.lat + random.uniform(-9, 9), ours.lon + random.uniform(-9, 9)
                x, y, far = theirs.place(lat, lon)
                if far > reach - 1:
                    continue
                for got, want in zip(ours.spot(ours.turned(lat, lon)), (x, y, far)):
                    self.assertAlmostEqual(got, float(want), places=5)
                if abs(lat) < 89.9 and far < 90:                # and back: how high the sun is over a pixel
                    sun = ours.turned(12, 34)
                    height = panel.math.sin(panel.math.pi / 2 - panel.angle_between(theirs.seen(x, y)[:2], (12, 34)))
                    self.assertAlmostEqual(ours.sun_height(sun, float(x), float(y)), float(height), places=5)

    def test_any_two_places_are_seen_from_one_side(self):
        """All where people live, as the outlines of the countries have them: never one of the two behind the globe."""
        points = [place for name, place in MAPS["middle"].items() if name != "AQ"]
        points += [(lat / 100, lon / 100) for name, rings in MAPS["outline"].items() if name not in ("AQ", "TF", "HM", "GS", "IO") and "-" not in name
                   for ring in rings for lon, lat in list(zip(ring[::2], ring[1::2]))[::12]]
        def direction(places):
            lat, lon = np.radians(np.array(places, np.float32).T)
            return np.stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))
        near = direction(points).T @ direction([side[:2] for side in MAPS["sides"]])        # the cosine of how far from the middle
        self.assertGreater(len(points), 1500)
        best = np.full((len(points),) * 2, -1, np.float32)
        for side in near.T:
            np.maximum(best, np.minimum(side[:, None], side[None]), out=best)
        one, other = np.unravel_index(best.argmin(), best.shape)
        far = panel.math.degrees(panel.math.acos(best.min()))
        self.assertLess(far, MAPS["globe"][0] - 1, (points[one], points[other]))

    def test_every_letter_is_in_the_font(self):
        font = panel_font.ZiFont(os.path.join(SOURCE, "fonts", "map.zi"))
        letters = "".join(chart[-1] for chart in (*MAPS["sides"], *MAPS["states"].values(), *MAPS["alone"].values()))
        self.assertEqual(len(letters), 24 * (DAYS + len(MAPS["alone"])))
        self.assertEqual({ch for ch in letters if ord(ch) not in font.entries}, set())
        self.assertEqual(re.sub(f"[{panel.MAP_LETTERS} ]", "", letters), "")
        self.assertEqual(font.height, M.TILE)

    def test_the_towns_have_their_letters(self):
        """A town or a name can be written with what the helper lets through."""
        letters = {chr(code) for code in range(0x7F, 0x3000) if re.match(f"[{panel.LETTERS}]", chr(code))}
        for name in (M.SMALL, M.MIDDLE, M.TITLE, M.PLAIN):
            font = panel_font.ZiFont(os.path.join(SOURCE, "fonts", name + ".zi"))
            self.assertEqual(sorted(ch for ch in {*letters, *"~,.0123456789 MIKM"} if ord(ch) not in font.entries), [], name)

    def test_nothing_on_it_moves(self):
        """The neon only glows.  The page has one timer, which draws once; only the clocks are written again, every minute."""
        with open(os.path.join(SOURCE, "pages", M.PAGE + ".page.toml"), "rb") as fh:
            comps = tomllib.load(fh)["component"]
        self.assertEqual([c["name"] for c in comps if c["type"] == "timer"], ["fxtimer"])
        self.assertEqual({c["type"] for c in comps}, {"picture", "timer", "variable", "hotspot"})


class Finger:
    """A finger on the rows of Last Callers, and what came out of the panel."""

    def __init__(self, page="Callers", rows=ROWS):
        self.app, self.seen = AppSimulation(SOURCE, page=page), 0
        self.app.wait(0.5)
        if page == "Callers":
            self.fill(rows)

    def fill(self, rows):
        for row, (call, name, country, flag) in rows.items():
            for command in (f'c{row}.txt="{call}"', f'n{row}.txt="{name}"', f'k{row}.txt="{country}"', f"f{row}.pic={flag}",
                            f'm{row}.txt="DMR"', f'r{row}.txt="TG 9{row}"', f'a{row}.txt="{row}m"'):
                self.app.send(command)
        self.app.wait(0.2)

    def tap(self, x, y):
        self.app.press_at(x, y)
        self.app.release()

    def tap_row(self, row):
        """Anywhere in it."""
        x, y, w, h = PAGE["touch"][M.TOUCH.format(row)]
        self.tap(x + random.randrange(w), y + random.randrange(h))

    def sent(self):
        new, self.seen = bytes(self.app.sent[self.seen:]), len(self.app.sent)
        return new

    def get(self, *lines, wait=0.5):
        for line in lines:
            self.app.send(line)
        self.app.wait(wait)

    def text(self, name):
        return self.app.value(name + ".txt")

    def map(self, contact="globe", row=1, **more):
        """The page with this contact on it."""
        self.tap_row(row)
        self.get(*answer(contact, row, **more), wait=0.8)
        return shot(self.app)


def like(im, name, x, y, reach=3):
    """Whether there is about this colour at a place, or next to it."""
    want = colour(name)
    return any(max(abs(a - b) for a, b in zip(im.getpixel((i, j)), want)) <= 24
               for i in range(max(0, x - reach), min(im.width, x + reach + 1)) for j in range(max(0, y - reach), min(im.height, y + reach + 1)))


def numbers(contact, **more):
    """The numbers in the answer of the helper."""
    return values(re.fullmatch(r'.*="(\d+)"', answer(contact, **more)[0])[1])


@per_case
class Panel(unittest.TestCase):
    def setUp(self):
        random.seed(self.id())

    @each(*ROWS)
    def test_a_tap_on_row(self, row):
        """It opens the page, asks the helper, and says at once whom it is about.  A tap anywhere goes back, and all rows are still there."""
        finger, (call, name, country, flag) = Finger(), ROWS[row]
        before = [finger.text(f"{field}{n}") for n in ROWS for field in M.ROW_FIELDS]
        self.assertTrue(all(finger.text(f"{field}{row}") for field in "ckam"))
        finger.sent()
        finger.tap_row(row)
        self.assertEqual((finger.app.page, finger.sent()), (M.PAGE, frame(f"caller {row} {call[:10]}")))
        finger.app.wait(0.5)
        self.assertEqual((finger.text(M.SAY), finger.text(M.CALLED), finger.text(M.NAMED), finger.text(M.FROM), finger.app.value("mapflg.val")),
                         (M.LOOKING, call[:10], name, country, flag))
        finger.tap(random.randrange(480), random.randrange(320))
        finger.app.wait(0.5)
        self.assertEqual((finger.app.page, finger.sent()), ("Callers", b""))
        self.assertEqual([finger.text(f"{field}{n}") for n in ROWS for field in M.ROW_FIELDS], before)
        self.assertEqual(finger.app.value(f"f{row}.pic"), flag)

    def test_rows_after_another_page(self):
        """Whenever else Last Callers opens, its rows are empty until the helper writes them, as before."""
        finger = Finger()
        finger.get("page MMDVM", "page Callers")
        self.assertEqual({finger.text(f"{field}{row}") for row in ROWS for field in M.ROW_FIELDS}, {""})
        finger.fill(ROWS)
        finger.tap_row(2)
        finger.get("page DMR")                                  # somebody talks: the driver opens another page
        finger.get("page Callers")
        self.assertEqual({finger.text(f"{field}{row}") for row in ROWS for field in M.ROW_FIELDS}, {""})

    def test_a_row_without_a_caller(self):
        finger = Finger(rows={1: ROWS[1]})
        finger.sent()
        for row in (2, 3, 4):
            finger.tap_row(row)
            finger.app.wait(0.3)
            self.assertEqual((finger.app.page, finger.sent()), ("Callers", b""), row)

    def test_the_rows_are_where_the_boxes_are(self):
        """None overlaps another one, or a button."""
        self.assertEqual(list(PAGE["touch"]), [M.TOUCH.format(row) for row in ROWS])
        boxes = list(PAGE["touch"].values()) + [[c[k] for k in "xywh"] for c in PAGE["components"].values() if c["type"] == "button"]
        for n, one in enumerate(boxes):
            self.assertTrue(one[0] >= 0 and one[1] >= 0 and one[0] + one[2] <= 480 and one[1] + one[3] <= 320 and one[3] >= 34, one)
            self.assertEqual([other for other in boxes[:n] if panel.shared(one, other)], [], one)
        for row in ROWS:
            (x, y, w, h), call = PAGE["touch"][M.TOUCH.format(row)], PAGE["components"][f"c{row}"]
            self.assertTrue(x <= call["x"] and y <= call["y"] and call["x"] + call["w"] <= x + w and call["y"] + call["h"] <= y + h)

    @each(*CONTACTS)
    def test_a_map(self, contact):
        """Both ends of the arc in their colours, the arc between them, the labels, and the banner; and then nothing moves."""
        finger = Finger()
        finger.tap_row(1)
        finger.app.wait(0.5)
        waiting = shot(finger.app)
        finger.sent()
        finger.get(*answer(contact), wait=0.8)
        im, n = shot(finger.app), numbers(contact)
        self.assertEqual(finger.app.value("mapdraw.val"), 0)
        for x, y, ink in ((n["ax"], n["ay"], M.MINE), (n["bx"], n["by"], M.THEIRS)):
            self.assertTrue(like(im, ink, x, y, 1), (contact, ink))
        arc = panel.along_arc([(n["ax"], n["ay"]), (n["bx"], n["by"])], (n["cx"] - M.CURVE, n["cy"] - M.CURVE))
        free = [(round(x), round(y)) for x, y in arc[4:-4] if not panel.hides((n["tdx"], n["tdy"], n["tdw"], M.FAR_HIGH), [(x, y)])]
        self.assertGreater(len(free), 4)
        self.assertEqual([at for at in free if not like(im, M.ARC_HOT, *at, 2)], [])
        high = M.CHIP_HIGH + (M.CLOCK_HIGH if n["off"] else 0)
        for end, tall, ink in (("ta", high, M.MINE), ("tb", high, M.THEIRS), ("td", M.FAR_HIGH, M.CHIP_FAR)):
            box = im.crop((n[end + "x"], n[end + "y"], n[end + "x"] + n[end + "w"], n[end + "y"] + tall))
            self.assertTrue(like(box, ink, box.width // 2, M.CHIP_HIGH // 2, 24), (contact, end))
        self.assertTrue(like(im, M.CALL_HOT, M.BANNER[0] + M.CALL_AT[0] + M.CALL_AT[1] // 2, n["ban"] + M.BANNER[2] // 2, 12))
        self.assertIsNotNone(ImageChops.difference(im, waiting).getbbox())
        for _ in range(6):
            finger.app.wait(0.9)
            self.assertIsNone(ImageChops.difference(im, shot(finger.app)).getbbox(), "it moves")
        self.assertEqual(finger.sent(), b"")
        finger.tap(240, 160)
        finger.app.wait(0.5)
        self.assertEqual(finger.app.page, "Callers")

    def test_day_and_night(self):
        """The same map by day is bright, at night dark with lights, and at dusk both; on a country alone too."""
        finger = Finger()
        for kind in ("states", "state"):
            light = {}
            for when in ("_day", "_night", ""):
                im = finger.map(kind + when).convert("L")
                finger.tap(240, 160)
                finger.app.wait(0.3)
                boxes = {"states": ((80, 60, 160, 120), (350, 140, 385, 170)), "state": ((60, 20, 180, 110), (390, 20, 432, 110))}[kind]
                light[when] = [sum(im.crop(box).tobytes()) / ((box[2] - box[0]) * (box[3] - box[1])) for box in boxes]      # west, east
            for side in (0, 1):
                self.assertGreater(light["_day"][side], 1.4 * light["_night"][side], light)
            self.assertGreater(light[""][0], 0.9 * light["_day"][0], light)         # the sun goes down in the east first
            self.assertLess(light[""][1], 0.8 * light["_day"][1], light)

    def test_the_neon_is_weaker_here(self):
        """The callsign and its box are less bright than on other pages, and bleed less into what is around them."""
        finger = Finger()
        finger.app.wait(0.5)
        row = shot(finger.app)
        im = finger.map("states_night")
        c, ban = PAGE["components"]["c1"], numbers("states_night")["ban"]
        x, wide = M.BANNER[0] + M.CALL_AT[0], M.CALL_AT[1]

        def brightest(box):
            return max(sum(pixel) for pixel in zip(*(band.tobytes() for band in box.split())))
        self.assertLess(brightest(im.crop((x, ban, x + wide, ban + M.BANNER[2]))), brightest(row.crop((c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"]))) - 60)
        self.assertEqual(M.CALL_FONT + "-0", "neon-call-06-31-2-0")     # of the glows of the other page, the weakest

    def test_a_banner_to_look_through(self):
        """What is under it can be seen, less than half as bright: the same map with the banner elsewhere, where no text is."""
        finger = Finger()
        finger.tap_row(1)
        first, *rest = answer("states_night")
        n, at = numbers("states_night"), first.index('"') + 1 + sum(list(M.NUMBERS.values())[:list(M.NUMBERS).index("ban")])
        self.assertEqual(n["ban"], 254)
        finger.get(f"{first[:at]}004{first[at + 3:]}", *rest, wait=0.8)
        without = shot(finger.app).crop((385, 274, 465, 294))
        finger.get(first, *rest, wait=0.8)
        under = shot(finger.app).crop((385, 274, 465, 294))
        veil, seen = colour(M.VEIL), 0
        for x in range(under.width):
            for y in range(under.height):
                for old, new, dark in zip(without.getpixel((x, y)), under.getpixel((x, y)), veil):
                    self.assertAlmostEqual(new, old * 3 / 7 + dark * 4 / 7, delta=14)
                    seen += new > 60
        self.assertGreater(seen, 100)                           # Florida at night

    def test_no_answer(self):
        """After 20 s the panel says so, not earlier.  An answer that comes late still counts."""
        finger = Finger()
        finger.tap_row(1)
        finger.app.wait(19)
        self.assertEqual(finger.text(M.SAY), M.LOOKING)
        finger.app.wait(1.5)
        self.assertEqual(finger.text(M.SAY), M.NOBODY)
        said = shot(finger.app)
        finger.get(*answer("globe"), wait=0.8)
        self.assertIsNotNone(ImageChops.difference(said, shot(finger.app)).getbbox())
        self.assertEqual(finger.app.value("mapkind.val"), M.GLOBE)
        finger.app.wait(25)
        self.assertNotEqual(finger.text(M.SAY), M.LOOKING)
        self.assertEqual(finger.app.page, M.PAGE)

    def test_why_there_is_no_map(self):
        """The reason of the helper stands in the banner, and does not turn into NO ANSWER."""
        finger = Finger()
        finger.tap_row(2)
        finger.app.wait(0.5)
        waiting = shot(finger.app)
        finger.get(f'{M.PAGE}.{M.SAY}.txt="PLACE NOT KNOWN"', f"{M.PAGE}.{M.GO}.val={2 + M.REFUSED}")
        im = shot(finger.app)
        self.assertIsNotNone(ImageChops.difference(waiting, im).getbbox())
        finger.app.wait(22)
        self.assertEqual(finger.text(M.SAY), "PLACE NOT KNOWN")
        self.assertIsNone(ImageChops.difference(im, shot(finger.app)).getbbox())

    def test_an_answer_about_somebody_else(self):
        """Back, and another row, before the first answer is there: that is not for this page any more."""
        finger = Finger()
        finger.tap_row(1)
        finger.tap(240, 160)
        finger.tap_row(3)
        finger.app.wait(0.5)
        waiting = shot(finger.app)
        for late in (answer("globe", 1), [f"{M.PAGE}.{M.GO}.val={1 + M.REFUSED}"]):
            finger.get(*late)
            self.assertIsNone(ImageChops.difference(waiting, shot(finger.app)).getbbox())
        finger.get(*answer("states", 3), wait=0.8)
        self.assertIsNotNone(ImageChops.difference(waiting, shot(finger.app)).getbbox())

    def test_a_helper_with_other_maps(self):
        finger = Finger()
        finger.tap_row(1)
        first, *rest = answer("globe")
        finger.get(first.replace(str(MAPS["number"]), f"{(MAPS['number'] + 1) % 100000:05d}", 1), *rest)
        self.assertEqual(finger.text(M.SAY), M.OTHER_BUILD)
        finger.app.wait(25)
        self.assertEqual(finger.text(M.SAY), M.OTHER_BUILD)

    def test_the_clocks(self):
        """Local time at both ends, if it is not the same.  They go on by themselves, over midnight too, and nothing else changes."""
        finger = Finger()
        for command in ("MMDVM.tz_off.val=-420", "MMDVM.tz_src.val=1", "MMDVM.tz_ord.val=1", 'MMDVM.tz_abbr.txt="MST"', 't2.txt="12/31/26 15:59:30"'):
            finger.app.send(command)
        finger.app.wait(0.5)
        clock, real = time.struct_time((2026, 12, 31, 15, 59, 30, 3, 365, 0)), panel.local_now
        self.addCleanup(setattr, panel, "local_now", real)
        panel.local_now = lambda: panel.datetime.datetime(*clock[:6], tzinfo=panel.datetime.timezone(panel.datetime.timedelta(hours=-7)))
        im, n = finger.map("globe"), numbers("globe")
        self.assertEqual(n["off"] - M.LATER, 8 * 60)
        self.assertEqual(finger.text(M.SCRAP), "23:59")         # the caller's is written last
        labels = [(n[end + "x"], n[end + "y"], n[end + "x"] + n[end + "w"], n[end + "y"] + M.CHIP_HIGH + M.CLOCK_HIGH) for end in ("ta", "tb")]
        finger.app.wait(30)
        later = shot(finger.app)
        self.assertEqual(finger.text(M.SCRAP), "00:00")
        for x0, y0, x1, y1 in labels:
            self.assertIsNotNone(ImageChops.difference(im, later).crop((x0, y0, x1, y1)).getbbox())
            self.assertIsNone(ImageChops.difference(im, later).crop((x0, y0, x1, y0 + M.CHIP_HIGH - 3)).getbbox())          # the town
            im.paste(later.crop((x0, y0, x1, y1)), (x0, y0))
        self.assertIsNone(ImageChops.difference(im, later).getbbox())

    def test_no_clocks_in_one_zone(self):
        for contact in ("state", "country"):
            real = panel.local_now
            self.addCleanup(setattr, panel, "local_now", real)
            zone = {"state": -420, "country": 120}[contact]
            panel.local_now = lambda: panel.datetime.datetime.now(panel.datetime.timezone(panel.datetime.timedelta(minutes=zone)))
            finger = Finger()
            finger.get('MMDVM.tz_abbr.txt="MST"', 't2.txt="12/31/26 15:59:30"')
            finger.map(contact)
            self.assertEqual(finger.app.value("mapoff.val"), 0, contact)
            self.assertNotRegex(finger.text(M.SCRAP), r"\d\d:\d\d")

    def test_a_place_that_is_only_roughly_known(self):
        """Its ring is another one, and the distance says about."""
        finger = Finger()
        sure, n = finger.map("globe"), numbers("globe")
        finger.tap(240, 160)
        finger.app.wait(0.3)
        rough = finger.map("globe", sure=False)
        x, y = n["bx"], n["by"]
        self.assertIsNotNone(ImageChops.difference(sure.crop((x - 10, y - 10, x + 11, y + 11)), rough.crop((x - 10, y - 10, x + 11, y + 11))).getbbox())
        self.assertEqual((finger.text(M.FAR), finger.text(M.TOWN_B)), ("~5,300 MI", "~Warszawa"))

    def test_the_driver_of_the_screen_goes_on(self):
        """It is idle and does not know that the page is open: nothing it writes is an error, or changes the picture."""
        finger = Finger()
        im, n = finger.map("globe"), numbers("globe")
        finger.sent()
        for command in ROUND:
            finger.get(command, wait=0.05)
            self.assertEqual(finger.sent(), b"", command)
        finger.app.wait(1)
        later = shot(finger.app)
        for end in ("ta", "tb"):                                # the time has come: now there are clocks
            box = n[end + "x"], n[end + "y"], n[end + "x"] + n[end + "w"], n[end + "y"] + M.CHIP_HIGH + M.CLOCK_HIGH
            im.paste(later.crop(box), box[:2])
        self.assertIsNone(ImageChops.difference(im, later).getbbox())


class PanelAndHelper(unittest.TestCase):
    """From the finger to the registries and back to the screen, by the programs themselves."""
    HEARD = helper.Globe.HEARD

    def carry(self, finger, line):
        """What the helper has written goes to the panel."""
        finger.get(*(part.decode() for part in helper.read(line, wait=0.3).split(helper.END) if part), wait=0.8)

    def test_three_callers(self):
        """In the state of the hotspot, abroad, and one of whom only the country is known."""
        people = [("K0DEMO", 11, {"name": "Chris", "city": "Grand Junction", "state": "Colorado", "country": "United States"}),
                  ("SP0DEMO", 10, {"name": "Andrzej Wólka", "city": "Kraków", "country": "Poland"}), ("DL0DEMO", 9, {"country": "Germany"})]
        spot = helper.Globe.spot(self, heard=[
            {"callsign": call, "start": f"2026-01-02T{hour:02d}:00:00Z", "mode": "DMR", "target": "91", "caller": who} for call, hour, who in people])
        with open(os.path.join(HERE, "..", "host", "neon-ultra.conf"), encoding="utf-8") as fh:
            fields = re.findall(r"^#   (\w+=.+)$", fh.read(), re.M)      # as the example has them for this theme
        with open(spot.path("etc/neon-ultra.conf"), "a", encoding="utf-8") as fh:
            fh.write("[lastheard]\n" + "\n".join(fields) + "\n")
        spot.answers["/hamdb/K0DEMO"] = spot.answers["/hamdb/DL0DEMO"] = helper.hamdb(status="NOT_FOUND")
        spot.answers["/callook/K0DEMO"] = helper.callook("39.07", "-108.55", "GRAND JUNCTION, CO 81501")
        spot.answers["/hamdb/SP0DEMO"] = helper.hamdb("50.0614", "19.9366", "", "", "Poland")
        line, finger = spot.screen(self), Finger(rows={})
        self.assertEqual(spot.start(self, "lastheard", "--once").wait(), 0)
        self.carry(finger, line)
        self.assertEqual([finger.text(f"c{row}") for row in ROWS], ["K0DEMO", "SP0DEMO", "DL0DEMO", ""])
        for row, kinds, shown in ((1, (M.DAY, M.NIGHT, M.BOTH), ("Denver", "Grand Junction", "196 MI", 1)),
                                  (2, (M.GLOBE,), ("Denver", "Kraków", "5,391 MI", 1)), (3, (M.GLOBE,), ("Denver", "~Germany", "~5,100 MI", 0))):
            finger.sent()
            finger.tap_row(row)
            words = re.fullmatch(rb"\x2a\xf1sudo neon-ultra ([ -~]*)\xff{3}", finger.sent())[1].decode().split()
            self.assertEqual(words, ["tap", "caller", str(row), people[row - 1][0]])
            self.assertEqual(spot.start(self, "--stay", *words).wait(), 0)
            self.carry(finger, line)
            self.assertEqual((finger.text(M.TOWN_A), finger.text(M.TOWN_B), finger.text(M.FAR), finger.app.value("mapsure.val")), shown)
            self.assertIn(finger.app.value("mapkind.val"), kinds)
            finger.tap(240, 160)
            finger.app.wait(0.3)
            self.assertEqual((finger.app.page, finger.text("c1")), ("Callers", "K0DEMO"))


if __name__ == "__main__":
    unittest.main()
