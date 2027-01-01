#!/usr/bin/env python3
"""The official logos (SOURCES.md) made ready for the dark mode tiles of the home page.

    python3 fb2-3.5/tools/logos/prepare.py          needs rsvg-convert, for the SVG of M17

Writes tile-<mode>.png beside the originals: cut to the lettering, background transparent.  The
originals are made for white paper, so what is black or dark grey in them is white here, and the
teal of DMR is lighter; red, orange and blue are untouched.  The build reads only the results, so
this has to run again only when an original changes.
"""
import io
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WHITE = (248, 252, 248)
TEAL = (0, 168, 176)            # DMR: #006C74 of the original, lighter


def source(name):
    return Image.open(os.path.join(HERE, name))


def inked(paper, colour):
    """Print on white paper -> the same shapes in one colour.  paper: grey, 255 where it is empty."""
    out = Image.new("RGBA", paper.size, colour + (0,))
    out.putalpha(paper.point(lambda v: 255 - v))
    return out


def stretch(im, dark, light):
    """Grey values from `dark` to `light` spread over 0 to 255."""
    return im.point(lambda v: max(0, min(255, round((v - dark) * 255 / (light - dark)))))


def m17():
    """The M white instead of black, the shadow dark; 1 and 7 red."""
    with open(os.path.join(HERE, "m17-project-logo.svg"), encoding="utf-8") as fh:
        svg = fh.read()
    for old, new in (("stroke:#000000", "stroke:#%02x%02x%02x" % WHITE),
                     ("stroke:#999999", "stroke:#485468")):
        assert old in svg, f"m17-project-logo.svg has no {old}"
        svg = svg.replace(old, new)
    png = subprocess.run(["rsvg-convert", "-w", "800"], input=svg.encode(), capture_output=True,
                         check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def dmr():
    """DMR white, the wedge below it teal.  The line of small print between them would be 2 px high
    on the panel, so it is left out and the wedge moves up."""
    im = source("dmr-association-logo.png").convert("RGB")
    word = inked(stretch(im.crop((0, 124, 500, 256)).convert("L"), 60, 245), WHITE)
    wedge = inked(stretch(im.crop((0, 289, 500, 374)).getchannel("R"), 8, 245), TEAL)
    out = Image.new("RGBA", (500, 132 + 12 + 85), WHITE + (0,))
    out.paste(word, (0, 0))
    out.paste(wedge, (0, 144))
    return out


def nxdn():
    """"NXDN(TM)" of "NXDN(TM)-Forum", without the reflection: the whole line would be 6 px high."""
    im = source("nxdn-forum-logo.gif").convert("L").crop((0, 7, 95, 34))
    im.paste(255, (80, 10, 95, 27))                 # the hyphen, below the TM
    return inked(stretch(im, 90, 240), WHITE)


def ysf():
    """The radio left of the words, as in the original, but larger and closer to them.  The words are
    lower than the middle: fb2_plate.py writes YSF above them (LOGO_NAME)."""
    im = source("yaesu-system-fusion.webp").convert("RGBA")
    radio, words = im.crop((9, 0, 68, 77)), im.crop((101, 0, 355, 77))
    words = words.crop(words.getchannel("A").getbbox())
    radio = radio.resize((radio.width * 5 // 4, radio.height * 5 // 4), Image.LANCZOS)
    out = Image.new("RGBA", (radio.width + 14 + words.width, radio.height), (0, 0, 0, 0))
    out.paste(radio, (0, 0))
    out.paste(words, (radio.width + 14, 61))
    return out


if __name__ == "__main__":
    for mode, make in {"M17": m17, "DMR": dmr, "NXDN": nxdn, "YSF": ysf}.items():
        im = make()
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
        im.save(os.path.join(HERE, f"tile-{mode}.png"), optimize=True)
        print(f"tile-{mode}.png {im.width}x{im.height}")
