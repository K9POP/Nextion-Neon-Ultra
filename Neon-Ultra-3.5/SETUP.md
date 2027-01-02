# Neon-Ultra 3.5" — setup with the K9POP Nextion Helper (Linux / Windows)

Two halves: **the screen** (the `.tft` file goes on the Nextion display once) and
**the helper** (a small program that lets the screen link and unlink reflectors and shows
the last callers — installed on the hotspot with the script below).

What you need:
- a Nextion **NX4832K035** 3.5" display, flashed with `tft/Neon-Ultra-3.5.tft` (step 1),
- a hotspot running **WPSD** (classic or Palisade) or **Pi-Star 4.x**, on your network,
- its IP address (router page, or `pi-star.local` / `wpsd.local`),
- the SSH login of the hotspot: default **pi-star / raspberry** (WPSD makes you change it —
  the script asks),
- a computer on the same network: Linux, macOS, WSL, or Windows 10/11.

## 1. Flash the screen (once)

Easiest — **microSD**: put a FAT32 microSD card with `Neon-Ultra-3.5.tft` renamed to
**`nx4832k035.tft`** in the screen's card slot, power the screen on: it flashes itself
(about 2–4 minutes), then power it off, remove the card, power on.

Other way — **USB-TTL**: connect the screen's TX/RX to a USB-serial adapter (crossed:
screen TX → adapter RX) and use the nxwright tool:

```
nxwright upload --port /dev/ttyUSB0 Neon-Ultra-3.5.tft      (Windows: --port COM5)
```

(about 30 MB: at 115200 baud this takes some 100 minutes. The data lines have to be crossed.)

**A new theme needs the new helper as well**: after you have flashed a newer `.tft`, run step 3
again with the files that came with it. Otherwise the map of a caller says `NO ANSWER` or
`UPDATE HELPER`.

## 2. The hotspot's own settings (once)

### WPSD (classic or Palisade)
Dashboard → Configuration:
- Display = **Nextion**, Nextion port `/dev/ttyNextionDriver`, layout **ON7LDS L3**
  (`ScreenLayout=3`), NextionDriver **Enable=1**, Port=modem, SendFrameType=1.
- Callsign, DMR ID, frequencies, latitude/longitude (needed for the globe screen).
- **Time zone**: on the dashboard under Preferences → Time. WPSD Palisade keeps the system clock of the
  hotspot on UTC; the helper of step 3 sets it to the zone you chose here, now and after every start,
  or the screen would show UTC twice.
- WPSD will ask for its dashboard login: put it in `/etc/neon-ultra.conf`, section
  `[api]`, `User=` and `Password=` if the screen says `LOGIN REFUSED` (the script tells
  you again at the end).

### Pi-Star 4.x
Dashboard → Configuration (`http://<hotspot>/admin/configure.php`):
- Controller Software **MMDVMHost**, Controller Mode **Duplex Repeater** (for a duplex
  hat) — callsign, DMR ID, RX / TX frequency, latitude, longitude, town, country, time zone. Pi-Star sets
  the system clock to that time zone by itself; the helper only reads it.
- Modem (hardware) page: **your modem** from the list (for an MMDVM_HS Duplex Hat:
  `MMDVM_HS_Duplex_Hat (DB9MAT, DF2ET & DO7EN) for Pi (GPIO)`) — if you skip this the
  hotspot may hear nothing at all.
- Display: **Nextion** · port **/dev/ttyNextionDriver** · **Nextion Display Type: ON7LDS L3**
  (G4KLX sends no owner callsign — the call area stays empty).
- **Brightness:** Admin → Expert → MMDVMHost editor → `[Nextion]` →
  `IdleBrightness=100` (Pi-Star's default 20 looks dim when idle); `Brightness=50` is fine.
- **Enable the modes you use** (D-Star, DMR, YSF, …). A fresh Pi-Star has every mode off:
  keying up then gives nothing and no LEDs.
- D-Star: the module letter must match your radio: `[D-Star] Module=H` and
  `ircddbgateway` `repeaterBand1=H` if your Icom sends `N0CALL H`. The dashboard has the
  module setting.
- Pi-Star 4.3.7's stock MMDVMHost has **no M17** (the dashboard toggle does nothing). M17
  needs the M17-Project MMDVMHost v1.0 fork built and put over `/usr/local/bin/MMDVMHost`.
- Pi-Star OS (the Alpine-based beta) is **not supported** — the script tells you and
  changes nothing.

## 3. Install the helper on the hotspot — the script

Getting the files: on the GitHub page of this theme press the green **Code** button →
**Download ZIP** (or `git clone` the repository), unzip it on your computer, and open the
`host/` folder of your size — e.g. `Neon-Ultra-5.0/host/` for the 5.0" theme. The script
lives there next to the helper files (`neon-ultra-install.sh`, `neon-ultra`, …) and has to
be run from that folder. (The ZIP holds all seven sizes and their sources, so it is large;
this step only needs that one `host/` folder.)

### Linux, macOS, WSL
```
cd host
bash k9pop-nextion-helper.sh
Hotspot IP address: 192.168.x.x
SSH login name on the hotspot [pi-star]:
Does the hotspot still have the default SSH password (raspberry)? [Y/n]
```
(Or `bash k9pop-nextion-helper.sh 192.168.x.x`. Enter = default password; `n` = it asks
for the password, typed hidden. Login name: Enter keeps `pi-star`; on WPSD type `wpsd` or the
name you chose — then it asks for the password straight away.)

### Windows (PowerShell, built-in OpenSSH)
```
cd host
powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1
Hotspot IP address: 192.168.x.x
SSH login name on the hotspot [pi-star]:
```
Windows OpenSSH cannot reuse a login: it asks for the password for every connection, up to
seven times. On WPSD `sudo` may ask for it as well.

**What the script does** (identical in both versions):
- asks for the hotspot's IP, the SSH login name and (Linux) the password,
- logs in with that name (to skip the question: `K9POP_USER=myuser` / `$env:K9POP_USER='myuser'`),
- finds out what the hotspot runs (Pi-Star / WPSD / Pi-Star OS → refused),
- copies the helper files to `/tmp/k9pop-nextion-helper` on the hotspot,
- runs `sudo sh neon-ultra-install.sh --host pistar|wpsd`: installs `/usr/local/sbin/neon-ultra`,
  `/usr/local/share/neon-ultra-maps.json` (for the map of a caller), `/etc/neon-ultra.conf`, the
  systemd units and timers, enables them, prints `check`,
- WPSD: installs the `neon-ultra-taps` service (Palisade's MMDVM-Display needs it),
- Pi-Star: tells you if Display / Nextion layout are not what the theme needs.

## 4. Check

On the hotspot:
```
sudo /usr/local/sbin/neon-ultra check
```
It should say the hotspot kind, how links are made, where the answers go
(`/dev/ttyNextionDriver` on Pi-Star, `mqtt://…` on WPSD Palisade), and the location of the
hotspot, which the map of a caller needs.

On the screen: the boot page says `Detecting MMDVM…` then the host name; Info shows
`WPSD by W0CHP` / `Pi-Star by MW0MWZ`. Tap a mode tile → its selector opens; tap
**Last Heard** → the Callers page. See `USER-GUIDE.md` for all the screens.

## If something does not work

| On the screen / the log | What it means |
|---|---|
| `NO ANSWER` (20 s) | the screen's command never reached `neon-ultra`. Step 4 of `host/INSTALL.md` (letting the driver run the command) is missing: on Pi-Star nothing more is needed; on WPSD the taps service must run. |
| `LOGIN REFUSED` | WPSD: the dashboard login is missing in `/etc/neon-ultra.conf` `[api] User` / `Password`. |
| `GATEWAY IS OFF` | Pi-Star: the gateway of that mode is not running (usually the mode is disabled). |
| `D-STAR IS OFF`, `NOT ON THIS OS` | the mode is switched off on the hotspot / Pi-Star OS not supported. |
| `NO CONNECTION`, `REQUEST REFUSED` | the dashboard (or BrandMeister) refused; the log says why. |
| not bright | Pi-Star `[Nextion] IdleBrightness=100`. |
| the callsign area is empty on Pi-Star | Nextion Display Type must be **ON7LDS L3**. |
| keying up shows nothing | enable that mode; check the D-Star module letter; check the modem hardware is selected. |
| Pi-Star: the M17 link drops ~20 s after linking | Pi-Star ships `/etc/m17gateway` `[Network]` `HangTime=20` (seconds of inactivity before auto-unlink). Set `HangTime=0` and `sudo systemctl restart m17gateway` (remount `/` read-write first on Pi-Star). |
| local time and UTC are the same | WPSD Palisade: choose your time zone on the dashboard, Preferences → Time. The helper takes it over within a minute; `journalctl -t neon-ultra` says `time zone: set the system to …`, or why it could not. |
| last callers show no name / country / flag | WPSD Palisade and Pi-Star need the helper of this release; names on Pi-Star come from HamDB (needs internet). |
| `SET YOUR LOCATION` on the map of a caller | latitude and longitude are missing in the hotspot's settings (step 2). |
| `UPDATE HELPER`, `NO MAPS`, or `NO ANSWER` only on the map of a caller | the helper does not fit the theme on the screen, or is older than the map: run step 3 again with the files that came with the `.tft`. |
| `~` and a round distance on the map of a caller | neither HamDB nor callook.info knows where this caller is, or the hotspot has no internet: you see the middle of the state or country. |

The log of the helper: `journalctl -t neon-ultra -n 50`.

## Removing it

```
sudo mount -o remount,rw /                                   # Pi-Star only: its card is read-only
sudo systemctl disable --now neon-ultra-host.service
sudo systemctl disable --now neon-ultra-lastheard.timer neon-ultra-linked.timer neon-ultra-timezone.timer
sudo systemctl disable --now neon-ultra-taps.service         # WPSD only
sudo rm -f /usr/local/sbin/neon-ultra /usr/local/sbin/neon-ultra-taps /etc/neon-ultra.conf
sudo rm -f /usr/local/share/neon-ultra-maps.json
sudo rm -f /etc/systemd/system/neon-ultra-*
sudo systemctl daemon-reload
sync; sudo mount -o remount,ro /                             # Pi-Star only
```
(the theme on the screen keeps working without the helper — only linking, the last callers
and the map of a caller need it.)

If you would rather type every command yourself, see `SETUP-MANUAL.md`.
