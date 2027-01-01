"""What drivers of the screen write that this theme does not show, so that nothing they send is an error on the panel.

MMDVM-Display, the driver of WPSD since 2026.12, does what MMDVMHost and NextionDriver did together.  While it is idle it
writes the readings of the processor every half a minute, t20 to t23 and cpuload, to whatever page is open.  After every
group of fields it says what it has done, for layouts that act on it:

    MMDVM.status.val=24         a variable of the home page, global; the base project has it
    click S0,1                  a touch area of the page that is open; no page of the base has it

A panel answers `click` for a component that is not there with 0x02, "invalid component ID", and a value for one that is not
there with 0x1A.  So every page has an S0 now.  It has no code and is two pixels wide in the corner of the screen,
where no finger meets it.

nxwright's simulator says nothing to a `click` that leads nowhere.  test_driver.py therefore looks whether the
components are there, and not only for errors.

msg1 and msg2 are the answer to a question that the buttons of this theme never ask (0xFC 0x02, the model of the hotspot).
They are here all the same.  Not here: a page FM, and A1 to A6 and N0 to N6, whose colours some layouts take for modes.
"""
CLICKED = "S0"
STATUS = "status"                       # on the home page, from the base project
LOAD = "cpuload"                        # load average x 100
READINGS = {"t20": 20, "t21": 12, "t22": 12, "t23": 12}         # texts, and their room; the home page has them as fields
MESSAGES = {"msg1": 40, "msg2": 40}
BRIEF = 3                               # fewer would not take less memory


def touch_area():
    return {"name": CLICKED, "type": "hotspot", "x": 0, "y": 0, "w": 2, "h": 2}


def variables(home=False, brief=False):
    """Of a page that can be open while the driver is idle.  brief: nothing reads the readings there, so where memory is short they
    have room for BRIEF characters, and the panel cuts the rest."""
    texts = MESSAGES if home else dict.fromkeys(READINGS, BRIEF) if brief else READINGS
    return [{"name": n, "type": "variable", "sta": 1, "txt": "", "txt_maxl": maxl} for n, maxl in texts.items()] + [
        {"name": LOAD, "type": "variable", "sta": 0, "val": 0}]
