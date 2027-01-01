#!/usr/bin/env python3
"""Tests of the clock: what the panel makes of the text of the driver and of the time zone of the helper, on the home page
and on the others.

    python3 fb2-3.5/tools/test_utc.py                       the calculation in Python
    ~/builds/nxvenv/bin/python fb2-3.5/tools/test_utc.py    also the panel's code, on nxwright's simulator

The second one runs what is in fb2-3.5/source, so build and copy first, or name the folder the build
has written in FB2_SOURCE."""
import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.environ.get("FB2_SOURCE") or os.path.join(HERE, "..", "source")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fb1", "tools")]

import fb2_clock as K                               # noqa: E402

try:
    from nxwright.testing import AppSimulation
except ImportError:
    AppSimulation = None

SHIPPED = "%m/%d/%Y %I:%M:%S %p"        # MMDVM-Display on WPSD: %x in the locale en_US, %I:%M:%S %p
SHORT = "%m/%d/%y %I:%M:%S %p"          # the same in the locale C
CLASSIC = "%m/%d/%y %H:%M:%S"           # MMDVMHost, %x %X in the locale C
SHOWN = {K.MDY: "%m/%d/%y %H:%M:%S", K.DMY: "%d/%m/%y %H:%M:%S", K.YMD: "%y/%m/%d %H:%M:%S"}
FORMS = {K.MDY: (SHIPPED, SHORT, CLASSIC), K.DMY: ("%d/%m/%y %I:%M:%S %p", "%d.%m.%Y %H:%M:%S"),
         K.YMD: ("%Y-%m-%d %H:%M:%S", "%y-%m-%d %I:%M:%S %p")}
# With summer time in the north and in the south, without any, and with half and quarter hours.
PLACES = ("America/New_York", "America/Denver", "America/Phoenix", "Pacific/Honolulu", "Europe/London", "UTC",
          "Asia/Kolkata", "Asia/Kathmandu", "Australia/Lord_Howe", "Pacific/Kiritimati", "America/St_Johns")
MST = K.Zone(-420, K.IS_UTC, K.MDY, "MST")
# What the driver sends -> local time and UTC on the screen.
CASES = {
    (MST, "12/30/2026 11:59:59 PM"): ("12/30/26 16:59:59", "12/30/26 23:59:59"),
    (MST, "12/31/2026 12:00:00 AM"): ("12/30/26 17:00:00", "12/31/26 00:00:00"),
    (MST, "12/31/2026 12:00:00 PM"): ("12/31/26 05:00:00", "12/31/26 12:00:00"),
    (MST, "01/01/2027 06:59:59 AM"): ("12/31/26 23:59:59", "01/01/27 06:59:59"),
    (MST, "03/01/28 01:00:00 AM"): ("02/29/28 18:00:00", "03/01/28 01:00:00"),
    (MST, "01/01/00 01:00:00 AM"): ("12/31/99 18:00:00", "01/01/00 01:00:00"),
    (MST._replace(source=K.IS_LOCAL), "12/31/26 23:30:00"): ("12/31/26 23:30:00", "01/01/27 06:30:00"),
    (MST._replace(source=K.IS_LOCAL), "12/31/2026 11:30:00 PM"): ("12/31/26 23:30:00", "01/01/27 06:30:00"),
    (K.Zone(330, K.IS_UTC, K.DMY, "IST"), "31/12/26 06:30:00 pm"): ("01/01/27 00:00:00", "31/12/26 18:30:00"),
    (K.Zone(345, K.IS_LOCAL, K.YMD, "+0545"), "2028-03-01 05:44:59"): ("28/03/01 05:44:59", "28/02/29 23:59:59"),
    (K.Zone(840, K.IS_UTC, K.MDY, "+14"), "12/31/2026 11:59:59 PM"): ("01/01/27 13:59:59", "12/31/26 23:59:59"),
    # the order is not known, or wrong, but there is only one that can be
    (K.Zone(60, K.IS_UTC, 0, "CET"), "30/12/26 11:30:00 PM"): ("31/12/26 00:30:00", "30/12/26 23:30:00"),
    (K.Zone(0, K.IS_UTC, K.DMY, "GMT"), "12/30/26 11:30:00 PM"): ("12/30/26 23:30:00", "12/30/26 23:30:00"),
    # before the helper has written: AM and PM are the clock of MMDVM-Display, which is UTC; 24 hours are local time
    (K.UNKNOWN, "12/30/2026 11:59:59 PM"): ("", "12/30/26 23:59:59"),
    (K.UNKNOWN, "12/30/26 16:59:59"): ("12/30/26 16:59:59", "")}
NO_CLOCK = ("", "-70dBm", "26/12/28 20:09", "December 30 2026", "99/99/26 10:00:00", "12/30/26 77:00:00")


def moments():
    """Every seven hours and some minutes through four years, a leap year among them."""
    at = datetime(2026, 1, 1, 0, 34, 56, tzinfo=timezone.utc)
    while at.year < 2030:
        yield at
        at += timedelta(hours=7, minutes=11, seconds=13)


def zone_at(at, source, order):
    """What the helper writes at a moment, and its place."""
    return K.Zone(int(at.utcoffset().total_seconds()) // 60, source, order, at.tzname())


class Calculation(unittest.TestCase):
    def test_cases(self):
        for (zone, clock), want in CASES.items():
            self.assertEqual(K.times(clock, zone), want, clock)

    def test_no_clock(self):
        for clock in NO_CLOCK:
            self.assertIsNone(K.times(clock, MST), clock)

    def test_against_the_time_zone_database(self):
        """Every place, every format, with the driver in UTC and in local time."""
        for place in PLACES:
            for n, at in enumerate(moments()):
                local = at.astimezone(ZoneInfo(place))
                order = n % 3 + 1
                form, source = FORMS[order][n // 3 % len(FORMS[order])], (K.IS_LOCAL, K.IS_UTC)[n % 2]
                sent = (at if source == K.IS_UTC else local).strftime(form)
                self.assertEqual(K.times(sent, zone_at(local, source, order)),
                                 (local.strftime(SHOWN[order]), at.strftime(SHOWN[order])), (place, sent))

    def test_no_zone_in_the_theme(self):
        """Neither the panel's code nor its components know a time zone."""
        names = re.compile(r"\b(?:[ECMP][SD]T|AK[SD]T|HST|GMT|BST|CES?T|America/|Europe/)\b")
        for file in os.listdir(os.path.join(SOURCE, "pages")):
            with open(os.path.join(SOURCE, "pages", file), encoding="utf-8") as fh:
                self.assertEqual(names.findall(fh.read()), [], file)


class Panel(unittest.TestCase):
    def helper(self, app, zone):
        """What neon-ultra timezone writes, in its order."""
        for name, value in ((K.OFF, zone.off), (K.SOURCE, zone.source), (K.ORDER, zone.order)):
            app.send(f"{K.HOME}.{name}.val={value}")
        app.send(f'{K.HOME}.{K.ABBR}.txt="{zone.abbr}"')

    def shown(self, app):
        return [app.value(f"{cell}.txt") for cell in (*K.LOCAL, K.ZONE_CELL)]


@unittest.skipUnless(AppSimulation, "nxwright is not installed for this Python")
class HomePage(Panel):
    """The code on the home page gives the same as the calculation."""

    def check(self, app, clock, zone):
        app.send(f't2.txt="{clock}"')
        app.wait(0.21)
        want = K.cells(clock, zone)
        self.assertEqual({cell: app.value(cell + ".txt") for cell in want}, want, (clock, zone))

    def test_source_is_up_to_date(self):
        with open(os.path.join(SOURCE, "pages", "MMDVM.nx"), encoding="utf-8") as fh:
            self.assertIn("".join(f"  {line}\n" for line in K.home_code()), fh.read())

    def test_cases(self):
        """One after the other, so that nothing of the last one may stay, with texts between them that are no clock."""
        app = AppSimulation(SOURCE, page="MMDVM")
        for n, ((zone, clock), _) in enumerate(CASES.items()):
            self.helper(app, zone)
            self.check(app, clock, zone)
            self.check(app, NO_CLOCK[n % len(NO_CLOCK)], zone)
        self.assertNotIn(b"\x1a\xff\xff\xff", bytes(app.sent))

    def test_some_moments_everywhere(self):
        app = AppSimulation(SOURCE, page="MMDVM")
        some = list(moments())[::97]
        for n, (place, at) in enumerate((place, at) for place in PLACES for at in some):
            local, order = at.astimezone(ZoneInfo(place)), n % 3 + 1
            source = (K.IS_LOCAL, K.IS_UTC)[n % 2]
            zone = zone_at(local, source, order)
            self.helper(app, zone)
            sent = (at if source == K.IS_UTC else local).strftime(FORMS[order][n % len(FORMS[order])])
            self.check(app, sent, zone)

    def test_summer_time_begins(self):
        """The driver sends UTC and goes on as ever; the helper writes another offset, and the next second has it."""
        app = AppSimulation(SOURCE, page="MMDVM")
        self.helper(app, MST)
        self.check(app, "03/08/2026 08:59:59 AM", MST)
        self.assertEqual(self.shown(app), ["03/08/26", "01:59:59", "MST"])
        summer = MST._replace(off=-360, abbr="MDT")
        self.helper(app, summer)
        self.check(app, "03/08/2026 09:00:00 AM", summer)
        self.assertEqual(self.shown(app), ["03/08/26", "03:00:00", "MDT"])


@unittest.skipUnless(AppSimulation, "nxwright is not installed for this Python")
class OtherPages(Panel):
    """The clock in the top box of the pages that are not the home page."""

    def opened(self, page, local, zone=MST):
        """The app on a page, opened from the home page, where the driver wrote this local time, as UTC."""
        app = AppSimulation(SOURCE, page="MMDVM")
        self.helper(app, zone)
        app.send(f't2.txt="{self.sent(local, zone)}"')
        app.wait(0.5)
        app.send(f"page {page}")
        app.wait(0.5)
        return app

    def sent(self, local, zone=MST):
        return (datetime.strptime(local, CLASSIC) - timedelta(minutes=zone.off)).strftime(SHIPPED)

    def about(self, app, local, name="MST"):
        """The page shows this time, or a second more or less."""
        day, time, zone = self.shown(app)
        off = datetime.strptime(f"{day} {time}", CLASSIC) - datetime.strptime(local, CLASSIC)
        self.assertLessEqual(abs(off), timedelta(seconds=1), (day, time, local))
        self.assertEqual(zone, name)

    def test_source_is_up_to_date(self):
        for page in K.CORNERS:
            code = K.corner_code(page in K.HOST_WRITES)
            with open(os.path.join(SOURCE, "pages", page + ".nx"), encoding="utf-8") as fh:
                self.assertIn("".join(f"  {line}\n" for line in code), fh.read(), page)

    def test_home_shows_the_time_again_at_once(self):
        """Its cells are global: after a visit to another page they still have the time, before the first tick."""
        app = self.opened("Info", "12/17/26 13:45:22")
        cells = [f"{cell}.txt" for cell in (*K.LOCAL, K.ZONE_CELL, *K.CELLS)]
        app.send("page MMDVM")
        self.assertNotIn("", [app.value(cell) for cell in cells])

    def test_every_page_counts_on(self):
        for page in K.CORNERS:
            app = self.opened(page, "12/31/26 23:59:55")
            self.about(app, "12/31/26 23:59:56")
            app.wait(10)
            self.about(app, "01/01/27 00:00:06")

    def test_the_day_first(self):
        """The pages of the modes keep the order of the home page."""
        app = AppSimulation(SOURCE, page="MMDVM")
        self.helper(app, K.Zone(60, K.IS_UTC, K.DMY, "CET"))
        app.send('t2.txt="05/12/26 10:30:00 PM"')
        app.wait(0.5)
        for page in ("DMR", "Info"):
            app.send(f"page {page}")
            app.wait(0.5)
            self.assertEqual(self.shown(app)[::2], ["05/12/26", "CET"], page)

    def test_summer_begins_while_a_page_is_open(self):
        """The driver writes no clock to the page of a mode, but the helper writes the zone."""
        for page in ("M17", "DMR", "POCSAG"):
            app = self.opened(page, "03/08/26 01:59:57")
            self.about(app, "03/08/26 01:59:57")
            app.wait(5)
            self.helper(app, MST._replace(off=-360, abbr="MDT"))
            app.wait(1)
            self.about(app, "03/08/26 03:00:03", "MDT")
            app.wait(3)
            self.about(app, "03/08/26 03:00:06", "MDT")     # once, not again and again

    def test_t2_of_a_mode_is_not_the_clock(self):
        for page in set(K.CORNERS) - set(K.HOST_WRITES) - {"POCSAG"}:   # it has no t2
            app = self.opened(page, "12/17/26 13:45:22")
            app.send('t2.txt="12/25/2030 01:02:03 PM"')
            app.wait(1)
            self.about(app, "12/17/26 13:45:24")

    def test_driver_sets_info_and_callers_right(self):
        for page in K.HOST_WRITES:
            app = self.opened(page, "12/17/26 13:45:22")
            app.send(f't2.txt="{self.sent("07/04/26 09:10:11")}"')
            app.wait(0.5)
            self.about(app, "07/04/26 09:10:11")
            app.send('t2.txt="no clock"')
            app.wait(2)
            self.assertEqual(self.shown(app), ["", "", ""])

    def test_nothing_before_anybody_has_written(self):
        for page in K.CORNERS:
            app = AppSimulation(SOURCE, page=page)
            app.wait(3)
            self.assertEqual(self.shown(app), ["", "", ""], page)


if __name__ == "__main__":
    unittest.main()
