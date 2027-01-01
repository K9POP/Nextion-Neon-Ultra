# Neon-Ultra — a Nextion screen theme for WPSD and Pi-Star hotspots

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
| 3.5" | NX4832K035 | [Neon-Ultra-3.5.tft](Neon-Ultra-3.5/tft/Neon-Ultra-3.5.tft) | **yes** | [SETUP](Neon-Ultra-3.5/SETUP.md) · [manual](Neon-Ultra-3.5/SETUP-MANUAL.md) · [guide](Neon-Ultra-3.5/USER-GUIDE.md) |
| 4.3" | NX4827K043 | [Neon-Ultra-4.3.tft](Neon-Ultra-4.3/tft/Neon-Ultra-4.3.tft) | not yet | [SETUP](Neon-Ultra-4.3/SETUP.md) · [manual](Neon-Ultra-4.3/SETUP-MANUAL.md) · [guide](Neon-Ultra-4.3/USER-GUIDE.md) |
| 5.0" | NX8048K050 | [Neon-Ultra-5.0.tft](Neon-Ultra-5.0/tft/Neon-Ultra-5.0.tft) | not yet | [SETUP](Neon-Ultra-5.0/SETUP.md) · [manual](Neon-Ultra-5.0/SETUP-MANUAL.md) · [guide](Neon-Ultra-5.0/USER-GUIDE.md) |
| 7.0" | NX8048K070 | [Neon-Ultra-7.0.tft](Neon-Ultra-7.0/tft/Neon-Ultra-7.0.tft) | not yet | [SETUP](Neon-Ultra-7.0/SETUP.md) · [manual](Neon-Ultra-7.0/SETUP-MANUAL.md) · [guide](Neon-Ultra-7.0/USER-GUIDE.md) |

> We own one 3.5" panel (NX4832K035). Everything else is built and checked in the simulator only,
> so we cannot say what the other screens look like on real glass yet.
>
> **The caller map / globe page is on the 3.5" build only.** The other sizes have the rest:
> home page, mode pages, the reflectors and talkgroups, Last Callers, Info, the boot page.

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
   layout **ON7LDS L3**, brightness; enable the modes you use. Step 2 of SETUP.md has the
   WPSD and Pi-Star settings (Pi-Star: the modem hardware must be selected too, and the
   D-Star module letter has to match your radio).
3. **Install the helper on the hotspot** — get the files first: on this page press **Code →
   Download ZIP** (or `git clone` the repository), unzip it, and go into the `host/` folder
   of your size (`Neon-Ultra-5.0/host/` for the 5.0"). The ZIP has all seven sizes and
   their sources, so it is large; only this one `host/` folder is needed. On a computer on
   the same network:

   ```
   # Linux, macOS, WSL
   bash k9pop-nextion-helper.sh
   # Windows 10/11 (PowerShell, built-in OpenSSH)
   powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1
   ```

   It asks for the hotspot's IP and the SSH password (default `pi-star` / `raspberry`; WPSD
   makes you change it), works out by itself whether the hotspot runs **WPSD** or **Pi-Star**
   and installs the right way. It never stores a password.

Prefer to type the commands yourself? `SETUP-MANUAL.md` in the same folder.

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

Everything that needs the helper also works without it (the screen just cannot link, and
shows no last callers).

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

`Neon-Ultra-3.5/tools/` additionally holds the scripts that build the theme and the previews;
the same generator code builds every size (each size's `tools/size_cfg.py` says which panel).

## Credits and licence

GPL-3.0 — see [LICENSE](LICENSE).

MMDVMHost by G4KLX · WPSD by W0CHP · Pi-Star by MW0MWZ · flag pictures by PD0DIB ·
fonts Jost and Roboto Mono (SIL OFL) · map data from Natural Earth (public domain) ·
callsign lookups by [HamDB](https://www.hamdb.org) and [callook.info](https://callook.info)
(optional; switch them off in `/etc/neon-ultra.conf`).
