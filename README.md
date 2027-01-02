# Neon-Ultra — a Nextion screen theme for WPSD and Pi-Star hotspots

<p align="center">
  <img alt="NOTICE: K-series (Enhanced) screens ONLY" src="https://img.shields.io/badge/%E2%9A%A0%20NOTICE%20%E2%80%94%20K--SERIES%20%28Enhanced%29%20SCREENS%20ONLY-cc0000?style=for-the-badge&labelColor=7a0000" height="52">
  <img alt="NOTICE: helper script required" src="https://img.shields.io/badge/%E2%9A%A0%20HELPER%20SCRIPT%20REQUIRED-b34700?style=for-the-badge&labelColor=6e2b00" height="52">
</p>

## <span style="color:#cc0000">⚠ READ THIS FIRST — two things you need to know</span>

### <span style="color:#cc0000">1. This is for <b>K-series (Enhanced)</b> Nextion screens only</span>

**Supported:** the **K** models only — NX3224K024, NX3224K028, NX4024K032, NX4832K035, NX4827K043,
NX8048K050, NX8048K070 (the `NX....K...` panels).

**Not supported:** **P-series (Intelligent)** and **E-series** panels (`NX....P...`, `NX....E...`).
They store pictures compressed, and a test compile for a P-series panel showed
**"Show Picture Error!"** over the animated neon lights. See
[PICTURE-ERROR.md](PICTURE-ERROR.md). A static no-lights variant exists for
5.0" and 7.0" (`*-nolights.hmi`) — see below.

### <span style="color:#cc0000">2. You must also install the <b>K9POP Nextion Helper</b> on the hotspot</span>

The theme is **two halves**: the `.tft` file on the screen, and the helper script on the
hotspot. **The screen alone cannot do the touch features** — the hotspot's MMDVM/NextionDriver
only pushes text and numbers to it.

The helper (`k9pop-nextion-helper.sh` + `neon-ultra-install.sh`, in the `host/` folder of your
size) installs the small `neon-ultra` program and its services on your **WPSD or Pi-Star 4.x**
hotspot. It is what makes the screen able to:

- **link and unlink reflectors / talkgroups by touch** — the screen sends the command and the helper carries it out,
- show the **Last Callers** names, country and flag,
- show your **local time** (WPSD Palisade keeps the system clock on UTC),
- look up the **caller's map** (your callsign, their grid, the distance).

**Without the helper:** the selector and Unlink buttons answer `NO ANSWER`, Last Callers stays
empty, the clock shows UTC, the map says `NO ANSWER`. Install steps (Linux, macOS, WSL, Windows)
are under **In short** below.

### What Neon-Ultra is

A **neon-lit touch theme for MMDVM digital hotspots** (WPSD and Pi-Star): a home page with RX/TX
and the digital-mode tiles, a page per mode (DMR, D-Star, YSF, P25, NXDN, POCSAG, M17), reflector
and talkgroup selectors you can tap, a Last Callers list, an Info page, and a caller map with a
neon arc — in seven screen sizes (2.4" to 7.0").

---

A neon-lit Nextion theme for MMDVM digital hotspots: touch the screen to link and unlink
reflectors, see the last callers with name, country and flag, tap a caller and see where
they are — a map (or the globe) with a neon arc and the distance of the QSO.

![Neon-Ultra home page](Neon-Ultra-3.5/previews/preview-MMDVM.png)
![Last callers](Neon-Ultra-3.5/previews/preview-Callers.png)
![Caller map](Neon-Ultra-3.5/previews/preview-Map.png)

More pictures: the map examples in [previews/preview-maps.png](Neon-Ultra-3.5/previews/preview-maps.png),
all pages in [previews/preview-all.png](Neon-Ultra-3.5/previews/preview-all.png),
the animations (`*.gif`) in [Neon-Ultra-3.5/previews](Neon-Ultra-3.5/previews) (the other
sizes have their own `previews/`).

## Pick your screen

| Screen | Nextion model | Theme file | On a real panel? | Guides |
|---|---|---|---|---|
| 2.4" | NX3224K024 | [Neon-Ultra-2.4.tft](Neon-Ultra-2.4/tft/Neon-Ultra-2.4.tft) | not yet | [SETUP](Neon-Ultra-2.4/SETUP.md) · [manual](Neon-Ultra-2.4/SETUP-MANUAL.md) · [guide](Neon-Ultra-2.4/USER-GUIDE.md) |
| 2.8" | NX3224K028 | [Neon-Ultra-2.8.tft](Neon-Ultra-2.8/tft/Neon-Ultra-2.8.tft) | not yet | [SETUP](Neon-Ultra-2.8/SETUP.md) · [manual](Neon-Ultra-2.8/SETUP-MANUAL.md) · [guide](Neon-Ultra-2.8/USER-GUIDE.md) |
| 3.2" | NX4024K032 | [Neon-Ultra-3.2.tft](Neon-Ultra-3.2/tft/Neon-Ultra-3.2.tft) | not yet | [SETUP](Neon-Ultra-3.2/SETUP.md) · [manual](Neon-Ultra-3.2/SETUP-MANUAL.md) · [guide](Neon-Ultra-3.2/USER-GUIDE.md) |
| 3.5" | NX4832K035 | [Neon-Ultra-3.5.tft](Neon-Ultra-3.5/tft/Neon-Ultra-3.5.tft) | **previous build: yes**; this build: not yet | [SETUP](Neon-Ultra-3.5/SETUP.md) · [manual](Neon-Ultra-3.5/SETUP-MANUAL.md) · [guide](Neon-Ultra-3.5/USER-GUIDE.md) |
| 4.3" | NX4827K043 | [Neon-Ultra-4.3.tft](Neon-Ultra-4.3/tft/Neon-Ultra-4.3.tft) | not yet | [SETUP](Neon-Ultra-4.3/SETUP.md) · [manual](Neon-Ultra-4.3/SETUP-MANUAL.md) · [guide](Neon-Ultra-4.3/USER-GUIDE.md) |
| 5.0" | NX8048K050 | [Neon-Ultra-5.0.tft](Neon-Ultra-5.0/tft/Neon-Ultra-5.0.tft) | not yet | [SETUP](Neon-Ultra-5.0/SETUP.md) · [manual](Neon-Ultra-5.0/SETUP-MANUAL.md) · [guide](Neon-Ultra-5.0/USER-GUIDE.md) |
| 7.0" | NX8048K070 | [Neon-Ultra-7.0.tft](Neon-Ultra-7.0/tft/Neon-Ultra-7.0.tft) | not yet | [SETUP](Neon-Ultra-7.0/SETUP.md) · [manual](Neon-Ultra-7.0/SETUP-MANUAL.md) · [guide](Neon-Ultra-7.0/USER-GUIDE.md) |

> We own one 3.5" panel (NX4832K035). The previous 3.5" build ran on it; the current one, with the
> pictures of the lights cut smaller, has not been flashed to it yet. Everything else is built and
> checked in the simulator only, so we cannot say what the other screens look like on real glass yet.
>
> **The caller map / globe page is on the 3.5" build only.** The other sizes have the rest:
> home page, mode pages, the reflectors and talkgroups, Last Callers, Info, the boot page.

### These files are for the K (Enhanced) models only

The `.tft` and `.hmi` files are built for the **K** models named in the table above
(`NX....K...`). The **P (Intelligent)** and **E** models (`NX....P...`, `NX....E...`) are a
different series and not supported — they store pictures compressed. There is only one
P-series 5.0" test build (below), and it is untested on a real panel. A test
compile of our `.hmi` for a P-series panel showed **"Show Picture Error!"** on the animated
neon lights (the `xpic` crops from the atlas sheets) and ran them about 8× too slow.
Details and the evidence: [PICTURE-ERROR.md](PICTURE-ERROR.md).

If your panel is a P/E model:

- **P-series 5.0" (NX8048P050) test build:** [Neon-Ultra-5.0-P050](Neon-Ultra-5.0-P050/README.md)
  — a build for the P050 device with smaller atlas sheets (800×160). **Untested on a P panel** —
  please report back whether the lights still show "Show Picture Error!".

- **Static variant (no moving lights):** `5.0` and `7.0` have a `-nolights.hmi` beside the
  normal `.hmi` (`Neon-Ultra-5.0/hmi/Neon-Ultra-5.0-nolights.hmi`,
  `Neon-Ultra-7.0/hmi/Neon-Ultra-7.0-nolights.hmi`). Same theme and the same text, clock
  and buttons — only the animated lights are switched off (in the code the timer's
  `fxt0`/`fxt1` are set to 100 so no light step matches). Open it in Nextion Editor, set
  **Device** to your own panel model, compile and flash.
- **Same edit by hand:** in every page whose code has `fxt0=fxs0%22` and `fxt1=fxs0%44`
  (the `fxtimer` code), change those two lines to `fxt0=100` and `fxt1=100`.

## The guides (same layout in every size folder)

| Guide | What it is for |
|---|---|
| `SETUP.md` | Install with the **K9POP Nextion Helper** script (Linux, macOS, WSL, Windows) — start here |
| `SETUP-MANUAL.md` | The same install by hand: every `ssh` / `scp` / install command in the open |
| `USER-GUIDE.md` | How to use the screens: what every page and button does |
| `host/INSTALL.md` | Every message the screen can show, what it means, and the settings behind it |

## In short

1. **Flash the screen** with the `.tft` of your size — microSD card (rename it to the model
   name in lower case, e.g. `nx4832k035.tft`, power the screen on with the card in) or over
   USB-TTL with the `nxwright` tool. Step 1 of `SETUP.md`.
2. **Tell the hotspot about the screen** — Display `Nextion`, port `/dev/ttyNextionDriver`,
   layout **ON7LDS L3**, brightness; enable the modes you use. Step 2 of `SETUP.md` has the
   WPSD and Pi-Star settings (Pi-Star: the modem hardware must be selected too, and the
   D-Star module letter has to match your radio).
3. **Install the helper on the hotspot** — get the files and run the helper script; the full
   steps for Linux and for Windows are just below.

### Install the helper — Linux, macOS, WSL

All of these commands run on **your own computer** (Linux, macOS or WSL), not on the hotspot —
the helper and the `ssh pi-star@…` lines connect to the hotspot from there.

```
# 1. Get the files: on this page press Code -> Download ZIP, then in a terminal:
cd ~/Downloads
unzip Nextion-Neon-Ultra-main.zip
cd Nextion-Neon-Ultra-main/Neon-Ultra-5.0/host        # your size's folder (5.0" shown)

#    or with git:
#    git clone https://github.com/K9POP/Nextion-Neon-Ultra.git
#    cd Nextion-Neon-Ultra/Neon-Ultra-5.0/host

# 2. The right folder lists the helper files (k9pop-nextion-helper.sh, neon-ultra-install.sh ...):
ls

# 3. Run the helper from your computer (same network as the hotspot):
bash k9pop-nextion-helper.sh 192.168.x.x        # the hotspot's IP address
```

It first asks for the **SSH login name on the hotspot** — press Enter to keep `pi-star` (Pi-Star);
on WPSD type `wpsd` (or the username you chose). For `pi-star` it then asks `Does the hotspot
still have the default SSH password (raspberry)? [Y/n]` — press Enter for a fresh Pi-Star, or
answer `n` and type the password you set (hidden). For any other login name it skips that question
and asks for the password straight away. Then it does
everything: copies the helper files to the hotspot, runs the installer with sudo, installs the
WPSD taps service and prints the check. Another SSH login name than `pi-star`:
`K9POP_USER=myuser bash k9pop-nextion-helper.sh 192.168.x.x`. If it says "Could not log in",
check the address and the password — nothing was changed.

### Install the helper — Windows 10/11 (PowerShell, built-in OpenSSH)

1. **Get the files**: on this page press **Code → Download ZIP**, right-click the ZIP →
   **Extract All**.
2. Open the extracted folder and go into your size's `host` folder, e.g. `Neon-Ultra-5.0\host`.
3. In that folder open a terminal (right-click → **Open in Terminal**, or type `powershell`
   in the address bar), then:

```
powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1
Hotspot IP address: 192.168.x.x
SSH login name on the hotspot [pi-star]: wpsd
```

(Or with the address on the command line:
`powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1 192.168.x.x`.)

Windows OpenSSH cannot reuse one login: it asks for the SSH password for every connection, up to
seven times, and on WPSD `sudo` may ask for it as well — the default is `pi-star` / `raspberry`
unless you changed it (WPSD makes you change it). If it says
`ssh was not found`: Settings → Apps → Optional features → add **OpenSSH Client**. Another
login name: `$env:K9POP_USER='myuser'; .\k9pop-nextion-helper.ps1 192.168.x.x`.

### Both systems: check and test

```
ssh -t pi-star@192.168.x.x 'sudo /usr/local/sbin/neon-ultra check'                    # hotspot kind, links by, answers go to
ssh -t pi-star@192.168.x.x 'sudo /usr/local/sbin/neon-ultra say HELLO'                # HELLO on the home page, 8 s
ssh -t pi-star@192.168.x.x 'sudo /usr/local/sbin/neon-ultra -n link dstar REF030 C'   # dry run, sends nothing
```

On WPSD replace `pi-star` with your login name; `-t` lets `sudo` ask for its password.

If the screen says `LOGIN REFUSED`: put the WPSD dashboard login into `/etc/neon-ultra.conf`,
section `[api]`, `User=` and `Password=` (then `sudo chmod 600 /etc/neon-ultra.conf`). Then tap
a mode tile on the screen with the log open:
`ssh pi-star@192.168.x.x 'journalctl -t neon-ultra -f'` — a `tap: …` line and the reflector name
on the screen mean it works.

Prefer to type every command yourself? `SETUP-MANUAL.md` in the same folder.

## What the helper adds to the screen

- **Reflector / talkgroup selectors** — tap a mode tile on the home page: wheels to pick the
  reflector (D-STAR: REF/XRF/DCS/XLX + number + module; DMR: network + talkgroup + slot;
  YSF: room + DG-ID; M17; P25/NXDN talkgroups) and **LINK · UNLINK · HOME**.
- **Last callers** — the newest calls with name, country and flag.
- **Caller map** (3.5" only) — tap a row of Last Callers: a map with the hotspot, the caller
  and a neon arc between them, the distance, both local times, with the day/night side of
  the Earth.
- **Host name on the boot page** — `WPSD`, `WPSD Palisade` or `Pi-Star`, by itself.
- **The clock** — local time with its zone name, UTC, and month-first dates in the USA.

The rest of the theme works without the helper (the screen just cannot link, and the pages that
need the helper stay empty).

## Layout of a size folder

```
Neon-Ultra-<size>/
  tft/                   the file you flash (Neon-Ultra-<size>.tft)
  hmi/                   the same project for the Nextion Editor
  source/                pages, fonts, pictures the theme is built from
  previews/              pictures and GIFs of every screen
  host/                  the helper for the hotspot: neon-ultra, the installer,
                         k9pop-nextion-helper.sh / .ps1, neon-ultra.conf, INSTALL.md
  SETUP.md  SETUP-MANUAL.md  USER-GUIDE.md
```

`Neon-Ultra-3.5/tools/` additionally holds the scripts that build the theme and the previews.
They import `fb_plate`, which is not in this repository, so they do not run from here alone.

## Credits and licence

GPL-3.0 — see [LICENSE](LICENSE). The flag pictures by PD0DIB are **not for commercial purposes**.

MMDVMHost by G4KLX · WPSD by W0CHP · Pi-Star by MW0MWZ · flag pictures by PD0DIB ·
fonts Jost and Roboto Mono (SIL OFL) · map data from Natural Earth (public domain) ·
callsign lookups by [HamDB](https://www.hamdb.org) and [callook.info](https://callook.info)
(optional; switch them off in `/etc/neon-ultra.conf`).
