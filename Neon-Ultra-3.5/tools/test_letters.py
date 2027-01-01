#!/usr/bin/env python3
"""Tests of the letters: names in the languages of Europe, from the font files to the simulated screen.

    python3 fb2-3.5/tools/test_letters.py                       the fonts and the previews
    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_letters.py    also the panel, on nxwright's simulator

They read fb2_layout.json and fb2-3.5/source, so build and copy first, or name the folder the build
has written in FB2_SOURCE."""
import glob
import io
import json
import os
import sys
import tomllib
import unicodedata
import unittest

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_fonts                                    # noqa: E402
import fb2_scroll                                   # noqa: E402
import fb_plate as F                                # noqa: E402
import panel_font                                   # noqa: E402

try:
    from nxwright.testing import AppSimulation
except ImportError:
    AppSimulation = None

with open(os.path.join(HERE, "fb2_layout.json"), encoding="utf-8") as fh:
    LAYOUT = json.load(fh)
POLISH = "łŁóÓżŻźŹćĆąĄęĘśŚńŃ"
WORDS = {"Polish": POLISH, "Czech, Slovak": "áčďéěíňóřšťúůýžľĺŕôÁČĎÉĚÍŇÓŘŠŤÚŮÝŽĽĹŔÔ", "German": "äöüßÄÖÜ",
         "French": "àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ", "Spanish, Portuguese": "áéíñóúüãõÁÉÍÑÓÚÜÃÕ", "Nordic": "åäöæøðþÅÄÖÆØÐÞ",
         "Hungarian": "áéíóöőúüűÁÉÍÓÖŐÚÜŰ", "Croatian": "čćđšžČĆĐŠŽ", "Romanian": "ăâîșțĂÂÎȘȚ"}
NAME = "Andrzej Wólka"          # nobody: the made-up caller of the preview, SP0DEMO
LONG = "Żółć Gęślą Jaźń, Świętosław z Łodzi"


def load(name):
    return panel_font.ZiFont(os.path.join(SOURCE, "fonts", name + ".zi"))


def component(page, name):
    with open(os.path.join(SOURCE, "pages", page + ".page.toml"), "rb") as fh:
        return next(c for c in tomllib.load(fh)["component"] if c["name"] == name)


FONTS = {name: load(name) for name in LAYOUT["fonts"]}


class Fonts(unittest.TestCase):
    def test_the_project_is_in_utf8(self):
        with open(os.path.join(SOURCE, "app.toml"), "rb") as fh:
            self.assertEqual(tomllib.load(fh)["encoding"], "utf-8")

    def test_every_font_has_the_letters(self):
        """In the header, in the table, and as dots: none is blank, and none is the plain letter.  Only the hot fonts may lack
        a mark: they are the bright middle of thick strokes, on top of the glow, and a thin accent has none."""
        self.assertGreater(len(FONTS), 60)
        for name, font in FONTS.items():
            self.assertTrue(font.utf8, name)
            for language, letters in WORDS.items():
                self.assertEqual([ch for ch in letters if ord(ch) not in font.entries], [], (name, language))
                for ch in letters:
                    self.assertTrue(font.glyph(ord(ch))[1], (name, ch))
                    plain = fb2_fonts.PLAIN_LETTER.get(ch, unicodedata.normalize("NFD", ch)[0])
                    if plain != ch and not name.endswith("-hot"):
                        self.assertNotEqual(font.glyph(ord(ch)), font.glyph(ord(plain)), (name, ch))
            self.assertEqual(set(fb2_fonts.CHARSET) - set(font.entries), set(), name)

    def test_every_field_has_such_a_font(self):
        """Also those that the generator did not make, whatever page they are on."""
        seen = 0
        for path in glob.glob(os.path.join(SOURCE, "pages", "*.page.toml")):
            with open(path, "rb") as fh:
                for c in tomllib.load(fh)["component"]:
                    if c["type"] == "text":
                        self.assertIn(c["font"], FONTS, (path, c["name"]))
                        seen += 1
        self.assertGreater(seen, 100)

    def test_ascii_is_as_it_was(self):
        """Dot for dot the fonts of the kit, so nothing that was right has moved."""
        shared = [name for name in FONTS if name.startswith("font-")]
        self.assertGreaterEqual(len(shared), len(fb2_fonts.BASE))
        for name in shared:
            was = panel_font.ZiFont(os.path.join(F.PANEL_FONTS, name + ".zi"))
            self.assertEqual(was.height, FONTS[name].height)
            for code in fb2_fonts.ASCII:
                self.assertEqual(FONTS[name].glyph(code), was.glyph(code), (name, chr(code)))


class Preview(unittest.TestCase):
    def test_the_name_in_the_preview(self):
        """Exactly these letters are on the picture of Callers, and not those of a font that lacks one."""
        c = component("Callers", "n1")
        with Image.open(os.path.join(HERE, "..", "previews", "preview-Callers.png")) as im:
            got = im.convert("RGB").crop(F.area(c))
        for text, same in ((NAME, True), (NAME.replace("ó", " "), False), (NAME.replace("ó", "o"), False)):
            self.assertEqual(off(got, drawn(c, text)) <= 8, same, text)


def drawn(c, text):
    want = Image.new("RGB", (F.W, F.H))
    panel_font.draw(want, FONTS[c["font"]], c, text)
    return want.crop(F.area(c))


def off(one, other):
    return max(high for _, high in ImageChops.difference(one, other).getextrema())


@unittest.skipUnless(AppSimulation, "nxwright is not installed for this Python")
class Panel(unittest.TestCase):
    def test_letters_on_the_screen(self):
        """The panel finds every one, 8 levels of difference are its rounding of colours."""
        app = AppSimulation(SOURCE, page="Callers")
        c = component("Callers", "n1")
        for text in (NAME, "łÓż", *(letters[at:at + 8] for letters in WORDS.values() for at in range(0, len(letters), 8))):
            app.send(f'n1.txt="{text}"')
            self.assertEqual(app.value("n1.txt"), text)
            got = Image.open(io.BytesIO(app.screen()["png"])).convert("RGB").crop(F.area(c))
            self.assertLessEqual(off(got, drawn(c, text)), 8, text)
            self.assertGreater(off(got, drawn(c, " " * len(text))), 8, text)

    def test_no_letter_is_cut(self):
        """A long name runs through its box one letter at a time, never half a one."""
        app = AppSimulation(SOURCE, page="MMDVM")
        app.send(f't31.txt="{LONG}"')
        app.send(f't1.txt="{LONG}"')
        tick, round_, seen = LAYOUT["anim"]["ms"] / 1000, (LONG + fb2_scroll.GAP) * 3, set()
        for _ in range(len(LONG) + fb2_scroll.HOLD + len(fb2_scroll.GAP) + 4):
            app.wait(tick * fb2_scroll.EVERY)
            text = app.value("mq1.txt")
            self.assertEqual(app.value("t1.txt"), LONG)
            self.assertIn(text, round_)
            seen.add(text)
        self.assertGreater(len(seen), len(LONG))

    def test_room_for_a_name(self):
        """The fields of names hold as many letters of two bytes as they had room for letters of one."""
        for page, name, letters in (("Callers", "n1", 22), ("MMDVM", "lc2", 22), ("MMDVM", "t31", 64)):
            app = AppSimulation(SOURCE, page=page)
            app.send(f'{name}.txt="{"ł" * letters}"')
            self.assertEqual(app.value(name + ".txt"), "ł" * letters, (page, name))


if __name__ == "__main__":
    unittest.main()
