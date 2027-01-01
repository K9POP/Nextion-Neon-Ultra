"""The selectors of fb2: a page for each mode that can be linked, with wheels to turn to a reflector, a room or a
talkgroup, and the buttons LINK, UNLINK and HOME.  A tap on the tile of a mode on the home page opens its
selector.  POCSAG has none, there is nothing to link.

The panel can link nothing by itself.  It sends the hotspot a command, the way the base theme sends "sudo reboot":
2A F1, the text, FF FF FF.  The command belongs to a helper on the hotspot, ../host/neon-ultra.  That checks what it is
told, does it, and writes its answer into `now`, or into `ans` on the home page, where the button Unlink Reflector sends
one too.  If nothing comes back for PATIENCE ticks, the panel says so.  tools/test_select.py lets both talk to
each other.

A column is one text component, however many wheels it has: the letters of its font are as far apart as the
wheels.  The panel puts the text together itself, so the wheels turn without the hotspot.  What they are turned to is
kept in integers of program.nx: a call that opens another page does not lose it.

This file has the facts and the panel's code; page_select() in fb2_plate.py draws the pages.  It imports none of
the other files of fb2, because they import it.
"""
from collections import namedtuple
from string import Formatter

COMMAND = "sudo neon-ultra tap "         # what every command begins with
LETTERS, DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789"
SIGNS = LETTERS + DIGITS                # text of the variable `abc`: a wheel shows one character of it

# A column.  field: its text component; caption; x: its left edge; pitch: width of a wheel; wheels: how many.
# values: the words of its only wheel, or the characters every wheel has, or None for the digits of one number.
# start: where it stands at first: number of the word, characters, or number.
Column = namedtuple("Column", "field caption x pitch wheels values start")
# mode: its name in the commands.  link, unlink, status: the commands, with the fields they send.
Selector = namedtuple("Selector", "mode title columns link unlink status")


def words(field, caption, x, wide, *values):
    return Column(field, caption, x, wide, 1, values, 0)


def number(field, caption, x, pitch, digits, start):
    return Column(field, caption, x, pitch, digits, None, start)


def signs(field, caption, x, pitch, values, start):
    return Column(field, caption, x, pitch, len(start), values, start)


def selector(mode, title, columns, link, unlink=""):
    return Selector(mode, title, columns, f"link {mode} {link}", f"unlink {mode} {unlink}".strip(), f"status {mode}")


# The first settings are reflectors and talkgroups for everybody, no one's own.  The DG-ID 00 is none.
SELECT = {
    "DStar": selector("dstar", "REFLECTOR", (
        words("sa", "TYPE", 26, 108, "REF", "XRF", "DCS", "XLX"), number("sb", "NUMBER", 164, 56, 3, 1),
        signs("sc", "MODULE", 362, 92, LETTERS, "C")), "{sa}{sb} {sc}"),
    "DMR": selector("dmr", "TALKGROUP", (
        words("sa", "NETWORK", 16, 96, "BM", "TGIF", "DMR+"), number("sb", "TALKGROUP", 128, 38, 7, 91),
        words("sc", "SLOT", 410, 54, "1", "2")), "{sa} {sb} {sc}", "{sa} {sb} {sc}"),
    "YSF": selector("ysf", "REFLECTOR", (
        words("sa", "TYPE", 19, 84, "YSF", "FCS"), number("sb", "ROOM", 121, 46, 5, 0),
        number("sc", "DG-ID", 369, 46, 2, 0)), "{sa}{sb} {sc}"),
    "P25": selector("p25", "TALKGROUP", (number("sb", "TALKGROUP", 100, 56, 5, 10100),), "{sb}"),
    "NXDN": selector("nxdn", "TALKGROUP", (number("sb", "TALKGROUP", 100, 56, 5, 65000),), "{sb}"),
    "M17": selector("m17", "REFLECTOR", (
        words("sa", "TYPE", 26, 108, "M17-", "URF"), signs("sb", "NAME", 164, 56, SIGNS, "M17"),
        signs("sc", "MODULE", 362, 92, LETTERS, "C")), "{sa}{sb} {sc}")}
PAGE = {key: "Sel" + key for key in SELECT}             # their pages come after all others, in this order
NOT_LINKED = "NOT LINKED"
SAMPLE_NOW = {"DStar": "REF001 C", "DMR": "TG 91 ON BM", "YSF": NOT_LINKED, "P25": "10100",
              "NXDN": NOT_LINKED, "M17": "M17-M17 C"}

NOW, HOME_ANSWER = "now", "ans"         # where the helper writes its answer
NOW_MAXL, HOME_MAXL = 20, 16            # characters it may have
# Hidden fields of the home page, one per mode: the helper writes LINKED into that of a mode that is linked, and nothing
# into the others.  The light of a tile runs while its field says something, so without the helper none does.
LINK_FIELD, LINKED = {key: "lnk" + key for key in SELECT}, "ON"
HOME_WORST = ("UNLINKING...", NOT_LINKED, "NO ANSWER", "FAILED: D-STAR", "FAILED: 2 MODES", "D-STAR UNLINKED", "2 MODES LINKED")
LOOKING, LINKING, UNLINKING, NOBODY = "LOOKING...", "LINKING...", "UNLINKING...", "NO ANSWER"
PATIENCE = 100                  # ticks of fxtimer until NOBODY is shown, 20 s: the helper needs up to 15
STAY = 40                       # ticks an answer stays on the home page, 8 s

# A wheel turns once when it is touched, and goes on while it is held.  HELD: the timer for that; TURN: which wheel and
# which way, counted from 1.
HELD, TURN, FIRST, AGAIN = "held", "turn", 450, 150     # the periods in milliseconds
ASKED, SAID, STAYED = "asked", "said", "stayed"         # ticks left for an answer; what was there; ticks it was shown


def block(condition, *body):
    return [f"if({condition})", "{"] + ["  " + line for line in body] + ["}"]


def var(key, column, wheel=0):
    """The integer of program.nx for a wheel; the digits of a number share one."""
    return f"w{'DRYPNM'[list(SELECT).index(key)].lower()}{column.field[1]}{0 if column.values is None else wheel}"


def wheels(key):
    """Every wheel of a selector: column, and its place in it."""
    return [(column, wheel) for column in SELECT[key].columns for wheel in range(column.wheels)]


def turns(key):
    """The touch areas of the wheels: name, column, place of the wheel, whether it goes up."""
    return [(f"{name}{n}", column, wheel, up) for n, (column, wheel) in enumerate(wheels(key))
            for name, up in (("u", True), ("d", False))]


def text_of(column, at):
    """What a column shows.  at: one number for a number or a word, a list of them for signs."""
    if column.values is None:
        return f"{at:0{column.wheels}d}"
    return column.values[at] if isinstance(column.values, tuple) else "".join(column.values[i] for i in at)


def start_texts(key):
    return {column.field: column.start if isinstance(column.start, str) else text_of(column, column.start)
            for column in SELECT[key].columns}


def longest(column):
    return column.values if isinstance(column.values, tuple) else "0" * column.wheels


def letters(column):
    """Every character that can ever stand in a column: digits, or all that the wheels with words and signs have together."""
    if column.values is None:
        return DIGITS
    shown = {ch for choice in SELECT.values() for other in choice.columns for word in other.values or () for ch in word}
    return SIGNS + "".join(sorted(shown - {*SIGNS}))


def fields(key):
    """The fields of a page with what they show, as in HOST of the kit."""
    return {NOW: "what is linked, or the answer (helper)",
            **{column.field: f"{column.caption.lower()}, as the wheels are turned" for column in SELECT[key].columns}}


# --------------------------------------------------------------- the panel's code ----
def program_line():
    """The integers of all wheels, for program.nx."""
    starts = {}
    for key, choice in SELECT.items():
        for column in choice.columns:
            first = [column.values.index(ch) for ch in column.start] if isinstance(column.start, str) else [column.start]
            starts.update({var(key, column, wheel): at for wheel, at in enumerate(first)})
    return "int " + ",".join(f"{name}={at}" for name, at in starts.items())


def command_code(command):
    """Send the helper a command.  {field} in it stands for the text of that component."""
    code = ["printh 2A F1"]
    for text, field, _, _ in Formatter().parse(COMMAND + command):
        code += ([f'print "{text}"'] if text else []) + ([f"print {field}.txt"] if field else [])
    return code + ["printh FF FF FF"]


def ask_code(field, saying, command):
    """Say what is going on in the field of the answer, and send the command."""
    return [f'{field}.txt="{saying}"', f"{SAID}.txt={field}.txt", f"{ASKED}.val={PATIENCE}", *command_code(command)]


def answer_code(field):
    """For every tick: when the text has changed there is an answer; when there is none for too long, say that."""
    return [*block(f"{ASKED}.val>0&&{field}.txt!={SAID}.txt", f"{ASKED}.val=0"),
            *block(f"{ASKED}.val>0", f"{ASKED}.val--", *block(f"{ASKED}.val==0", f'{field}.txt="{NOBODY}"'))]


def show_code(key, column):
    """Write what a column is turned to into its field."""
    out = column.field + ".txt"
    if column.values is None:
        return [f"un.val={var(key, column)}", f"covx un.val,{out},{column.wheels},0"]
    if isinstance(column.values, tuple):
        return [line for n, word in enumerate(column.values)
                for line in block(f"{var(key, column)}=={n}", f'{out}="{word}"')]
    code = [f"un.val={var(key, column)}", "substr abc.txt,scr.txt,un.val,1"]
    for wheel in range(1, column.wheels):
        code += [f"un.val={var(key, column, wheel)}", "substr abc.txt,two.txt,un.val,1", "scr.txt+=two.txt"]
    return code + [f"{out}=scr.txt"]


def turn_code(key, column, wheel, up):
    """Turn a wheel by one, from the last value to the first, and show it.  A digit changes no other one."""
    name = var(key, column, wheel)
    if column.values is None:
        unit = 10 ** (column.wheels - 1 - wheel)
        code = [f"un.val={name}/{unit}", "un.val=un.val%10"]
        code += (block("un.val<9", f"{name}+={unit}") + block("un.val==9", f"{name}-={9 * unit}") if up else
                 block("un.val>0", f"{name}-={unit}") + block("un.val==0", f"{name}+={9 * unit}"))
    else:
        last = len(column.values) - 1
        code = ([f"{name}++", *block(f"{name}>{last}", f"{name}=0")] if up else
                [f"{name}--", *block(f"{name}<0", f"{name}={last}")])
    return code + show_code(key, column)


def events(key):
    """The events of a selector: name -> code.  b0: HOME, b1: LINK, b2: UNLINK."""
    page, choice = PAGE[key], SELECT[key]
    out = {f"{page}.load": [line for column in choice.columns for line in show_code(key, column)]
           + ask_code(NOW, LOOKING, choice.status),
           "b0.up": ["page MMDVM"],
           "b1.up": ask_code(NOW, LINKING, choice.link), "b2.up": ask_code(NOW, UNLINKING, choice.unlink),
           "fxtimer.timer": answer_code(NOW), f"{HELD}.timer": [f"{HELD}.tim={AGAIN}"]}
    for n, (area, *turn) in enumerate(turns(key), 1):
        code = turn_code(key, *turn)
        out[f"{area}.down"] = [f"{TURN}.val={n}", f"{HELD}.tim={FIRST}", f"{HELD}.en=1", *code]
        out[f"{area}.up"] = [f"{HELD}.en=0"]
        out[f"{HELD}.timer"] += block(f"{TURN}.val=={n}", *code)
    return out


def home_events():
    """Those of the home page: the tiles, and the button Unlink Reflector."""
    clear = block(f'{HOME_ANSWER}.txt!=""&&{ASKED}.val==0', f"{STAYED}.val++",
                  *block(f"{STAYED}.val>={STAY}", f"{STAYED}.val=0", f'{HOME_ANSWER}.txt=""'))
    return {**{f"go{key}.up": [f"page {page}"] for key, page in PAGE.items()},
            "b0.down": [f"{STAYED}.val=0", *ask_code(HOME_ANSWER, UNLINKING, "unlink current")],
            "fxtimer.timer": answer_code(HOME_ANSWER) + clear}


UNLINK_ANSWER, UNLINK_TOUCH = "say", "unl"      # on the mode pages: the field of the answer, and the touch area
UNLINK_WORST = (*HOME_WORST, "KEY UP TG 4000")  # what it may say; the last one is for DMR
IN_BADGE = "saynow"                             # variable: the answer that is painted into the badge now


def mode_events(key):
    """The button in the footer of a mode page.  The helper answers on the home page; that text is taken over from there,
    and each one stays its full time."""
    home, say = f"MMDVM.{HOME_ANSWER}.txt", UNLINK_ANSWER
    take = block(f'{home}!=""', f"{say}.txt={home}", f'{home}=""', f"{STAYED}.val=0")
    clear = block(f'{say}.txt!=""&&{ASKED}.val==0', f"{STAYED}.val++",
                  *block(f"{STAYED}.val>={STAY}", f"{STAYED}.val=0", f'{say}.txt=""'))
    command = "unlink caller " + {"DStar": "D-STAR"}.get(key, key)
    return {f"{UNLINK_TOUCH}.up": [f'{home}=""', f"{STAYED}.val=0", *ask_code(say, UNLINKING, command)],
            "fxtimer.timer": take + answer_code(say) + clear}


def badge_code(box, empty, rest, font, color, fill):
    """A page without room for the answer shows it on the button itself, in the place of the lettering: painted when the
    text changes, and the button as it was when it is gone.  box: of the badge; empty: the same without lettering, a crop
    as xpic wants it; rest: the crops that bring back the badge of the plate; font: number of the font; color, fill: of the
    text and of what is behind it, as the panel has them."""
    x, y, w, h = box
    shown, text = f"{IN_BADGE}.txt", f"{UNLINK_ANSWER}.txt"
    return block(f"{text}!={shown}", f"{shown}={text}",
                 *block(f'{text}==""', *(f"xpic {crop}" for crop in rest)),
                 *block(f'{text}!=""', f"xpic {empty}", f"xstr {x},{y},{w},{h},{font},{color},{fill},1,1,3,{text}"))


def badge_variables():
    return [{"name": IN_BADGE, "type": "variable", "sta": 1, "txt": "", "txt_maxl": HOME_MAXL}]


def variables(home=False):
    """The variables this code needs, and the timer of a selector.  `un`, `scr` and `two` are those of the clock."""
    maxl = HOME_MAXL if home else NOW_MAXL
    out = [{"name": SAID, "type": "variable", "sta": 1, "txt": "", "txt_maxl": maxl},
           {"name": ASKED, "type": "variable", "sta": 0, "val": 0}]
    if home:
        return out + [{"name": STAYED, "type": "variable", "sta": 0, "val": 0}]
    return out + [{"name": TURN, "type": "variable", "sta": 0, "val": 0},
                  {"name": "abc", "type": "variable", "sta": 1, "txt": SIGNS, "txt_maxl": len(SIGNS)},
                  {"name": HELD, "type": "timer", "tim": FIRST, "en": 0}]


def touch_areas(areas):
    """Components for touch areas, name -> x, y, w, h.  A hotspot draws nothing.  They go to the end of the list, on top."""
    return [{"name": name, "type": "hotspot", **dict(zip("xywh", box))} for name, box in areas.items()]


# ------------------------------------------------------------------------ checks ----
FINGER = 36                     # pixels a touch area must have at least in both directions, on the 3.5" screen: 5.5 mm


def check_touch(pl, area, overlap, scale):
    """Touch areas are on the screen, large enough, and on no other one and no button.  area, overlap: of the kit."""
    areas = {**getattr(pl, "touch", {}), **{name: tuple(c[k] for k in "xywh") for name, c in pl.comps.items()
                                            if c["type"] == "button"}}
    boxes = {name: area(dict(zip("xywh", box))) for name, box in areas.items()}
    probs = [f"{pl.name}.{name}: too small for a finger" for name, (_, _, w, h) in areas.items()
             if min(w, h) < int(FINGER * scale) and name in getattr(pl, "touch", {})]
    names = list(boxes)
    return probs + [f"{pl.name}: a touch cannot tell {a} from {b}" for i, a in enumerate(names) for b in names[i + 1:]
                    if overlap(boxes[a], boxes[b])]
