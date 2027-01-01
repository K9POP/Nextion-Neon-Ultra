#!/usr/bin/env python3
"""The selectors, on nxwright's simulator: a finger on the wheels and the buttons, what the panel sends the
hotspot, and what it does with the answers.  The last class lets the panel and the helper of the hotspot,
../host/neon-ultra, talk to each other, with a pretended dashboard.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_select.py

It runs the app in fb2-3.5/source, so build and copy first, or name the folder the build has written in
FB2_SOURCE.  run_tests.py runs it and all others, many at the same time."""
import json
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "host")]

import fb2_select as S                                          # noqa: E402
from nxwright.testing import AppSimulation                      # noqa: E402
from PIL import ImageChops                                      # noqa: E402
from test_fb2_panel import END, Hotspot, panel, read            # noqa: E402
from test_lights import colour, each, per_case, shot            # noqa: E402

with open(os.path.join(HERE, "fb2_layout.json"), encoding="utf-8") as fh:
    LAYOUT = json.load(fh)
TICK = LAYOUT["anim"]["ms"] / 1000
KEYS = tuple(S.SELECT)


def frame(command):
    """What the panel sends for a command."""
    return b"\x2a\xf1sudo neon-ultra tap " + command.encode() + END


class Finger:
    """A finger on the panel, and what came out of it."""

    def __init__(self, page):
        self.app = AppSimulation(SOURCE, page=page)
        self.seen = 0

    def down(self, name):
        """Somewhere on a touch area, not only in its middle; or on a button."""
        page = LAYOUT["pages"][self.app.page]
        c = page["components"].get(name)
        x, y, w, h = page["touch"][name] if name in page["touch"] else (c[k] for k in "xywh")
        self.app.press_at(x + random.randrange(w), y + random.randrange(h))

    def tap(self, name):
        self.down(name)
        self.app.release()

    def sent(self):
        """What the panel has sent since the last time."""
        new, self.seen = bytes(self.app.sent[self.seen:]), len(self.app.sent)
        return new

    def text(self, field):
        return self.app.value(f"{field}.txt")

    def shown(self, key):
        return {column.field: self.text(column.field) for column in S.SELECT[key].columns}


class Wheels:
    """What the columns of a selector should show: a list of places per column, one per wheel."""

    def __init__(self, key):
        self.key, self.at = key, {}
        for column in S.SELECT[key].columns:
            first = S.start_texts(key)[column.field]
            self.at[column.field] = ([column.values.index(first)] if isinstance(column.values, tuple) else
                                     [self.signs(column).index(ch) for ch in first])

    @staticmethod
    def signs(column):
        return column.values or "0123456789"

    def turn(self, column, wheel, up):
        places = self.at[column.field]
        places[wheel] = (places[wheel] + (1 if up else -1)) % len(self.signs(column))

    def texts(self):
        return {column.field: "".join(self.signs(column)[at] for at in self.at[column.field])
                for column in S.SELECT[self.key].columns}


@per_case
class Panel(unittest.TestCase):
    def setUp(self):
        random.seed(self.id())

    @each(*KEYS)
    def test_a_tile_opens_its_selector(self, key):
        """With the wheels where they start, and the question what is linked now.  HOME goes back."""
        finger = Finger("MMDVM")
        finger.app.wait(1)
        finger.sent()
        finger.tap("go" + key)
        self.assertEqual(finger.app.page, S.PAGE[key])
        self.assertEqual(finger.shown(key), S.start_texts(key))
        self.assertEqual((finger.text(S.NOW), finger.sent()), (S.LOOKING, frame("status " + S.SELECT[key].mode)))
        finger.app.wait(1)
        finger.tap("b0")
        self.assertEqual((finger.app.page, finger.sent()), ("MMDVM", b""))

    def test_pocsag_has_no_selector(self):
        """There is nothing to link.  A tap beside the other tiles does nothing either."""
        touch = LAYOUT["pages"]["MMDVM"]["touch"]
        self.assertEqual(set(touch), {"go" + key for key in KEYS})
        finger = Finger("MMDVM")
        finger.app.wait(1)
        (left, y, w, h), (right, *_) = (touch["go" + key] for key in ("NXDN", "M17"))
        x = (left + right) // 2                                 # its tile is between these two
        finger.sent()
        for at in ((x + w // 2, y + h // 2), (243, 160), (360, 180), (300, 137)):
            finger.app.press_at(*at)
            finger.app.release()
            self.assertEqual((finger.app.page, finger.sent()), ("MMDVM", b""), at)

    @each(*KEYS)
    def test_wheels(self, key):
        """Every wheel once round, up and down, and then any of them.  A wheel moves no other one."""
        finger, wheels, areas = Finger(S.PAGE[key]), Wheels(key), S.turns(key)
        self.assertEqual(set(LAYOUT["pages"][S.PAGE[key]]["touch"]), {name for name, *_ in areas})
        finger.sent()
        rounds = [area for area in areas for _ in range(len(Wheels.signs(area[1])))]
        for name, column, wheel, up in rounds + random.choices(areas, k=60):
            finger.tap(name)
            wheels.turn(column, wheel, up)
            self.assertEqual(finger.shown(key), wheels.texts(), name)
        self.assertEqual(finger.sent(), b"")

    def test_a_wheel_goes_on_while_it_is_held(self):
        """First once, after 0.45 s again, then every 0.15 s, until the finger is gone."""
        for key, name, column, up in (("DMR", "u6", "sb", True), ("M17", "d1", "sb", False), ("DStar", "u4", "sc", True)):
            finger, wheels = Finger(S.PAGE[key]), Wheels(key)
            _, at, wheel, _ = next(area for area in S.turns(key) if area[0] == name)
            finger.down(name)
            for seconds, turns in ((0, 1), (0.4, 0), (0.1, 1), (0.15, 1), (0.6, 4)):
                if seconds:
                    finger.app.wait(seconds)
                for _ in range(turns):
                    wheels.turn(at, wheel, up)
                self.assertEqual(finger.text(column), wheels.texts()[column], (key, seconds))
            finger.app.release()
            finger.app.wait(1.5)
            self.assertEqual(finger.text(column), wheels.texts()[column], key)
            finger.tap(name)                                    # and once more, only once
            wheels.turn(at, wheel, up)
            finger.app.wait(0.4)
            self.assertEqual(finger.text(column), wheels.texts()[column], key)

    @each(*KEYS)
    def test_commands(self, key):
        """LINK sends what the wheels show, UNLINK its command, and the helper understands both."""
        choice, finger, areas = S.SELECT[key], Finger(S.PAGE[key]), S.turns(key)
        finger.sent()
        for _ in range(12):
            for name, *_ in random.choices(areas, k=8):
                finger.tap(name)
            shown = finger.shown(key)
            for button, command, saying in (("b1", choice.link, S.LINKING), ("b2", choice.unlink, S.UNLINKING)):
                finger.tap(button)
                want = command.format(**shown)
                self.assertEqual((finger.sent(), finger.text(S.NOW)), (frame(want), saying))
                highest = panel.HIGHEST.get(choice.mode)
                if highest and not 0 < int(shown["sb"]) <= highest and want.split()[2:]:
                    with self.assertRaises(panel.Problem, msg=want):    # wheels can show talkgroups there are not
                        panel.understand(want.split())
                    continue
                verb, mode, target = panel.understand(want.split())
                self.assertEqual([verb, mode], want.split()[:2])
                if verb == "link":
                    said = " ".join(target[name] for name in ("type", "to", "slot", "module", "dgid") if target.get(name))
                    for part in shown.values():                 # nothing of it is lost but zeros in front
                        self.assertIn(part.lstrip("0"), said, want)

    def test_the_choice_survives_a_call(self):
        """The host opens another page whenever somebody talks."""
        finger, wheels = Finger("SelM17"), Wheels("M17")
        for name, column, wheel, up in random.choices(S.turns("M17"), k=25):
            finger.tap(name)
            wheels.turn(column, wheel, up)
        for page in ("M17", "MMDVM", "SelDMR", "MMDVM"):
            finger.app.send("page " + page)
            finger.app.wait(0.5)
        finger.tap("goM17")
        self.assertEqual(finger.shown("M17"), wheels.texts())
        self.assertNotEqual(finger.shown("M17"), S.start_texts("M17"))

    def test_answers(self):
        """An answer stays.  Without one the panel says so after 20 s, not earlier; one that comes late still counts."""
        finger = Finger("SelDStar")
        self.assertEqual(finger.text(S.NOW), S.LOOKING)
        finger.app.wait(3)
        finger.app.send('SelDStar.now.txt="NOT LINKED"')
        finger.tap("b1")
        finger.app.wait(5)
        self.assertEqual(finger.text(S.NOW), S.LINKING)
        finger.app.send('SelDStar.now.txt="REF001 C"')
        finger.app.wait(25)
        self.assertEqual(finger.text(S.NOW), "REF001 C")
        finger.tap("b2")
        finger.app.wait(19)
        self.assertEqual(finger.text(S.NOW), S.UNLINKING)
        finger.app.wait(1.5)
        self.assertEqual(finger.text(S.NOW), S.NOBODY)
        finger.app.send('SelDStar.now.txt="NOT LINKED"')
        finger.app.wait(25)
        self.assertEqual(finger.text(S.NOW), "NOT LINKED")

    def test_an_answer_for_another_page(self):
        """The page it was for has been closed: it does not turn up on this one."""
        finger = Finger("SelYSF")
        finger.app.wait(1)
        for page in ("SelDStar", "SelP25"):
            finger.app.send(f'{page}.now.txt="REF001 C"')
        finger.app.wait(1)
        self.assertEqual(finger.text(S.NOW), S.LOOKING)

    def test_unlink_on_the_home_page(self):
        """The answer goes away after 8 s, whether there is one or not."""
        finger = Finger("MMDVM")
        finger.app.wait(1)
        finger.sent()
        self.assertEqual(finger.text(S.HOME_ANSWER), "")
        for answer, patience in (("UNLINKED", 4), (S.NOBODY, 20.5)):
            finger.tap("b0")
            self.assertEqual((finger.sent(), finger.text(S.HOME_ANSWER)), (frame("unlink current"), S.UNLINKING))
            finger.app.wait(patience)
            if answer != S.NOBODY:
                self.assertEqual(finger.text(S.HOME_ANSWER), S.UNLINKING)
                finger.app.send(f'MMDVM.ans.txt="{answer}"')
            self.assertEqual(finger.text(S.HOME_ANSWER), answer)
            finger.app.wait(7)
            self.assertEqual(finger.text(S.HOME_ANSWER), answer)
            finger.app.wait(2)
            self.assertEqual((finger.text(S.HOME_ANSWER), finger.sent()), ("", b""))

    @each(*KEYS)
    def test_unlink_on_the_page_of_a_mode(self, key):
        """The button in the footer unlinks this mode.  The answer comes to the home page and is taken over from there; it goes
        after 8 s, whether there is one or not."""
        finger, mode = Finger(key), "D-STAR" if key == "DStar" else key
        finger.app.wait(1)
        finger.sent()
        for answer, patience in ((f"{mode} UNLINKED", 4), (S.NOBODY, 20.5)):
            finger.tap(S.UNLINK_TOUCH)
            self.assertEqual((finger.sent(), finger.text(S.UNLINK_ANSWER)), (frame("unlink caller " + mode), S.UNLINKING))
            finger.app.wait(patience)
            if answer != S.NOBODY:
                self.assertEqual(finger.text(S.UNLINK_ANSWER), S.UNLINKING)
                finger.app.send(f'MMDVM.{S.HOME_ANSWER}.txt="{answer}"')
                finger.app.wait(TICK)
            self.assertEqual((finger.text(S.UNLINK_ANSWER), finger.app.value(f"MMDVM.{S.HOME_ANSWER}.txt")), (answer, ""))
            finger.app.wait(7 - TICK)
            self.assertEqual(finger.text(S.UNLINK_ANSWER), answer)
            finger.app.wait(2)
            self.assertEqual((finger.text(S.UNLINK_ANSWER), finger.sent()), ("", b""))

    def test_the_answer_on_the_badge(self):
        """DMR has no room for the answer beside the slogan: it stands on the button itself, in the place of the lettering, and
        nothing of it stays."""
        there = {page: info["answer"] for page, info in LAYOUT["pages"].items() if "answer" in info}
        self.assertEqual(set(there), {"DMR"})
        (x, y, w, h), finger = there["DMR"]["box"], Finger("DMR")
        finger.app.wait(1)
        rest, amber = shot(finger.app), colour(there["DMR"]["color"])

        def look():
            """The button.  What is beside it stays as it is."""
            im = shot(finger.app)
            self.assertIsNone(ImageChops.difference(im.crop((0, 284, x, 320)), rest.crop((0, 284, x, 320))).getbbox())
            return im.crop((x, y, x + w, y + h))
        plain, looks = look(), []
        for text in (S.UNLINKING, *S.UNLINK_WORST):
            if not looks:
                finger.tap(S.UNLINK_TOUCH)
            else:
                finger.app.send(f'MMDVM.{S.HOME_ANSWER}.txt="{text}"')
            finger.app.wait(2 * TICK)
            now = look()
            dots = [(i, j) for j in range(h) for i in range(w)
                    if max(abs(a - b) for a, b in zip(now.getpixel((i, j)), amber)) <= 16]
            self.assertGreater(len(dots), 60, text)
            left, right = min(i for i, _ in dots), max(i for i, _ in dots)
            self.assertTrue(6 <= left and right < w - 6, f"{text}: {left}..{right} of {w}")        # not on the tube
            self.assertLessEqual(abs(left - (w - 1 - right)), 5, text)
            looks.append(now.tobytes())
            finger.app.wait(2)
            self.assertEqual(look().tobytes(), looks[-1], f"{text}: does not stand still")
        self.assertEqual(looks[0], looks[1])            # the first of the others says the same
        self.assertEqual(len(set(looks)), len(looks) - 1)
        finger.app.wait(9)
        self.assertEqual((finger.text(S.UNLINK_ANSWER), look().tobytes()), ("", plain.tobytes()))

    def test_callers_unlinks_nothing(self):
        """The page has no such button any more.  A tap where it was does nothing."""
        there = LAYOUT["pages"]["Callers"]["components"]
        self.assertEqual([name for name, c in there.items() if c["type"] == "button"], ["b0"])
        self.assertNotIn(S.UNLINK_ANSWER, there)
        finger = Finger("Callers")
        finger.app.wait(1)
        finger.sent()
        for x in (122, 168, 214):
            finger.app.press_at(x, 301)
            finger.app.release()
        finger.app.wait(1)
        self.assertEqual((finger.app.page, finger.sent()), ("Callers", b""))

    def test_nothing_else_is_sent(self):
        """No page sends commands by itself, but for the question when a selector opens."""
        for page in LAYOUT["pages"]:
            finger = Finger(page)
            finger.app.wait(3)
            sent = finger.sent()
            key = next((key for key, name in S.PAGE.items() if name == page), None)
            self.assertEqual(sent.count(b"\x2a\xf1"), int(key is not None), page)
            self.assertNotRegex(sent, b"reboot|poweroff|halt", page)


class PanelAndHelper(unittest.TestCase):
    """From the finger to the dashboard and back to the screen."""

    def setUp(self):
        random.seed(self.id())
        self.spot = Hotspot(self)
        self.line = self.spot.screen(self)

    def carry(self, finger):
        """Give the helper what the panel has sent, as the driver of the screen does, and the panel the answer."""
        for part in finger.sent().split(END):
            if b"\x2a\xf1" in part:
                words = part.split(b"\x2a\xf1sudo neon-ultra ")[1].decode().split()
                self.spot.start(self, "--stay", *words).wait()
        for part in read(self.line, wait=0.3).split(END):
            if part:
                finger.app.send(part.decode())
        finger.app.wait(1)

    def test_link_and_unlink(self):
        finger = Finger("MMDVM")
        finger.app.wait(1)
        finger.tap("goDStar")
        self.carry(finger)
        self.assertEqual(finger.text(S.NOW), "NOT LINKED")
        for name in ("u2", "u2", "u2", "d3"):                   # 001 -> 030
            finger.tap(name)
        finger.tap("b1")
        self.assertEqual(finger.text(S.NOW), S.LINKING)
        self.carry(finger)
        self.assertEqual(finger.text(S.NOW), "REF030 C")
        finger.tap("b2")
        self.carry(finger)
        self.assertEqual(finger.text(S.NOW), "NOT LINKED")
        self.assertEqual(self.spot.posts(), [("dstar", {"to": "REF030", "module": "C"}), ("dstar", {"to": ""})])

    def test_the_tile_follows_the_link(self):
        """Linked, HOME: the field of the light says so.  Unlinked: it is empty again."""
        finger, field = Finger("SelDStar"), S.LINK_FIELD["DStar"]
        for button, text in (("b1", S.LINKED), ("b2", "")):
            finger.sent()                                       # not the question of the page: only the button counts
            finger.tap(button)
            self.carry(finger)
            finger.tap("b0")
            self.assertEqual((finger.app.page, finger.text(field)), ("MMDVM", text))
            finger.tap("goDStar")

    def test_unlink_reflector_on_the_home_page(self):
        finger = Finger("MMDVM")
        finger.app.wait(1)
        self.spot.link("m17", {"to": "M17-M17", "module": "C"})
        finger.tap("goM17")
        self.carry(finger)
        self.assertEqual(finger.text(S.NOW), "M17-M17 C")
        finger.tap("b0")
        finger.tap("b0")
        self.assertEqual((finger.app.page, finger.text(S.HOME_ANSWER)), ("MMDVM", S.UNLINKING))
        self.carry(finger)
        self.assertEqual(finger.text(S.HOME_ANSWER), "M17 UNLINKED")
        self.assertEqual(self.spot.posts(), [("m17", {"to": ""})])


if __name__ == "__main__":
    unittest.main()
