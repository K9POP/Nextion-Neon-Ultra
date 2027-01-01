#!/usr/bin/env python3
"""The buttons Restart Display and Restart Radio on Info, on nxwright's simulator: a finger on them, what they say, and what
the panel sends.  Nothing is restarted here, and no real driver has run the commands yet.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_restart.py

It runs the app in fb2-3.5/source, so build and copy first, or name the folder the build has written in FB2_SOURCE."""
import glob
import os
import random
import unittest

from PIL import Image, ImageChops

import fb2_restart as R
from test_lights import LANES, LAYOUT, SOURCE, STILL, TICK, TURN, button_box, crops, picture, ring, shot
from test_select import Finger

INFO = LAYOUT["pages"][R.PAGE]
DISPLAY, RADIO = (one.button for one in R.BUTTONS)
END = b"\xff\xff\xff"
FRAMES = {DISPLAY: b"\x2a\xf1sudo sh -c 'sleep 1; systemctl restart nextiondriver' &" + END,
          RADIO: b"\x2a\xf1sudo systemctl restart mmdvmhost" + END}


class Pills(unittest.TestCase):
    def setUp(self):
        random.seed(self.id())

    def finger(self):
        finger = Finger(R.PAGE)
        finger.app.wait(1)
        finger.sent()
        return finger

    def says(self, finger, **armed):
        """Which picture each button shows: as before, or the one after a first tap.  The panel has 5 or 6 bits a colour."""
        im = shot(finger.app)
        for button in FRAMES:
            for name, right in (("", not armed.get(button)), ("-again", bool(armed.get(button)))):
                off = ImageChops.difference(im.crop(button_box(button, R.PAGE)), picture(f"pic-{R.PAGE}-{button}{name}"))
                self.assertEqual(max(high for _, high in off.getextrema()) <= 8, right, f"{button}{name}, armed: {armed}")

    def test_two_taps_send_the_command(self):
        """The first tap sends nothing and says so; the second one sends, once, and the button is as before."""
        for button, frame in FRAMES.items():
            finger = self.finger()
            self.says(finger)
            for _ in range(2):                              # and all over again
                finger.down(button)
                self.says(finger, **{button: True})         # while the finger is on it, and when it is gone
                finger.app.release()
                self.says(finger, **{button: True})
                self.assertEqual(finger.sent(), b"")
                finger.app.wait(3)
                self.says(finger, **{button: True})
                finger.tap(button)
                self.assertEqual(finger.sent(), frame)
                self.says(finger)
                finger.app.wait(6)
                self.assertEqual(finger.sent(), b"")
                self.says(finger)

    def test_the_first_tap_is_forgotten_after_five_seconds(self):
        for button in FRAMES:
            finger = self.finger()
            finger.tap(button)
            finger.app.wait(4.7)
            self.says(finger, **{button: True})
            finger.app.wait(0.6)
            self.says(finger)
            finger.tap(button)                              # so this is a first one again
            self.assertEqual(finger.sent(), b"")
            finger.app.wait(4.7)                            # with all of its five seconds
            finger.tap(button)
            self.assertEqual(finger.sent(), FRAMES[button])

    def test_one_button_after_the_other(self):
        """A tap on each is no second tap.  Only the last one waits for one, with five seconds of its own."""
        finger = self.finger()
        finger.tap(DISPLAY)
        finger.app.wait(4)
        finger.tap(RADIO)
        self.says(finger, **{RADIO: True})
        finger.app.wait(4)
        self.says(finger, **{RADIO: True})
        finger.tap(DISPLAY)
        self.says(finger, **{DISPLAY: True})
        self.assertEqual(finger.sent(), b"")
        finger.tap(DISPLAY)
        self.assertEqual(finger.sent(), FRAMES[DISPLAY])

    def test_leaving_the_page_forgets_the_first_tap(self):
        """By HOME, or because the host opens the page of a call."""
        for leave in (lambda finger: finger.tap("b0"), lambda finger: finger.app.send("page DMR")):
            finger = self.finger()
            finger.tap(RADIO)
            leave(finger)
            self.assertNotEqual(finger.app.page, R.PAGE)
            finger.app.wait(0.5)
            finger.app.send("page " + R.PAGE)
            finger.app.wait(0.5)
            self.says(finger)
            finger.sent()
            finger.tap(RADIO)
            self.assertEqual(finger.sent(), b"")
            self.says(finger, **{RADIO: True})

    def test_they_stand_still(self):
        """Border, halo and words look the same at every tick of a lap, and as on the plate.  No tick paints there, and neither
        does a field: the clock the host writes is elsewhere."""
        tubes = [STILL[R.PAGE][one.words.replace("\n", " ")] for one in R.BUTTONS]
        parts = [box for tube, one in zip(tubes, R.BUTTONS) for box in (*ring(tube), button_box(one.button, R.PAGE))]
        fields = [button_box(name, R.PAGE) for name in INFO["components"] if name not in FRAMES]
        painted = [(x, y, x + w, y + h) for lane in LANES[R.PAGE] for x, y, w, h in set(crops(lane, "steps"))]
        for x0, y0, x1, y1 in fields + painted:
            for left, top, right, low in parts:
                self.assertFalse(x0 < right and left < x1 and y0 < low and top < y1, (x0, y0, x1, y1))
        finger, plate = self.finger(), picture("plate-" + R.PAGE)
        for tick in range(TURN + 1):
            finger.app.send(f't2.txt="12/17/26 13:45:{tick:02d}"')
            finger.app.wait(TICK)
            im = shot(finger.app)
            for box in parts:
                off = ImageChops.difference(im.crop(box), plate.crop(box)).getextrema()
                self.assertLessEqual(max(high for _, high in off), 8, f"tick {tick}, {box}")

    def test_both_are_neon_like_home(self):
        """The colour and the hot middle of HOME, on border and words."""
        home = next(lane["tube"] for lane in LANES[R.PAGE] if lane["name"] == "HOME tile")
        hot = Image.new("RGB", (1, 1), home["hot"]).getpixel((0, 0))
        for one in R.BUTTONS:
            tube = STILL[R.PAGE][one.words.replace("\n", " ")]
            self.assertEqual([tube[k] for k in ("color", "hot", "width")], [home[k] for k in ("color", "hot", "width")])
            for name in ("", "-again"):
                im = picture(f"pic-{R.PAGE}-{one.button}{name}")
                words = im.crop((8, 6, im.width - 8, im.height - 6))        # without border and halo
                near = [px for px in words.getdata() if max(abs(a - b) for a, b in zip(px, hot)) <= 60]
                self.assertGreater(len(near), 40, one.button + name)

    def test_only_on_info(self):
        """No other page restarts anything, and the previews show both buttons before any tap."""
        for path in glob.glob(os.path.join(SOURCE, "pages", "*.nx")):
            with open(path, encoding="utf-8") as fh:
                there = fh.read().count("systemctl")
            self.assertEqual(there, 2 if os.path.basename(path) == R.PAGE + ".nx" else 0, path)
        with Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "previews", f"preview-{R.PAGE}.png")) as im:
            still = im.convert("RGB")
        for button in FRAMES:
            self.assertEqual(still.crop(button_box(button, R.PAGE)).tobytes(), picture(f"pic-{R.PAGE}-{button}").tobytes())


if __name__ == "__main__":
    unittest.main()
