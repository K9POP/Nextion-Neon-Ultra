"""What a screen has room for.  The theme is drawn for the one of 3.5 inches, and the kit scales it for the others.  Where that
is not enough, the other modules ask here.  On the 3.5" screen both are False, so it gets what was drawn for it.

    screen        pixels     memory       flash
    2.4" 2.8"     320x240    3,584 bytes  16 MB     SMALL
    3.2"          400x240    3,584 bytes  16 MB     SMALL
    3.5"          480x320    8,192 bytes  32 MB
    4.3"          480x272    8,192 bytes  32 MB
    5.0" 7.0"     800x480    8,192 bytes  32 MB     LARGE

What is different there:
  SMALL   Memory: fields nobody sees have room for one character, those for names for fewer letters that are not ASCII
          (fb2_scroll.room_for()), and what fxtimer can write again is not kept while another page is open
          (apply_fb2.slim_home()).  Pixels: some things on the home page and on Info have other places.
  LARGE   Flash: the pages share pieces of their plates (fb2_shared.py), and the fonts of the wheels have only the characters a
          wheel can show (fb2_select.letters()).  Nobody can see either.  Pixels: a line is two rows high there, so a few
          fields begin or end a little earlier.
"""
import fb_plate as F

SMALL, LARGE = F.K < 0.8, F.K > 1


def under(y):
    """In design units, the first row below a thin line that is drawn at y.  On the 3.5" screen that is y + 1; on the others two
    places that are next to each other in the design can fall on the same row, or a line is two rows high."""
    return (F.Y(y) + F.lw(1)) / F.SY


def above(y):
    """The same above the lower edge of a box that ends at y: where its border begins."""
    return (F.Y(y) - F.lw(1)) / F.SY


def legible(px):
    """A size of baked lettering, enlarged if it would be left out on this screen as too small to read."""
    return max(px, F.MIN_CAP / F.CAP / F.K * 1.001)
