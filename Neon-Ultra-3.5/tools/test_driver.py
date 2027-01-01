#!/usr/bin/env python3
"""What the driver of the screen writes meets a component on every page where it writes it, and the fields that stand still are
drawn only when they say something else.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_driver.py

It runs what is in fb2-3.5/source, so build and copy first, or name the folder the build has written in FB2_SOURCE."""
import io
import os
import sys
import tomllib
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_clock                                    # noqa: E402
import fb2_driver as D                              # noqa: E402
import fb2_map                                      # noqa: E402
import fb2_trials                                   # noqa: E402

try:
    from nxwright.testing import AppSimulation
except ImportError:
    AppSimulation = None

# One round of the readings of the processor, as MMDVM-Display writes them while it is idle, and the clock.
ROUND = ('t20.txt="42.5"', 't21.txt="1000 MHz"', 't22.txt="0.12"', "cpuload.val=12", 't23.txt="80"',
         "MMDVM.status.val=24", "click S0,1", 't2.txt="12/30/2026 11:59:59 PM"')
MODEL = 'msg1.txt="Model Unknown"', 'msg2.txt=""'
# The home page as it opens; fields of the contract with the driver, in its order.
IDLE = ("page MMDVM", 't1.txt="MMDVM IDLE"', 't0.txt="N0CALL/1234567"', 't4.txt="N0CALL"', 't5.txt="1234567"',
        't3.txt="192.168.1.50"', 't30.txt="445.0000"', 't32.txt="440.0000"', 't31.txt="Hometown, USA"')
PAGES = ("MMDVM", "DStar", "DMR", "YSF", "P25", "NXDN", "POCSAG", "M17", "Info", "WPSD")     # the number is the place


def toml(*path):
    with open(os.path.join(SOURCE, *path), "rb") as fh:
        return tomllib.load(fh)


def components(page):
    return {c["name"]: c for c in toml("pages", page + ".page.toml")["component"]}


class Contract(unittest.TestCase):
    def test_pages_have_their_numbers(self):
        self.assertEqual(tuple(toml("app.toml")["pages"][:len(PAGES)]), PAGES)

    def test_every_page_has_the_touch_area(self):
        """The simulator does not mind a click that leads nowhere, the panel does: 0x02."""
        for page in toml("app.toml")["pages"]:
            comps = components(page)
            self.assertEqual(comps[D.CLICKED]["type"], "hotspot", page)
            self.assertEqual(list(comps)[-1], D.CLICKED, f"{page}: the others would get new numbers")

    def test_status_is_a_global_number(self):
        status = components("MMDVM")[D.STATUS]
        self.assertEqual((status["type"], status["vscope"], status.get("sta", 0)), ("variable", 1, 0))

    def test_fields_of_the_home_page(self):
        comps = components("MMDVM")
        for name in ("t0", "t1", "t2", "t3", "t4", "t5", "t20", "t21", "t22", "t23", "t30", "t31", "t32"):
            self.assertEqual((comps[name]["type"], comps[name]["vscope"]), ("text", 1), name)
        for name in ("b0", "b1", "b2"):
            self.assertEqual(comps[name]["type"], "button")


@unittest.skipUnless(AppSimulation, "nxwright is not installed for this Python")
class Panel(unittest.TestCase):
    def errors(self, app, commands):
        """Commands that the panel answers with an error."""
        out = []
        for command in commands:
            before = len(app.sent)
            app.send(command)
            app.wait(0.02)
            if bytes(app.sent[before:]):
                out.append((command, bytes(app.sent[before:]).hex(" ")))
        return out

    def test_nothing_is_an_error(self):
        app = AppSimulation(SOURCE, page="MMDVM")
        self.assertEqual(self.errors(app, (*IDLE, *ROUND, *MODEL)), [])
        for page in (*fb2_clock.HOST_WRITES, fb2_map.PAGE):     # the driver is idle, and does not know that they are open
            self.assertEqual(self.errors(AppSimulation(SOURCE, page=page), ROUND), [], page)

    def test_steady_fields_are_drawn_once(self):
        """The font never changes, and no pixel does: neither with the flicker of the others, nor when the driver writes the
        same text again.  A new text is there at the next tick."""
        app, boxes = AppSimulation(SOURCE, page="MMDVM"), components("MMDVM")
        for command in IDLE:
            app.send(command)
        app.wait(1)

        def look():
            im = Image.open(io.BytesIO(app.screen()["png"])).convert("RGB")
            return {name: im.crop((c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"])).tobytes()
                    for name in (*fb2_trials.STEADY, "lc1") for c in [boxes[name]]}
        app.send('lc1.txt="SP0DEMO"')
        app.wait(0.4)
        first, fonts, others = look(), {name: app.value(name + ".font") for name in fb2_trials.STEADY}, set()
        for n in range(2 * fb2_trials.ROUND):
            if n % 5 == 0:
                for command in IDLE[1:] + ROUND:
                    app.send(command)
            app.wait(0.2)
            now = look()
            others.add(now.pop("lc1"))
            self.assertEqual(now, {name: first[name] for name in now}, f"tick {n}")
            self.assertEqual({name: app.value(name + ".font") for name in fonts}, fonts)
        self.assertEqual(len(others), len(fb2_trials.GLOWS))        # the last caller does flicker
        app.send('t30.txt="446.5000"')
        app.wait(0.21)
        self.assertEqual(app.value("rxf.txt"), "446.5000")
        now = look()
        self.assertNotEqual(now["rxf"], first["rxf"])
        self.assertEqual((now["own"], now["txf"]), (first["own"], first["txf"]))

    def test_steady_fields_after_another_page(self):
        app = AppSimulation(SOURCE, page="MMDVM")
        for command in (*IDLE, "page Info", "page MMDVM"):
            app.send(command)
            app.wait(0.5 if command.startswith("page") else 0.21)
        self.assertEqual([app.value(name + ".txt") for name in fb2_trials.STEADY], ["N0CALL", "445.0000", "440.0000"])

    def test_steady_code_writes_only_what_is_new(self):
        with open(os.path.join(SOURCE, "pages", "MMDVM.nx"), encoding="utf-8") as fh:
            code = fh.read()
        self.assertIn("".join(f"  {line}\n" for line in fb2_trials.steady_code()), code)
        for name, source in fb2_trials.STEADY.items():
            self.assertNotIn(f"{name}.font=", code)
            self.assertEqual(code.count(f"  {name}.txt="), 1, name)
            comps = components("MMDVM")
            self.assertEqual(comps[name]["txt_maxl"], comps[source]["txt_maxl"], "a text that is cut would be new for ever")


if __name__ == "__main__":
    unittest.main()
