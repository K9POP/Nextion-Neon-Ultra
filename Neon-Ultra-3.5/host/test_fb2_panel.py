#!/usr/bin/env python3
"""The helper of the hotspot, against a pretended one: settings in a folder, a dashboard, gateways and a screen.

    python3 fb2-3.5/host/test_fb2_panel.py

It needs no hotspot and sends nothing out of this computer.  That the real dashboard answers like the one here is for the
first test on a hotspot to show, see INSTALL.md."""
import ast
import contextlib
import http.server
import importlib.machinery
import importlib.util
import io
import itertools
import json
import math
import os
import random
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import tty
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.join(HERE, "neon-ultra")
sys.path.append(os.path.join(HERE, "..", "tools"))

import fb2_select       # noqa: E402

loader = importlib.machinery.SourceFileLoader("fb2_panel", HELPER)
panel = importlib.util.module_from_spec(importlib.util.spec_from_loader("fb2_panel", loader))
loader.exec_module(panel)
panel.syslog.syslog = lambda *_: None           # the tests do not write to the log of this computer
END = panel.END


class Dashboard(http.server.BaseHTTPRequestHandler):
    """Links and unlinks like the one of the hotspot, and notes what it was asked."""

    def do_POST(self):
        spot = self.server.spot
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        spot.asked.append((self.command, self.path, json.loads(body) if body else None, self.headers.get("Authorization")))
        time.sleep(spot.delay)
        code, answer, headers = spot.answers.get(self.path, (200, '{"success": true}', {}))
        m = re.fullmatch(r"/api/v1/manage/(\w+)/link", self.path)
        if m and self.path not in spot.answers and spot.obeys:
            spot.link(m[1], json.loads(body))
        self.send_response(code)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(answer.encode())

    do_GET = do_DELETE = do_POST

    def log_message(self, *_):
        pass


class Hotspot:
    """A hotspot in a folder of its own.  Its owner is nobody."""

    def __init__(self, test, settings="", modes="dstar ysf p25 nxdn m17 dmr"):
        self.asked, self.answers, self.delay, self.obeys = [], {}, 0, True
        self.links = dict.fromkeys(panel.GATEWAYS, "")
        self.root = tempfile.mkdtemp(prefix="neon-ultra-")
        test.addCleanup(shutil.rmtree, self.root)
        for folder in ("etc", "run", "dev", "var/log/pi-star", "usr/local/etc"):
            os.makedirs(os.path.join(self.root, folder))
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Dashboard)
        self.server.spot = self
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        test.addCleanup(self.server.server_close)
        test.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.write("etc/neon-ultra.conf", f"[api]\nUrl={self.url}\n{settings}")
        on = modes.split()
        self.write("etc/mmdvmhost", "[General]\nCallsign=N0CALL\nId=1234567\nDuplex=0\nDisplay=Nextion\n" + "".join(
            f"[{name}{net}]\nEnable={int(mode in on)}\n" for mode, name in panel.SECTIONS.items()
            for net in ("", " Network")) + "[Nextion]\nPort=/dev/screen\n")
        self.write("var/log/pi-star/Links.log", "")
        self.write("usr/local/etc/YSFHosts.txt", "12345;AMERICALINK;A room;host.invalid;42000;000\n")
        for mode, (file, _, _) in panel.GATEWAYS.items():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("127.0.0.1", 0))
            test.addCleanup(sock.close)
            threading.Thread(target=self.gateway, args=(mode, sock), daemon=True).start()
            self.write(file, f"[Remote Commands]\nEnable=1\nPort={sock.getsockname()[1]}\n")

    def path(self, name):
        return os.path.join(self.root, name.lstrip("/"))

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def gateway(self, mode, sock):
        with contextlib.suppress(OSError):
            while True:
                words, who = sock.recvfrom(100)
                if words == b"host":
                    sock.sendto(f'{mode}:"{self.links[mode] or "NONE"}"'.encode(), who)

    def link(self, mode, body):
        name = " ".join(body[key] for key in ("to", "module") if body.get(key))
        if mode == "dstar":
            self.write("var/log/pi-star/Links.log", name and "2026-01-02 03:04:05: DPlus link - Type: Repeater "
                                                             f"Rptr: N0CALL B Refl: {name} Dir: Outgoing\n")
        else:
            self.links[mode] = {"YSF12345": "AMERICALINK"}.get(name, name)

    def settings(self, dry=False):
        return panel.Settings(root=self.root, dry=dry)

    def run(self, command):
        return panel.run(self.settings(), *panel.understand(command.split()))

    def posts(self):
        return [(path.split("/")[-2], body) for method, path, body, _ in self.asked if method == "POST"]

    def screen(self, test, name="dev/screen"):
        """A line with the screen at its other end: returns that end."""
        ours, theirs = os.openpty()
        for fd in (ours, theirs):
            test.addCleanup(os.close, fd)
        tty.setraw(theirs)
        os.symlink(os.ttyname(theirs), self.path(name))
        return ours

    def start(self, test, *words, **more):
        process = subprocess.Popen([sys.executable, HELPER, "--root", self.root, *words], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **more)
        test.addCleanup(process.stdout.close)
        test.addCleanup(process.wait)
        test.addCleanup(process.kill)
        return process


def read(fd, want=b"", wait=8.0):
    """What comes out of a line until `want` is in it, or for `wait` seconds."""
    seen, end = b"", time.monotonic() + wait
    while time.monotonic() < end and not (want and want in seen):
        if select.select([fd], [], [], 0.05)[0]:
            seen += os.read(fd, 4096)
    return seen


class Commands(unittest.TestCase):
    def test_what_is_understood(self):
        for words, want in (
                ("link dstar REF030 C", {"to": "REF030", "module": "C"}), ("link dstar XLX307 D", {"to": "XLX307", "module": "D"}),
                ("link ysf YSF12345", {"to": "YSF12345", "dgid": ""}), ("link ysf YSF12345 00", {"to": "YSF12345", "dgid": ""}),
                ("link ysf FCS00290 08", {"to": "FCS00290", "dgid": "08"}), ("link p25 00420", {"to": "420"}),
                ("link nxdn 65000", {"to": "65000"}), ("link m17 M17-M17 C", {"to": "M17-M17", "module": "C"}),
                ("link m17 URF307 A", {"to": "URF307", "module": "A"}),
                ("link dmr BM 0003100 2", {"type": "BM", "to": "3100", "slot": "2"}),
                ("unlink dmr DMR+ 0004000 1", {"type": "DMR+", "to": "4000", "slot": "1"})):
            verb, mode, target = panel.understand(words.split())
            self.assertEqual([verb, mode], words.split()[:2])
            self.assertEqual({name: target[name] for name in want}, want)
        for words in ("unlink all", "unlink dstar", "status m17", "status dmr"):
            self.assertEqual(panel.understand(words.split()), (*words.split(), None))

    def test_what_is_refused(self):
        for words in ("", "link", "link dstar", "reboot", "link pocsag 1", "link all", "status all", "unlink dstar REF030 C",
                      "link dstar REF030 c", "link dstar REF30 C", "link dstar REF030 C; reboot", "link dstar $(id) C",
                      "link dstar REF030 C extra", "link p25 0", "link p25 65536", "link nxdn 65520", "link p25 1 2",
                      "link dstar REF\u0660\u0660\u0661 C", "link dmr BM 0 1", "link dmr BM 91 3", "unlink dmr",
                      "--config /tmp/x link dstar REF030 C", "link ysf ../../x"):
            with self.assertRaises(panel.Problem, msg=words):
                panel.understand(words.split(" "))

    def test_words_of_the_screen_never_become_options(self):
        """The program itself, as it is called: an option after `tap` is refused like any other word."""
        spot = Hotspot(self)
        done = spot.start(self, "--stay", "-v", "tap", "--root", "/", "link", "dstar", "REF030", "C")
        self.assertIn(b"UNKNOWN COMMAND", done.stdout.read())
        self.assertEqual(spot.asked, [])

    def test_the_theme_and_the_helper_agree(self):
        """Pages, fields and their room; and whatever the wheels show is understood."""
        modes = {fb2_select.SELECT[key].mode: page for key, page in fb2_select.PAGE.items()}
        self.assertEqual(modes, panel.PAGES)
        self.assertEqual((panel.FIELD, panel.ROOM), (fb2_select.NOW, fb2_select.NOW_MAXL))
        self.assertEqual((panel.HOME_FIELD, panel.HOME_ROOM), ("MMDVM." + fb2_select.HOME_ANSWER, fb2_select.HOME_MAXL))
        self.assertEqual({key: panel.LINK_FIELDS[choice.mode] for key, choice in fb2_select.SELECT.items()},
                         {key: "MMDVM." + field for key, field in fb2_select.LINK_FIELD.items()})
        self.assertEqual(panel.LINKED, fb2_select.LINKED)
        self.assertEqual(panel.CALL, b"\x2a\xf1" + fb2_select.COMMAND.encode())
        self.assertLess(panel.BUDGET, fb2_select.PATIENCE * 0.2)
        for key, choice in fb2_select.SELECT.items():
            for command in (choice.link, choice.unlink, choice.status):
                verb, mode, _ = panel.understand(command.format(**fb2_select.start_texts(key)).split())
                self.assertEqual([verb, mode], command.split()[:2]) if key != "YSF" or verb != "link" else None


class Links(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, panel, "CONFIRM", panel.CONFIRM)
        panel.CONFIRM = 1

    def test_every_mode(self):
        """What the dashboard is asked, and the answer once the hotspot says it is linked.  Then unlink."""
        for command, body, answer in (
                ("dstar REF030 C", {"to": "REF030", "module": "C"}, "REF030 C"),
                ("ysf YSF12345 00", {"to": "YSF12345"}, "AMERICALINK"),
                ("ysf FCS00290 08", {"to": "FCS00290", "dgid": "08"}, "FCS00290"),
                ("p25 10200", {"to": "10200"}, "10200"), ("nxdn 65000", {"to": "65000"}, "65000"),
                ("m17 M17-M17 C", {"to": "M17-M17", "module": "C"}, "M17-M17 C")):
            with self.subTest(command):
                spot, mode = Hotspot(self), command.split()[0]
                self.assertEqual(spot.run("status " + mode), "NOT LINKED")
                self.assertEqual(spot.run("link " + command), answer)
                self.assertEqual(spot.run("status " + mode), answer)
                self.assertEqual(spot.run("unlink " + mode), "NOT LINKED")
                self.assertEqual(spot.posts(), [(mode, body), (mode, {"to": ""})])
                self.assertEqual({who for *_, who in spot.asked}, {None})

    def test_a_link_that_does_not_come_up(self):
        """The dashboard says yes, but nothing is linked: the screen must not say it is."""
        spot = Hotspot(self)
        spot.obeys = False
        self.assertEqual(spot.run("link dstar REF030 C"), "SENT REF030 C")
        spot.link("dstar", {"to": "REF001", "module": "C"})
        self.assertEqual(spot.run("link dstar REF030 C"), "SENT REF030 C")
        self.assertEqual(spot.run("unlink dstar"), "STILL REF001 C")

    def test_nobody_says_what_is_linked(self):
        spot = Hotspot(self)
        os.remove(spot.path("var/log/pi-star/Links.log"))
        spot.obeys = False
        self.assertEqual(spot.run("status dstar"), "NOT KNOWN")
        self.assertEqual(spot.run("link dstar REF030 C"), "SENT REF030 C")
        self.assertEqual(spot.run("unlink dstar"), "NOT LINKED")

    def test_talkgroups_from_the_log(self):
        """A gateway that answers with the address of a reflector; its log has the talkgroup."""
        spot = Hotspot(self)
        spot.links["p25"] = "203.0.113.7"
        spot.write("var/log/pi-star/P25Gateway-2026-01-01.log", "M: Linked to reflector 10999 by N0CALL\n")
        lines = ["M: Opening P25 network connection"]
        for line, link in (("M: Linked at startup to reflector 10100", "10100"),
                           ("M: Switched to reflector 10200 by remote command", "10200"),
                           ("M: Unlinked from reflector 10200 by N0CALL", "NOT LINKED"),
                           ("M: Statically linked to reflector 10300", "10300"),
                           ("M: No response from 10300, unlinking", "NOT LINKED")):
            lines.append(line)
            spot.write("var/log/pi-star/P25Gateway-2026-01-02.log", "\n".join(lines) + "\n")
            self.assertEqual(spot.run("status p25"), link)

    def test_a_mode_that_is_off(self):
        spot = Hotspot(self, modes="ysf")
        with self.assertRaises(panel.Problem) as caught:
            spot.run("link dstar REF030 C")
        self.assertEqual(caught.exception.say, "D-STAR IS OFF")
        self.assertEqual(spot.asked, [])

    def test_unlink_all(self):
        """Only what is on and linked.  Nothing linked: nothing is asked."""
        spot = Hotspot(self, modes="dstar ysf p25 dmr")
        self.assertEqual(spot.run("unlink all"), "NOT LINKED")
        self.assertEqual(spot.asked, [])
        spot.link("dstar", {"to": "REF030", "module": "C"})
        spot.link("ysf", {"to": "YSF12345"})
        spot.link("m17", {"to": "M17-M17", "module": "C"})      # a mode that is off
        self.assertEqual(spot.run("unlink all"), "UNLINKED")
        self.assertEqual(spot.posts(), [("dstar", {"to": ""}), ("ysf", {"to": ""})])
        self.assertEqual(spot.run("status ysf"), "NOT LINKED")

    def test_unlink_all_says_what_failed(self):
        spot = Hotspot(self)
        for mode, body in (("dstar", {"to": "REF030", "module": "C"}), ("p25", {"to": "10200"}), ("nxdn", {"to": "65000"})):
            spot.link(mode, body)
        spot.answers["/api/v1/manage/dstar/link"] = 200, '{"success": false, "message": "no"}', {}
        self.assertEqual(spot.run("unlink all"), "FAILED: D-STAR")
        self.assertEqual([mode for mode, _ in spot.posts()], ["dstar", "p25", "nxdn"])
        spot.link("p25", {"to": "10200"})
        spot.answers["/api/v1/manage/p25/link"] = 500, "", {}
        self.assertEqual(spot.run("unlink all"), "FAILED: 2 MODES")

    def test_other_body(self):
        """The settings can say what the dashboard gets."""
        spot = Hotspot(self, '[body]\nysf={"to": "{number}", "kind": "{type}", "keep": 7, "dgid": "{dgid}"}\n')
        spot.obeys = False
        spot.run("link ysf FCS00290 00")
        spot.run("unlink ysf")
        self.assertEqual(spot.posts(), [("ysf", {"to": "00290", "kind": "FCS", "keep": 7}), ("ysf", {"to": "", "keep": 7})])


class Trouble(unittest.TestCase):
    def test_what_the_dashboard_may_answer(self):
        spot = Hotspot(self)
        for (code, body, headers), say in (
                ((401, "", {}), "LOGIN REFUSED"), ((403, "no", {}), "LOGIN REFUSED"), ((404, "", {}), "NO SUCH API"),
                ((500, "<h1>oops</h1>", {}), "REQUEST REFUSED"), ((200, "<html>Log in</html>", {}), "NO SUCH API"),
                ((301, "", {"Location": "https://elsewhere.invalid/"}), "CHECK THE URL"),
                ((200, '{"success": false}', {}), "REQUEST REFUSED"), ((200, '{"error": "x"}', {}), "REQUEST REFUSED"),
                ((200, '{"status": "error"}', {}), "REQUEST REFUSED")):
            spot.answers["/api/v1/manage/dstar/link"] = code, body, headers
            with self.assertRaises(panel.Problem, msg=(code, body)) as caught:
                spot.run("link dstar REF030 C")
            self.assertEqual(caught.exception.say, say)
            self.assertLessEqual(len(say), panel.ROOM)
        self.assertEqual({method for method, *_ in spot.asked}, {"POST"})       # not followed as a GET

    def test_no_dashboard(self):
        spot = Hotspot(self)
        spot.write("etc/neon-ultra.conf", "[api]\nUrl=http://127.0.0.1:9\n")
        with self.assertRaises(panel.Problem) as caught:
            spot.run("link dstar REF030 C")
        self.assertEqual(caught.exception.say, "NO CONNECTION")

    def test_login_and_what_is_logged(self):
        """The login goes to the dashboard and nowhere else."""
        spot, said = Hotspot(self, "User=somebody\nPassword=se#cr;et=1\n"), io.StringIO()
        panel.verbose = True
        self.addCleanup(setattr, panel, "verbose", False)
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(said):
            spot.run("link dstar REF030 C")
            panel.check(spot.settings())
        self.assertEqual(spot.asked[0][3], panel.dashboard_headers(spot.settings())["Authorization"])
        self.assertEqual(panel.base64.b64decode(spot.asked[0][3].split()[1]), b"somebody:se#cr;et=1")
        self.assertIn("accepted", said.getvalue())
        for secret in ("se#cr", spot.asked[0][3].split()[1]):
            self.assertNotIn(secret, said.getvalue())
        spot.write("etc/neon-ultra.conf", "[api]\nUrl=http://a:secret@127.0.0.1\n")
        with self.assertRaises(panel.Problem) as caught:
            spot.run("link dstar REF030 C")
        self.assertNotIn("secret", str(caught.exception))

    def test_certificates(self):
        """The hotspot's own is not signed by anybody: accepted from this computer, not from elsewhere."""
        seen = {}

        class Opener:
            def open(self, asked, timeout):
                raise OSError("not in this test")

        def build(*handlers):
            seen["context"] = next(h for h in handlers if isinstance(h, panel.urllib.request.HTTPSHandler))._context
            return Opener()
        self.addCleanup(setattr, panel.urllib.request, "build_opener", panel.urllib.request.build_opener)
        panel.urllib.request.build_opener = build
        for url, checked in (("https://localhost/x", False), ("https://127.0.0.1/x", False), ("https://[::1]/x", False),
                             ("https://localhost.example/x", True), ("https://hotspot.example/x", True), ("https://192.0.2.1/x", True)):
            with self.assertRaises(panel.Problem):
                panel.request(url, "GET", None, {}, 1)
            self.assertEqual(seen["context"].verify_mode == panel.ssl.CERT_REQUIRED, checked, url)

    def test_check_changes_nothing(self):
        spot, said = Hotspot(self), io.StringIO()
        spot.link("ysf", {"to": "YSF12345"})
        with contextlib.redirect_stdout(said):
            panel.check(spot.settings())
        self.assertEqual([(method, path) for method, path, *_ in spot.asked], [("GET", "/api/v1/status"), ("GET", "/")])
        for words in (r"hotspot: +NOT KNOWN",r"YSF: +on, linked to AMERICALINK", r"P25: +on, not linked", "WHICH DOES NOT EXIST", r"login: +none",
                      r"DMR: +on, not on BrandMeister"):
            self.assertRegex(said.getvalue(), words)

    def test_dry_run_sends_nothing(self):
        spot = Hotspot(self)
        with contextlib.redirect_stderr(io.StringIO()):
            for words in ("link dstar REF030 C", "unlink all", "unlink ysf"):
                panel.run(spot.settings(dry=True), *panel.understand(words.split()))
        self.assertEqual(spot.asked, [])


class Dmr(unittest.TestCase):
    def spot(self, gateway="", host="", duplex=0):
        spot = Hotspot(self)
        spot.write("etc/neon-ultra.conf", f"[dmr]\nUrl={spot.url}/v2\n")
        with open(spot.path("etc/mmdvmhost"), encoding="utf-8") as fh:
            text = fh.read().replace("Duplex=0", f"Duplex={duplex}")
        spot.write("etc/mmdvmhost", text.replace("[DMR Network]\n", "[DMR Network]\n" + host))
        spot.write("etc/dmrgateway", gateway)
        spot.write("etc/bmapi.key", "[key]\napikey=a-key\n")
        return spot

    GATEWAY = ("[DMR Network 1]\nEnabled=1\nName=BM_1234\nAddress=master.invalid\nId=123456701\n"
               "[DMR Network 2]\nEnabled=1\nName=TGIF_Network\n")

    def test_brandmeister(self):
        for host, gateway, device in (("Address=127.0.0.1\n", self.GATEWAY, "123456701"),
                                      ("Address=1234.master.brandmeister.network\n", "", "1234567")):
            for duplex, slot in ((0, 0), (1, 2)):
                spot = self.spot(gateway, host, duplex)
                at = f"/v2/device/{device}/talkgroup"
                spot.answers[at] = 200, '[{"talkgroup": "3100", "slot": "0"}, {"talkgroup": "91", "slot": "0"}]', {}
                self.assertEqual(spot.run("status dmr"), "TG 91 3100")
                self.assertEqual(spot.run("link dmr BM 0003100 2"), "TG 3100 ON BM")
                self.assertEqual(spot.run("unlink dmr BM 0003100 2"), "TG 3100 REMOVED")
                self.assertEqual([ask[:3] for ask in spot.asked], [
                    ("GET", at, None), ("POST", at, {"slot": slot, "group": 3100}), ("DELETE", f"{at}/{slot}/3100", None)])
                self.assertEqual({ask[3] for ask in spot.asked}, {"Bearer a-key"})

    def test_many_talkgroups(self):
        spot = self.spot(self.GATEWAY, "Address=127.0.0.1\n")
        many = json.dumps([{"talkgroup": n} for n in (3100, 31081, 91, 310, 93)])
        spot.answers["/v2/device/123456701/talkgroup"] = 200, many, {}
        self.assertEqual(spot.run("status dmr"), "TG 91 93 310 3100 +")
        spot.answers["/v2/device/123456701/talkgroup"] = 200, "[]", {}
        self.assertEqual(spot.run("status dmr"), "NO STATIC TG")

    def test_other_networks_and_no_key(self):
        spot = self.spot("", "Address=dmrplus.invalid\n")
        self.assertEqual(spot.run("status dmr"), "KEY UP A TALKGROUP")
        self.assertEqual(spot.run("link dmr TGIF 0031665 2"), "KEY UP TG 31665")
        self.assertEqual(spot.run("unlink dmr DMR+ 0031665 2"), "KEY UP TG 4000")
        for text, say in (("Address=dmrplus.invalid\n", "HOTSPOT NOT ON BM"), ("Address=1.brandmeister.network\n", "NO BM API KEY")):
            spot = self.spot("", text)
            os.remove(spot.path("etc/bmapi.key"))
            with self.assertRaises(panel.Problem) as caught:
                spot.run("link dmr BM 0000091 1")
            self.assertEqual(caught.exception.say, say)
            self.assertEqual(spot.asked, [])


TILE = END + b'MMDVM.lnkDStar.txt="ON"' + END           # follows the answer to a tap that has linked D-STAR


class Screen(unittest.TestCase):
    def test_a_tap_comes_back_at_once_and_answers_on_the_screen(self):
        spot = Hotspot(self)
        screen, spot.delay = spot.screen(self), 1.5
        begin = time.monotonic()
        process = spot.start(self, "tap", "link", "dstar", "REF030", "C")
        self.assertEqual(process.wait(), 0)
        self.assertLess(time.monotonic() - begin, 1.2)          # the driver of the screen waits for it
        self.assertEqual(read(screen, TILE), END + b'SelDStar.now.txt="REF030 C"' + END + TILE)
        self.assertEqual(spot.posts(), [("dstar", {"to": "REF030", "module": "C"})])

    def test_every_tap_gets_an_answer(self):
        """The right words in the right field, whatever happens.  After LINK and UNLINK the tiles of the home page follow."""
        spot = Hotspot(self, modes="dstar ysf dmr")
        screen = spot.screen(self)
        spot.answers["/api/v1/manage/ysf/link"] = 401, "", {}
        for words, field, text in (
                ("status dstar", "SelDStar.now", "NOT LINKED"), ("link dstar REF030 C", "SelDStar.now", "REF030 C"),
                ("unlink all", "MMDVM.ans", "UNLINKED"), ("unlink all", "MMDVM.ans", "NOT LINKED"),
                ("link ysf YSF12345 00", "SelYSF.now", "LOGIN REFUSED"), ("link p25 10200", "SelP25.now", "P25 IS OFF"),
                ("link nxdn 00000", "SelNXDN.now", "NO SUCH TALKGROUP"), ("link dmr TGIF 0000091 1", "SelDMR.now", "KEY UP TG 91")):
            self.assertEqual(spot.start(self, "--stay", "tap", *words.split()).wait(), 0)
            verb, mode = words.split()[:2]
            modes = () if verb == "status" else panel.REFLECTORS if mode == "all" else (mode,)
            want = [(field, text)] + [(panel.LINK_FIELDS[name], "ON" if text == "REF030 C" else "") for name in modes]
            self.assertEqual(read(screen, wait=0.3), b"".join(END + f'{name}.txt="{said}"'.encode() + END for name, said in want),
                             words)

    def test_the_driver_of_the_screen_comes_first(self):
        spot = Hotspot(self)
        self.assertEqual(panel.screen_port(spot.settings()), "/dev/screen")
        spot.write("dev/ttyNextionDriver", "")
        self.assertEqual(panel.screen_port(spot.settings()), "/dev/ttyNextionDriver")
        spot.write("etc/neon-ultra.conf", "[screen]\nPort=/dev/other\n")
        self.assertEqual(panel.screen_port(spot.settings()), "/dev/other")
        spot = Hotspot(self)
        spot.write("etc/mmdvmhost", "[General]\nDisplay=Nextion\n[Nextion]\nPort=modem\n")
        with self.assertRaises(panel.Problem):
            panel.screen_port(spot.settings())

    def test_the_radio_board_never_gets_what_is_for_the_screen(self):
        """Pi-Star ships [Nextion] with the port of the radio board, whatever the display is."""
        spot = Hotspot(self)
        os.symlink("ttyAMA0", spot.path("dev/serial0"))
        shipped = "[Nextion]\nPort=/dev/ttyAMA0\n[TFT Serial]\nPort=/dev/ttyAMA0\n"
        driver = "[Nextion]\nPort=/dev/ttyNextionDriver\n[NextionDriver]\nPort=/dev/ttyAMA0\n"
        for display, modem, screen, want in (
                ("OLED", "Port=/dev/ttyAMA0", shipped, None), ("OLED", "Port=/dev/ttyACM0", shipped, None),
                ("TFT Serial", "Port=/dev/ttyACM0", shipped, None), ("", "Port=/dev/ttyACM0", shipped, None),
                ("Nextion", "Port=/dev/ttyAMA0", shipped, None), ("Nextion", "UARTPort=/dev/ttyAMA0", shipped, None),
                ("Nextion", "Port=/dev/serial0", shipped, None), ("Nextion", "Port=/dev/ttyAMA0", driver, None),
                ("Nextion", "Port=/dev/ttyACM0", shipped, "/dev/ttyAMA0"), ("nextion", "", shipped, "/dev/ttyAMA0"),
                ("Nextion", "Port=/dev/ttyACM0", driver, "/dev/ttyAMA0")):
            with self.subTest((display, modem, screen)):
                spot.write("etc/mmdvmhost", f"[General]\nDisplay={display}\n[Modem]\n{modem}\n{screen}")
                if want:
                    self.assertEqual(panel.screen_port(spot.settings()), want)
                    continue
                with self.assertRaises(panel.Problem) as caught:
                    panel.screen_port(spot.settings())
                self.assertEqual(caught.exception.say, "NO SCREEN")
        spot.write("etc/displaydriver", "[General]\nDisplay=Nextion\n[Nextion]\nPort=/dev/ttyAMA0\n")
        spot.write("etc/mmdvmhost", "[Modem]\nUARTPort=/dev/ttyAMA0\n")         # the board is in the other file
        with self.assertRaises(panel.Problem):
            panel.screen_port(spot.settings())
        spot.write("etc/neon-ultra.conf", "[screen]\nPort=/dev/ttyAMA0\n")       # who says so himself is believed
        self.assertEqual(panel.screen_port(spot.settings()), "/dev/ttyAMA0")

    def test_a_text_cannot_leave_its_field(self):
        spot = Hotspot(self)
        screen = spot.screen(self)
        panel.show(spot.settings(), "MMDVM.ans", 'a"b\\c\xff\u20ac\nd' + "x" * 30, 16)
        self.assertEqual(read(screen, b'"' + END), END + b'MMDVM.ans.txt="abcdxxxxxxxxxxxx"' + END)

    def test_a_name_keeps_its_letters(self):
        """In UTF-8, cut between two letters; what the fonts of fb2 do not have becomes plain or is left out."""
        for name, text in (("Andrzej Wólka", "Andrzej Wólka"), ("łÓż Ľďťș", "łÓż Ľďťș"), ("Jo\u0301zef", "Józef"),
                           ("  Ann \u2013\tB. ", "Ann B."), ("Vi\u1ec7t", "Viet"), ("\u0416\u0443\u043a", ""), (None, ""), ({}, "")):
            self.assertEqual(panel.person(name), text)
        spot = Hotspot(self)
        screen = spot.screen(self)
        panel.show(spot.settings(), "n1", 'ż"' * 30, 22, letters=panel.LETTERS)
        self.assertEqual(read(screen, ("ż" + '"').encode() + END), END + f'n1.txt="{"ż" * 22}"'.encode() + END)

    def test_an_old_question_keeps_quiet(self):
        """LOOKING, and before the answer comes LINK: the first answer would look like that to the second."""
        spot = Hotspot(self)
        screen = spot.screen(self)
        turn = panel.Turn(spot.settings())
        with turn:                                              # something else is at work
            asking = spot.start(self, "--stay", "tap", "status", "dstar")
            time.sleep(0.8)
            linking = spot.start(self, "--stay", "tap", "link", "dstar", "REF030", "C")
            time.sleep(0.8)
            self.assertFalse(turn.newest())
        self.assertEqual((asking.wait(), linking.wait()), (0, 0))
        self.assertEqual(read(screen, wait=0.5), END + b'SelDStar.now.txt="REF030 C"' + END + TILE)


class Proxy(unittest.TestCase):
    TAP = b"\x2a\xf1sudo neon-ultra tap link dstar REF030 C" + END

    def test_sieve(self):
        """Our commands are taken out, in however many pieces they come.  All the rest arrives as it was."""
        other = b"\x2a\xf1sudo reboot" + END + b"\x65\x00\x01\x01" + END + b"\x2a\x2a\xf1" + END
        stream = other + self.TAP + b"\x1a" + END + self.TAP + other + b"\x2a\xf1sudo neon-ultra tap " + b"x" * 200 + other
        for size in (1, 2, 3, 7, 40, len(stream)):
            sieve, through, commands = panel.Sieve(), b"", []
            for at in range(0, len(stream), size):
                more, found = sieve.feed(stream[at:at + size])
                through, commands = through + more, commands + found
            self.assertEqual(commands, ["link dstar REF030 C"] * 2, size)
            self.assertEqual(through + sieve.give_up(), stream.replace(self.TAP, b""), size)

    def test_systemd_waits_for_the_port(self):
        """The service is ready when the port is there, not before: the driver of the screen starts after it."""
        spot = Hotspot(self, "[proxy]\nScreen=/dev/real\n")
        spot.screen(self, "dev/real")
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as systemd:
            systemd.bind(spot.path("run/notify"))
            systemd.settimeout(8)
            spot.start(self, "proxy", env={**os.environ, "NOTIFY_SOCKET": spot.path("run/notify")})
            self.assertEqual(systemd.recv(100), b"READY=1")
            self.assertTrue(os.path.exists(spot.path("dev/ttyNeonUltra")))

    def test_between_the_screen_and_its_driver(self):
        """The driver uses the port of the proxy.  Both sides get what the other sends, but the tap is ours, and its answer
        comes to the screen by the same way."""
        spot = Hotspot(self, "[proxy]\nScreen=/dev/real\n")
        spot.write("etc/mmdvmhost", "[General]\nDisplay=Nextion\n[Nextion]\nPort=/dev/ttyNeonUltra\n")
        screen = spot.screen(self, "dev/real")
        process, port = spot.start(self, "proxy"), spot.path("dev/ttyNeonUltra")
        for _ in range(100):
            if os.path.exists(port):
                break
            time.sleep(0.05)
        driver = os.open(port, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(driver)
        os.write(driver, b'page MMDVM' + END)
        self.assertEqual(read(screen, END), b'page MMDVM' + END)
        every = bytes(range(256))
        os.write(driver, every)
        self.assertEqual(read(screen, every), every)
        os.write(screen, b"\x65\x00\x02\x01" + END + self.TAP + b"\x2a")
        self.assertEqual(read(screen, TILE), END + b'SelDStar.now.txt="REF030 C"' + END + TILE)
        self.assertEqual(read(driver, wait=1), b"\x65\x00\x02\x01" + END + b"\x2a")
        os.close(driver)                                        # the driver starts anew
        driver = os.open(port, os.O_RDWR | os.O_NOCTTY)
        os.write(screen, b"again")
        self.assertEqual(read(driver, b"again"), b"again")
        os.close(driver)
        process.terminate()
        self.assertEqual(process.wait(), 0)
        self.assertFalse(os.path.lexists(port))


class Taps(unittest.TestCase):
    """neon-ultra-taps, which gets the commands of the screen from the broker of a WPSD with MMDVM-Display."""

    def setUp(self):
        taps_loader = importlib.machinery.SourceFileLoader("neon_ultra_taps", os.path.join(HERE, "neon-ultra-taps"))
        self.taps = importlib.util.module_from_spec(importlib.util.spec_from_loader("neon_ultra_taps", taps_loader))
        taps_loader.exec_module(self.taps)

    def test_every_command_of_the_theme_gets_through(self):
        """A page with a command that is not let through would wait for an answer that never comes."""
        pages, commands = os.path.join(HERE, "..", "source", "pages"), set()
        for name in os.listdir(pages):
            if name.endswith(".nx"):
                with open(os.path.join(pages, name), encoding="utf-8") as fh:
                    commands |= set(re.findall(r'print "(sudo neon-ultra tap [^"]*)"', fh.read()))
        self.assertEqual({command.split()[3] for command in commands}, {"link", "unlink", "status", "caller"})
        for command in commands:
            for front in (b"\xf1", b""):
                payload = front + command.encode() + (b"SP0DEMO" if command.endswith(" ") else b"")
                self.assertTrue(self.taps.TAP.fullmatch(payload), payload)
        for other in (b"sudo reboot", b"sudo neon-ultra tap", b"sudo neon-ultra check", b"sudo neon-ultra tap proxy 1",
                      b"sudo neon-ultra tap caller 1\nreboot", b"x sudo neon-ultra tap status m17"):
            self.assertIsNone(self.taps.TAP.fullmatch(other), other)

    def test_from_the_broker_to_the_helper(self):
        """A tap on a row is run; a command of another theme is not, nor an old tap the broker has kept."""
        folder = tempfile.mkdtemp(prefix="neon-ultra-")
        self.addCleanup(shutil.rmtree, folder)
        self.taps.HELPER, self.taps.DISPLAY, ran = (os.path.join(folder, name) for name in ("helper", "display.ini", "ran"))
        with open(self.taps.HELPER, "w", encoding="ascii") as fh:
            fh.write(f'#!/bin/sh\necho "$@" >> {ran}\n')
        os.chmod(self.taps.HELPER, 0o755)
        topic, asked = "display-driver/nextion-out", []
        with socket.create_server(("127.0.0.1", 0)) as server:
            with open(self.taps.DISPLAY, "w", encoding="ascii") as fh:
                fh.write(f"[MQTT]\nHost=127.0.0.1\nPort={server.getsockname()[1]}\nName=display-driver\n")

            def broker():
                sock, _ = server.accept()
                with sock:
                    asked.append(sock.recv(1000))
                    sock.sendall(b"\x20\x02\0\0")
                    asked.append(sock.recv(1000))
                    sock.sendall(b"\x90\x03\0\1\0")
                    for kind, payload in ((0x31, b"\xf1sudo neon-ultra tap unlink all"), (0x30, b"\xf1sudo reboot"),
                                          (0x30, b"\xf1sudo neon-ultra tap caller 2 SP0DEMO")):
                        sock.sendall(self.taps.packet(kind, self.taps.text(topic) + payload))
            threading.Thread(target=broker, daemon=True).start()
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(OSError, "hung up"):
                self.taps.listen()
        self.assertEqual([packet[0] for packet in asked], [0x10, 0x82])
        self.assertIn(topic.encode(), asked[1])
        with open(ran, encoding="ascii") as fh:
            self.assertEqual(fh.read(), "tap caller 2 SP0DEMO\n")


# What the dashboard has heard, not in order.  At NOW the newest one stopped two minutes ago.
HEARD = [
    {"Callsign": "JA0TEST", "Name": "Taro", "Mode": "M17", "Target": "M17-C", "Duration": "4.0", "Source": "Net",
     "Start": "2026-01-02T09:00:00Z"},
    {"Callsign": "DL0TEST", "Name": "Jörg", "Mode": "DMR Slot 2", "Target": "3100 USA Nationwide", "Duration": 10,
     "Start": "2026-01-02T11:57:50.123456789Z", "Source": "Net", "Gateway": "", "Slot": 2, "Country": "Germany",
     "State": "Baden-Württemberg"},
    {"Callsign": "N0CALL", "Name": "Owner", "Mode": "DMR Slot 2", "Target": "TG 9", "Duration": "1.0", "Source": "RF",
     "Start": "2026-01-02T11:59:00Z", "Country": "United States", "State": "Kansas"},
    {"Callsign": "VK0TEST", "Mode": "YSF", "Target": "US-KANSAS", "Start": "2025-12-30 12:00:00"}]
NOW = panel.calendar.timegm((2026, 1, 2, 12, 0, 0))


class LastHeard(unittest.TestCase):
    PATH = "/api/v1/mqtt/lastheard?limit=20"

    def setUp(self):
        self.addCleanup(setattr, panel, "PAUSE", panel.PAUSE)
        panel.PAUSE = 0

    def spot(self, answer=HEARD, settings=""):
        spot = Hotspot(self, settings)
        spot.answers[self.PATH] = 200, json.dumps(answer), {}
        return spot

    def text(self, *path):
        with open(os.path.join(HERE, *path), encoding="utf-8") as fh:
            return fh.read()

    def written(self, spot, screen):
        """What a round writes: the fields and their values, in this order."""
        panel.refresh(spot.settings(), 20, NOW)
        commands = [part.decode() for part in read(screen, wait=0.3).split(END) if part]
        return [tuple(command.split("=", 1)) for command in commands]

    def test_newest_first_without_the_owner(self):
        people = panel.last_callers(self.spot().settings(), HEARD, NOW)
        self.assertEqual([person["call"] for person in people], ["DL0TEST", "JA0TEST", "VK0TEST"])
        self.assertEqual(people[0], {
            "call": "DL0TEST", "name": "Jörg", "age": "2m", "mode": "DMR", "target": "TG 3100 USA NATIONWIDE",
            "route": "DMR TG 3100 USA NATIONWIDE", "country": "GERMANY", "state": "BADEN-WURTTEMBERG", "flag": 101})
        self.assertEqual((people[1]["route"], people[1]["age"], people[1]["flag"]), ("M17 M17-C", "2h", panel.NO_FLAG))
        self.assertEqual((people[2]["name"], people[2]["route"], people[2]["age"]), ("", "YSF US-KANSAS", "3d"))

    def test_the_mqtt_list_of_palisade(self):
        """Palisade's last heard list: the time is in timestamp and the person in caller; the newest comes first."""
        spot = self.spot()
        heard = [{"id": 1, "mode": "M17", "callsign": "DL0TEST", "timestamp": "2026-01-02T11:00:00.000Z", "duration": 1.0,
                  "caller": {"name": "Michael", "country": "United States"}},
                 {"id": 2, "mode": "M17", "callsign": "JA0TEST", "timestamp": "2026-01-02T11:58:00.000Z", "duration": 2.0,
                  "caller": {"name": "Somebody", "country": "United Kingdom"}}]
        people = panel.last_callers(spot.settings(), heard, NOW)
        self.assertEqual([person["call"] for person in people], ["JA0TEST", "DL0TEST"])
        self.assertEqual((people[0]["age"], people[0]["name"], people[0]["country"], people[0]["flag"]),
                         ("1m", "Somebody", "UNITED KINGDOM", panel.FLAGS["UNITED KINGDOM"]))

    def test_the_owner_in_every_form(self):
        spot = self.spot()
        heard = [{"Callsign": call} for call in ("n0call", "N0CALL-7", "N0CALL B", "N0CALL/ID51", "XN0CALL")]
        self.assertEqual([p["call"] for p in panel.last_callers(spot.settings(), heard, NOW)], ["XN0CALL"])
        spot.write("etc/mmdvmhost", "")                         # it does not say who the owner is
        self.assertEqual(len(panel.last_callers(spot.settings(), heard, NOW)), panel.ROWS)

    def test_whatever_is_missing(self):
        settings = self.spot().settings()
        for nothing in (None, [], [None, 7, "x", [], {}, {"Callsign": None}, {"Callsign": ""}, {"Name": "x"}]):
            self.assertEqual(panel.last_callers(settings, nothing, NOW), [])
        self.assertEqual(panel.last_callers(settings, [{"Callsign": "DL0TEST"}], NOW), [{**panel.NOBODY, "call": "DL0TEST"}])
        odd = {"Callsign": "DL0TEST", "Name": {}, "Mode": 5, "Target": 91, "Start": [], "Duration": {}, "Country": True}
        self.assertEqual(panel.last_callers(settings, [odd], NOW)[0]["route"], "5 91")
        for wrong in ({"rows": []}, "x"):
            with self.assertRaises(panel.Problem):
                panel.last_callers(settings, wrong, NOW)

    def test_age(self):
        for ago, text in ((0, "now"), (59, "now"), (60, "1m"), (3599, "59m"), (3600, "1h"), (86399, "23h"), (86400, "1d"),
                          (-30, "now"), (-3600, "")):
            self.assertEqual(panel.age(NOW - ago, 0, NOW), text, ago)
        self.assertEqual(panel.age(NOW - 130, "70.5 s", NOW), "now")            # since the end, not the beginning
        for start in ("2026-01-02T11:58:00Z", "2026-01-02 11:58:00", "2026-01-02T04:58:00.5-07:00", "2026-01-02 13:58:00 +0200",
                      NOW - 120, (NOW - 120) * 1000, str(NOW - 120)):
            self.assertEqual(panel.age(start, None, NOW), "2m", start)
        for start in (None, "", "yesterday", "2026-13-45T00:00:00Z", "0001-01-01T00:00:00Z", 0, float("nan"), float("inf")):
            self.assertEqual(panel.age(start, 5, NOW), "", start)

    def test_flags(self):
        for country, picture in (("USA", 246), ("United States", 246), ("The Netherlands", 231), ("Bosnia & Herzegovina", 51),
                                 ("Türkiye", 238), ("Korea, Republic of", 214), ("Cote d'Ivoire", 124)):
            self.assertEqual(panel.flag_of(country), picture, country)
        for country in ("", None, "Atlantis", "THE ", "Kosovo"):
            self.assertEqual(panel.flag_of(country), panel.NO_FLAG, country)
        self.assertEqual([name for name in panel.FLAGS if panel.country_name(name) != name], [])    # or nobody finds it: HONG\nKONG

    def test_the_flags_are_those_of_the_theme(self):
        """The numbers against the flag code of the pages, which has them with the prefixes."""
        theme = {(name.upper(), int(number)) for number, name in re.findall(
            r'p1\.pic=@pic\(picture-(\d+)\)\s+t200\.txt="([^"]+)"', self.text("..", "source", "pages", "DStar.nx"))}
        self.assertEqual(set(panel.FLAGS.values()) - {number for _, number in theme}, set())
        shared = {(name, number) for name, number in theme if name in panel.FLAGS}
        self.assertGreater(len(shared), 130)
        self.assertEqual({(name, number) for name, number in shared if panel.FLAGS[name] != number}, set())

    def test_the_numbers_of_the_pictures(self):
        """A command takes the place in the list of the project, not the name: they are the same, in every size."""
        for size in ("2.4", "2.8", "3.2", "3.5", "4.3", "5.0", "7.0"):
            pictures = re.findall(r'^ +"(picture-\d+)",$', self.text("..", "..", f"LCARS-Ultra-{size}", "source", "app.toml"), re.M)
            for number in (panel.NO_FLAG, *panel.FLAGS.values()):
                self.assertEqual(pictures[number], f"picture-{number:04d}", size)

    def test_rows_on_the_page_comms(self):
        """Four rows of six fields.  The last has no caller: emptied, so nobody of before stays there."""
        spot = self.spot()
        got = self.written(spot, spot.screen(self))
        self.assertEqual(len(got), 24)
        got = dict(got)
        self.assertEqual({name: got[name] for name in got if "1" in name}, {
            "c1.txt": '"DL0TEST"', "a1.txt": '"2m"', "m1.txt": '"DMR TG 3100 USA NATIONWIDE"', "k1.txt": '"GERMANY"',
            "s1.txt": '"BADEN-WURTTEMBERG"', "f1.pic": "101"})
        self.assertEqual((got["c3.txt"], got["k3.txt"], got["s3.txt"], got["f3.pic"]), ('"VK0TEST"', '""', '""', "19"))
        self.assertEqual({got[f"{key}4.txt"] for key in "camks"} | {got["f4.pic"]}, {'""', "19"})
        self.assertEqual([ask[:3] for ask in spot.asked], [("GET", self.PATH, None)])

    def test_nobody_heard(self):
        spot = self.spot([])
        self.assertEqual({value for _, value in self.written(spot, spot.screen(self))}, {'""', "19"})

    def test_other_fields(self):
        """Only what the settings name; without a row it is the newest caller."""
        spot = self.spot(settings="[lastheard]\ncall=MMDVM.lc1\nname=MMDVM.lc2\ncountry=MMDVM.lc3\n")
        screen = spot.screen(self)
        self.assertEqual(self.written(spot, screen), [
            ("MMDVM.lc1.txt", '"DL0TEST"'), ("MMDVM.lc2.txt", '"Jörg"'), ("MMDVM.lc3.txt", '"GERMANY"')])
        spot.write("etc/neon-ultra.conf", f'[api]\nUrl={spot.url}\n[lastheard]\ncall=c{{i}}.txt="x"\n')
        with self.assertRaises(panel.Problem) as caught:
            self.written(spot, screen)
        self.assertEqual(caught.exception.say, "CHECK THE CONF")

    def test_the_themes_have_the_fields(self):
        """Every name in the default and in the example for fb2, with the room it has there."""
        def room(theme, page, field):
            parts = self.text("..", "..", theme, "source", "pages", page + ".page.toml").split("[[component]]")
            part = next((part for part in parts if f'\nname = "{field}"\n' in part), None)
            self.assertIsNotNone(part, (theme, page, field))
            m = re.search(r"txt_maxl = (\d+)", part)
            return m and int(m[1])
        for size in ("2.4", "2.8", "3.2", "3.5", "4.3", "5.0", "7.0"):
            for what, field in panel.FIELDS.items():
                for i in range(1, panel.ROWS + 1):
                    self.assertEqual(room(f"LCARS-Ultra-{size}", "Comms", field.format(i=i)), panel.ROOMS.get(what), (size, field))
        example = dict(re.findall(r"^#   (\w+)=(.+)$", self.text("neon-ultra.conf"), re.M))
        self.assertEqual(set(example), {"call", "name", "country", "flag", "age", "mode", "target"})
        for what, names in example.items():
            for name in names.format(i=1).split(", "):
                page, _, field = name.rpartition(".")
                there = room("fb2-3.5", page or "Callers", field)
                self.assertEqual(there is None, what == "flag", name)       # a picture has no room for a text
        for page, field in (("MMDVM", "lc2"), ("Callers", "n1")):       # bytes: two for each letter of a name
            self.assertGreaterEqual(room("fb2-3.5", page, field), 2 * panel.ROOMS["name"])
        for what, names in example.items():                     # the guide has the same
            self.assertIn(f"\n   {what}={names}\n", self.text("INSTALL.md"))

    def test_the_letters_are_those_of_the_fonts(self):
        chars = {}
        exec(compile(re.search(r"(?ms)^ASCII = .*?^CHARSET = [^\n]*\n", self.text("..", "tools", "fb2_fonts.py"))[0], "CHARSET", "exec"),
             chars)
        both = {chr(code) for code in range(0x7F, 0x3000) if re.match(f"[{panel.LETTERS}]", chr(code))}
        self.assertEqual({chr(code) for code in chars["LETTERS"]}, both)

    def test_the_example_shows_the_defaults(self):
        part = self.text("neon-ultra.conf").split("[lastheard]")[1].split("[proxy]")[0]
        self.assertEqual(dict(re.findall(r"^#(\w+)=(.+)$", part, re.M)), panel.FIELDS)

    def test_the_program_once(self):
        spot = self.spot()
        screen = spot.screen(self)
        done = spot.start(self, "lastheard")
        self.assertEqual((done.stdout.read(), done.wait()), (b"last callers: DL0TEST, JA0TEST, VK0TEST\n", 0))
        self.assertIn(b'c1.txt="DL0TEST"' + END, read(screen, wait=0.3))
        spot.answers[self.PATH] = 500, "", {}
        done = spot.start(self, "lastheard", "--once", "--limit", "20")
        self.assertIn(b"REQUEST REFUSED", done.stdout.read())
        self.assertEqual(done.wait(), 1)

    def test_what_the_program_refuses(self):
        spot = self.spot()
        for words in ("--loop 0", "--loop x", "--once --loop 30", "--limit 0", "extra"):
            self.assertEqual(spot.start(self, "lastheard", *words.split()).wait(), 2, words)
        with self.assertRaises(panel.Problem):                  # and the screen cannot start it
            panel.understand(["lastheard", "--loop", "30"])
        self.assertEqual(spot.asked, [])

    def test_the_loop(self):
        """It comes back at once, says which process it is, and goes on, also after a round that failed."""
        spot = self.spot()
        spot.answers[self.PATH] = 500, "", {}
        screen, file = spot.screen(self), spot.path(panel.LASTHEARD_PID)
        self.assertEqual(spot.start(self, "lastheard", "--loop", "5").wait(), 0)
        end = time.monotonic() + 8
        while time.monotonic() < end and not (os.path.exists(file) and os.path.getsize(file) and spot.asked):
            time.sleep(0.05)
        with open(file, encoding="ascii") as fh:
            pid = int(fh.read())
        self.addCleanup(os.kill, pid, panel.signal.SIGKILL)
        self.assertEqual(len(spot.asked), 1)
        spot.answers[self.PATH] = 200, json.dumps(HEARD), {}
        self.assertIn(b"f4.pic=19" + END, read(screen, b"f4.pic=19" + END, wait=12))

    def test_the_units_and_the_guide_agree(self):
        service, guide = self.text("neon-ultra-lastheard.service"), self.text("INSTALL.md")
        path = re.search(r"^ExecStart=(\S+) lastheard --loop 10$", service, re.M)[1]
        self.assertIn(f"sudo install -m 755 /tmp/neon-ultra {path}\n", guide)
        self.assertIn(f"\nPIDFile={panel.LASTHEARD_PID}\n", service)
        self.assertIn("\nWantedBy=timers.target\n", self.text("neon-ultra-lastheard.timer"))
        self.assertIn("sudo systemctl enable --now neon-ultra-lastheard.timer\n", guide)


class Linked(unittest.TestCase):
    """The lights of the tiles on the home page."""

    def setUp(self):
        self.addCleanup(setattr, panel, "PAUSE", panel.PAUSE)
        panel.PAUSE = 0

    def tiles(self, screen, wait=0.3):
        """What has been written: mode -> text."""
        modes = {field: mode for mode, field in panel.LINK_FIELDS.items()}
        parts = [part.decode().split(".txt=") for part in read(screen, wait=wait).split(END) if part]
        return {modes[field]: text.strip('"') for field, text in parts}

    def lit(self, *modes):
        return {mode: "ON" if mode in modes else "" for mode in panel.PAGES}

    def test_only_what_is_linked(self):
        """Nothing, one mode, two.  One that is off or does not say has no light, nor DMR on a network that cannot tell.
        The dashboard is asked only for a mode whose gateway does not answer."""
        spot = Hotspot(self, modes="dstar ysf p25 nxdn dmr")
        screen = spot.screen(self)
        for link, on in ((("dstar", {"to": ""}), ()), (("dstar", {"to": "REF030", "module": "C"}), ("dstar",)),
                         (("ysf", {"to": "YSF12345"}), ("dstar", "ysf")),
                         (("m17", {"to": "M17-M17", "module": "C"}), ("dstar", "ysf")), (("dstar", {"to": ""}), ("ysf",))):
            spot.link(*link)
            seen = panel.show_linked(spot.settings(), panel.PAGES)
            self.assertEqual(self.tiles(screen), self.lit(*on), link)
            self.assertEqual(seen, {mode: mode in on for mode in panel.PAGES}, link)
        spot.link("dstar", {"to": "REF030", "module": "C"})
        os.remove(spot.path("var/log/pi-star/Links.log"))
        spot.write("etc/ysfgateway", "[Remote Commands]\nEnable=0\n")
        self.assertEqual(spot.asked, [])
        panel.show_linked(spot.settings(), panel.PAGES)
        self.assertEqual(self.tiles(screen), self.lit())
        self.assertEqual([ask[:2] for ask in spot.asked], [("GET", "/api/v1/manage/dstar"), ("GET", "/api/v1/manage/ysf")])

    def test_dstar_from_the_dashboard(self):
        """Palisade keeps no Links.log: the dashboard says what D-STAR is linked to.  Where there is one, it is not asked."""
        spot = Hotspot(self, modes="dstar")
        screen, at = spot.screen(self), "/api/v1/manage/dstar"
        linked = {"running": True, "targets": [{"state": "idle", "to": "REF001", "module": "A"},
                                               {"state": "linked", "to": "REF030", "module": "C"}]}
        spot.answers[at] = 200, json.dumps(linked), {}
        self.assertEqual((spot.run("status dstar"), spot.asked), ("NOT LINKED", []))
        os.remove(spot.path("var/log/pi-star/Links.log"))
        for answer, said, text in (((200, json.dumps(linked), {}), "REF030 C", "ON"),
                                   ((200, '{"running": true, "targets": []}', {}), "NOT LINKED", ""),
                                   ((200, '{"running": false, "targets": []}', {}), "NOT KNOWN", ""),
                                   ((404, "", {}), "NOT KNOWN", "")):
            spot.answers[at], spot.asked = answer, []
            self.assertEqual(spot.run("status dstar"), said, answer)
            self.assertEqual([ask[:2] for ask in spot.asked], [("GET", at)])
            panel.show_linked(spot.settings(), ["dstar"])
            self.assertEqual(self.tiles(screen), {"dstar": text}, answer)

    def test_dmr_is_a_static_talkgroup(self):
        spot = Dmr.spot(self, Dmr.GATEWAY, "Address=127.0.0.1\n")
        screen = spot.screen(self)
        for answer, text in (((200, '[{"talkgroup": "91"}]', {}), "ON"), ((200, "[]", {}), ""), ((500, "", {}), "")):
            spot.answers["/v2/device/123456701/talkgroup"] = answer
            panel.show_linked(spot.settings(), ["dmr"])
            self.assertEqual(self.tiles(screen), {"dmr": text}, answer)

    def test_the_program_once(self):
        spot = Hotspot(self)
        screen = spot.screen(self)
        spot.link("m17", {"to": "M17-M17", "module": "C"})
        done = spot.start(self, "linked")
        self.assertEqual((done.stdout.read(), done.wait()), (b"linked: M17\n", 0))
        self.assertEqual(self.tiles(screen), self.lit("m17"))
        for words in ("--loop 4", "--loop x", "--once --loop 30", "extra"):
            self.assertEqual(spot.start(self, "linked", *words.split()).wait(), 2, words)
        with self.assertRaises(panel.Problem):                  # and the screen cannot start it
            panel.understand(["linked"])

    def test_the_loop(self):
        """The first round has every mode, the second leaves DMR as it is."""
        spot = Hotspot(self)
        screen = spot.screen(self)
        spot.start(self, "--stay", "linked", "--loop", "5")
        self.assertEqual(self.tiles(screen, 3), self.lit())
        spot.link("p25", {"to": "10200"})
        second = self.lit("p25")
        del second["dmr"]
        self.assertEqual(self.tiles(screen, 4), second)

    def test_the_units_and_the_guide_agree(self):
        texts = []
        for name in ("neon-ultra-linked.service", "neon-ultra-linked.timer", "INSTALL.md"):
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                texts.append(fh.read())
        service, timer, guide = texts
        path = re.search(r"^ExecStart=(\S+) linked --loop 30$", service, re.M)[1]
        self.assertIn(f"sudo install -m 755 /tmp/neon-ultra {path}\n", guide)
        self.assertIn(f"\nPIDFile={panel.LINKED_PID}\n", service)
        self.assertIn("\nWantedBy=timers.target\n", timer)
        self.assertIn("sudo systemctl enable --now neon-ultra-linked.timer\n", guide)
        self.assertEqual([field for field in panel.LINK_FIELDS.values() if f"`{field}`" not in guide], [])


class Zone(unittest.TestCase):
    """The time zone for the clock."""

    def setUp(self):
        self.addCleanup(setattr, panel, "PAUSE", panel.PAUSE)
        panel.PAUSE = 0

    def ends(self, value):
        """The rest of the test has this TZ; None for none."""
        def put(tz):
            os.environ.pop("TZ", None)
            if tz is not None:
                os.environ["TZ"] = tz
            time.tzset()
        self.addCleanup(put, os.environ.get("TZ"))
        put(value)

    def written(self, screen):
        """Variable -> what the screen got, in this order."""
        parts = [part.decode() for part in read(screen, wait=0.3).split(END) if part]
        return {name.rpartition(".")[0]: value.strip('"') for name, _, value in (part.partition("=") for part in parts)}

    def test_the_variables_are_those_of_the_theme(self):
        sys.path.append(os.path.join(HERE, "..", "..", "fb1", "tools"))
        import fb2_clock
        self.assertEqual({field.partition(".")[2] for field in panel.CLOCK_FIELDS.values()}, set(fb2_clock.HELPER))
        self.assertEqual({field.partition(".")[0] for field in panel.CLOCK_FIELDS.values()}, {fb2_clock.HOME})
        self.assertEqual([panel.CLOCK_FIELDS[key].partition(".")[2] for key in ("off", "source", "order", "abbr")],
                         [fb2_clock.OFF, fb2_clock.SOURCE, fb2_clock.ORDER, fb2_clock.ABBR])
        self.assertEqual((panel.IS_LOCAL, panel.IS_UTC, panel.ABBR_ROOM), (fb2_clock.IS_LOCAL, fb2_clock.IS_UTC, fb2_clock.ABBR_MAXL))
        self.assertEqual(panel.ORDERS, {"mdy": fb2_clock.MDY, "dmy": fb2_clock.DMY, "ymd": fb2_clock.YMD})

    def test_zones(self):
        """Zones without summer time, with a half and a quarter of an hour, east and west.  The abbreviation comes last."""
        for tz, minutes, name in (("America/Phoenix", -420, "MST"), ("Pacific/Honolulu", -600, "HST"), ("UTC", 0, "UTC"),
                                  ("Asia/Kolkata", 330, "IST"), ("Asia/Kathmandu", 345, "+0545")):
            self.ends(tz)
            spot = Hotspot(self)
            screen = spot.screen(self)
            panel.show_timezone(spot.settings())
            got = self.written(screen)
            self.assertEqual((got["MMDVM.tz_off"], got["MMDVM.tz_abbr"]), (str(minutes), name), tz)
            self.assertEqual(list(got)[-1], "MMDVM.tz_abbr")

    def test_summer_time(self):
        """Rules made for today: summer time began five days ago, or begins in five.  It may go over New Year."""
        day = time.gmtime().tm_yday - 1
        for start, end, minutes, name in ((day - 5, day + 5, -360, "SUM"), (day + 5, day + 10, -420, "WIN")):
            self.ends(f"WIN7SUM,{start % 365},{end % 365}")
            now = panel.local_now()
            self.assertEqual((now.utcoffset().total_seconds() / 60, now.tzname()), (minutes, name))

    def test_another_zone_in_the_settings_of_the_hotspot(self):
        """A program that runs for weeks notices it: the C library is made to read the zone again."""
        root = Hotspot(self).root
        link = os.path.join(root, "zone")
        shutil.copy("/usr/share/zoneinfo/America/Phoenix", link)
        self.ends(":" + link)
        self.assertEqual(panel.local_now().tzname(), "MST")
        shutil.copy("/usr/share/zoneinfo/Asia/Kolkata", link)
        self.assertEqual(panel.local_now().tzname(), "IST")
        self.assertEqual(os.environ["TZ"], ":" + link)

    def test_what_the_driver_writes(self):
        """MMDVM-Display as it is shipped, and with other settings; MMDVMHost, if that is all there is."""
        spot = Hotspot(self)
        self.assertEqual(panel.clock_settings(spot.settings()), (False, "%x"))
        spot.write("etc/mmdvmhost", "[Nextion]\nPort=/dev/screen\nUTC=1\n")
        self.assertEqual(panel.clock_settings(spot.settings()), (True, "%x"))
        os.makedirs(os.path.dirname(spot.path(panel.DISPLAY)))
        shipped = "TimeFormat=%I:%M:%S %p\nDateFormat=%x\n"
        for text, want in ((f"[Nextion]\n{shipped}UTC=1\n", (True, "%x")), (f"[Nextion]\n{shipped}", (True, "%x")),
                           (f"[Nextion]\n{shipped}UTC=0\n", (False, "%x")), (f"[Display]\n{shipped}UTC=0\n", (False, "%x")),
                           ("[OLED]\nUTC=1\n[Nextion]\nUTC=0\nDateFormat=%d.%m.%Y\n", (False, "%d.%m.%Y"))):
            spot.write(panel.DISPLAY, text)
            self.assertEqual(panel.clock_settings(spot.settings()), want, text)

    def test_order_of_the_date(self):
        for form, order in (("%m/%d/%Y", 1), ("%D", 1), ("%d/%m/%y", 2), ("%d.%m.%Y", 2), ("%Y-%m-%d", 3), ("%F", 3),
                            ("%d %B %Y", 0), ("", 0)):
            self.assertEqual(panel.date_order(form), order, form)

    def test_the_date_goes_month_first_in_the_usa(self):
        """In the USA the month is first wherever the locale would put the day; [clock] Order says it outright."""
        spot = Hotspot(self)
        spot.write("etc/timezone", "America/Denver\n")
        settings = spot.settings()
        for form in ("%d/%m/%y", "%d.%m.%Y", "%x"):
            self.assertEqual(panel.date_order(form, settings), 1, form)
        spot.write("etc/timezone", "Europe/London\n")
        self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 2)
        self.assertEqual(panel.date_order("%m/%d/%Y", spot.settings()), 1)
        spot.write("etc/neon-ultra.conf", "[clock]\nOrder=dmy\n")
        self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 2)
        spot.write("etc/neon-ultra.conf", "[clock]\nOrder=ymd\n")
        self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 3)

    def palisade(self, zone="America/Denver", works=True):
        """A WPSD Palisade after a start: the system on UTC, and the zone of the dashboard in a file.  Its timedatectl notes what it
        was asked, and sets the system only if it `works`.  Returns the hotspot, and a list that gets what goes to the log."""
        spot, said = Hotspot(self), []
        for name in (panel.CLOCK_ENV, panel.ZONE_TOOL[0]):
            os.makedirs(os.path.dirname(spot.path(name)))
        spot.write("etc/wpsd-os-release", "")
        self.dashboard_says(spot, f"TZ={zone}\n")
        self.system_on(spot, "UTC")
        spot.write(panel.ZONE_TOOL[0], f'#!/bin/sh\necho "$*" >> "{spot.root}/asked"\n' + (
            f'ln -sf "/usr/share/zoneinfo/$3" "{spot.root}/etc/localtime"\n' if works else
            'echo "Failed to set time zone: Read-only file system"\nexit 1\n'))
        os.chmod(spot.path(panel.ZONE_TOOL[0]), 0o755)
        self.addCleanup(setattr, panel, "log", panel.log)
        self.addCleanup(setattr, panel, "not_set", "")
        panel.log = lambda text, *_: said.append(text)
        return spot, said

    def dashboard_says(self, spot, line):
        spot.write(panel.CLOCK_ENV, f"# Written by WPSD from the dashboard's time zone.  The system clock stays on UTC.\n{line}")

    def system_on(self, spot, zone):
        link = spot.path(panel.LOCALTIME)
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(f"/usr/share/zoneinfo/{zone}", link)

    def asked(self, spot):
        """What timedatectl was asked so far."""
        if not os.path.exists(spot.path("asked")):
            return []
        with open(spot.path("asked"), encoding="utf-8") as fh:
            return fh.read().splitlines()

    def test_the_time_zone_of_the_dashboard(self):
        """WPSD Palisade has it in a file of its own.  Nothing but the name of a zone this system has gets through."""
        spot, _ = self.palisade()
        for line, zone in (("TZ=America/Denver\n", "America/Denver"), ('TZ="Europe/Warsaw"\n', "Europe/Warsaw"),
                           ("export TZ='Asia/Kathmandu' \r\n", "Asia/Kathmandu"), ("TZ=Etc/GMT+5", "Etc/GMT+5"),
                           ("TZ=UTC\nTZ=America/Port-au-Prince\n", "America/Port-au-Prince"), ("", ""), ("TZ=\n", ""),
                           ("#TZ=America/Denver\n", ""), ("TZDIR=America/Denver\n", ""), ("America/Denver\n", "")):
            self.dashboard_says(spot, line)
            self.assertEqual(panel.dashboard_zone(spot.settings()), zone, line)
        for odd in ("../../../etc/localtime", "America/../UTC", "/usr/share/zoneinfo/UTC", "America", "America/", "America/Nowhere",
                    "zone.tab", "leapseconds", "-h", "--help", "America/Denver; reboot", "$(reboot)", "America/Denver MST", ":UTC"):
            self.dashboard_says(spot, f"TZ={odd}\n")
            self.assertEqual(panel.dashboard_zone(spot.settings()), "", odd)
            panel.set_zone(spot.settings())
        self.assertEqual(self.asked(spot), [])

    def test_the_system_goes_by_the_dashboard(self):
        """WPSD puts the system on UTC at every start, so it is set again after each, and never while it is right already."""
        spot, said = self.palisade()
        want = "--no-ask-password set-timezone America/Denver"
        for start in (1, 2):
            self.system_on(spot, "UTC")
            for _ in range(3):
                panel.set_zone(spot.settings())
            self.assertEqual(self.asked(spot), [want] * start)
            self.assertEqual(os.readlink(spot.path(panel.LOCALTIME)), "/usr/share/zoneinfo/America/Denver")
        self.assertEqual(said, ["time zone: set the system to America/Denver (WPSD's clock.env)"] * 2)
        os.remove(spot.path(panel.LOCALTIME))           # a copy in the place of the link is the same zone
        shutil.copy("/usr/share/zoneinfo/America/Denver", spot.path(panel.LOCALTIME))
        panel.set_zone(spot.settings())
        self.assertEqual(len(self.asked(spot)), 2)
        self.dashboard_says(spot, "TZ=Europe/Warsaw\n")         # somebody moves
        panel.set_zone(spot.settings())
        self.assertEqual(self.asked(spot)[2:], [want.replace("America/Denver", "Europe/Warsaw")])

    def test_only_a_palisade_is_set(self):
        """Without the file, or with nonsense in it, all is as before.  And on a Pi-Star /etc/timezone counts, whatever WPSD may
        have left on the card."""
        spot, said = self.palisade()
        spot.write("etc/timezone", "Europe/London\n")
        self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 1)      # Denver, by the dashboard
        for release in ("wpsd-os-release", "pistar-release"):
            for file in ("wpsd-os-release", "pistar-release"):
                if os.path.exists(spot.path("etc/" + file)):
                    os.remove(spot.path("etc/" + file))
            spot.write("etc/" + release, "")
            if release == "wpsd-os-release":
                self.dashboard_says(spot, "TZ=Mars/Olympus\n")
                self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 2)
                os.rename(spot.path(panel.CLOCK_ENV), spot.path("clock.env"))
            else:
                os.rename(spot.path("clock.env"), spot.path(panel.CLOCK_ENV))
                self.dashboard_says(spot, "TZ=America/Denver\n")
            for name, order in (("Europe/London", 2), ("America/Denver", 1)):
                spot.write("etc/timezone", name + "\n")
                self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), order, (release, name))
                panel.set_zone(spot.settings())
        self.assertEqual((self.asked(spot), said), ([], []))
        self.assertEqual(os.readlink(spot.path(panel.LOCALTIME)), "/usr/share/zoneinfo/UTC")

    def test_an_old_zone_on_a_palisade(self):
        """/etc/timezone is not the truth there: somebody in Warsaw gets the day first, whatever it says."""
        spot, _ = self.palisade("Europe/Warsaw")
        spot.write("etc/timezone", "America/Denver\n")
        self.assertEqual(panel.date_order("%d/%m/%y", spot.settings()), 2)

    def test_a_system_that_cannot_be_set(self):
        """The screen gets what there is, and the log says why, but only once."""
        for works, why in ((False, "Failed to set time zone: Read-only file system"), (None, "No such file or directory")):
            spot, said = self.palisade(works=works)
            if works is None:
                os.remove(spot.path(panel.ZONE_TOOL[0]))
            self.ends("UTC")
            screen = spot.screen(self)
            for _ in range(3):
                self.assertIn("time zone: UTC, +0 minutes", panel.show_timezone(spot.settings()))
            self.assertEqual(self.written(screen)["MMDVM.tz_abbr"], "UTC")
            said = [line for line in said if "cannot" in line]
            self.assertEqual(len(said), 1, said)
            self.assertIn("time zone: cannot set the system to America/Denver (WPSD's clock.env): ", said[0])
            self.assertIn(why, said[0])

    def test_who_sets_the_system(self):
        """`timezone`, and `host --boot` from the very start, when the screen may have no port yet.  Not `check`, which says what is
        to be done, and not a dry run."""
        spot, _ = self.palisade()
        check = spot.start(self, "check").stdout.read().decode()
        self.assertRegex(check, r"(?m)^time zone: .*; NOT YET America/Denver as on the dashboard, `neon-ultra timezone` sets it$")
        dry = spot.start(self, "--dry-run", "timezone").stdout.read().decode()
        self.assertIn("time zone: set the system to America/Denver (WPSD's clock.env) (dry run, not done)\n", dry)
        self.assertEqual(self.asked(spot), [])
        boot = spot.start(self, "host", "--boot", "0")
        self.assertEqual(boot.wait(), 0, boot.stdout.read())
        self.assertEqual(len(self.asked(spot)), 1)
        self.system_on(spot, "UTC")
        spot.screen(self)
        once = spot.start(self, "timezone")
        self.assertEqual(once.wait(), 0, once.stdout.read())
        self.assertEqual(len(self.asked(spot)), 2)
        self.assertNotIn("NOT YET", spot.start(self, "check").stdout.read().decode())

    def test_the_program(self):
        """Once, and again and again: another offset is on the screen with the next round."""
        spot = Hotspot(self)
        screen = spot.screen(self)
        self.ends("America/Phoenix")
        done = spot.start(self, "timezone")
        self.assertEqual((done.stdout.read(), done.wait()),
                         (b"time zone: MST, -420 minutes; the driver of the screen writes local time\n", 0))
        self.assertEqual(self.written(screen)["MMDVM.tz_src"], "1")
        for words in ("--loop 4", "--once --loop 30", "extra"):
            self.assertEqual(spot.start(self, "timezone", *words.split()).wait(), 2, words)
        zone = spot.path("zone")
        shutil.copy("/usr/share/zoneinfo/America/Phoenix", zone)
        self.ends(":" + zone)
        spot.start(self, "--stay", "timezone", "--loop", "5")
        time.sleep(1)
        self.assertEqual(self.written(screen)["MMDVM.tz_abbr"], "MST")
        shutil.copy("/usr/share/zoneinfo/Asia/Kolkata", zone)
        time.sleep(5)
        self.assertEqual(self.written(screen)["MMDVM.tz_abbr"], "IST")

    def test_the_units_and_the_guide_agree(self):
        texts = []
        for name in ("neon-ultra-timezone.service", "neon-ultra-timezone.timer", "INSTALL.md"):
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                texts.append(fh.read())
        service, timer, guide = texts
        self.assertRegex(service, r"(?m)^ExecStart=\S+ timezone --loop 30$")       # twice a minute
        self.assertIn(f"\nPIDFile={panel.TIMEZONE_PID}\n", service)
        self.assertIn("\nWantedBy=timers.target\n", timer)
        self.assertIn("sudo systemctl enable --now neon-ultra-timezone.timer\n", guide)
        self.assertEqual([field for field in panel.CLOCK_FIELDS.values() if f"`{field}`" not in guide], [])
        for name in (panel.DISPLAY, panel.CLOCK_ENV, panel.TIMEZONE):
            self.assertIn(f"`{name}`", guide)
        for line in ("set the system to America/Denver (WPSD's clock.env)", "cannot set the system to America/Denver (WPSD's clock.env): "):
            self.assertIn(f"`time zone: {line}", guide)


with open(os.path.join(HERE, "neon-ultra-maps.json"), encoding="ascii") as maps_file:
    MAPS = json.load(maps_file)
NAMES = {letters: name for kind in ("states", "alone") for name, (*_, letters) in MAPS[kind].items()}      # of the maps but the globe
TOWNS = {town: panel.Place(lat, lon, town, country, state, True) for town, lat, lon, country, state in (
    ("Denver", 39.74, -104.99, "US", "CO"), ("Grand Junction", 39.07, -108.55, "US", "CO"), ("Raleigh", 35.78, -78.64, "US", "NC"),
    ("Miami", 25.76, -80.19, "US", "FL"), ("Honolulu", 21.31, -157.86, "US", "HI"), ("Anchorage", 61.22, -149.90, "US", "AK"),
    ("Toronto", 43.65, -79.38, "CA", "ON"), ("Ottawa", 45.42, -75.70, "CA", "ON"), ("Vancouver", 49.28, -123.12, "CA", "BC"),
    ("Halifax", 44.65, -63.58, "CA", "NS"), ("Resolute", 74.70, -94.97, "CA", "NU"), ("San Juan", 18.47, -66.11, "PR", ""),
    ("Ponce", 18.01, -66.61, "PR", ""), ("Warszawa", 52.23, 21.01, "PL", ""), ("Kraków", 50.06, 19.94, "PL", ""),
    ("Tokyo", 35.68, 139.69, "JP", ""), ("Sydney", -33.87, 151.21, "AU", ""), ("Perth", -31.95, 115.86, "AU", ""),
    ("Ushuaia", -54.80, -68.30, "AR", ""), ("Cape Town", -33.92, 18.42, "ZA", ""), ("London", 51.51, -0.13, "GB", ""))}


def hamdb(lat="", lon="", town="", state="", country="", status="OK"):
    """An answer of HamDB, as it was in December 2026."""
    return 200, json.dumps({"hamdb": {"version": "1", "callsign": {
        "lat": lat, "lon": lon, "addr2": town, "state": state, "country": country}, "messages": {"status": status}}}), {}


def callook(lat, lon, line):
    """And one of callook.info."""
    return 200, json.dumps({"status": "VALID", "address": {"line1": "", "line2": line},
                            "location": {"latitude": lat, "longitude": lon, "gridsquare": ""}}), {}


class Globe(unittest.TestCase):
    """Where a caller is: the places, the maps, day and night, and what a tap on a row of Last Callers brings to the screen."""
    HEARD = "/api/v1/mqtt/lastheard?limit="
    INFO = "Latitude=39.7392\nLongitude=-104.9903\nLocation=Denver, CO\nDescription=United States\n"

    def setUp(self):
        self.addCleanup(setattr, panel, "PAUSE", panel.PAUSE)
        panel.PAUSE = 0
        random.seed(self.id())

    def spot(self, info=INFO, globe="", heard=()):
        """A hotspot that knows where it is, and has the maps.  Its dashboard is both registries as well."""
        spot = Hotspot(self)
        spot.write("etc/neon-ultra.conf", f"[api]\nUrl={spot.url}\n[globe]\nhamdb={spot.url}/hamdb/{{call}}\n"
                                          f"callook={spot.url}/callook/{{call}}\n{globe}")
        spot.write("etc/mmdvmhost", f"[General]\nCallsign=N0CALL\nDisplay=Nextion\n[Info]\n{info}[Nextion]\nPort=/dev/screen\n")
        os.makedirs(spot.path("usr/local/share"))
        shutil.copy(os.path.join(HERE, "neon-ultra-maps.json"), spot.path(panel.MAPS))
        for limit in (20, 50):
            spot.answers[f"{self.HEARD}{limit}"] = 200, json.dumps(list(heard)), {}
        return spot

    def asked(self, spot):
        """Which registry has been asked for whom, since the last time."""
        paths, spot.asked = [path for _, path, *_ in spot.asked], []
        return [path[1:] for path in paths if path.startswith(("/hamdb/", "/callook/"))]

    def place(self, spot, call):
        return panel.caller_place(spot.settings(), MAPS, call)

    def refused(self, say, work, *args):
        with self.assertRaises(panel.Problem) as caught:
            work(*args)
        self.assertEqual(caught.exception.say, say)

    def pairs(self, count):
        """Any two places: in the same state or country, or anywhere."""
        names = [name for name, rings in MAPS["outline"].items() if rings and name not in ("AQ", "TF", "HM", "GS", "IO")]

        def somewhere(name):
            """In the box round one of the parts of a country or state, if that is on land there."""
            while True:
                ring = random.choice(MAPS["outline"][name][:3])
                lon, lat = (random.uniform(min(part), max(part)) / 100 for part in (ring[::2], ring[1::2]))
                if not panel.degrees_from(MAPS["outline"][name], lat, lon) or max(ring[::2]) - min(ring[::2]) < 50:
                    country, _, state = name.partition("-")
                    return panel.Place(lat, lon, "W" * random.randint(1, 24), country, state, random.random() < 0.7)
        for n in range(count):
            one = random.choice(names)
            yield somewhere(one), somewhere(one if n % 2 else random.choice(names))

    # ---- the places ----
    def test_where_the_hotspot_is(self):
        """From its own settings; the name of the town, with what people write behind it."""
        for info, want in (
                (self.INFO, (39.74, -104.99, "Denver", "US", "CO")),
                ('Latitude="39.74"\nLongitude="-104.99"\nLocation="Denver, Colorado DM79mr"\n', (39.74, -104.99, "Denver", "US", "CO")),
                ("Latitude=52,2297\nLongitude=21,0122\nLocation=WARSZAWA\nDescription=Poland\n", (52.23, 21.01, "Warszawa", "PL", "")),
                ("Latitude=0.0\nLongitude=0.0\nLocation=Newington, CT FN31pr\n", (41.73, -72.71, "Newington", "US", "CT")),
                ("Location=JO91\n", (51.5, 19, "JO91", "PL", "")), ("Latitude=50.06\nLongitude=19.94\n", (50.06, 19.94, "Hotspot", "PL", "")),
                ("Latitude=43.65\nLongitude=-79.38\nLocation=Toronto, ON\n", (43.65, -79.38, "Toronto", "CA", "ON")),
                # at a border: whoever lives there knows on which side
                ("Latitude=39.10\nLongitude=-94.59\nLocation=Kansas City, MO\n", (39.10, -94.59, "Kansas City", "US", "MO")),
                ("Latitude=39.10\nLongitude=-94.59\nLocation=Kansas City, KS\n", (39.10, -94.59, "Kansas City", "US", "KS")),
                ("Latitude=39.74\nLongitude=-104.99\nLocation=Denver, FL\n", (39.74, -104.99, "Denver", "US", "CO"))):    # but this is wrong
            place = panel.own_place(self.spot(info).settings(), MAPS)
            self.assertEqual((round(place.lat, 2), round(place.lon, 2), *place[2:]), (*want, True), info)

    def test_a_hotspot_that_does_not_know_where_it_is(self):
        for info in ("", "Latitude=0\nLongitude=0\nLocation=\n", "Latitude=95\nLongitude=10\nLocation=Nowhere\n", "Latitude=x\nLongitude=\n"):
            self.refused("SET YOUR LOCATION", panel.own_place, self.spot(info).settings(), MAPS)

    def test_the_settings_of_a_new_wpsd_come_first(self):
        spot = self.spot()
        os.makedirs(os.path.dirname(spot.path(panel.WPSD_HOST)))
        spot.write(panel.WPSD_HOST, "[General]\nCallsign=N0CALL\n")                # which does not say it
        self.assertEqual(panel.own_place(spot.settings(), MAPS).town, "Denver")
        spot.write(panel.WPSD_HOST, "[Info]\nLatitude=35.78\nLongitude=-78.64\nLocation=Raleigh, NC\n")
        self.assertEqual(panel.own_place(spot.settings(), MAPS).state, "NC")

    def test_where_a_caller_is(self):
        """As HamDB says, whatever is round the callsign.  The town comes from the dashboard, if that names one."""
        spot = self.spot(heard=[{"callsign": "SP0TEST", "caller": {"city": "Wólka Mała", "country": "Poland"}}])
        spot.answers["/hamdb/SP0DEMO"] = spot.answers["/hamdb/SP0TEST"] = hamdb("52.2297", "21.0122", "WARSZAWA", "", "Poland")
        for call, town, sure in (("SP0DEMO", "Warszawa", True), ("SP0DEMO/P", "Warszawa", True), ("SP0DEMO B", "Warszawa", True),
                                 ("DL/SP0DEMO", "Warszawa", False), ("SP0TEST", "Wólka Mała", True)):
            self.assertEqual(self.place(spot, call), (52.2297, 21.0122, town, "PL", "", sure), call)
        self.assertEqual(self.asked(spot), ["hamdb/SP0DEMO", "hamdb/SP0TEST"])

    def test_the_second_registry(self):
        """callook.info, which has the USA only, if HamDB does not know a callsign, has no position, or does not answer."""
        for first in (hamdb(status="NOT_FOUND"), hamdb("0", "0", "Denver", "CO", "United States"), hamdb("", ""), (500, "", {}),
                      (200, "<html>", {}), (200, "[]", {}), (200, '{"hamdb": null}', {})):
            spot = self.spot()
            spot.answers["/hamdb/K0DEMO"] = first
            spot.answers["/callook/K0DEMO"] = callook("39.7392", "-104.9903", "DENVER, CO 80202")
            self.assertEqual(self.place(spot, "K0DEMO"), (39.7392, -104.9903, "Denver", "US", "CO", True), first)
            self.assertEqual(self.asked(spot), ["hamdb/K0DEMO", "callook/K0DEMO"])
        spot.answers["/hamdb/SP0DEMO"] = hamdb(status="NOT_FOUND")
        self.refused("PLACE NOT KNOWN", self.place, spot, "SP0DEMO")
        self.assertEqual(self.asked(spot), ["hamdb/SP0DEMO"])

    def test_nobody_knows_exactly(self):
        """Then it is the middle of the state or the country that the dashboard names, and is marked as such."""
        heard = [{"callsign": "DL0TEST", "city": "Ulm", "country": "Germany"}, {"callsign": "K0DEMO", "state": "Colorado", "country": "United States"},
                 {"callsign": "JA0TEST", "country_code": "jp"}, {"callsign": "VE0DEMO", "state": "ON", "country": "Canada"},
                 {"callsign": "KP0DEMO", "state": "PR", "country": "United States"}, {"callsign": "SP0DEMO", "country": "Atlantis"}]
        for wrong in (hamdb(status="NOT_FOUND"), (500, "", {})):
            spot = self.spot(heard=heard)
            for entry in heard:
                spot.answers["/hamdb/" + entry["callsign"]] = spot.answers["/callook/" + entry["callsign"]] = wrong
            for call, name, town in (("DL0TEST", "DE", "Ulm"), ("K0DEMO", "US-CO", ""), ("JA0TEST", "JP", ""), ("VE0DEMO", "CA-ON", ""),
                                     ("KP0DEMO", "PR", "")):
                country, _, state = name.partition("-")
                self.assertEqual(self.place(spot, call), (*MAPS["middle"][name], town, country, state, False), call)
            self.refused("PLACE NOT KNOWN", self.place, spot, "SP0DEMO")
        self.assertEqual(panel.place_name(MAPS, self.place(spot, "DL0TEST")), "~Ulm")
        self.assertEqual(panel.place_name(MAPS, self.place(spot, "K0DEMO")), "~Colorado")
        self.assertEqual(panel.place_name(MAPS, self.place(spot, "JA0TEST")), "~Japan")

    def test_small_countries_and_those_overseas(self):
        """The maps have no outline of them, but that of the large one around them, or that they belong to."""
        spot = self.spot()
        for lat, lon, name, country in (("43.73", "7.42", "Monaco", "MC"), ("22.19", "113.54", "Macau", "MO"), ("41.90", "12.45", "Vatican", "VA"),
                                        ("-20.88", "55.45", "Reunion", "RE"), ("3.9", "-54.1", "French Guiana", "GF"), ("14.61", "-61.07", "Martinique", "MQ"),
                                        ("4.18", "73.51", "Maldives", "MV"), ("48.85", "2.35", "Reunion", "FR"), ("43.73", "7.42", "", "FR")):
            os.path.exists(spot.path(panel.PLACES)) and os.remove(spot.path(panel.PLACES))
            spot.answers["/hamdb/SP0DEMO"] = hamdb(lat, lon, "", "", name)
            self.assertEqual(self.place(spot, "SP0DEMO")[3:], (country, "", True), name)
        self.assertEqual({name for name, rings in MAPS["outline"].items() if not rings} - set(MAPS["middle"]), set())
        self.assertTrue(all(MAPS["outline"][name] for name in MAPS["outline"] if "-" in name))

    def test_a_callsign_is_asked_about_once_a_day(self):
        """Also one that nobody knows.  But if a registry did not answer, the next tap asks again."""
        spot, real = self.spot(heard=[{"callsign": "SP0TEST", "country": "Poland"}]), time.time
        self.addCleanup(setattr, panel.time, "time", real)
        spot.answers["/hamdb/SP0DEMO"], spot.answers["/hamdb/SP0TEST"] = hamdb("52.23", "21.01"), hamdb(status="NOT_FOUND")
        for hours, want in ((0, ["hamdb/SP0DEMO", "hamdb/SP0TEST"]), (23, []), (25, ["hamdb/SP0DEMO", "hamdb/SP0TEST"]), (26, [])):
            panel.time.time = lambda: real() + hours * 3600
            self.assertEqual([self.place(spot, call).sure for call in ("SP0DEMO", "SP0TEST")], [True, False])
            self.assertEqual(self.asked(spot), want, hours)
        panel.time.time = real
        spot.write(panel.PLACES, '{"SP0DEMO": "nonsense"}')
        self.assertTrue(self.place(spot, "SP0DEMO").sure)
        os.remove(spot.path(panel.PLACES))
        self.asked(spot)
        spot.answers["/hamdb/SP0TEST"] = 500, "", {}
        for _ in range(2):
            self.assertFalse(self.place(spot, "SP0TEST").sure)
            self.assertEqual(self.asked(spot), ["hamdb/SP0TEST"])

    def test_registries_that_are_off(self):
        spot = self.spot(heard=[{"callsign": "K0DEMO", "country": "United States"}])
        spot.write("etc/neon-ultra.conf", f"[api]\nUrl={spot.url}\n[globe]\nhamdb=off\ncallook=OFF\n")
        self.assertEqual(self.place(spot, "K0DEMO"), (*MAPS["middle"]["US"], "", "US", "", False))
        self.assertEqual(self.asked(spot), [])

    def test_what_a_registry_gets_to_know(self):
        """The callsign that was tapped: nothing about the owner of the hotspot, nor which program asks."""
        asked = []

        def request(url, method, body, headers, *_):
            asked.append((method, url, body, headers))
            return json.loads(hamdb(status="NOT_FOUND")[1])
        self.addCleanup(setattr, panel, "request", panel.request)
        panel.request = request
        spot = self.spot()
        spot.write("etc/neon-ultra.conf", "")
        self.assertIsNone(panel.looked_up(spot.settings(), "K0DEMO"))
        self.assertEqual(asked, [("GET", "https://api.hamdb.org/K0DEMO/json/hotspot", None, {"User-Agent": "hotspot"}),
                                 ("GET", "https://callook.info/K0DEMO/json", None, {"User-Agent": "hotspot"})])

    # ---- the maps ----
    def test_which_map(self):
        """The globe for two countries, the country with its states for two states, the state alone for one.  Only the USA and Canada have
        states: everywhere else it is the country."""
        for one, other, want in (
                ("Denver", "Tokyo", ""), ("Denver", "Warszawa", ""), ("Denver", "Toronto", ""), ("Denver", "San Juan", ""),
                ("Denver", "Raleigh", "US"), ("Denver", "Honolulu", "US+"), ("Anchorage", "Miami", "US+"), ("Vancouver", "Halifax", "CA"),
                ("Miami", "Denver", "US"), ("Denver", "Grand Junction", "US-CO"), ("Toronto", "Ottawa", "CA-ON"), ("Toronto", "Resolute", "CA"),
                ("San Juan", "Ponce", "PR"), ("Warszawa", "Kraków", "PL"), ("Sydney", "Perth", "AU")):
            for mine, theirs in ((one, other), (other, one)):
                alone, number, *_, letters = panel.choose_map(MAPS, TOWNS[mine], TOWNS[theirs])
                self.assertEqual(NAMES.get(letters, ""), want, (mine, theirs))
                self.assertEqual(alone, want in MAPS["alone"], want)
                if not want:
                    self.assertEqual(MAPS["sides"][number][2], letters)
        deeper = [TOWNS[town]._replace(state="MZ") for town in ("Warszawa", "Kraków")]
        self.assertEqual(NAMES[panel.choose_map(MAPS, *deeper)[-1]], "PL")
        self.assertEqual({name[:2] for name in MAPS["alone"] if "-" in name}, {"US", "CA"})

    def test_every_state_and_country_has_a_map(self):
        """Somebody in the middle of it is on it, and so is somebody in the middle of it on the one of the whole country."""
        for name, middle in MAPS["middle"].items():
            country, _, state = name.partition("-")
            place = panel.Place(*middle, "", country, state, True)
            letters = panel.choose_map(MAPS, place, place)[-1]
            self.assertIn(NAMES.get(letters, ""), {name} if name in MAPS["alone"] else {country, country + "+", ""}, name)
            if state:
                other = next(key for key in MAPS["names"][country].values() if key != state)
                letters = panel.choose_map(MAPS, place, panel.Place(*MAPS["middle"][f"{country}-{other}"], "", country, other, True))[-1]
                self.assertIn(NAMES.get(letters), (country, country + "+"), name)
        self.assertEqual({name for name in MAPS["middle"] if name not in MAPS["alone"]} & set(MAPS["outline"]),
                         {"US", "CA", "AQ", "TF", "HM", "GS", "IO", "VA"})

    def test_both_ends_are_on_the_map(self):
        """And every number has room in its digits, every text in its field."""
        for one, other in self.pairs(400):
            fields, _ = panel.between(Plain(), MAPS, "SP0DEMO", one, other, NOW + random.randrange(366 * 86400))
            numbers = values(fields["numbers"])
            self.assertEqual(len(fields["numbers"]), sum(panel.MAP_NUMBERS.values()), (one, other))
            self.assertEqual(numbers["build"], MAPS["number"])
            self.assertTrue(all(11 <= numbers[x] <= 469 and 11 <= numbers[y] <= 309 for x, y in (("ax", "ay"), ("bx", "by"))), (one, other))
            self.assertLessEqual(max(len(fields["mine"]), len(fields["theirs"])), panel.TOWN_ROOM)
            self.assertLessEqual(len(fields["far"]), panel.FAR_ROOM)
            self.assertLessEqual(len(fields["sun"]), 1600)
            self.assertEqual(len(fields["letters"]), 24)

    def test_places_for_the_banner_and_the_labels(self):
        """All are on the screen, and none hides another one, nor the banner an end of the arc.  The distance is on the middle of the arc,
        or beside it if there is not enough of it."""
        on, beside = 0, 0
        for one, other in self.pairs(400):
            fields, _ = panel.between(Plain(), MAPS, "SP0DEMO", one, other, NOW)
            n = values(fields["numbers"])
            high = panel.CHIP_HIGH + panel.CLOCK_HIGH * (n["off"] > 0)
            banner = panel.BANNER[0], n["ban"], *panel.BANNER[1:]
            boxes = [banner, (n["tax"], n["tay"], n["taw"], high), (n["tbx"], n["tby"], n["tbw"], high), (n["tdx"], n["tdy"], n["tdw"], panel.FAR_HIGH)]
            for box in boxes:
                self.assertTrue(box[0] >= 0 and box[1] >= 0 and box[0] + box[2] <= 480 and box[1] + box[3] <= 320, (one, other, box))
            hidden = [panel.shared(a, b) for a, b in itertools.combinations(boxes, 2)]
            self.assertEqual(hidden, [0] * 6, (one, other))
            rings = [(n[x] - 7, n[y] - 7, 14, 14) for x, y in (("ax", "ay"), ("bx", "by"))]
            self.assertEqual([panel.shared(banner, ring) for ring in rings], [0, 0], (one, other))
            arc = panel.along_arc([(n["ax"], n["ay"]), (n["bx"], n["by"])], (n["cx"] - panel.CURVE, n["cy"] - panel.CURVE))
            if sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(arc, arc[1:])) >= 120:
                there = panel.hides(boxes[3], arc[10:23])
                on, beside = on + bool(there), beside + (not there)
        self.assertGreater(on, 150)
        self.assertLessEqual(beside, 1)

    def test_the_banner_makes_room(self):
        """It is above Australia and below the north of Canada.  Who is in Australia has the south in the middle, and America above.  From
        Denver to Perth the arc goes from the top of the globe to its bottom: then it is in the middle."""
        for one, other, top in (("Denver", "Sydney", 4), ("Denver", "Perth", 129), ("Sydney", "Denver", 254), ("Denver", "Ushuaia", 254),
                                ("Miami", "Resolute", 254), ("Vancouver", "Resolute", 254), ("Denver", "Warszawa", 254)):
            fields, _ = panel.between(Plain(), MAPS, "SP0DEMO", TOWNS[one], TOWNS[other], NOW)
            self.assertEqual(values(fields["numbers"])["ban"], top, (one, other))

    def test_somebody_next_door(self):
        """Also the same place, the other side of the Earth, the poles and both sides of the date line."""
        denver = TOWNS["Denver"]
        for other, far in ((denver, "0.0 MI"), (denver._replace(lat=39.75), "0.7 MI"), (denver._replace(lat=39.9), "11 MI"),
                           (denver._replace(sure=False), "~0.0 MI"), (panel.Place(-39.74, 75.01, "", "", "", True), "12,437 MI"),
                           (panel.Place(90, 0, "", "", "", True), "3,473 MI"), (panel.Place(-90, 0, "", "AQ", "", True), "8,964 MI")):
            self.assertEqual(panel.between(Plain(), MAPS, "K0DEMO", denver, other, NOW)[0]["far"], far)
        fiji, samoa = (panel.Place(-17, lon, "", country, "", True) for lon, country in ((179.5, "FJ"), (-171.8, "WS")))
        n = values(panel.between(Plain(), MAPS, "K0DEMO", fiji, samoa, NOW)[0]["numbers"])
        self.assertLess(abs(n["ax"] - n["bx"]), 60)

    # ---- day and night ----
    def test_where_the_sun_is(self):
        """Against the almanac: declination, and the longitude where it is noon, which is as far from that of the clock as the equation of
        time says."""
        for when, lat, minutes in (((2026, 3, 20, 14, 46), 0, -7.4), ((2026, 6, 21, 8, 25), 23.44, -1.8), ((2026, 9, 23, 0, 6), 0, 7.4),
                                   ((2026, 12, 21, 20, 50), -23.44, 1.9), ((2026, 11, 3, 12, 0), -15.1, 16.4), ((2027, 2, 11, 0, 0), -14.3, -14.2)):
            sun = panel.sun_over(panel.calendar.timegm((*when, 0)))
            noon = (12 - when[3] - when[4] / 60) * 15 - minutes / 4
            self.assertAlmostEqual(sun[0], lat, delta=0.15, msg=when)
            self.assertAlmostEqual((sun[1] - noon + 180) % 360 - 180, 0, delta=0.1, msg=when)

    def test_day_and_night_on_the_maps(self):
        """What the screen is told, against the height of the sun over places on all kinds of maps, at any time of the year."""
        cases = [(TOWNS[a], TOWNS[b]) for a, b in (("Denver", "Tokyo"), ("Sydney", "Cape Town"), ("Resolute", "Ushuaia"), ("Denver", "Raleigh"),
                                                   ("Anchorage", "Miami"), ("Vancouver", "Halifax"), ("Toronto", "Ottawa"), ("Warszawa", "Kraków"),
                                                   ("Sydney", "Perth"), ("Denver", "Grand Junction"))]
        seen = {"day": 0, "night": 0, "between": 0}
        for n in range(160):
            one, other = cases[n % len(cases)]
            now = NOW + random.randrange(366 * 86400)
            alone, _, chart, *_ = panel.choose_map(MAPS, one, other)
            kind, text = panel.daylight(chart, alone, now)
            self.assertEqual((kind in (panel.DAY, panel.NIGHT, panel.BOTH), kind == panel.GLOBE), (alone, bool(chart.reach)))
            self.assertEqual({panel.DAY: panel.ALL_DAY, panel.NIGHT: panel.ALL_NIGHT}.get(kind, text), text)
            (lat0, lon0), wide = panel.sun_over(now), min(8, 45 / chart.scale())
            for _ in range(60):
                lat, lon = math.degrees(math.asin(random.uniform(-1, 1))), random.uniform(-180, 180)
                if not chart.reach:
                    lat, lon = (at + random.uniform(-1, 1) * 15 * 20 / chart.scale() for at in (chart.lat, chart.lon))
                x, y, far = chart.spot(chart.turned(lat, lon))
                if not (4 < x < 476 and 4 < y < 316 and far < 80) or abs(lat) > 90:       # nearer to the rim a row has many heights
                    continue
                height = (math.sin(math.radians(lat)) * math.sin(math.radians(lat0))
                          + math.cos(math.radians(lat)) * math.cos(math.radians(lat0)) * math.cos(math.radians(lon - lon0)))
                dark, clear = (math.sin(math.radians(-4 + side * wide)) for side in (-1, 1))
                part = min(1, max(0, (height - dark) / (clear - dark)))
                want, got = part * part * (3 - 2 * part), shade(text, x, y)
                self.assertAlmostEqual(got, want, delta=0.3, msg=(one.town, other.town, now, lat, lon, x, y))
                seen["day" if want == 1 else "night" if not want else "between"] += 1
        self.assertGreater(min(seen.values()), 150, seen)

    # ---- distance and time ----
    def test_miles_or_kilometres(self):
        denver, warsaw = TOWNS["Denver"], TOWNS["Warszawa"]
        for one, other in (*self.pairs(100), ((51.5074, -0.1278), (40.7128, -74.006))):
            (lat, lon), (lat2, lon2) = (map(math.radians, place[:2]) for place in (one, other))         # by another formula
            part = math.sin(lat) * math.sin(lat2) + math.cos(lat) * math.cos(lat2) * math.cos(lon2 - lon)
            self.assertAlmostEqual(panel.angle_between(one, other), math.acos(max(-1, min(1, part))), delta=1e-6)
        self.assertAlmostEqual(panel.angle_between(one, other) * panel.EARTH, 5570, delta=1)            # London to New York
        for units, mine, theirs, want in (("", denver, warsaw, "5,306 MI"), ("", warsaw, denver, "8,539 KM"), ("km", denver, warsaw, "8,539 KM"),
                                          ("MI", warsaw, denver, "5,306 MI"), ("", TOWNS["London"], warsaw, "900 MI"),
                                          ("", denver, warsaw._replace(sure=False), "~5,300 MI"),
                                          ("km", denver, TOWNS["Grand Junction"]._replace(sure=False), "~310 KM")):
            settings = self.spot(globe=f"units={units}\n").settings()
            self.assertEqual(panel.distance_text(settings, mine, theirs), want)
        self.refused("CHECK THE CONF", panel.distance_text, self.spot(globe="units=miles\n").settings(), denver, warsaw)

    def test_time_zones(self):
        """Also in the states that have two; and for somebody who is only known to be in a country, if all of it has the same time."""
        winter, summer = (panel.calendar.timegm((2026, month, 15, 12, 0, 0)) for month in (1, 7))
        for place, zone in (*((TOWNS[town], zone) for town, zone in (
                ("Denver", "America/Denver"), ("Raleigh", "America/New_York"), ("Honolulu", "Pacific/Honolulu"), ("Anchorage", "America/Anchorage"),
                ("Toronto", "America/Toronto"), ("Vancouver", "America/Vancouver"), ("Halifax", "America/Halifax"), ("San Juan", "America/Puerto_Rico"),
                ("Warszawa", "Europe/Warsaw"), ("Tokyo", "Asia/Tokyo"), ("Sydney", "Australia/Sydney"), ("Perth", "Australia/Perth"))),
                *((panel.Place(lat, lon, "", country, state, True), zone) for lat, lon, country, state, zone in (
                    (31.76, -106.49, "US", "TX", "America/Denver"), (29.76, -95.37, "US", "TX", "America/Chicago"),          # El Paso, Houston
                    (30.42, -87.22, "US", "FL", "America/Chicago"), (36.16, -86.78, "US", "TN", "America/Chicago"),          # Pensacola, Nashville
                    (35.96, -83.92, "US", "TN", "America/New_York"), (41.59, -87.35, "US", "IN", "America/Chicago"),         # Knoxville, Gary
                    (39.77, -86.16, "US", "IN", "America/New_York"), (47.68, -116.78, "US", "ID", "America/Los_Angeles"),    # Indianapolis, Coeur d'Alene
                    (33.45, -112.07, "US", "AZ", "America/Phoenix"), (48.38, -89.25, "CA", "ON", "America/Toronto"),         # Phoenix, Thunder Bay
                    (49.77, -94.49, "CA", "ON", "America/Winnipeg"), (47.56, -52.71, "CA", "NL", "America/St_Johns"),        # Kenora, St. John's
                    (53.30, -60.33, "CA", "NL", "America/Goose_Bay"), (52.52, 13.40, "DE", "", "Europe/Berlin"),
                    (16.24, -61.53, "FR", "", "America/Guadeloupe"), (-20.88, 55.45, "FR", "", "Indian/Reunion"),          # overseas
                    (42.55, 8.76, "FR", "", "Europe/Paris"), (71.0, 180.0 - 178.5, "", "", ""), (67.5, 64.0, "RU", "", "Asia/Yekaterinburg"),
                    (0, 0, "", "", ""), (0, 0, "XX", "", ""), (39, -100, "US", "", "")))):
            self.assertEqual(panel.zone_of(place, winter), zone, place)
            self.assertTrue(not zone or os.path.exists(f"{panel.ZONES}/{zone}"), zone)
        for name, when, zone in (("PL", winter, "Europe/Warsaw"), ("DE", winter, "Europe/Berlin"), ("US-CO", winter, "America/Denver"),
                                 ("US-AZ", winter, "America/Phoenix"), ("US-AZ", summer, ""), ("US-TX", winter, ""), ("US", winter, ""),
                                 ("CA", summer, ""), ("AU", winter, ""), ("RU", summer, "")):
            country, _, state = name.partition("-")
            self.assertEqual(panel.zone_of(panel.Place(*MAPS["middle"][name], "", country, state, False), when), zone, (name, when))

    def test_clocks_only_if_they_differ(self):
        """And how far the caller's is ahead; half hours and the other day too."""
        os_tz = os.environ.get("TZ")

        def put(zone):
            os.environ.pop("TZ", None)
            if zone:
                os.environ["TZ"] = zone
            time.tzset()
        self.addCleanup(put, os_tz)
        delhi, chatham = panel.Place(28.61, 77.21, "Delhi", "IN", "", True), panel.Place(-43.95, -176.56, "Waitangi", "NZ", "", True)
        for mine, zone, theirs, ahead in (("Denver", "America/Denver", TOWNS["Grand Junction"], None), ("Miami", "America/New_York", TOWNS["Raleigh"], None),
                                          ("Warszawa", "Europe/Warsaw", delhi, 270), ("Denver", "America/Phoenix", chatham, 20 * 60 + 45),
                                          ("Tokyo", "Asia/Tokyo", TOWNS["Honolulu"], -19 * 60),
                                          ("Denver", "America/Phoenix", panel.Place(39, -100, "", "US", "", False), None)):
            put(zone)
            now = panel.calendar.timegm((2026, 1, 15, 12, 0, 0))
            real = panel.local_now
            panel.local_now = lambda: panel.datetime.datetime.fromtimestamp(now).astimezone()
            self.addCleanup(setattr, panel, "local_now", real)
            off = values(panel.between(Plain(), MAPS, "K0DEMO", TOWNS[mine], theirs, now)[0]["numbers"])["off"]
            panel.local_now = real
            self.assertEqual(off, 0 if ahead is None else ahead + panel.LATER, (mine, theirs))
            self.assertEqual(os.environ["TZ"], zone)

    # ---- on the screen ----
    def commands(self, screen, wait=0.3):
        return [part.decode() for part in read(screen, wait=wait).split(END) if part]

    def test_a_tap_on_a_row(self):
        """The texts in pieces the screen has room for, the number of the row last."""
        spot = self.spot()
        screen = spot.screen(self)
        spot.answers["/hamdb/SP0DEMO"] = hamdb("50.0614", "19.9366", "Kraków", "", "Poland")
        self.assertEqual(spot.start(self, "--stay", "tap", "caller", "2", "SP0DEMO").wait(), 0)
        commands = self.commands(screen)
        self.assertEqual(commands[-1], "Map.mapgo.val=2")
        self.assertLess(max(map(len, commands)), panel.PIECE + 30)
        texts = {}
        for command in commands[:-1]:
            name, more, text = re.fullmatch(r'Map\.(\w+)\.txt(\+?)="([^"]*)"', command).groups()
            self.assertEqual(name in texts, bool(more), command)
            texts[name] = texts.get(name, "") + text
        self.assertEqual(set(texts), set(panel.MAP_FIELDS.values()) - {"mapgo", "mapsay"})
        self.assertEqual((texts["mapta"], texts["maptb"], texts["mapfar"]), ("Denver", "Kraków", "5,391 MI"))
        n = values(texts["mapnum"])
        self.assertEqual((n["build"], n["kind"], n["sure"]), (MAPS["number"], panel.GLOBE, 1))
        self.assertIn(texts["mapabc"], [letters for *_, letters in MAPS["sides"]])
        self.assertTrue(texts["mapsun"] in (panel.ALL_DAY, panel.ALL_NIGHT) or texts["mapsun"].count("/") == 128)

    def test_why_there_is_no_map(self):
        """It says so, in a text that has room, and with a number that is not that of a map."""
        for info, remove, call, say in ((self.INFO, panel.MAPS, "SP0DEMO", "NO MAPS"), ("", None, "SP0DEMO", "SET YOUR LOCATION"),
                                        (self.INFO, None, "SP0DEMO", "PLACE NOT KNOWN"), (self.INFO, None, "", "NO CALLER"),
                                        (self.INFO, None, "sp0demo; reboot", "UNKNOWN COMMAND")):
            spot = self.spot(info)
            screen = spot.screen(self)
            spot.answers["/hamdb/SP0DEMO"] = hamdb(status="NOT_FOUND")
            if remove:
                os.remove(spot.path(remove))
            spot.start(self, "--stay", "tap", "caller", "3", *call.split()).wait()
            self.assertEqual(self.commands(screen), [f'Map.mapsay.txt="{say}"', f"Map.mapgo.val={3 + panel.REFUSED}"])
            self.assertLessEqual(len(say), panel.SAY_ROOM)
        for words in ("caller", "caller 5 SP0DEMO", "caller 0", "caller x SP0DEMO"):        # no row of the screen: no answer either
            spot.start(self, "--stay", "tap", *words.split()).wait()
            self.assertEqual(self.commands(screen), [], words)

    def test_whoever_is_in_the_row(self):
        """Without a callsign, as somebody at the keyboard may ask; the program says it in words."""
        spot = self.spot(heard=[
            {"callsign": "N0CALL", "start": "2026-01-02T12:00:00Z"}, {"callsign": "K0DEMO", "start": "2026-01-02T11:00:00Z"},
            {"callsign": "SP0DEMO", "start": "2026-01-02T10:00:00Z", "city": "Kraków", "country": "Poland"}])
        spot.answers["/hamdb/SP0DEMO"] = hamdb("50.0614", "19.9366", "", "", "Poland")
        done = spot.start(self, "caller", "2")
        self.assertEqual((done.stdout.read().decode(), done.wait()), (
            "SP0DEMO: 5,391 MI from Denver; Kraków, PL, at 50.06, 19.94; time zone Europe/Warsaw\n", 0))
        self.assertIn("NO CALLER", spot.start(self, "caller", "3").stdout.read().decode())

    def test_only_the_last_tap_counts(self):
        """Back, and another row, before the first answer is there: that keeps quiet."""
        spot = self.spot()
        screen = spot.screen(self)
        spot.answers["/hamdb/SP0DEMO"] = spot.answers["/hamdb/SP0TEST"] = hamdb("50.0614", "19.9366", "Kraków", "", "Poland")
        with panel.Turn(spot.settings()):                       # something else is at work
            first = spot.start(self, "--stay", "tap", "caller", "1", "SP0DEMO")
            time.sleep(0.8)
            second = spot.start(self, "--stay", "tap", "caller", "4", "SP0TEST")
            time.sleep(0.8)
        self.assertEqual((first.wait(), second.wait()), (0, 0))
        self.assertEqual([command for command in self.commands(screen) if "mapgo" in command or "mapnum" in command][1:], ["Map.mapgo.val=4"])

    def test_check_says_where_it_is(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            panel.check(self.spot().settings())
            panel.check(self.spot("").settings())
        self.assertRegex(said.getvalue(), rf"maps: +number {MAPS['number']}\nlocation: +39\.74, -104\.99, Denver, US, CO\n")
        self.assertRegex(said.getvalue(), r"map of a caller: +NONE, SET YOUR LOCATION")


class Plain:
    """Settings that say nothing."""

    def get(self, section, key, default=""):
        return default


def values(numbers):
    """The numbers of the page Map, by their names, as the screen takes them out of the text."""
    out, at = {}, 0
    for name, digits in panel.MAP_NUMBERS.items():
        out[name], at = int(numbers[at:at + digits]), at + digits
    return out


def shade(text, x, y):
    """How bright it is at a place of a map, as the screen reads it: 1 by day, 0 at night."""
    if text in (panel.ALL_DAY, panel.ALL_NIGHT):
        return int(text == panel.ALL_DAY)
    one, other = text.split("/")[int(y) // panel.BAND * 2:][:2]
    begin, end = int(one[:3]), int(one[3:6])
    if not (begin <= x < end if begin < end else end and (x < end or x >= begin)):
        return 0
    for start, letters, stop in ((begin, one[6:], 480), (int(other[:3] or 0), other[3:], end)):
        place = (x - start) / panel.CELL
        if 0 <= place < len(letters) and x < stop:
            left, right = divmod(panel.SHADES.index(letters[int(place)]), 8)
            return 1 - (left + (right - left) * (place % 1)) / panel.DARKEST
    return 1


class Files(unittest.TestCase):
    def text(self, name):
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            return fh.read()

    def test_for_any_operator(self):
        """No callsign, no address of somebody's network, no key in what gets installed."""
        for name in sorted(os.listdir(HERE)):
            if name.startswith((".", "__")) or name.startswith("k9pop-nextion-helper."):   # runs on the computer, not installed
                continue
            text = self.text(name)
            self.assertEqual(re.findall(r"\b[A-Z]{1,2}[0-9][A-Z]{1,3}\b", text), [], name)
            self.assertEqual(re.findall(r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+(?:\.\d+)?\b", text), [], name)

    def test_the_example_changes_nothing(self):
        """Every setting in it is commented out and shows the default, or an example."""
        spot = Hotspot(self)
        spot.write("etc/neon-ultra.conf", self.text("neon-ultra.conf"))
        settings = spot.settings()
        self.assertTrue(settings.own.sections())
        self.assertEqual([(s, settings.own.options(s)) for s in settings.own.sections() if settings.own.options(s)], [])
        spot.write("etc/neon-ultra.conf", re.sub(r"^#(?=\w+ *=)", "", self.text("neon-ultra.conf"), flags=re.M))
        settings = spot.settings()                              # and they are the names the helper looks for
        sections = {"host": ("kind",), "api": ("url", "user", "password", "header"), "body": panel.BODIES, "dmr": ("url", "key"),
                    "clock": ("order",), "globe": ("units", *panel.REGISTRIES), "screen": ("port",), "proxy": ("screen", "port", "baud")}
        self.assertEqual(set(settings.own.sections()), {*sections, "lastheard"})
        for section, options in sections.items():
            self.assertEqual(set(settings.own.options(section)), set(options), section)
        self.assertEqual({name: settings.get("globe", name) for name in panel.REGISTRIES}, panel.REGISTRIES)
        self.assertEqual({mode: json.loads(settings.get("body", mode)) for mode in panel.BODIES},
                         {mode: json.loads(body) for mode, body in panel.BODIES.items()})
        self.assertEqual(panel.dashboard(settings), "https://localhost")

    def test_the_guide_explains_every_answer(self):
        """Whatever the screen may say is in INSTALL.md, and so is every command and every setting it mentions."""
        helper, guide = self.text("neon-ultra"), self.text("INSTALL.md")
        said = set(re.findall(r'Problem\("([^"]+)"', helper)) | set(re.findall(r'say = .*?"([A-Z ]+)"', helper))
        self.assertGreater(len(said), 8)
        said |= {"LOGIN REFUSED", "NO SUCH API", "CHECK THE URL", "REQUEST REFUSED", "D-STAR IS OFF", "SENT ", "STILL ",
                 panel.NOT_LINKED, "NOT KNOWN", "UNLINKED", "FAILED: ", "HELPER FAILED", "KEY UP TG ", " ON BM", " REMOVED",
                 "NO STATIC TG", fb2_select.NOBODY}
        self.assertEqual([text for text in sorted(said) if text not in guide], [])
        example = self.text("neon-ultra.conf")
        for section, option in re.findall(r"`\[(\w+)\] (\w+)`", guide):
            self.assertRegex(example, rf"(?ms)^\[{section}\]$(?:(?!^\[).)*^#{option}=", f"[{section}] {option}")

    def test_the_service_and_the_guide_agree(self):
        service, guide = self.text("neon-ultra.service"), self.text("INSTALL.md")
        path = re.search(r"^ExecStart=(\S+) proxy$", service, re.M)[1]
        self.assertIn(f"sudo install -m 755 /tmp/neon-ultra {path}\n", guide)
        self.assertIn(f"NOPASSWD: {path} tap *", guide)
        self.assertIn("Type=notify", service)

    def test_old_python(self):
        ast.parse(self.text("neon-ultra"), feature_version=(3, 7))


if __name__ == "__main__":
    unittest.main()
