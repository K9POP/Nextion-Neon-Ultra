#!/usr/bin/env python3
"""Tests of the CPU temperature: its colour, and its degree sign.

    python3 fb2-3.5/tools/test_temp.py                       the decision in Python
    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_temp.py    also the panel's code, on nxwright's simulator

The second one runs the app in fb2-3.5/source, so build and copy first, or name the folder the build
has written in FB2_SOURCE."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_temp as T                                # noqa: E402
from fb_plate import P                              # noqa: E402

try:
    from nxwright.testing import AppSimulation, SourceFolderRunner
except ImportError:
    AppSimulation = SourceFolderRunner = None

CASES = {"42.5 °C": False, "60.0 °C": False, "60.1 °C": True, "61.0 °C": True, "100.0 °C": True,
         "9.9 °C": False, "107.6 °F": False, "140.0 °F": False, "140.1 °F": True, "212.0 °F": True,
         "61 °C": True, "60 °C": False, "": False}


def as_sent(text):
    """A text of the host as a panel in UTF-8 gets it: the degree sign is the single byte B0, which is no character there."""
    return text.encode("latin-1").decode("utf-8", "surrogateescape")


class Decision(unittest.TestCase):
    def test_cases(self):
        for text, hot in CASES.items():
            self.assertEqual(T.is_hot(text), hot, text)

    def test_the_text_stays(self):
        for text in CASES:
            self.assertEqual(T.shown(text), text)
            self.assertEqual(T.shown(as_sent(text)), text)

    def test_limits_are_the_same_temperature(self):
        self.assertEqual((T.TEMP_MAX, T.TEMP_MAX_F), (60, 140))


NEON_GIVEN = {"lc1.font": 9, "mqlc1.font": 9,
              "neonlastown.txt": "", "neonlastrxf.txt": "", "neonlasttxf.txt": "", "neonlastlc1.txt": ""}
               # the neon fields the event code reads before it sets them (glow font, last text)


@unittest.skipUnless(SourceFolderRunner, "nxwright is not installed for this Python")
class PanelCode(unittest.TestCase):
    def test_source_is_up_to_date(self):
        with open(os.path.join(SOURCE, "pages", "MMDVM.nx"), encoding="utf-8") as fh:
            self.assertIn("".join(f"  {line}\n" for line in T.temp_code()), fh.read())

    def test_cases_one_after_the_other(self):
        screen, values = SourceFolderRunner(SOURCE), {}
        shown = T.SHOWN
        for text, hot in [*CASES.items(), *reversed(CASES.items())]:
            given = {k: v for k, v in values.items()
                     if k.split(".")[0] in {*T.TEXT_VARS, *T.NUMBER_VARS} or k in (shown + ".pco", shown + ".txt")}
            # the code compares the colour it reads with the one it wants before it sets it
            given.setdefault(shown + ".pco", T.panel_colour(P[T.GOOD]))
            values = screen.run("MMDVM", [("fxtimer", "timer")],
                                {**NEON_GIVEN, **given, T.FIELD + ".txt": text}, blank_fields=True)
            self.assertFalse(values.get("refusals"))
            self.assertEqual(int(values[shown + ".pco"]), T.panel_colour(P[T.HOT if hot else T.GOOD]), text)
            self.assertEqual(values[shown + ".txt"], text)

    def test_the_single_byte_of_the_host(self):
        """The same on the running app, with the degree sign as the host sends it."""
        app = AppSimulation(SOURCE, page="MMDVM")
        for text, hot in CASES.items():
            app.send(f'{T.FIELD}.txt="{as_sent(text)}"')
            app.wait(0.5)
            self.assertEqual(app.value(T.SHOWN + ".txt"), text)
            self.assertEqual(int(app.value(T.SHOWN + ".pco")), T.panel_colour(P[T.HOT if hot else T.GOOD]), text)


if __name__ == "__main__":
    unittest.main()
