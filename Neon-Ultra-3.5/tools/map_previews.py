#!/usr/bin/env python3
"""Previews of the page Map: what nxwright's simulator paints after a tap on a row, with the answer of ../host/neon-ultra.

    ~/builds/nxvenv/bin/python fb2-3.5/tools/map_previews.py

It writes preview-Map.png, the globe, and preview-maps.png, every kind of map, into ../previews.  build.py makes those of all other
pages.  Like the tests it takes the app in ../source, so build and copy first."""
import calendar
import datetime
import os
import zoneinfo

import test_map as T
from test_map import TOWNS, M, panel            # before fb_plate: it finds the folders
import fb_plate as F

PREVIEWS = os.path.join(T.HERE, "..", "previews")
GERMANY = panel.Place(*T.MAPS["middle"]["DE"], "", "DE", "", False)
# What it shows; the hotspot and its time zone, the caller, when that is in UTC, and the row of Last Callers.
CONTACTS = (
    ("another country: the globe, day and night", "Denver", "America/Denver", TOWNS["Warszawa"], (2026, 12, 31, 23, 52),
     ("SP0DEMO", "Andrzej Wólka", "POLAND", 187)),
    ("far in the south: the banner is at the top", "Denver", "America/Denver", TOWNS["Sydney"], (2026, 6, 21, 4, 0),
     ("VK0DEMO", "Bruce", "AUSTRALIA", 35)),
    ("far in the north: the banner is at the bottom", "Miami", "America/New_York", TOWNS["Resolute"], (2026, 3, 20, 23, 30),
     ("VY0DEMO", "Ann", "CANADA", 59)),
    ("two states of the USA, in the evening", "Denver", "America/Denver", TOWNS["Raleigh"], (2026, 12, 31, 22, 40),
     ("K0DEMO", "Chris", "UNITED STATES", 246)),
    ("two provinces of Canada, by day", "Vancouver", "America/Vancouver", TOWNS["Halifax"], (2026, 6, 21, 18, 0),
     ("VE0DEMO", "Alexander", "CANADA", 59)),
    ("the same state", "Denver", "America/Denver", TOWNS["Grand Junction"], (2026, 6, 21, 18, 0),
     ("K0DEMO", "Chris", "UNITED STATES", 246)),
    ("any other country, by day", "Warszawa", "Europe/Warsaw", TOWNS["Kraków"], (2026, 6, 21, 10, 0),
     ("SP0DEMO", "Andrzej Wólka", "POLAND", 187)),
    ("and at night", "Warszawa", "Europe/Warsaw", TOWNS["Kraków"], (2026, 12, 31, 22, 0),
     ("SP0DEMO", "Andrzej Wólka", "POLAND", 187)),
    ("nobody knows exactly where", "Denver", "America/Denver", GERMANY, (2026, 12, 31, 12, 0),
     ("DL0DEMO", "Jörg", "GERMANY", 101)),
)


def picture(finger, town, zone, theirs, when, row):
    """The page Map of one contact, at this moment on the clock of the hotspot."""
    now = calendar.timegm((*when, 0))
    clock = datetime.datetime.fromtimestamp(now, zoneinfo.ZoneInfo(zone))
    panel.local_now = lambda: clock
    fields, said = panel.between(T.helper.Plain(), T.MAPS, row[0], TOWNS[town], theirs, now)
    finger.get("page Callers", f"MMDVM.tz_off.val={int(clock.utcoffset().total_seconds()) // 60}", "MMDVM.tz_src.val=1",
               f'MMDVM.tz_abbr.txt="{clock.tzname()}"', f't2.txt="{clock:%m/%d/%y %H:%M:%S}"')
    finger.fill({1: row})
    finger.tap_row(1)
    finger.get(*T.commands(fields, 1), wait=0.8)
    assert (finger.app.page, finger.app.value("mapask.val"), finger.text(M.SAY)) == (M.PAGE, 0, M.LOOKING), said    # it has not been refused
    print(said)
    return T.shot(finger.app)


def main():
    finger = T.Finger()
    looks = [(about, picture(finger, *contact)) for about, *contact in CONTACTS]
    looks[0][1].save(os.path.join(PREVIEWS, f"preview-{M.PAGE}.png"))
    F.sheet(looks, os.path.join(PREVIEWS, "preview-maps.png"), cols=3)


if __name__ == "__main__":
    main()
