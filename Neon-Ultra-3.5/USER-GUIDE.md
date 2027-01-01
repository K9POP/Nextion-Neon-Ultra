# Neon-Ultra 3.5" — how to use the screen

The theme is a set of pages. Almost everything is a tap: **tap a tile to open its mode,
tap the same spot at the bottom to go back.** Nothing on the screen changes your hotspot's
settings by itself — it sends a short command to the helper (`neon-ultra`) on the hotspot,
and the helper does the work and writes the answer back on the screen.

## The pages at a glance

| Page | How you get there | What it shows |
|---|---|---|
| **MMDVM** (home) | the hotspot always starts here | clock + date, hotspot callsign, your last caller, mode tiles |
| **D-Star / DMR / YSF / P25 / NXDN / POCSAG / M17** | tap the mode's tile on the home page | the last transmission on that mode |
| **Selectors** (`Sel…` — one per linkable mode) | tap a mode's tile on the home page | wheels to pick a reflector / room / talkgroup, and LINK · UNLINK · HOME |
| **Callers** (Last Callers) | tap **Last Heard** on the home page | the last four callers |
| **Map** (caller detail) | tap a caller's row on Callers | where the caller is, on the globe |
| **Info** | its button / page | credits, mode names, temperatures, Restart buttons |
| **WPSD** (boot) | at power-on only | `Detecting MMDVM…` → the software the hotspot runs |

## Home page (MMDVM)

- **Clock / date** — local time of the hotspot (the date is M/D/YY in the USA, D/M/YY
  elsewhere; can be forced with `[clock] Order` in `/etc/neon-ultra.conf`).
- **Mode tiles** (D-Star, DMR, YSF, P25, NXDN, POCSAG, M17):
  - **tap** a tile → opens that mode's **selector** (POCSAG has none — nothing to link).
  - a tile **swirls / lights up** while that mode is linked.
- **Last Heard** (the button beside the tiles) → opens the **Callers** page.
- **Unlink Reflector** → unlinks **every** mode that is linked, in one go. DMR is left
  alone (it has no reflector — unlink its talkgroup from the DMR page).
  The answer is shown on the button: `D-STAR UNLINKED`, `M17 UNLINKED`,
  `2 MODES LINKED` (not clear which one you are on — unlink from the mode's page),
  `FAILED: …`, `NO ANSWER` (the helper did not answer in time).
- **Last caller** (the row under the tiles) — the newest caller that is not your own
  callsign.

## Mode pages (the last transmission on that mode)

Tap a mode tile → the page opens; the last transmission is already written on it:

| Mode | What you see |
|---|---|
| D-Star | who (MY), where to (UR), via, RSSI, BER |
| DMR | slot 1 / slot 2 source + destination, your alias, TG names, RSSI, BER |
| YSF | source, DG-ID, origin, RSSI, BER |
| P25 / NXDN / M17 | source, destination, RSSI, BER |
| POCSAG | RIC and the message |

At the bottom there is **UNLINK `<mode>`** — it unlinks **only this mode**, even while a
QSO is going on. Anything the helper says appears in the badge at the top (`… UNLINKED`,
`NOT LINKED`, `CANNOT UNLINK`, `NO ANSWER`, `FAILED: …`).

## Selectors (link a mode)

One page per linkable mode, opened by its tile on the home page. Turn the **wheels**
(drag them up/down; they wrap around) to choose, then:

- **LINK** — link to what the wheels show.
- **UNLINK** — unlink this mode.
- **HOME** — back to the home page without doing anything.

What the wheels hold:

| Mode | Wheels |
|---|---|
| D-Star | TYPE (REF · XRF · DCS · XLX) · NUMBER · module letter |
| DMR | NETWORK (BM · TGIF · DMR+) · TALKGROUP · SLOT (1/2) |
| YSF | TYPE (YSF · FCS) · ROOM (and a DG-ID where it applies) |
| P25 | NAC / talkgroup number |
| NXDN | talkgroup number |
| M17 | TYPE (M17- · URF) · the reflector name (letters/digits) |

While it works the badge says `LINKING…` / `UNLINKING…`; then what came back:
the linked target (`REF030 C`, `TG 91 ON BM`), `NOT LINKED`, `NOT KNOWN`,
`REQUEST REFUSED`, `NO CONNECTION`, `GATEWAY IS OFF`, `LOGIN REFUSED`, `NO ANSWER` (20 s
without an answer) — the log on the hotspot says why: `journalctl -t neon-ultra`.

DMR is special: a link is a **static talkgroup** on BrandMeister — it stays linked until
you unlink it again. `KEY UP TG <n>` means this network has no remote linking: key up on
the talkgroup with your radio instead.

## Callers (Last Callers)

Four rows, newest first, **without your own callsign**:

- **callsign**, **name** (when the dashboard/registry knows it), **age** (now · 3m · 2h · 4d),
  **mode + target**, **country**, **flag**.
- On Pi-Star the dashboard does not send names or countries: the helper looks them up
  (HamDB, once a day each, kept in `/run/neon-ultra-callers.json`).
- Updated every 10 seconds while the page is open; opening the page blanks the fields
  for a moment until the next round fills them.
- **Tap a row** → the **Map** page for that caller.

## Map (caller detail)

Opened from a row of Callers. A map fills the screen, with your hotspot (blue ring), the
caller (yellow ring) and a glowing arc between them. **Tap anywhere** to go back to Callers.

| On the map | What it is |
|---|---|
| the banner | callsign, flag, name, country and distance. The map shows through it, and it goes to the top, the middle or the bottom by itself, where it hides the least |
| beside the arc | the town at each end, and the distance in the middle |
| the clocks | your time and the caller's time, below the towns — only when they are different |
| light and dark | where it is day and where it is night at this moment; at night you see the lights of the cities |

How much of the Earth you see depends on how far away the caller is:

| You and the caller are in | The map shows |
|---|---|
| two different countries | the globe |
| the USA or Canada, two different states / provinces | that country with its states / provinces |
| the same US state or Canadian province | that state or province alone |
| the same country, any other | that country alone |

- **Miles or kilometres**: miles in the USA, the UK and Liberia, kilometres elsewhere; or say
  it with `[globe] units=mi` (or `km`) in `/etc/neon-ultra.conf`.
- **`~` before the town and the distance, and a ring with gaps**: nobody knows the exact place
  of this caller. You see the middle of the state or country, and the distance is rounded.
- While it works it says `LOOKING...`. Instead of a map it can say:
  - `SET YOUR LOCATION` — fill in latitude and longitude in the hotspot's dashboard,
  - `PLACE NOT KNOWN` — nobody knows even the country of this caller,
  - `NO CALLER` — the list has changed, and this row is empty now,
  - `NO ANSWER` — the helper did not answer in 20 seconds. If only the map says this, the
    helper on the hotspot is older than the map,
  - `UPDATE HELPER` or `NO MAPS` — the helper on the hotspot does not fit this theme.
    For this and for an old helper: install the helper files that came with the theme.

## Info

- **Credits** — the hotspot's software and its maker, e.g. `WPSD Palisade by W0CHP`,
  `Pi-Star by MW0MWZ`, filled in by the helper at boot.
- The digital mode names, temperatures (CPU / radio), CPU load, disk, etc.
- **Restart Display** and **Restart Radio** — two buttons at the bottom.
  A finger can hit them by mistake, so they take **two taps**: the first makes the button
  say **`Tap again`**, the second one restarts `nextiondriver` (the screen driver) or
  `mmdvmhost` (the radio service). They never restart the hotspot itself.

## Boot page (WPSD)

At power-on it says `Detecting MMDVM…` until the helper tells it what the hotspot runs
(`WPSD`, `WPSD Palisade`, `Pi-Star`, `Pi-Star OS`) — the same name then shows as the
credit line on Info.

## Brightness

Brightness is a setting of the hotspot, not of the theme: see the setup guide
(`IdleBrightness=100` on Pi-Star — the default of 20 looks dim).
