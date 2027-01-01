"""The clock: local date and time with the time zone in the corner of the top box, on all pages but the
boot page, and on the home page UTC in a row of SYSTEM STATUS.

The driver of the screen sends one text, t2: a date, a blank, a time.  What it looks like depends on the driver:

  MMDVM-Display, as WPSD ships it    "12/30/2026 11:59:59 PM"   DateFormat=%x, TimeFormat=%I:%M:%S %p, UTC=1: it is UTC
  MMDVMHost, Pi-Star, older WPSD     "12/30/26 16:59:59"        %x %X: usually local time

%x is the date as the locale of the hotspot writes it, so the year has two or four digits, and the day may come first, or
the year.  t2 itself is hidden.  The panel's code takes the numbers out of it and shows them in fields of its own, always
with 24 hours and a year of two digits, in the order the driver has.

There is no time zone in this theme.  The helper on the hotspot, `neon-ultra timezone`, knows it, with daylight saving time and
all, and writes four global variables of the home page, HELPER: minutes that local time is ahead of UTC, the abbreviation,
whether t2 is local time or UTC, and the order of the date.  UTC is local time minus tz_off, and the other way round.

Until the helper has written, tz_abbr is empty, and the panel shows only what it can know.  A clock with AM or PM is taken
for that of MMDVM-Display, so for UTC: the row UTC shows it, and the corner stays empty.  One with 24 hours is taken for
local time: the corner shows it without a zone, and the row UTC stays empty.

cells() does the same steps in the same order as the code home_code() writes.  tools/test_utc.py checks both; change them
together.  The panel's code cannot format texts, so the UTC row is made of cells, one per number, and the "/" and ":" between
them are drawn on the plate.

The other pages (CORNERS).  The driver writes the clock only while it is idle, and always into "t2" of the
page that is open; on the pages of the modes that is another field, on DMR a caller.  So the home page
leaves the local time in integers of program.nx, HANDS, and on the other pages fxtimer counts them
on, see corner_code().  Info, Callers and the selectors open while the driver is idle: they have a hidden t2
of their own, which it goes on writing, and which sets the hands right every second (HOST_WRITES).  A page of
a mode relies on its own counting until the home page is back; if tz_off changes meanwhile, it moves the hands by that.
"""
from collections import namedtuple

import fb2_select
import fb_plate as F
from fb_plate import C, P

# What the helper writes, and where.  The variables are global, so it can write them whatever page is open.
HOME = "MMDVM"
OFF, SOURCE, ORDER, ABBR = "tz_off", "tz_src", "tz_ord", "tz_abbr"
HELPER = {OFF: "minutes that local time is ahead of UTC", SOURCE: "what t2 is: 1 local time, 2 UTC, 0 not known",
          ORDER: "date in t2: 1 month first, 2 day first, 3 year first, 0 not known", ABBR: "abbreviation of the time zone"}
IS_LOCAL, IS_UTC = 1, 2                 # values of tz_src
MDY, DMY, YMD = 1, 2, 3                 # and of tz_ord
ABBR_MAXL = 6                           # characters of an abbreviation: some zones are called +0545
Zone = namedtuple("Zone", "off source order abbr")
UNKNOWN = Zone(0, 0, 0, "")             # before the helper has written
SAMPLE = Zone(-420, IS_LOCAL, MDY, "MST")       # of the previews; the panel gets nothing of it

LENGTH = 17                             # characters of the UTC row, "MM/DD/YY HH:MM:SS"
CELLS = {   # component: first character, number of characters, what it shows
    "utc_mm": (0, 2, "UTC month, or what is first in a date"), "utc_dd": (3, 2, "UTC day, or what is second"),
    "utc_yy": (6, 2, "UTC year, or what is third"), "utc_hh": (9, 2, "UTC hour"),
    "utc_ms": (12, 5, "UTC minutes and seconds")}
SEPARATORS = {2: "/", 5: "/", 11: ":"}                  # the other ":" is part of utc_ms
ZONE_CELL = "loc_tz"            # component with the abbreviation, left of the local time
# Components for the local date and time: what they show, and their room.  A t2 the panel cannot read is shown there as
# it is, split at the first blank.
LOCAL = {"loc_date": ("local date", 10), "loc_time": ("local time", 11)}
# Variables of every page with a clock.  Texts: scratch, and two digits.  Numbers: month, day, year, hour, minute, second;
# whether t2 could be read, whether it is UTC; the date in the order it is shown; minutes to add, minutes of the day; length
# of the month, scratch.
TEXT_VARS = {"scr": 12, "two": 2}
NUMBERS = ("um", "ud", "uy", "uh", "ui", "us")
DATE = ("ua", "ub", "uc")
NUMBER_VARS = (*NUMBERS, "uk", "zu", *DATE, "zo", "zt", "ul", "un")
LAST = {"lastclk": 24}          # t2 as it was last time, on pages where the driver writes it

HOST_WRITES = ("Info", "Callers", *fb2_select.PAGE.values())
CORNERS = ("DMR", "DStar", "YSF", "P25", "NXDN", "POCSAG", "M17", *HOST_WRITES)
# Integers of program.nx.  The local time that all pages share, and the numbers it is taken from; a month of 0: not known.
# TICKS: ticks of fxtimer since the last second.  HANDS_OFF: the tz_off this time was made with, NO_OFF if with none.
# SHOWN_ORDER: the order of the date.
HANDS = dict(zip(("clkmo", "clkdd", "clkyy", "clkhh", "clkmi", "clkss"), NUMBERS))
TICKS, HANDS_OFF, SHOWN_ORDER = "clkt", "clkzo", "clkor"
NO_OFF = 9999
TICKS_A_SECOND = 1000 // F.FX_MS
SHOWN = "clksec"                # variable of a page in CORNERS: the second it shows now
NEVER = 99                      # in SHOWN: nothing yet


# ------------------------------------------------------------- the calculation ----
def month_length(month, year):
    """Two-digit years are 2000 to 2099.  2000 was a leap year, so every fourth one is."""
    if month in (4, 6, 9, 11):
        return 30
    if month == 2:
        return 29 if year % 4 == 0 else 28
    return 31


def number(text, at):
    digits = text[at:at + 2]
    return int(digits) if digits.isdigit() else 0


def read(clock, zone):
    """The numbers in a text of t2, whether they are UTC, and the order of its date; None if it is no clock."""
    day, time, half = (clock.split(" ") + ["", ""])[:3]
    if len(day) not in (8, 10) or len(time) != 8:
        return None
    order = MDY
    if zone.order == YMD:
        order, at = YMD, len(day) - 8
        year, month, mday = number(day, at), number(day, at + 3), number(day, at + 6)
    else:
        month, mday, year = number(day, 0), number(day, 3), number(day, len(day) - 2)
        if zone.order == DMY and mday <= 12 or month > 12:      # whatever anybody says, there is no month 13
            order, month, mday = DMY, mday, month
    hour, minute, second = (number(time, at) for at in (0, 3, 6))
    utc = False
    if half[:1] in ("A", "a"):
        utc, hour = True, 0 if hour == 12 else hour
    if half[:1] in ("P", "p"):
        utc, hour = True, hour + 12 if hour < 12 else hour
    if zone.source:
        utc = zone.source == IS_UTC
    if not (1 <= month <= 12 and 1 <= mday <= 31 and hour <= 23 and minute <= 59):
        return None
    return (month, mday, year, hour, minute, second), utc, order


def shifted(numbers, minutes):
    """A time, so many minutes later.  Less than a day."""
    month, day, year, hour, minute, second = numbers
    total = hour * 60 + minute + minutes
    if total >= 1440:
        total -= 1440
        day += 1
        if day > month_length(month, year):
            day = 1
            month += 1
            if month > 12:
                month = 1
                year += 1
                if year > 99:
                    year = 0
    if total < 0:
        total += 1440
        day -= 1
        if day < 1:
            month -= 1
            if month < 1:
                month = 12
                year -= 1
                if year < 0:
                    year = 99
            day = month_length(month, year)
    return month, day, year, total // 60, total % 60, second


def written(numbers, order):
    """A date and a time as the panel shows them."""
    month, day, year, hour, minute, second = numbers
    first = {MDY: (month, day, year), DMY: (day, month, year), YMD: (year, month, day)}[order]
    return "{:02d}/{:02d}/{:02d} {:02d}:{:02d}:{:02d}".format(*first, hour, minute, second)


def times(clock, zone):
    """Local time and UTC for a text in t2, as they are shown; "" for one that is not known.  None if t2 is no clock."""
    found = read(clock, zone)
    if not found:
        return None
    numbers, is_utc, order = found
    if not zone.abbr:
        return ("", written(numbers, order)) if is_utc else (written(numbers, order), "")
    other = shifted(numbers, zone.off if is_utc else -zone.off)
    return tuple(written(n, order) for n in ((other, numbers) if is_utc else (numbers, other)))


def cells(clock, zone=SAMPLE):
    """Text of every cell of the home page, of the zone and of both halves of the local time, for a text in t2."""
    both = times(clock, zone)
    if both is None:
        day = clock.split(" ")[0][:TEXT_VARS["scr"]]
        return {ZONE_CELL: "", **dict.fromkeys(CELLS, ""), "loc_date": day[:LOCAL["loc_date"][1]],
                "loc_time": clock[len(day) + 1:][:LOCAL["loc_time"][1]]}
    local, utc = both
    return {ZONE_CELL: zone.abbr if local else "", **{cell: utc[at:at + n] for cell, (at, n, _) in CELLS.items()},
            "loc_date": local[:8], "loc_time": local[9:]}


# --------------------------------------------------------------- the panel's code ----
def block(condition, *body):
    return [f"if({condition})", "{"] + ["  " + line for line in body] + ["}"]


def helper(name):
    """A variable of the helper, as the code of any page names it."""
    return f"{HOME}.{name}.{'txt' if name == ABBR else 'val'}"


KNOWN, NOT_KNOWN = f'{helper(ABBR)}!=""', f'{helper(ABBR)}==""'


def number_code(var, at):
    """number() for the panel: two characters of scr -> a variable."""
    return [f"substr scr.txt,two.txt,{at},2", f"covx two.txt,{var}.val,0,0"]


def read_code():
    """read() for the panel.  uk: whether it worked; zu: whether it is UTC; the order goes to the integer all pages share."""
    source, order = helper(SOURCE), helper(ORDER)
    return [
        "uk.val=0", 'spstr t2.txt,scr.txt," ",1', "strlen scr.txt,ul.val",
        'spstr t2.txt,scr.txt," ",0', "strlen scr.txt,un.val",
        *block("un.val==8||un.val==10", "uk.val=1"), *block("ul.val!=8", "uk.val=0"),
        *block(
            "uk.val==1", f"{SHOWN_ORDER}={MDY}",
            *block(f"{order}=={YMD}", f"{SHOWN_ORDER}={YMD}", "un.val-=8", *number_code("uy", "un.val"),
                   "un.val+=3", *number_code("um", "un.val"), "un.val+=3", *number_code("ud", "un.val")),
            *block(f"{order}!={YMD}", *number_code("um", 0), *number_code("ud", 3), "un.val-=2",
                   *number_code("uy", "un.val"),
                   *block(f"{order}=={DMY}&&ud.val<=12", f"{SHOWN_ORDER}={DMY}"),
                   *block("um.val>12", f"{SHOWN_ORDER}={DMY}"),
                   *block(f"{SHOWN_ORDER}=={DMY}", "un.val=um.val", "um.val=ud.val", "ud.val=un.val")),
            'spstr t2.txt,scr.txt," ",1', *number_code("uh", 0), *number_code("ui", 3), *number_code("us", 6),
            'spstr t2.txt,scr.txt," ",2', "substr scr.txt,two.txt,0,1", "zu.val=0",
            *block('two.txt=="A"||two.txt=="a"', "zu.val=1", *block("uh.val==12", "uh.val=0")),
            *block('two.txt=="P"||two.txt=="p"', "zu.val=1", *block("uh.val<12", "uh.val+=12")),
            *block(f"{source}=={IS_LOCAL}", "zu.val=0"), *block(f"{source}=={IS_UTC}", "zu.val=1"),
            *block("um.val<1||um.val>12||ud.val<1||ud.val>31||uh.val>23||ui.val>59", "uk.val=0"))]


def length_code():
    """month_length() for the panel: um and uy -> ul."""
    return ["ul.val=31",
            *block("um.val==4||um.val==6||um.val==9||um.val==11", "ul.val=30"),
            *block("um.val==2", "ul.val=28", "un.val=uy.val%4", *block("un.val==0", "ul.val=29"))]


def shift_code():
    """shifted() for the panel, by zo minutes.  Every step has a line of its own: the panel knows no precedence."""
    return ["zt.val=uh.val*60", "zt.val+=ui.val", "zt.val+=zo.val", *block(
                "zt.val>=1440", "zt.val-=1440", "ud.val++", *length_code(), *block(
                    "ud.val>ul.val", "ud.val=1", "um.val++", *block(
                        "um.val>12", "um.val=1", "uy.val++", *block("uy.val>99", "uy.val=0")))),
            *block(
                "zt.val<0", "zt.val+=1440", "ud.val--", *block(
                    "ud.val<1", "um.val--", *block(
                        "um.val<1", "um.val=12", "uy.val--", *block("uy.val<0", "uy.val=99")),
                    *length_code(), "ud.val=ul.val")),
            "uh.val=zt.val/60", "ui.val=zt.val%60"]


def hands_code():
    """Set the hands to the numbers, which are local time."""
    return [*(f"{hand}={var}.val" for hand, var in HANDS.items()), f"{HANDS_OFF}={NO_OFF}",
            *block(KNOWN, f"{HANDS_OFF}={helper(OFF)}")]


def order_code(month, day, year):
    """The date in the order it is shown."""
    first, second, third = (f"{name}.val" for name in DATE)
    return [f"{first}={month}", f"{second}={day}", f"{third}={year}",
            *block(f"{SHOWN_ORDER}=={DMY}", f"{first}={day}", f"{second}={month}"),
            *block(f"{SHOWN_ORDER}=={YMD}", f"{first}={year}", f"{second}={month}", f"{third}={day}")]


def join_code(field, first, *others):
    """Put numbers of two digits together in scr, and that into a field if it says something else: a field that is written
    is drawn again.  others: pairs of the character in front of a number, and the number."""
    code = [f"un.val={first}", "covx un.val,scr.txt,2,0"]
    for mark, value in others:
        code += [f'scr.txt+="{mark}"', f"un.val={value}", "covx un.val,two.txt,2,0", "scr.txt+=two.txt"]
    return code + block(f"scr.txt!={field}.txt", f"{field}.txt=scr.txt")


def clear_code(*fields):
    return [line for field in fields for line in block(f'{field}.txt!=""', f'{field}.txt=""')]


def utc_code():
    """Show the numbers, which are UTC, in the row."""
    code = order_code("um.val", "ud.val", "uy.val")
    for cell, value in zip(CELLS, (*(f"{name}.val" for name in DATE), "uh.val")):
        code += join_code(cell, value)
    return code + join_code("utc_ms", "ui.val", (":", "us.val"))


def local_code():
    """Show the hands."""
    first, second, third = (f"{name}.val" for name in DATE)
    return [*join_code("loc_time", "clkhh", (":", "clkmi"), (":", "clkss")),
            *order_code("clkmo", "clkdd", "clkyy"), *join_code("loc_date", first, ("/", second), ("/", third)),
            *block(f"{ZONE_CELL}.txt!={helper(ABBR)}", f"{ZONE_CELL}.txt={helper(ABBR)}")]


def home_code():
    """The clock of the home page.  It runs on every tick of fxtimer, but works only when t2 has changed.  It also sets the
    hands, for the other pages."""
    return [f"{TICKS}++"] + block(
        "t2.txt!=lastclk.txt", "lastclk.txt=t2.txt", f"{TICKS}=0", "clkmo=0", *read_code(),
        *block("uk.val==0",
               'spstr t2.txt,scr.txt," ",0', *block("scr.txt!=loc_date.txt", "loc_date.txt=scr.txt"),
               "strlen scr.txt,un.val", "un.val++", f"substr t2.txt,loc_time.txt,un.val,{LOCAL['loc_time'][1]}",
               *clear_code(ZONE_CELL, *CELLS)),
        *block("uk.val==1",
               *block("zu.val==0", *hands_code()), *block("zu.val==1", *utc_code()),
               *block(KNOWN, f"zo.val={helper(OFF)}", *block("zu.val==0", f"zo.val=0-{helper(OFF)}"), *shift_code(),
                      *block("zu.val==0", *utc_code()), *block("zu.val==1", *hands_code())),
               *block(f"{NOT_KNOWN}&&zu.val==0", *clear_code(*CELLS)),
               *block("clkmo==0", *clear_code(ZONE_CELL, *LOCAL)), *block("clkmo>0", *local_code())))


# ------------------------------------------------------------ the other pages ----
def tick_code():
    """Move the hands on by a second whenever one has passed."""
    return [f"{TICKS}++", *block(
        f"{TICKS}>={TICKS_A_SECOND}&&clkmo>0", f"{TICKS}=0", "clkss++", *block(
            "clkss>=60", "clkss=0", "clkmi++", *block(
                "clkmi>=60", "clkmi=0", "clkhh++", *block(
                    "clkhh>=24", "clkhh=0", "clkdd++", "um.val=clkmo", "uy.val=clkyy", *length_code(), *block(
                        "clkdd>ul.val", "clkdd=1", "clkmo++", *block(
                            "clkmo>12", "clkmo=1", "clkyy++", *block("clkyy>99", "clkyy=0")))))))]


def host_hands_code():
    """Set the hands to what read_code() has found, moved to local time if it is UTC."""
    return block("uk.val==1",
                 *block(f"zu.val==1&&{KNOWN}", f"zo.val={helper(OFF)}", *shift_code(), "zu.val=0"),
                 *block("zu.val==0", *hands_code()))


def corner_code(host):
    """The clock of a page in CORNERS, for every tick of fxtimer: count, take over the clock of the driver if
    it writes to this page (host), or else a change of tz_off, and show the second if it is a new one."""
    code = tick_code()
    if host:                    # after counting, so that the driver has the last word
        code += block(
            "t2.txt!=lastclk.txt", "lastclk.txt=t2.txt", f"{TICKS}=0", "clkmo=0", *read_code(), *host_hands_code(),
            *block("clkmo==0", f"{SHOWN}.val={NEVER}", *clear_code(ZONE_CELL, *LOCAL)))
    else:
        code += block(
            f"{HANDS_OFF}!={helper(OFF)}&&{HANDS_OFF}!={NO_OFF}&&clkmo>0",
            *(f"{var}.val={hand}" for hand, var in HANDS.items()),
            f"zo.val={helper(OFF)}-{HANDS_OFF}", *shift_code(), *hands_code(), f"{SHOWN}.val={NEVER}")
    return code + block(f"{SHOWN}.val!=clkss&&clkmo>0", f"{SHOWN}.val=clkss", *local_code())


def hidden_code():
    """The clock of a page that shows it in a way of its own (fb2_map.py), for every tick of fxtimer: count, and take over the
    clock of the driver, which writes to every page that is open while it is idle."""
    return [*tick_code(), *block(
        "t2.txt!=lastclk.txt", "lastclk.txt=t2.txt", f"{TICKS}=0", "clkmo=0", *read_code(), *host_hands_code())]


# ------------------------------------------------------------------ the variables ----
def text_variable(name, maxl, **more):
    return {"name": name, "type": "variable", **more, "sta": 1, "txt": "", "txt_maxl": maxl}


def number_variable(name, val=0, **more):
    return {"name": name, "type": "variable", **more, "sta": 0, "val": val}


def home_variables():
    """The variables home_code() needs, and those of the helper."""
    return [text_variable(n, maxl) for n, maxl in {**TEXT_VARS, **LAST}.items()] + [
        number_variable(n) for n in NUMBER_VARS] + [
        text_variable(n, ABBR_MAXL, vscope=1) if n == ABBR else number_variable(n, vscope=1) for n in HELPER]


def corner_variables(host):
    """The variables corner_code() needs."""
    return [text_variable(n, maxl) for n, maxl in {**TEXT_VARS, **(LAST if host else {})}.items()] + [
        number_variable(n) for n in NUMBER_VARS] + [number_variable(SHOWN, NEVER)]


def hidden_variables():
    """The variables hidden_code() needs, and the t2 the driver writes."""
    return [text_variable("t2", LAST["lastclk"])] + [v for v in corner_variables(True) if v["name"] != SHOWN]


# ------------------------------------------------------------------ the fields ----
def add_clock(pl, clock):
    """The right end of the top box: local date over local time, green, the zone left of the time.
    clock: a text in t2, for the previews."""
    c = pl.comps
    left, edge, zone, room = 367, 363, (328, 29, 35, 12), 30
    rows = (3, 20), (23, 19)                                            # "/" is lower than the digits
    if F.K < 1:             # the box is lower, its frame as thick: date and time share all rows between, and both move to the right
        first, last = max(F.FX_T, F.lw(3)), F.BAR_H - F.FX_T
        middle = (first + last + 1) // 2
        rows = (first / F.SY, (middle - first) / F.SY), (middle / F.SY, (last - middle) / F.SY)
        left, edge, zone, room = 371, 366, (328.5, 23, 38.5, last / F.SY - 23), 36
    for cell, (y, h) in zip(LOCAL, rows):
        c[cell] = C(left, y, 477 - left, h, "RM", 24, "green", "bar", txt_maxl=LOCAL[cell][1], grp="clock")
    pl.text(edge, 14.5, "LOCAL", 9, P["cyan"], "r", max_w=room)
    c[ZONE_CELL] = C(*zone, "RM", 16, "green", "bar", 2, txt_maxl=ABBR_MAXL)
    pl.sample = {**pl.sample, **cells(clock)}           # new ones: some pages share theirs with fb1
    pl.worst = {**pl.worst, "loc_date": "12/28/2026", ZONE_CELL: ("AKDT", "+0545")}
    pl.long = {**pl.long, "loc_time": "04:59:59 PM"}
    pl.clock = [F.rect(314, 0, 166, 44)]            # places for utc-check.png


def add_utc(pl, x, y, w):
    """The UTC row, yellow, from x.  Every cell gets its share of w, by which its font is chosen;
    place_cells() moves it to its column when the font is known."""
    for cell, (_, n, _) in CELLS.items():
        pl.comps[cell] = C(x, y, w * n / LENGTH, 20, "RM", 24, "yellow", "panel", txt_maxl=n, grp="utc")
    pl.clock.append(F.rect(2, y - 1, 236, 21))


def place_cells(pl):
    """Put the cells of the UTC row beside each other, and the "/" and ":" between them on the plate.
    All characters of the font must be equally wide."""
    first = pl.comps["utc_mm"]
    font, chars = F.pfont(first["font"]), "0123456789/:"
    wide = {font.width(ch) for ch in chars}
    if len(wide) != 1 or any(ord(ch) not in font.entries for ch in chars):
        pl.probs.append(f"{pl.name}: {first['font']} is not a fixed-width font with / and :")
    step, left = max(wide), first["x"]
    for cell, (at, n, _) in CELLS.items():
        pl.comps[cell].update(x=left + at * step, w=n * step)
    row = {k: first[k] for k in ("y", "h", "font", "pco", "bco")}
    pl.baked += [dict(row, x=left + at * step, w=step, txt=ch) for at, ch in SEPARATORS.items()]
