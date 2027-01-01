#!/usr/bin/env python3
"""Trial only: the TX box of the home page as a neon box.  No page uses this and the build does not call it.

Usage:  python3 trial_txneon.py     trial-txneon (.gif, .png) in ../previews/

The page and its light are the real ones, played by fb2_fx.Player.  Every tick, the brightness of the border
is read from that picture and drawn again as a glass tube with a halo.  So the light has the direction, the
speed and the start of today by itself.

The halo stays out of the box of the frequency: the panel fills that with one flat colour whenever it writes
the text, so light in there would not last."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fb1", "tools"))

import fb2_fonts                 # noqa: E402
import fb2_fx                                                   # noqa: E402
import fb2_plate                                                # noqa: E402
import fb2_trials                                               # noqa: E402
import fb_plate as F                                            # noqa: E402
from fb_plate import P, S, mix, rgb                             # noqa: E402
from PIL import Image, ImageDraw, ImageFilter                   # noqa: E402

AREA = 274, 38, 206, 98         # what the pictures show, up to the right edge of the screen
ZOOM = 3
TICKS = 0, 6, 13, 19, 25, 31, 38            # of the 44 of a lap, for the sheet
NEAR, FAR = (1.3, 0.75), (3.6, 1.0)         # the halo: blur in pixels, strength
HALO_MAX = 0.8


def core_mask(lane):
    """The bright line in the middle of the border, one pixel wide."""
    _, _, w, h = lane.box
    big, inset = Image.new("L", (w * S, h * S), 0), (lane.t - 1) * S // 2
    ImageDraw.Draw(big).rounded_rectangle((inset, inset, w * S - 1 - inset, h * S - 1 - inset),
                                          radius=lane.sub - inset, outline=255, width=S)
    return big.resize((w, h), Image.BOX)


def neon_box(im, lane, border, core, keep):
    """The page at a tick -> the same with the border of the lane as a neon tube.  keep: box without halo."""
    x, y, w, h = lane.box
    tube, hot = rgb(lane.color), rgb(fb2_plate.HOT["tx"])
    source, cover, middle = im.load(), border.load(), core.load()
    level = Image.new("L", im.size, 0)              # light of the border, 0 to 255
    lit = level.load()
    for j in range(h):
        for i in range(w):
            if cover[i, j]:
                lit[x + i, y + j] = min(255, round(source[x + i, y + j][0] / tube[0] * cover[i, j]))
    halos = [(level.filter(ImageFilter.GaussianBlur(blur)).load(), power) for blur, power in (NEAR, FAR)]
    out = im.copy()
    px = out.load()
    left, top, wide, high = keep
    for j in range(AREA[1], AREA[1] + AREA[3]):
        for i in range(AREA[0], AREA[0] + AREA[2]):
            if left <= i < left + wide and top <= j < top + high:
                continue
            glow = min(HALO_MAX, sum(halo[i, j] * power for halo, power in halos) / 255)
            # light is added, so the lettering in it stays as bright as it was
            dot = [p + (255 - p) * glow * t / 255 for p, t in zip(px[i, j], tube)]
            at = i - x, j - y
            if 0 <= at[0] < w and 0 <= at[1] < h and cover[at]:
                light = lit[i, j] / cover[at]       # 0.32 at the end of the tail, 1 at the head
                glass = rgb(mix("#000000", lane.color, min(1, 0.25 + 0.75 * light)))
                glass = [g + (c - g) * middle[at] / 255 * light ** 1.3 for g, c in zip(glass, hot)]
                dot = [d + (g - d) * cover[at] / 255 for d, g in zip(dot, glass)]
            px[i, j] = tuple(round(v) for v in dot)
    return out


def closeup(im):
    x, y, w, h = AREA
    return fb2_trials.as_panel(im.crop((x, y, x + w, y + h))).resize((w * ZOOM, h * ZOOM), Image.NEAREST)


def main():
    fb2_fonts.load(F)
    pl, plate, atlas = fb2_fx.staged(fb2_plate.page_mmdvm())
    lane = next(lane for lane in pl.lanes if lane.name == "TX")
    assert F.is565(P["tx"]) and lane.turn == -1 and lane.lap == fb2_fx.TURN
    player = fb2_fx.Player(pl, F.preview(pl, plate, atlas), atlas)
    player.tick(fb2_fx.LAP - 1, pl.sample)          # the first frame follows the last one
    today = [player.tick(n, pl.sample) for n in range(lane.lap)]
    border, core = lane.mask(), core_mask(lane)
    keep = [pl.comps["t32"][k] for k in "xywh"]
    neon = [closeup(neon_box(im, lane, border, core, keep)) for im in today]
    stills = [("as it is today, tick 0", closeup(today[0]))]
    stills += [(f"NEON, tick {n} of {lane.lap}, {n * F.FX_MS / 1000:.1f} s", neon[n]) for n in TICKS]
    fb2_trials.save(neon, "trial-txneon", stills, zoom=1)


if __name__ == "__main__":
    main()
