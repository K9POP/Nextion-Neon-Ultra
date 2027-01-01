#!/usr/bin/env python3
"""Tests of the name of the hotspot's software, WPSD or Pi-Star, on the boot page and in the credits of Info.

    python3 fb2-3.5/tools/test_host.py                       the lines, and the pages the build has written
    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_host.py    also the panel's code, on nxwright's simulator

It looks at the app in fb2-3.5/source, so build and copy first, or name the folder the build has written in FB2_SOURCE."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_host as H                                # noqa: E402

try:
    from nxwright.testing import SourceFolderRunner
except ImportError:
    SourceFolderRunner = None

LINES = {"WPSD Palisade": "WPSD Palisade by W0CHP", "WPSD": "WPSD by W0CHP", "Pi-Star": "Pi-Star by MW0MWZ",
         "Pi-Star OS": "Pi-Star OS by MW0MWZ", H.WAITING: "", "": "", "Something new": "Something new"}


def text(name):
    with open(os.path.join(SOURCE, "pages", name), encoding="utf-8") as fh:
        return fh.read()


def component(page, name):
    return next(part for part in text(page + ".page.toml").split("[[component]]") if f'\nname = "{name}"\n' in part)


class Pages(unittest.TestCase):
    def test_lines(self):
        """One system on it, never both."""
        self.assertEqual({name: H.credit(name) for name in LINES}, LINES)
        self.assertEqual(set(H.MAKERS), set(LINES) - {H.WAITING, "", "Something new"})
        self.assertLessEqual(max(map(len, LINES.values())), H.CREDIT_MAXL)

    def test_the_field_of_the_boot_page(self):
        """The helper can write it from any page, and it is still there for Info.  The page has the number it always had."""
        part = component(H.PAGE, H.FIELD)
        self.assertIn(f'txt = "{H.WAITING}"', part)
        self.assertRegex(part, r"vscope = 1\b")
        self.assertEqual(int(re.search(r"txt_maxl = (\d+)", part)[1]), H.MAXL)
        pages = re.findall(r'^ +"(\w+)",$', re.search(r"(?ms)^pages = \[\n(.*?)^\]", open(
            os.path.join(SOURCE, "app.toml"), encoding="utf-8").read())[1], re.M)
        self.assertEqual(pages[9], H.PAGE)

    def test_the_plate_of_the_boot_page(self):
        """All modes and the notice are on the plate, so they are there without the helper.  The name of the system is not."""
        import fb2_fonts
        import fb2_plate as T
        fb2_fonts.load(T.F)
        page = T.page_wpsd()
        self.assertIn(T.NOTICE, page.words)
        self.assertIn(["DMR", "D-STAR", "YSF", "P25", "NXDN", "POCSAG", "M17"], [word.split() for word in page.words])
        self.assertEqual(H.check_plate(page), [])

    def test_info_has_the_code(self):
        self.assertIn("".join(f"  {line}\n" for line in H.credit_code()), text("Info.nx"))


@unittest.skipUnless(SourceFolderRunner, "nxwright is not installed for this Python")
class PanelCode(unittest.TestCase):
    def test_every_name_after_every_other(self):
        """Also when the helper knows it only after Info has opened, and Palisade after WPSD.  The line is in neon and runs if it
        is too long, so the code reads its font and that of its running text as well; which one they have is all the same here."""
        screen, names = SourceFolderRunner(SOURCE), [*LINES, *reversed(LINES)]
        fonts = {f"{name}.font": 9 for name in (H.CREDIT, "mq" + H.CREDIT)}
        last, line = "", ""
        for name in names:
            got = screen.run("Info", [("fxtimer", "timer")], {
                **fonts, f"{H.PAGE}.{H.FIELD}.txt": name, f"{H.LAST}.txt": last, f"{H.CREDIT}.txt": line}, blank_fields=True)
            self.assertFalse(got.get("refusals"))
            last, line = got.get(f"{H.LAST}.txt", last), got.get(f"{H.CREDIT}.txt", line)
            self.assertEqual((last, line), (name, LINES[name]))


if __name__ == "__main__":
    unittest.main()
