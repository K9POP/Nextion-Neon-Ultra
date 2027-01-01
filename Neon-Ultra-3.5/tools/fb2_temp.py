"""The CPU temperature on the home page: green, or red above TEMP_MAX.

The host sends it as a text with one decimal and the unit, "42.5 °C" or "108.5 °F", in t20.  Its degree sign is a single
byte, B0, as in Latin-1.  In a project in UTF-8 that is no character at all, and what a panel makes of it is anybody's guess.
So t20 is hidden, like the clock t2, and the panel shows the text in a field of its own, SHOWN, with a degree sign that is
right.  A host that sends the sign in UTF-8 gets the same.

The panel also takes the number out of the text, in tenths so that 60.1 counts as above 60, and sets the colour.

is_hot() and shown() do the same as the code temp_code() writes.  tools/test_temp.py checks both; change them
together.
"""
from fb_plate import P, rgb

TEMP_MAX = 60                               # °C; the highest temperature that is still green
TEMP_MAX_F = TEMP_MAX * 9 // 5 + 32         # the same for a text with an F in it: 140

FIELD, SHOWN = "t20", "cputemp"             # components: of the host, hidden; and what is on the screen
SHOWN_MAXL = 20                             # bytes
GOOD, HOT = "green", "tx"                   # its two colours in the palette
# Variables of the page.  Texts: the temperature as it was last time, a part of it, one digit.
# Numbers: the temperature and the limit in tenths of a degree, scratch.
TEXT_VARS = {"tmplast": 20, "tmptxt": 20, "tmpdig": 20}
NUMBER_VARS = ("tmpnum", "tmpmax", "tmpfrac")


def panel_colour(c):
    """A colour as the number the panel's code wants, RGB565."""
    r, g, b = rgb(c)
    return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3


def is_hot(text):
    """Whether a text of the host is shown in red."""
    whole, _, rest = text.partition(".")
    number = whole.split(" ")[0]
    tenths = 10 * int(number) if number.isdigit() else 0
    if rest[:1].isdigit():
        tenths += int(rest[0])
    return tenths > 10 * (TEMP_MAX_F if "F" in text else TEMP_MAX)


def shown(text):
    """What the panel shows for a text of the host: the number and the unit.  One without a blank stays as it is."""
    number, blank, _ = text.partition(" ")
    return number + (" °F" if "F" in text else " °C") if blank else text


def block(condition, *body):
    return [f"if({condition})", "{"] + ["  " + line for line in body] + ["}"]


def temp_code():
    """The same for the panel.  It runs on every tick of fxtimer, but works only when the text has
    changed, and touches colour and text only when they have to change: setting them draws the field again."""
    good, hot = panel_colour(P[GOOD]), panel_colour(P[HOT])
    return block(
        f"{FIELD}.txt!=tmplast.txt", f"tmplast.txt={FIELD}.txt",
        f'spstr {FIELD}.txt,tmptxt.txt,".",0', 'spstr tmptxt.txt,tmpdig.txt," ",0',
        "tmpnum.val=0", *block('tmpdig.txt!=""', "covx tmpdig.txt,tmpnum.val,0,0"),
        "tmpnum.val*=10",
        f'spstr {FIELD}.txt,tmptxt.txt,".",1', "substr tmptxt.txt,tmpdig.txt,0,1",
        *block('tmpdig.txt!=""', "covx tmpdig.txt,tmpfrac.val,0,0", "tmpnum.val+=tmpfrac.val"),
        f"tmpmax.val={10 * TEMP_MAX}",
        f'spstr {FIELD}.txt,tmptxt.txt,"F",0',      # the whole text if there is no F in it
        *block(f"tmptxt.txt!={FIELD}.txt", f"tmpmax.val={10 * TEMP_MAX_F}"),
        *block(f"tmpnum.val>tmpmax.val&&{SHOWN}.pco!={hot}", f"{SHOWN}.pco={hot}"),
        *block(f"tmpnum.val<=tmpmax.val&&{SHOWN}.pco!={good}", f"{SHOWN}.pco={good}"),
        *text_code())


def text_code():
    """What shown() does.  tmptxt is the text up to an F, so all of it if there is none."""
    return [f'spstr {FIELD}.txt,tmpdig.txt," ",0', *block(
        f"tmpdig.txt!={FIELD}.txt", *block(f"tmptxt.txt=={FIELD}.txt", 'tmpdig.txt+=" °C"'),
        *block(f"tmptxt.txt!={FIELD}.txt", 'tmpdig.txt+=" °F"')),
        *block(f"tmpdig.txt!={SHOWN}.txt", f"{SHOWN}.txt=tmpdig.txt")]
