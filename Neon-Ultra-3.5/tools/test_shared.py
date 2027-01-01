#!/usr/bin/env python3
"""Plates cut into pieces that pages share, on small pages made up for it, see fb2_shared.py.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_shared.py

No project has to be built for this.  That the pieces of the real pages make their plates, the patcher looks at itself."""
import os
import random
import sys
import unittest

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fb2_shared as S                              # noqa: E402

WIDE, HIGH = 20 * S.CELL[0], 40 * S.CELL[1]         # 320x240
OWN = "#000C28"


def page(*spots, own=OWN):
    """A page in one colour, with a picture of noise in some places: box, number of the noise."""
    im = Image.new("RGB", (WIDE, HIGH), own)
    for (x0, y0, x1, y1), seed in spots:
        im.paste(Image.frombytes("RGB", (x1 - x0, y1 - y0), random.Random(seed).randbytes((x1 - x0) * (y1 - y0) * 3)), (x0, y0))
    return im


def bytes_of(plates, boxes):
    """What the pieces take, each one stored once."""
    parts = {(part.size, part.tobytes()) for name, plate in plates.items() for part in map(plate.crop, boxes[name])}
    return sum(w * h * 2 for (w, h), _ in parts)


class Pieces(unittest.TestCase):
    def cut(self, plates, families=()):
        """Cuts, and looks whether the pieces of every page make its plate again and lie beside each other."""
        colours, boxes = S.cut(plates, families)
        for name, plate in plates.items():
            again, times = Image.new("RGB", plate.size, "#%06X" % colours[name]), Image.new("L", plate.size)
            for box in boxes[name]:
                again.paste(plate.crop(box), box[:2])
                times.paste(times.crop(box).point(lambda v: v + 1), box[:2])
            self.assertIsNone(ImageChops.difference(again, plate).getbbox(), name)
            self.assertLessEqual(times.getextrema()[1], 1, f"{name}: two pieces in one place")
            self.assertEqual(boxes[name], sorted(boxes[name], key=lambda box: (box[1], box[0])), f"{name}: not from the top down")
        return boxes

    def test_what_is_the_same_is_stored_once(self):
        """The upper half is the same on both pages, the lower one is not: three halves, not four."""
        half, plates = (0, 0, WIDE, HIGH // 2), {}
        for name, seed in (("one", 1), ("two", 2)):
            plates[name] = page((half, 0), ((0, HIGH // 2, WIDE, HIGH), seed))
        boxes = self.cut(plates)
        self.assertEqual({name: len(those) for name, those in boxes.items()}, {"one": 2, "two": 2})
        self.assertEqual(bytes_of(plates, boxes), 3 * WIDE * HIGH)

    def test_the_own_colour_needs_no_piece(self):
        """Each page has its own; a page with nothing else has no pieces at all."""
        spot = S.CELL[0] * 4, S.CELL[1] * 10, S.CELL[0] * 12, S.CELL[1] * 30
        plates = {"spot": page((spot, 3)), "black": page((spot, 3), own="#000000"), "empty": page(own="#001808")}
        boxes = self.cut(plates)
        self.assertEqual(boxes, {"spot": [spot], "black": [spot], "empty": []})

    def test_a_family_is_cut_by_itself(self):
        """Two kinds of pages, one with its boxes side by side, one with them above each other: no cut goes through a box."""
        left, right = (0, 0, WIDE // 2, HIGH), (WIDE // 2, 0, WIDE, HIGH)
        top, low = (0, 0, WIDE, HIGH // 2), (0, HIGH // 2, WIDE, HIGH)
        plates = {f"side{n}": page((left, 10), (right, 11 + n)) for n in range(3)}
        plates.update({f"above{n}": page((top, 20), (low, 21 + n)) for n in range(3)})
        boxes = self.cut(plates, [[name for name in plates if name.startswith(kind)] for kind in ("side", "above")])
        for name, those in boxes.items():
            self.assertEqual(those, [left, right] if name.startswith("side") else [top, low], name)
        self.assertEqual(bytes_of(plates, boxes), 8 * WIDE * HIGH)

    def test_boxes_anywhere(self):
        """Where nothing fits the cells, and pages have something in common by chance."""
        chance, plates = random.Random(7), {}
        spots = []
        for n in range(12):
            x, y = chance.randrange(WIDE - 60), chance.randrange(HIGH - 50)
            spots.append(((x, y, x + chance.randrange(5, 60), y + chance.randrange(5, 50)), n))
        for n in range(6):
            plates[f"page{n}"] = page(*chance.sample(spots, 5))
        boxes = self.cut(plates, [["page0", "page1", "page2"], ["page3", "page4"]])
        self.assertLess(bytes_of(plates, boxes), 6 * WIDE * HIGH * 2 // 2)


if __name__ == "__main__":
    unittest.main()
