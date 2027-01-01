"""The letters of the panel fonts: ASCII, and the Latin letters of the languages of Europe.

Hosts send names and aliases in UTF-8.  The panel reads a text the way its font says, so a font needs two things to show
"Wólka": it must be in UTF-8, and it must have the letter.  A letter it lacks is a blank; a font in Latin-1 shows two wrong
characters instead.  Cyrillic and Greek are not here.

extended() makes such a font from one that has ASCII or Latin-1 only.  What it has stays as it is, dot for dot.  A new letter
is the plain letter of the same font, with what the typeface puts on it: the accent, the tail, the stroke.  So the o of ó is
the o beside it, although other software drew it.  Letters like æ and ß, which have no plain one, come from the typeface as a
whole, and so do ď, ľ, ť and Ľ in Roboto Mono.  In a small font there is little room above a capital: an accent that would leave the cell is made as low as it must be.

load() does this for the generator, fb2_trials.py for the fonts in neon.
"""
import os
import struct
import sys
import unicodedata

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fb1", "tools"))

import panel_font                                                           # noqa: E402
from PIL import Image, ImageDraw, ImageFont                                 # noqa: E402

ENCODING = "utf-8"              # of the projects, in app.toml: then the panel counts and cuts texts by letters
ASCII = range(0x20, 0x7F)
# Latin-1 without its signs; Latin Extended-A without the long s, which Jost lacks and nobody writes any more; and the
# s and t with a comma below of Romanian, which Unicode has put elsewhere.
LETTERS = [code for code in (*range(0xC0, 0x17F), *range(0x218, 0x21C)) if code not in (0xD7, 0xF7)]
CHARSET = [*ASCII, *LETTERS]
# What else a font keeps or gets that had the signs of Latin-1: degree, middle dot, dashes, quotes, ellipsis.
SIGNS = [0xB0, 0xB7, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026]
LETTER_BYTES = 2                # what a letter takes at most; txt_maxl of a component counts bytes, not letters

TYPEFACES = os.path.expanduser("~/builds/themes/fonts")
MONO, SANS = "RobotoMono.ttf", "Jost.ttf"
STRONG, PLAIN = 600, 400        # weight of the fonts of the base, font-00 to font-07, and of the others
BASE = [f"font-{n:02d}" for n in range(8)]
# Letters that Unicode does not take apart, but which are a plain one with a stroke or a dot.
PLAIN_LETTER = dict(zip("ØøŁłĐđÐĦħŦŧĿŀ", "OoLlDdDHhTtLl"))
WHOLE = set("ÆæŒœÞþßðŊŋĸĲĳŉ")    # those that are no plain letter with something on it
NO_DOT = {"i": "ı", "j": "ȷ"}   # an accent stands in the place of the dot
BESIDE = set("ďťľĽ")
OGONEK = "\u0328"


# ------------------------------------------------------------- .zi files ----
def pack_glyph(levels):
    """The levels of a glyph as a stream of a .zi font, see panel_font.ZiFont._pixels()."""
    out, i = bytearray(b"\x03"), 0
    while i < len(levels):
        run = next((n for n in range(i, len(levels)) if levels[n] != levels[i]), len(levels)) - i
        if levels[i] in (0, 7) and run > (7 if levels[i] == 0 else 1):
            run = min(run, 31)
            out.append((0x20 if levels[i] else 0) | run)
            i += run
        elif levels[i] == 0 and i + run < len(levels):
            out.append(0x80 | run << 3 | levels[i + run])
            i += run + 1
        elif levels[i] == 0:
            out.append(run)
            i += run
        elif i + 1 < len(levels):
            out.append(0xC0 | levels[i] << 3 | levels[i + 1])
            i += 2
        else:
            out.append(0x80 | levels[i])
            i += 1
    return bytes(out)


def stream_of(levels, wide, high, turned):
    """The same from levels row by row, for a font that is stored upright or turned by 90 degrees."""
    assert turned in (0, 90), "fonts turned this way are not written here"
    if turned == 90:                            # columns from the left, each bottom up
        levels = [levels[y * wide + x] for x in range(wide) for y in reversed(range(high))]
    return pack_glyph(levels)


def zi_file(model, name, high, glyphs):
    """A .zi font in UTF-8.  model: the ZiFont whose header it gets, so size, name and table are all that differ.
    glyphs: (code, advance, overhang left and right, stream), by code.
    Byte 5 says how the panel finds a letter: 2, it looks for the code in the table.  With the 0 of the ASCII
    fonts it may count from the blank, which only works without gaps.  nxwright writes the same header."""
    codes = [glyph[0] for glyph in glyphs]
    assert codes == sorted(set(codes)) and codes[0] == 0x20, "the table is not in order, or has no blank"
    table, data = bytearray(), bytearray()
    first = -(-len(glyphs) * panel_font.ENTRY.size // 8) * 8        # the glyphs begin at a multiple of 8
    for code, advance, left, right, stream in glyphs:
        at = first + len(data)
        table += panel_font.ENTRY.pack(code, advance, left, right, at & 0xFFFF, at >> 16, len(stream))
        data += stream
    label = name.encode() + ENCODING.encode()
    head = bytearray(model.data[:44])
    head[4], head[5], head[7], head[8:12] = panel_font.UTF8, 2, high, b"\xff\xff\x00\xff"
    head[17], head[32] = len(label), len(name.encode())
    body = label + table.ljust(first, b"\0") + data
    for at, value in ((12, len(glyphs)), (20, len(body)), (36, len(glyphs))):
        struct.pack_into("<I", head, at, value)
    return bytes(head) + body


def name_of(font):
    """The name a font has in its file."""
    return font.data[44:44 + font.data[32]].decode("utf-8", "replace")


# ------------------------------------------------------------- the letters ----
def squeezed(marks, top):
    """What stands above a letter, whose first row is `top`, made low enough for the cell, which begins at row 0."""
    lowest = min((y for _, y in marks), default=0)
    if lowest >= 0 or top < 1:
        return marks
    scale, out = (top - lowest) / top, {}
    for (x, y), v in marks.items():             # each row falls on one or two of those there are
        begin, end = (y - lowest) / scale, (y - lowest + 1) / scale
        for row in range(int(begin), min(top, int(end) + 1)):
            share = min(end, row + 1) - max(begin, row)
            if share > 0:
                out[x, row] = out.get((x, row), 0) + v * share
    peak = max(out.values())
    return {at: v * max(marks.values()) / peak for at, v in out.items()}      # as bright as it was


def narrowed(dots, advance):
    """A letter with something beside it, made narrow enough for a cell of a fixed width."""
    begin, end = min(x for x, _ in dots), max(x for x, _ in dots) + 1
    if end <= advance:
        return dots
    first, out = min(begin, 1), {}
    scale = (end - begin) / (advance - first)
    for row in {y for _, y in dots}:
        for x in range(first, advance):         # the light of what falls on this column
            left, right = begin + (x - first) * scale, begin + (x + 1 - first) * scale
            light = sum(dots.get((at, row), 0) * (min(right, at + 1) - max(left, at)) for at in range(int(left), -int(-right // 1)))
            out[x, row] = round(light / scale)
    return out


class Pen:
    """The typeface of a panel font, in its size, on its base line."""

    def __init__(self, font, typeface, weight):
        self.font = font
        path = os.path.join(TYPEFACES, typeface)
        up, down = ImageFont.truetype(path, 1000).getmetrics()
        self.face = ImageFont.truetype(path, font.height * 1000 / (up + down), layout_engine=ImageFont.Layout.BASIC)
        self.face.set_variation_by_axes([weight])
        self.base = max(y for _, y, _ in font.glyph(ord("E"))[1]) + 1
        self.margin = font.height
        self.mono = len({font.glyph(code)[0] for code in ASCII}) == 1
        self.offsets = {}

    def draw(self, ch, offset):
        """The dots of a letter whose pen is `offset` right of 0: (x, y) -> light from 0 to 7.  Rows above the cell are
        below 0; what is under it is cut."""
        room, high = self.margin, self.font.height
        im = Image.new("L", (4 * room, room + high), 0)
        ImageDraw.Draw(im).text((room + offset, room + self.base), ch, font=self.face, fill=255, anchor="ls")
        return {(i % im.width - room, i // im.width - room): v * 7 / 255 for i, v in enumerate(im.tobytes()) if v}

    def offset(self, ch):
        """Where the pen has to be for a letter to lie on the one the font has."""
        if ch not in self.offsets:
            have = {(x, y): v for x, y, v in self.font.glyph(ord(ch))[1]}

            def error(offset):
                drawn = self.draw(ch, offset)
                return sum(abs(have.get(at, 0) - drawn.get(at, 0)) for at in have.keys() | drawn.keys())
            self.offsets[ch] = min((n / 4 for n in range(-6, 7)), key=lambda n: (error(n), abs(n)))
        return self.offsets[ch]

    def letter(self, ch):
        """A letter the font does not have: advance and dots."""
        plain = PLAIN_LETTER.get(ch) or unicodedata.normalize("NFD", ch)[0]
        # In a cell of a fixed width there is no room beside a letter: the typeface has a narrower one for a caron there.
        if ch in WHOLE or plain not in map(chr, ASCII) or plain == ch or self.mono and ch in BESIDE:
            offset, like = self.offset("n"), "n"
            dots = {(x, y): round(v) for (x, y), v in self.draw(ch, offset).items() if y >= 0 and round(v)}
            if self.mono:
                dots = narrowed(dots, self.font.glyph(ord(like))[0])
        else:
            offset, like = self.offset(plain), plain
            dots = {(x, y): v for x, y, v in self.font.glyph(ord(plain))[1]}
            under = plain
            if plain in NO_DOT and unicodedata.normalize("NFD", ch)[1:] != OGONEK:       # į keeps its dot
                under = NO_DOT[plain]
                top = min(y for _, y, _ in self.font.glyph(ord("x"))[1])
                dots = {(x, y): v for (x, y), v in dots.items() if y >= top}
            old, top = self.draw(under, offset), min(y for _, y in dots)
            more = {at: v - old.get(at, 0) for at, v in self.draw(ch, offset).items() if v > old.get(at, 0)}
            # The typeface may draw the letter itself a bit differently below a mark: only the mark counts.  A stroke is
            # anywhere, a caron like an apostrophe beside the letter, all others are above it or below the base line.
            if ch in BESIDE:
                stem = max(x for x, y in dots if y <= top + 2)      # the foot of an L reaches further, below the caron
                more = {(x, y): v for (x, y), v in more.items() if x >= stem and 2 * y < top + self.base}
            elif ch not in PLAIN_LETTER:
                more = {(x, y): v for (x, y), v in more.items() if y < top or y >= self.base}
            more = {**{at: v for at, v in more.items() if at[1] >= top},
                    **squeezed({at: v for at, v in more.items() if at[1] < top}, top)}
            for at, v in more.items():
                have = dots.get(at, 0)
                dots[at] = min(7, round(have + v * (7 - have) / 7)) if have else round(v)
        dots = {at: v for at, v in dots.items() if v}
        advance = self.font.glyph(ord(like))[0]
        if not self.mono:
            advance += round(self.face.getlength(ch) - self.face.getlength(like))
            left = max(0, -min(x for x, _ in dots))                 # wide accents on narrow letters get room
            advance += left
            dots = {(x + left, y): v for (x, y), v in dots.items()}
            advance = max(advance, 1 + max(x for x, _ in dots))
        return advance, dots


def extended(font, typeface, weight):
    """A .zi font with all letters of CHARSET, made from one that has ASCII or Latin-1; with SIGNS as well if it had some."""
    pen, glyphs = Pen(font, typeface, weight), []
    for code in sorted([*CHARSET, *(() if font.utf8 else SIGNS)]):
        if code in ASCII or code < 0x100 and code in font.entries:  # below 0x100 Latin-1 has the same codes
            advance, left, right, low, high, length = font.entries[code]
            start = font.table + (low | high << 16)
            glyphs.append((code, advance, left, right, font.data[start:start + length]))
            continue
        advance, dots = pen.letter(chr(code))
        levels = [dots.get((x, y), 0) for y in range(font.height) for x in range(advance)]
        glyphs.append((code, advance, 0, 0, stream_of(levels, advance, font.height, font.rotation)))
    return zi_file(font, name_of(font), font.height, glyphs)


def complete(font):
    return font.utf8 and set(CHARSET) <= set(font.entries)


def typeface_of(name, files):
    """Typeface and weight of a font of the kit.  files: fb_plate.FONT_FILES."""
    number = int(name.removeprefix("font-"))
    return MONO if number in files["RM"].values() else SANS, STRONG if name in BASE else PLAIN


# ------------------------------------------------------- for the generator ----
def load(F):
    """fb_plate.load_fonts(), and then every font with all letters, in F.OUT."""
    F.load_fonts()
    os.makedirs(F.OUT, exist_ok=True)
    for name in sorted({*BASE, *(name for fonts in F.LADDER.values() for _, name in fonts)}):
        if not complete(F.pfont(name)):
            path = os.path.join(F.OUT, name + ".zi")
            data = extended(F.pfont(name), *typeface_of(name, F.FONT_FILES))
            with open(path, "wb") as fh:
                fh.write(data)
            F._zi[name] = panel_font.ZiFont(path)


def files_for(used):
    """Name -> path of these fonts and of those of the base, for the layout, by which the patcher finds them."""
    return {name: f"out/{name}.zi" for name in sorted({*BASE, *used})}
