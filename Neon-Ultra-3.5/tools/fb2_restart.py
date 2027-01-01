"""The buttons Restart Display and Restart Radio on Info.  They restart a service of the hotspot, never the hotspot itself.

The panel sends the command the way the base theme sent "sudo reboot": 2A F1, the text, FF FF FF.  The driver of the screen
runs it, see "Restart buttons" in ../host/INSTALL.md; ../host/neon-ultra has nothing to do with it.

A finger may hit one by mistake, so it takes two taps: the first one only makes the button say AGAIN, the second one sends.
After PATIENCE without a second tap, or when the other button is touched, it is as before.  All that is local to the page:
closing it forgets the first tap.  What a button says is in its picture, so there are two of each, and pic and pic2 are always
the same one: whatever the panel paints when a finger comes or goes, it is right.

This file has the facts and the panel's code; page_info() in fb2_plate.py draws the buttons.  It imports none of the other
files of fb2, because they import it."""
from collections import namedtuple

PAGE = "Info"
Restart = namedtuple("Restart", "button words x command")
Y, WIDE, HIGH = 284, 98, 34             # in design units, like x: beside HOME, and as high as that
AGAIN = "Tap again"
# The driver that runs the command is what the first one restarts.  So a shell in the background waits until the driver is done
# with it, and only then asks systemd, which goes on by itself when that shell ends together with the driver.
BUTTONS = (Restart("b1", "Restart\nDisplay", 119, "sudo sh -c 'sleep 1; systemctl restart nextiondriver' &"),
           Restart("b2", "Restart\nRadio", 223, "sudo systemctl restart mmdvmhost"))
PATIENCE = 5000                         # milliseconds between the two taps, at most
ARMED, TIMER = "armed", "again"         # variable: which button has had its first tap, from 1; the timer that forgets it
SENT = 9                                # value of ARMED between sending and the end of the event


def block(condition, *body):
    return [f"if({condition})", "{"] + ["  " + line for line in body] + ["}"]


def wear(button, picture):
    return [f"{button}.pic={picture}", f"{button}.pic2={picture}"]


def events(rest, again):
    """The events of the buttons and of the timer: name -> code.  rest, again: button -> number of its two pictures."""
    out = {}
    for n, one in enumerate(BUTTONS, 1):
        send = [f"{TIMER}.en=0", *wear(one.button, rest[one.button]), "printh 2A F1", f'print "{one.command}"', "printh FF FF FF",
                f"{ARMED}.val={SENT}"]
        others = [line for m, other in enumerate(BUTTONS, 1) if m != n
                  for line in block(f"{ARMED}.val=={m}", *wear(other.button, rest[other.button]))]
        out[f"{one.button}.down"] = [
            *block(f"{ARMED}.val=={n}", *send),
            *block(f"{ARMED}.val!={SENT}", *others, *wear(one.button, again[one.button]), f"{ARMED}.val={n}",
                   f"{TIMER}.en=0", f"{TIMER}.tim={PATIENCE}", f"{TIMER}.en=1"),
            *block(f"{ARMED}.val=={SENT}", f"{ARMED}.val=0")]
    out[f"{TIMER}.timer"] = [f"{TIMER}.en=0", f"{ARMED}.val=0",
                             *(line for one in BUTTONS for line in wear(one.button, rest[one.button]))]
    return out


def variables():
    return [{"name": ARMED, "type": "variable", "sta": 0, "val": 0},
            {"name": TIMER, "type": "timer", "tim": PATIENCE, "en": 0}]
