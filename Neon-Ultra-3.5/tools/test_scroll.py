#!/usr/bin/env python3
"""Tests of the running texts.

    python3 fb2-3.5/tools/test_scroll.py                       the steps in Python
    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_scroll.py    also the panel's code, on nxwright's simulator

They read fb2_layout.json and fb2-3.5/source, so build and copy first, or name the folder the build
has written in FB2_SOURCE."""
import io
import json
import os
import re
import sys
import tomllib
import unittest

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_fonts                                    # noqa: E402
import fb2_scroll as R                              # noqa: E402
import fb2_temp                                     # noqa: E402
import fb2_trials                                   # noqa: E402
import fb_plate as F                                # noqa: E402
import panel_font                                   # noqa: E402

try:
    from nxwright.testing import AppSimulation, SourceFolderRunner
except ImportError:
    AppSimulation = SourceFolderRunner = None

with open(os.path.join(HERE, "fb2_layout.json"), encoding="utf-8") as fh:
    LAYOUT = json.load(fh)
for _name, _path in LAYOUT["fonts"].items():        # those the build has drawn itself
    F._zi[_name] = panel_font.ZiFont(os.path.join(HERE, _path))
NEON = {(page, neon["field"]): neon for page, neons in LAYOUT["anim"]["neon"].items() for neon in neons}


def neon_given(page):
    """What the event code reads of the neon fields before it sets it: the font, and the last text."""
    given = {}
    for name in (field for at, field in NEON if at == page):
        given.update({f"{name}.font": 9, f"{R.MARK}{R.tag(name)}.font": 9,
                      fb2_trials.last_var(name) + ".txt": ""})
    return given


FIELDS = {(page, name): at for page, fields in LAYOUT["anim"]["scroll"].items()
          for name, at in fields.items()}
TICK = LAYOUT["anim"]["ms"] / 1000
PLACE = "Hometown, Some County, USA, FN31pr"
SHORT = "FN31pr"
# free texts, wide and narrow ones, letters of two bytes, and characters that the list of widths does not have
TEXTS = (PLACE, SHORT, "", "Hometown, USA", "WWWWWWWWWWWW", "WWWWWWWWWWWWW", "i" * 30, "i" * 60,
         "Kansas City EM29", "N VA3ABCD Jonathan Smithson, Ohio", 'A "big" town & more, 100% (yes)!',
         "Zürich, Switzerland, JN47", "1296.0000 MHz", "TG16777215", "Andrzej Wólka", "Żółć Gęślą Jaźń Świętosław",
         "łÓż" * 12, "ĂÎȘȚŐŰŘŮĐŽ" * 3, "Жук 東京 €100")


def listed(text):
    """Whether the panel knows the width of every character."""
    return all(ord(ch) in fb2_fonts.CHARSET and ch not in '"\\' for ch in text)


def cut(text, room):
    """What of a text goes into so many bytes, in whole letters."""
    return text.encode()[:room].decode(errors="ignore")


def component(page, name):
    return LAYOUT["pages"][page]["components"][name]


class Steps(unittest.TestCase):
    def test_width_is_that_of_the_font(self):
        for (page, name), at in FIELDS.items():
            font = F.pfont(at["font"])
            for text in TEXTS:
                if listed(text):
                    self.assertEqual(R.text_width(font, text), font.width(text))
                else:
                    self.assertGreaterEqual(R.text_width(font, text), font.width(text))

    def test_runs_exactly_when_it_would_be_cut(self):
        for (page, name), at in FIELDS.items():
            for text in TEXTS:
                if not listed(text):
                    continue
                runs = F.pfont(at["font"]).width(text) > component(page, name)["w"]
                self.assertEqual(R.Marquee(at).step(text) is not None, runs, (page, name, text))

    def test_steady_neon_begins_as_another_text(self):
        """Its hot middle is painted with another text only.  So no text that is too long may be as long as the running one
        shows at once: it would have no hot middle until it moves."""
        steady = [at for at in FIELDS if NEON.get(at, {}).get("steady")]
        self.assertTrue(steady)
        for page, name in steady:
            at = FIELDS[page, name]
            self.assertTrue(at["room"] <= at["limit"] or at["room"] > component(page, name)["txt_maxl"], (page, name))

    def test_every_character_comes_to_the_left_edge(self):
        at = FIELDS["MMDVM", "t1"]
        marquee, seen = R.Marquee(at), []
        whole = PLACE + R.GAP
        for _ in range(2 * (len(whole) + R.HOLD)):
            window = marquee.step(PLACE)
            if window is not None:
                self.assertIn(window, whole + PLACE)
                self.assertTrue(window.endswith(PLACE))
                seen.append(len(whole) + len(PLACE) - len(window))
        self.assertEqual(seen, 2 * list(range(len(whole))))

    def test_other_fields_fit(self):
        """Names of the flag table, and readings: they have no code to run."""
        for page, names in R.FIXED.items():
            for name in names & {"t200", "t202"}:
                c = component(page, name)
                with open(os.path.join(SOURCE, "pages", page + ".nx"), encoding="utf-8") as fh:
                    countries = set(re.findall(name + r'\.txt="([^"]*)"', fh.read()))
                self.assertGreater(len(countries), 100)
                for country in countries:
                    self.assertLessEqual(F.pfont(c["font"]).width(country), c["w"], country)
                    self.assertLessEqual(len(country.encode()), c["txt_maxl"], country)
        for page, name, text in (("MMDVM", fb2_temp.SHOWN, "107.66 °F"),
                                 ("DMR", "t4", "-120dBm"), ("DMR", "t6", "50.0%"),
                                 ("M17", "t2", "-120dBm"), ("M17", "t3", "100.0%")):
            c = component(page, name)
            self.assertLessEqual(F.pfont(c["font"]).width(text), c["w"], (page, name))


def shot(app):
    return Image.open(io.BytesIO(app.screen()["png"])).convert("RGB")


@unittest.skipUnless(AppSimulation, "nxwright is not installed for this Python")
class PanelCode(unittest.TestCase):
    def test_source_is_up_to_date(self):
        for page, fields in LAYOUT["anim"]["scroll"].items():
            with open(os.path.join(SOURCE, "pages", page + ".nx"), encoding="utf-8") as fh:
                self.assertIn("".join(f"  {line}\n" for line in R.scroll_code(fields)), fh.read())

    def test_same_steps_as_in_python(self):
        """Every field with every text, one after the other, the variables carried along."""
        screen = SourceFolderRunner(SOURCE)
        for (page, name), at in FIELDS.items():
            marquee, n, values = R.Marquee(at), R.tag(name), {}
            for text in TEXTS:
                text = cut(text, component(page, name)["txt_maxl"])
                for _ in range(4 if at["limit"] != FIELDS["MMDVM", "t1"]["limit"] else 55):
                    want = marquee.step(text)
                    given = {k: v for k, v in values.items() if k.startswith(R.MARK)}
                    values = screen.run(page, [("fxtimer", "timer")],
                                        {**neon_given(page), **given, f"{name}.txt": text, f"{R.MARK}{n}.txt": "untouched",
                                         **({fb2_trials.STEADY[name] + ".txt": text} if name in fb2_trials.STEADY else {}),
                                         R.SHARED_GAP + ".txt": R.GAP, R.COUNT: R.EVERY - 1}, blank_fields=True)
                    self.assertFalse(values.get("refusals"))
                    self.assertEqual(values[f"{name}.txt"], text)       # the field stays as it is
                    got = values[f"{R.MARK}{n}.txt"]
                    self.assertEqual(got, "untouched" if want is None else want[:at["room"]],
                                     (page, name, text))

    def look(self, app, page, name, text, shown=None):
        """The box of a field on the simulated screen shows this text.  A panel has 5 or 6 bits a
        colour, so small differences are rounding.  shown: the component on top, if not the field.
        Neon has the font of its glow now, and its hot middle, whose edges are rounded twice."""
        c, neon = component(page, name), NEON.get((page, name))
        want, font, most = Image.new("RGB", F.rect(0, 0, F.W, F.H)[2:]), c["font"], 8
        if neon:
            font, most = app.value(f"{shown or name}.font"), 24
            if font not in neon["fonts"]:           # its number in the project
                with open(os.path.join(SOURCE, "app.toml"), "rb") as fh:
                    font = tomllib.load(fh)["fonts"][font]
            self.assertIn(font, neon["fonts"])
        panel_font.draw(want, F.pfont(font), c, text)
        if neon:
            fb2_trials.draw_core(want, F.pfont(neon["hot"]), c, text, neon["hot_color"])
        off = ImageChops.difference(shot(app).crop(F.area(c)), want.crop(F.area(c)))
        self.assertLessEqual(max(high for _, high in off.getextrema()), most, (page, name, text))

    def test_status_on_the_screen(self):
        app = AppSimulation(SOURCE, page="MMDVM")
        app.send(f't1.txt="{PLACE}"')
        self.look(app, "MMDVM", "t1", PLACE)
        app.wait(8)
        window = app.value("mq1.txt")
        self.assertFalse(PLACE.startswith(window[:10]))
        self.look(app, "MMDVM", "t1", window)
        # the same text again does not start it anew
        step = app.value("mqp1.val")
        app.send(f't1.txt="{PLACE}"')
        app.wait(2 * TICK * R.EVERY)
        self.assertGreater(app.value("mqp1.val"), step)
        self.look(app, "MMDVM", "t1", app.value("mq1.txt"))
        # Info and back: the field is global, the whole text is still there
        app.send("page Info")
        app.wait(1)
        app.send("page MMDVM")
        self.look(app, "MMDVM", "t1", PLACE)
        app.wait(6)
        self.assertEqual(app.value("t1.txt"), PLACE)
        self.look(app, "MMDVM", "t1", app.value("mq1.txt"))
        # a short one stands still at once, and stays
        app.send(f't1.txt="{SHORT}"')
        self.look(app, "MMDVM", "t1", SHORT)
        for _ in range(3):
            app.wait(3)
            self.look(app, "MMDVM", "t1", SHORT)

    def test_long_caller_and_the_end_of_the_call(self):
        for page, name, call, quiet in (("M17", "t0", "N N0CALL Alexander Portable", "Listening"),
                                        ("DMR", "t2", "2 N N0CALL Alexander", "2 Listening")):
            app = AppSimulation(SOURCE, page=page)
            app.wait(1)
            gate = "fxs3" if name == "t0" else "fxs4"       # the light of its box
            app.send(f'{name}.txt="{call}"')
            for _ in range(4):
                app.wait(3.1)
                self.assertEqual(app.value(gate), 1)
                self.assertEqual(app.value(f"{name}.txt"), call)
                self.look(app, page, name, app.value(f"mq{name[1:]}.txt"), f"mq{name[1:]}")
            app.send(f'{name}.txt="{quiet}"')
            app.wait(1)
            self.assertEqual(app.value(gate), 0)
            self.look(app, page, name, quiet)


if __name__ == "__main__":
    unittest.main()
