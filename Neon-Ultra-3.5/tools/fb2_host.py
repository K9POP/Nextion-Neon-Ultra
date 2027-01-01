"""What the hotspot runs, WPSD or Pi-Star, on the boot page and in the credits of Info.

The panel cannot find that out.  The helper on the hotspot, ../host/neon-ultra, does, and writes the name into one field,
`host` of the boot page.  The field is global: it keeps the name after the boot page has closed, and the helper can write it
whatever page is open.  The panel starts before the helper, so until then the boot page says WAITING.

Info takes the name from there and adds who made it.  So neither page has a name on its plate: check_plate() looks for that.

This file has the facts and the panel's code; it imports none of the other files of fb2, because they import it.
"""
PAGE, FIELD = "WPSD", "host"            # WPSD is the name the page has in the contract with MMDVMHost, number 9
MAXL = 20                               # characters it holds
WAITING = "Detecting MMDVM..."          # the fonts of the panel have no ellipsis
# What the helper may write, and who made it.  The same names as HOSTS in the helper; its test compares them.
MAKERS = {"WPSD Palisade": "W0CHP", "WPSD": "W0CHP", "Pi-Star": "MW0MWZ", "Pi-Star OS": "MW0MWZ"}
CREDIT = "hostby"                       # the line on Info
LAST = "lasthost"                       # variable of Info: the name the line was made from
CREDIT_MAXL = 32

assert all(len(name) <= MAXL for name in (WAITING, *MAKERS))


def credit(name):
    """The line on Info for a name."""
    return "" if name == WAITING else f"{name} by {MAKERS[name]}" if name in MAKERS else name


def credit_code():
    """Event code of fxtimer on Info: make the line when the name has changed.  Nothing while it is not known; a name this
    theme has never heard of stands there without a maker."""
    source, line = f"{PAGE}.{FIELD}.txt", f"{CREDIT}.txt"
    code = [f"{LAST}.txt={source}", f"{line}={source}"]
    for name in (WAITING, *MAKERS):
        code += [f'if({source}=="{name}")', "{", f'  {line}="{credit(name)}"', "}"]
    return [f"if({source}!={LAST}.txt)", "{", *("  " + row for row in code), "}"]


def variables():
    return [{"name": LAST, "type": "variable", "sta": 1, "txt": "", "txt_maxl": MAXL}]


def check_plate(pl):
    """The name of one system must not stand on the plate for operators of the other."""
    return [f"{pl.name}: '{word}' is on the plate, but not every hotspot runs that" for word in pl.words
            if any(name in word.upper() for name in ("WPSD", "PI-STAR", "W0CHP", "MW0MWZ"))]
