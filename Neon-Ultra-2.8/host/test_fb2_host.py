#!/usr/bin/env python3
"""WPSD or Pi-Star: what the helper makes of each, and neon-ultra-install.sh.  Against the pretended hotspot of test_fb2_panel.py.

    python3 fb2-3.5/host/test_fb2_host.py

What the gateways and the dashboard of Pi-Star get and send here was read in their sources, not seen on a hotspot."""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

from test_fb2_panel import END, HERE, NOW, Hotspot, panel, read

import fb2_host         # noqa: E402  (test_fb2_panel has made its folder known)

PALISADE = {"app": "WPSD", "ui_build": "2026.01", "guide": "x"}
OLD = {"app": "WPSD", "guide": "x"}


class Spot(Hotspot):
    """One that runs WPSD or Pi-Star: with the files that has, and a dashboard that knows as much."""

    def __init__(self, test, name=None, status=None, settings=""):
        super().__init__(test, settings)
        self.told = []
        os.makedirs(self.path("usr/local/bin"))
        for file in {"WPSD": ["etc/WPSD-release", "etc/pistar-release"], "WPSD 2026.12": ["etc/wpsd-os-release"],
                     "Pi-Star": ["etc/pistar-release"], "Pi-Star OS": ["etc/pistar-os-release"], None: []}[name]:
            self.write(file, "for the tests\n")
        self.answers["/api/v1/status"] = (200, json.dumps(status), {}) if status is not None else (404, "", {})
        for mode in panel.REFLECTORS if status is None else ():
            self.answers[f"/api/v1/manage/{mode}/link"] = 404, "", {}

    def gateway(self, mode, sock):
        """It says what is linked, and does what it is told without a word."""
        try:
            while True:
                data, who = sock.recvfrom(100)
                words = data.decode()
                if words == "host":
                    sock.sendto(f'{mode}:"{self.links[mode] or "NONE"}"'.encode(), who)
                    continue
                self.told.append((mode, words))
                verb, _, name = words.partition(" ")
                if verb.startswith("Link"):
                    name = verb[4:] + name
                self.link(mode, {"to": "" if name in ("9999", "unlink") else name})
        except OSError:
            pass

    def dstar_gateway(self, code=0, settings="gatewayCallsign=N0CALL\nrepeaterCall1=N0CALL\nrepeaterBand1=C\n"):
        """The tool of ircDDBGateway: notes how it was called, and keeps the list of links."""
        self.write("etc/ircddbgateway", settings)
        self.write("usr/local/bin/remotecontrold", f"""#!/bin/sh
printf '%s|' "$HOME" "$@" >> "{self.root}/dstar"
echo >> "{self.root}/dstar"
[ {code} = 0 ] || {{ echo "it says no" >&2; exit {code}; }}
if [ "$2" = link ]; then echo "x: Refl: $4 Dir: Outgoing"; fi > "{self.root}/var/log/pi-star/Links.log"
""")
        os.chmod(self.path("usr/local/bin/remotecontrold"), 0o755)


class Host(unittest.TestCase):
    def setUp(self):
        for name, value in (("CONFIRM", 1), ("PAUSE", 0)):
            self.addCleanup(setattr, panel, name, getattr(panel, name))
            setattr(panel, name, value)

    def say(self, spot, command):
        """What the screen says to a command that does not work."""
        with self.assertRaises(panel.Problem) as caught:
            spot.run(command)
        self.assertLessEqual(len(caught.exception.say), panel.ROOM)
        return caught.exception.say

    def test_what_it_runs(self):
        """By its files; the dashboard only tells the new WPSD from the old one.  What nobody knows is not guessed."""
        for name, status, want in (("WPSD", PALISADE, "WPSD Palisade"), ("WPSD", OLD, "WPSD"), ("WPSD", None, "WPSD"),
                                   ("WPSD 2026.12", PALISADE, "WPSD Palisade"), ("WPSD 2026.12", None, "WPSD"),
                                   ("Pi-Star", None, "Pi-Star"), ("Pi-Star", PALISADE, "Pi-Star"),
                                   ("Pi-Star OS", None, "Pi-Star OS"), (None, PALISADE, "WPSD Palisade"), (None, OLD, "WPSD"),
                                   (None, {"app": "other", "ui_build": "1"}, None), (None, [], None), (None, None, None)):
            spot = Spot(self, name, status)
            self.assertEqual(panel.host_name(spot.settings()), want, (name, status))
            self.assertEqual(len(spot.asked), int(name in ("WPSD", "WPSD 2026.12", None)), (name, status))

    def test_the_settings_can_say_it(self):
        spot = Spot(self, "WPSD", PALISADE, "[host]\nKind=pi-star\n")
        self.assertEqual(panel.host_name(spot.settings()), "Pi-Star")
        spot = Spot(self, settings="[host]\nKind=toaster\n")
        with self.assertRaises(panel.Problem) as caught:
            panel.host_name(spot.settings())
        self.assertEqual(caught.exception.say, "CHECK THE CONF")

    def test_the_theme_knows_the_names(self):
        self.assertEqual(set(panel.HOSTS), set(fb2_host.MAKERS))
        self.assertEqual((panel.HOST_PAGE_FIELD, panel.HOST_ROOM), (f"{fb2_host.PAGE}.{fb2_host.FIELD}", fb2_host.MAXL))

    def test_where_the_dashboard_is(self):
        for name, url in (("WPSD", "https://localhost"), ("Pi-Star", "http://localhost")):
            spot = Spot(self, name)
            spot.write("etc/neon-ultra.conf", "")
            self.assertEqual(panel.dashboard(spot.settings()), url)

    def test_the_program_writes_it(self):
        want = END + b'WPSD.host.txt="Pi-Star"' + END
        spot = Spot(self, "Pi-Star")
        screen = spot.screen(self)
        done = spot.start(self, "host")
        self.assertEqual((done.stdout.read(), done.wait(), read(screen, wait=0.3)), (b"Pi-Star\n", 0, want))
        spot.start(self, "linked").wait()                       # that does it as well
        self.assertTrue(read(screen, wait=0.3).startswith(want))
        spot = Spot(self)                                       # not known: the page goes on looking
        screen = spot.screen(self)
        done = spot.start(self, "host")
        self.assertIn(b"NOT KNOWN", done.stdout.read())
        self.assertEqual((done.wait(), read(screen, wait=0.3)), (1, b""))

    def test_while_it_starts(self):
        """The screen is there after the helper, its driver not yet, and the dashboard comes last."""
        spot = Spot(self, "WPSD")
        spot.write("etc/mmdvmhost", "[General]\nDisplay=Nextion\n[Nextion]\nPort=/dev/ttyNextionDriver\n"
                                    "[NextionDriver]\nPort=/dev/screen\n")
        process = spot.start(self, "host", "--boot", "10")
        time.sleep(1)
        screen = spot.screen(self)
        self.assertEqual(read(screen, b'WPSD"' + END), END + b'WPSD.host.txt="WPSD"' + END)
        spot.answers["/api/v1/status"] = 200, json.dumps(PALISADE), {}
        self.assertIn(b'WPSD.host.txt="WPSD Palisade"', read(screen, b'Palisade"'))
        self.assertEqual((process.stdout.read(), process.wait()), (b"WPSD\nWPSD Palisade\n", 0))

    def test_a_dashboard_that_is_down_for_a_while(self):
        """Palisade does not become the old one by that."""
        spot, works = Spot(self, "WPSD", PALISADE), []
        screen = spot.screen(self)
        self.addCleanup(setattr, panel, "for_good", panel.for_good)
        panel.for_good = lambda *given: works.append(given[-1])
        options = panel.argparse.Namespace(config=panel.CONFIG, root=spot.root, dry_run=False)
        panel.linked_modes(options, ["--loop", "30"])
        for turn in (0, 1, panel.DMR_ROUNDS):
            works[0](turn)
            self.assertIn(b'WPSD.host.txt="WPSD Palisade"', read(screen, wait=0.2), turn)
            spot.answers["/api/v1/status"] = 502, "", {}

    def test_links_by_the_gateways(self):
        """The words they get.  On Pi-Star the dashboard is not asked; an old WPSD goes the same way after it has said no."""
        for name in ("Pi-Star", "WPSD"):
            for command, words, answer, unlink in (
                    ("ysf YSF12345 00", "LinkYSF 12345", "AMERICALINK", "UnLink"),
                    ("ysf FCS00290 08", "LinkFCS 00290", "FCS00290", "UnLink"),
                    ("p25 10200", "TalkGroup 10200", "10200", "TalkGroup 9999"),
                    ("nxdn 65000", "TalkGroup 65000", "65000", "TalkGroup unlink"),
                    ("m17 M17-M17 C", "Reflector M17-M17 C", "M17-M17 C", "Reflector unlink")):
                with self.subTest((name, command)):
                    spot, mode = Spot(self, name), command.split()[0]
                    self.assertEqual(spot.run("link " + command), answer)
                    self.assertEqual(spot.run("unlink " + mode), "NOT LINKED")
                    self.assertEqual(spot.told, [(mode, words), (mode, unlink)])
                    self.assertEqual(len(spot.asked), 0 if name == "Pi-Star" else 2)

    def test_dstar_on_a_pi_star(self):
        spot = Spot(self, "Pi-Star")
        spot.dstar_gateway()
        self.assertEqual(spot.run("link dstar REF030 C"), "REF030 C")
        self.assertEqual(spot.run("unlink dstar"), "NOT LINKED")
        with open(spot.path("dstar"), encoding="utf-8") as fh:
            home = spot.path("root")
            self.assertEqual(fh.read(), f"{home}|N0CALL C|link|never|REF030 C|\n{home}|N0CALL C|unlink|\n")
        spot.dstar_gateway(settings="gatewayCallsign=n0call\n")
        self.assertEqual(panel.dstar_module(spot.settings()), "N0CALL B")

    def test_a_pi_star_that_does_not_link(self):
        spot = Spot(self, "Pi-Star")
        self.assertEqual(self.say(spot, "link dstar REF030 C"), "NO D-STAR GATEWAY")
        spot.dstar_gateway(code=1)
        self.assertEqual(self.say(spot, "link dstar REF030 C"), "REQUEST REFUSED")
        spot.write("etc/p25gateway", "[Remote Commands]\nEnable=0\n")
        self.assertEqual(self.say(spot, "link p25 10200"), "REMOTE IS OFF")
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", 0))
            free = sock.getsockname()[1]
        spot.write("etc/p25gateway", f"[Remote Commands]\nEnable=1\nPort={free}\n")
        self.assertEqual(self.say(spot, "link p25 10200"), "GATEWAY IS OFF")

    def test_pi_star_os_says_that_it_cannot(self):
        spot = Spot(self, "Pi-Star OS")
        spot.link("ysf", {"to": "YSF12345"})
        for command in ("link ysf YSF12345", "unlink all"):
            self.assertEqual(self.say(spot, command), "NOT ON THIS OS")
        self.assertLessEqual(len("NOT ON THIS OS"), panel.HOME_ROOM)
        self.assertEqual((spot.told, spot.asked), ([], []))

    def test_palisade_has_only_one_way(self):
        spot = Spot(self, "WPSD", PALISADE)
        self.assertEqual(spot.run("link ysf YSF12345"), "AMERICALINK")
        spot.answers["/api/v1/manage/ysf/link"] = 401, "", {}
        self.assertEqual((self.say(spot, "link ysf YSF12345"), spot.told), ("LOGIN REFUSED", []))

    def test_dry_run_on_a_pi_star(self):
        spot = Spot(self, "Pi-Star")
        spot.dstar_gateway()
        for words in ("link dstar REF030 C", "link ysf YSF12345", "unlink nxdn"):
            panel.run(spot.settings(dry=True), *panel.understand(words.split()))
        self.assertEqual((spot.told, os.path.exists(spot.path("dstar"))), ([], False))

    def test_last_callers_of_a_pi_star(self):
        """The list as api/last_heard.php of its dashboard makes it."""
        spot = Spot(self, "Pi-Star")
        spot.answers["/api/last_heard.php?num_transmissions=20"] = 200, json.dumps([
            {"time_utc": "2026-01-02 11:59:00", "mode": "DMR Slot 2", "callsign": "N0CALL", "callsign_suffix": "",
             "target": "TG 9", "src": "RF", "duration": "1.0", "loss": "0%", "bit_error_rate": "0.1%", "rssi": ""},
            {"time_utc": "2026-01-02 11:57:50", "mode": "YSF", "callsign": "DL0TEST", "callsign_suffix": "",
             "target": "ALL", "src": "Net", "duration": "10.0", "loss": "0%", "bit_error_rate": "0.0%", "rssi": ""}]), {}
        screen = spot.screen(self)
        self.assertEqual(panel.refresh(spot.settings(), 20, NOW), ["DL0TEST"])
        got = read(screen, wait=0.3)
        for text in (b'c1.txt="DL0TEST"', b'a1.txt="2m"', b'm1.txt="YSF ALL"', b"f1.pic=19"):
            self.assertIn(END + text + END, got)


class Installer(unittest.TestCase):
    """neon-ultra-install.sh, below a folder of its own."""
    FILES = sorted(["etc/neon-ultra.conf", "usr/local/sbin/neon-ultra", "usr/local/share/neon-ultra-maps.json"]
                   + [f"etc/systemd/system/neon-ultra-{unit}" for unit in (
                       "host.service", "lastheard.service", "lastheard.timer", "linked.service", "linked.timer",
                       "timezone.service", "timezone.timer")])

    def install(self, *words, files=(), answer="", conf=None):
        """Returns its exit code, what it said, the settings of the hotspot after it, and which files are new."""
        root = tempfile.mkdtemp(prefix="fb2-install-")
        self.addCleanup(shutil.rmtree, root)
        for file, text in [(file, "") for file in files] + ([("etc/neon-ultra.conf", conf)] if conf else []):
            os.makedirs(os.path.dirname(os.path.join(root, file)), exist_ok=True)
            with open(os.path.join(root, file), "w", encoding="ascii") as fh:
                fh.write(text)
        done = subprocess.run(["sh", os.path.join(HERE, "neon-ultra-install.sh"), "--root", root, *words], input=answer, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        there = sorted(os.path.relpath(os.path.join(at, name), root) for at, _, names in os.walk(root) for name in names)
        return done.returncode, done.stdout, panel.Settings(root=root), [name for name in there if name not in files]

    def test_it_finds_out_by_itself(self):
        for files, name in ((["etc/WPSD-release"], "WPSD"), (["etc/WPSD-release", "etc/pistar-release"], "WPSD"),
                            (["usr/local/sbin/wpsd-version", "etc/pistar-release"], "WPSD"),
                            (["etc/wpsd-os-release"], "WPSD"), (["etc/wpsd-os-release", "etc/pistar-release"], "WPSD"),
                            (["etc/pistar-release"], "Pi-Star")):
            code, said, settings, there = self.install(files=files)
            self.assertEqual((code, there), (0, self.FILES), said)
            self.assertIn(f"This hotspot runs {name}.", said)
            self.assertNotIn("Are you running", said)
            self.assertEqual((settings.get("host", "Kind"), panel.marked(settings)), ("", name))    # the helper agrees

    def test_it_asks_only_if_it_must(self):
        for answer, name in (("wpsd\n", "WPSD"), ("Pi-Star\n", "Pi-Star"), ("what?\n\npistar\n", "Pi-Star")):
            code, said, settings, there = self.install(answer=answer)
            self.assertEqual((code, there), (0, self.FILES), said)
            self.assertEqual(said.count("Are you running WPSD or Pi-Star?"), answer.count("\n"))
            self.assertEqual(panel.marked(settings), name)      # the helper could not find it out either
        code, said, _, there = self.install()                   # nobody there to answer
        self.assertEqual((code, there), (1, []), said)

    def test_it_can_be_told(self):
        code, said, settings, _ = self.install("--host", "pistar")
        self.assertEqual((code, panel.marked(settings)), (0, "Pi-Star"), said)
        for words in (("--host", "toaster"), ("--host",), ("--other",)):
            code, _, _, there = self.install(*words)
            self.assertEqual((code, there), (1, []), words)

    def test_pi_star_os_stays_as_it_is(self):
        for words in ((), ("--host", "pistar")):
            code, said, _, there = self.install(*words, files=["etc/pistar-os-release"])
            self.assertEqual((code, there), (1, []))
            self.assertIn("Nothing has been changed", said)

    def test_the_settings(self):
        """New ones have the fields of fb2; those of somebody stay."""
        _, _, settings, _ = self.install(files=["etc/pistar-release"])
        self.assertEqual({field for _, _, field in panel.caller_fields(settings)},
                         {"MMDVM.lc1", "MMDVM.lc2", "MMDVM.lc3"} | {f"{key}{i}" for key in "cnkfamr" for i in range(1, 5)})
        self.assertEqual(os.stat(settings.path("etc/neon-ultra.conf")).st_mode & 0o777, 0o600)
        self.assertTrue(os.access(settings.path("usr/local/sbin/neon-ultra"), os.X_OK))
        code, said, settings, _ = self.install("--host", "wpsd", conf="[api]\nUser=somebody\n")
        self.assertEqual((code, settings.own.sections(), settings.get("api", "User")), (0, ["api"], "somebody"))
        self.assertIn("Kind=WPSD", said)

    def test_unit_guide_and_script_agree(self):
        texts = []
        for name in ("neon-ultra-host.service", "INSTALL.md", "neon-ultra-install.sh"):
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                texts.append(fh.read())
        unit, guide, script = texts
        self.assertIn("\nExecStart=/usr/local/sbin/neon-ultra host --boot 120\n", unit)
        self.assertIn("sudo systemctl enable --now neon-ultra-host.service\n", guide)
        self.assertIn("sudo sh /tmp/fb2/neon-ultra-install.sh", guide)
        for _, files in panel.MARKS:
            for file in files:
                self.assertIn(f"`{file}`", guide)
                self.assertIn(f'"$root{file}"', script)


if __name__ == "__main__":
    unittest.main()
