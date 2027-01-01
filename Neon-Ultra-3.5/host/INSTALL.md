# The reflector selector of Neon-Ultra: what the hotspot needs for it

The screen cannot link a reflector by itself. It sends the hotspot a short command, and `neon-ultra` carries it out:

```
tap on LINK  ->  "sudo neon-ultra tap link dstar REF030 C"  ->  neon-ultra  ->  (dashboard)  ->  gateway
                                 "REF030 C" on the screen  <-  neon-ultra
```

Without `neon-ultra` the rest of the theme works as always; the selector and **Unlink Reflector** then say `NO ANSWER`.

| File | Goes to | |
|---|---|---|
| `neon-ultra-install.sh` | stays where it is | does steps 1 and 2 and the sections below them for you, see [Installer](#installer) |
| `neon-ultra` | `/usr/local/sbin/` | the helper; Python 3.7 or newer, nothing else |
| `neon-ultra.conf` | `/etc/` | settings, all of them optional |
| `neon-ultra.service` | `/etc/systemd/system/` | only for step 4b |
| `neon-ultra-lastheard.service`, `neon-ultra-lastheard.timer` | `/etc/systemd/system/` | only for [Last callers](#last-callers) |
| `neon-ultra-linked.service`, `neon-ultra-linked.timer` | `/etc/systemd/system/` | only for [Linked modes](#linked-modes) |
| `neon-ultra-host.service` | `/etc/systemd/system/` | only for [WPSD or Pi-Star](#wpsd-or-pi-star) |
| `neon-ultra-timezone.service`, `neon-ultra-timezone.timer` | `/etc/systemd/system/` | only for [Time zone](#time-zone) |
| `neon-ultra-maps.json` | `/usr/local/share/` | only for [The map of a caller](#the-map-of-a-caller) |
| `neon-ultra-taps`, `neon-ultra-taps.service` | `/usr/local/sbin/`, `/etc/systemd/system/` | only for step 4c |

There is no callsign, address or key in these files. The helper reads what it needs from the settings of the hotspot.
Replace `<hotspot>` below by the name or address of yours, and `pi-star` by your login if it is another one.

**Please read "Not tried on a hotspot yet" at the end first.**

## Installer

On your computer, in the folder of this file:

```
ssh pi-star@<hotspot> mkdir -p /tmp/neon-ultra
scp neon-ultra-install.sh neon-ultra neon-ultra-maps.json neon-ultra.conf neon-ultra-*.service neon-ultra-*.timer pi-star@<hotspot>:/tmp/neon-ultra/
ssh -t pi-star@<hotspot> sudo sh /tmp/neon-ultra/neon-ultra-install.sh
```

It looks whether the hotspot runs WPSD or Pi-Star, and asks only if it cannot tell. Then it installs the helper, its maps, the settings
with the fields of Neon-Ultra, the last callers, the linked modes, the time zone and the name on the boot page, and starts them. Settings in
`/etc/neon-ultra.conf` that are there already stay as they are. On Pi-Star it makes the card writable for that and read-only again
afterwards. On Pi-Star OS it stops and changes nothing, see [WPSD or Pi-Star](#wpsd-or-pi-star). `--host wpsd` or `--host pistar`
says it yourself.

After it, go on with step 3 and step 4. The rest of this guide is the same by hand.

## 1. Copy the files

On your computer, in the folder of this file:

```
scp neon-ultra neon-ultra.conf neon-ultra.service pi-star@<hotspot>:/tmp/
ssh pi-star@<hotspot>
```

Everything from here on is typed on the hotspot.

## 2. Install the helper

```
sudo install -m 755 /tmp/neon-ultra /usr/local/sbin/neon-ultra
sudo install -m 600 /tmp/neon-ultra.conf /etc/neon-ultra.conf      # the first time only, it replaces your settings
sudo neon-ultra check
```

`check` changes nothing. It should look like this:

```
settings:          /etc/neon-ultra.conf
hotspot:           WPSD Palisade
links by:          the dashboard
answers go to:     /dev/ttyNextionDriver
maps:              number 40001
location:          41.71, -72.73, Newington, US, CT
time zone:         EST, -300 minutes from UTC
clock:             the driver writes local time, the date as mdy
dashboard:         https://localhost answers
login:             none
D-STAR:            on, linked to REF001 C
YSF:               on, not linked
...
```

- **hotspot**: what it runs, see [WPSD or Pi-Star](#wpsd-or-pi-star). If it is not known, set `[host] Kind`.
- **answers go to**: the port the texts for the screen are written to. If it is wrong or does not exist, set `[screen] Port` in
  `/etc/neon-ultra.conf`.
- **maps**, **location**: see [The map of a caller](#the-map-of-a-caller). `map of a caller: NONE` says what is missing for it; all the
  rest works without.
- **dashboard**: if it does not answer at `https://localhost`, on Pi-Star `http://localhost`, set `[api] Url`.
- **does not say what is linked**: linking works all the same, but the screen then says `SENT ...` instead of the name.

## 3. Try it without a tap

```
sudo neon-ultra say HELLO                      # HELLO on the home page of the screen, for eight seconds
sudo neon-ultra -n link dstar REF030 C         # shows what the dashboard would get, and sends nothing
sudo neon-ultra -v link dstar REF030 C         # links; take a reflector you want
sudo neon-ultra status dstar
sudo neon-ultra -v unlink dstar
```

If the dashboard answers `LOGIN REFUSED`, put its login into `/etc/neon-ultra.conf`, `[api] User` and `Password`. The file must
stay readable for root only (`-rw-------`), as step 2 has made it.

Do not go on before linking works here. `sudo neon-ultra --help` lists the commands of the other modes.

## 4. Let the screen do it

Open the log, then tap the D-STAR tile on the home page of the screen:

```
journalctl -t neon-ultra -f
```

If `tap: status dstar` appears in it and the screen shows what is linked, you are done. If not, there are three ways. If `check` says
`answers go to: mqtt://...`, it is 4c. Otherwise **try 4a first.**

### 4a. The driver of the screen runs the command

This is for hotspots with a driver between MMDVMHost and the screen (NextionDriver). It also runs `sudo reboot` for themes with a
RESTART button. WPSD lets the buttons of the screen run only what is on a list, the whitelist for screen buttons. Put this on it:

```
sudo neon-ultra tap
```

All commands of the theme begin with that; what follows is the mode and the reflector, so there are too many to list them one by
one. If your list takes only whole commands, use 4b.

### 4b. The proxy takes the command off the line

This works without the list, and without a driver. `neon-ultra proxy` sits between the screen and whatever uses it now, takes
out the commands that begin with `sudo neon-ultra tap`, and passes everything else on unchanged, in both directions.

1. Find the port of the screen:

   ```
   grep -A8 '^\[Nextion' /etc/mmdvmhost
   ```

   With a driver, `[Nextion]` has `Port=/dev/ttyNextionDriver`, and the port you need is the one in `[NextionDriver]`. Without a
   driver it is the one in `[Nextion]`. If that says `modem`, the screen is connected to the radio board and has no port of its
   own: then only 4a is possible.

2. Stop what uses the port. A name your hotspot does not have gives an error; that does not matter.

   ```
   sudo systemctl stop mmdvmhost
   sudo systemctl stop nextiondriver
   ```

3. In `/etc/neon-ultra.conf`, write that port into `[proxy]`, for example:

   ```
   [proxy]
   Screen=/dev/ttyUSB0
   ```

4. In `/etc/mmdvmhost`, write `/dev/ttyNeonUltra` in its place, on the line where you found it. **Note down what was there.**

5. Start the proxy, and then the others:

   ```
   sudo install -m 644 /tmp/neon-ultra.service /etc/systemd/system/neon-ultra.service
   sudo systemctl daemon-reload
   sudo systemctl enable --now neon-ultra
   sudo systemctl start nextiondriver
   sudo systemctl start mmdvmhost
   ```

If the screen stands still after you have saved the settings in the dashboard, look at `/etc/mmdvmhost` first: the dashboard may have put
another port there.

### 4c. A WPSD with MMDVM-Display

That driver, in WPSD since 2026.12, runs no commands. It hands them to the MQTT broker of the hotspot, where `neon-ultra-taps` picks up
those that are for `neon-ultra`. On your computer:

```
scp neon-ultra-taps neon-ultra-taps.service pi-star@<hotspot>:/tmp/
```

On the hotspot, and again after every new version of `neon-ultra-taps`:

```
sudo install -m 755 /tmp/neon-ultra-taps /usr/local/sbin/neon-ultra-taps
sudo install -m 644 /tmp/neon-ultra-taps.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neon-ultra-taps
sudo systemctl restart neon-ultra-taps
```

## Restart buttons

The page Info has two buttons that restart a service of the hotspot, not the hotspot itself: Restart Display and Restart Radio. Each needs two
taps within five seconds. They do not need `neon-ultra`, but a driver between MMDVMHost and the screen (NextionDriver), as in 4a; the proxy of
4b passes them on. On WPSD put both commands on the whitelist for screen buttons, exactly like this:

```
sudo sh -c 'sleep 1; systemctl restart nextiondriver' &
sudo systemctl restart mmdvmhost
```

After Restart Display the screen should be dark for about 2 seconds, then the boot page comes again.

## Last callers

The page **Comms** of LCARS Ultra, and the last caller and the page **Callers** of Neon-Ultra, stay empty until something on the hotspot
fills them. `neon-ultra lastheard` does: every 10 seconds it asks the dashboard who was heard last, leaves out your own callsign
and writes the four newest on the screen. For LCARS Ultra this section is all you need; the steps above are for Neon-Ultra.

1. On your computer, in the folder of this file:

   ```
   scp neon-ultra neon-ultra.conf neon-ultra-lastheard.service neon-ultra-lastheard.timer pi-star@<hotspot>:/tmp/
   ssh pi-star@<hotspot>
   ```

2. On the hotspot:

   ```
   sudo install -m 755 /tmp/neon-ultra /usr/local/sbin/neon-ultra
   sudo install -m 644 /tmp/neon-ultra-lastheard.service /tmp/neon-ultra-lastheard.timer /etc/systemd/system/
   ```

3. **Only for Neon-Ultra:** install `/etc/neon-ultra.conf` as in step 2 further up, if you do not have it yet, and add this to it. Without it
   the fields of LCARS Ultra are written.

   ```
   [lastheard]
   call=MMDVM.lc1, c{i}
   name=MMDVM.lc2, n{i}
   country=MMDVM.lc3, k{i}
   flag=f{i}
   age=a{i}
   mode=m{i}
   target=r{i}
   ```

4. Open the page on the screen, and try it once. It prints what it writes:

   ```
   sudo neon-ultra -v lastheard --once
   ```

5. Let it run, now and after every start of the hotspot:

   ```
   sudo systemctl daemon-reload
   sudo systemctl enable --now neon-ultra-lastheard.timer
   ```

6. See whether it does. The log gets a line when the callers change or something is wrong, not every 10 seconds:

   ```
   systemctl status neon-ultra-lastheard.service
   journalctl -t neon-ultra -n 20
   ```

- **The list is empty when the page opens**, for up to 10 seconds: the screen forgets it when the page closes. For a shorter wait
  change `--loop 10` in the service, 5 is the least; then `sudo systemctl daemon-reload` and
  `sudo systemctl restart neon-ultra-lastheard.service`.
- **`last callers: nobody`**: the dashboard has nobody in its list, or only you.
- **Two wrong characters in place of a letter like ó or ł**: the screen still has an Neon-Ultra from before 2026-12-30. This `neon-ultra`
  sends names with their accents, so install the newer `Neon-Ultra-3.5.tft` as well.
- **No country, state or flag**: the dashboard did not send them for this caller, or the theme has no flag for the country.
- **Last Callers of Neon-Ultra has no flags and no countries at all**: your `/etc/neon-ultra.conf` is from before 2026-12-31. In
  `[lastheard]` the line `country=MMDVM.lc3` must become `country=MMDVM.lc3, k{i}`, and `flag=f{i}` must be there as well. The
  installer leaves settings that are there as they are.
- A change in `/etc/neon-ultra.conf` counts from the next round. After a new version of `neon-ultra`, restart the service.

To take it off again:

```
sudo systemctl disable --now neon-ultra-lastheard.timer
sudo systemctl stop neon-ultra-lastheard.service
sudo rm -f /etc/systemd/system/neon-ultra-lastheard.service /etc/systemd/system/neon-ultra-lastheard.timer
```

## The map of a caller

A tap on a row of Last Callers opens the page **Map** of Neon-Ultra: your hotspot and the caller with an arc between them, both towns, the
distance, and where on the Earth it is day and night at this moment. The screen has the maps; the helper finds out where the caller is and
what belongs where. It needs steps 1, 2 and 4 from the top, the [Last callers](#last-callers) and, for the exact place, the internet.

1. On your computer, in the folder of this file:

   ```
   scp neon-ultra neon-ultra-maps.json pi-star@<hotspot>:/tmp/
   ssh pi-star@<hotspot>
   ```

2. On the hotspot:

   ```
   sudo install -m 755 /tmp/neon-ultra /usr/local/sbin/neon-ultra
   sudo mkdir -p /usr/local/share
   sudo install -m 644 /tmp/neon-ultra-maps.json /usr/local/share/neon-ultra-maps.json
   ```

3. Try it without a tap. This says in words what the map of the first row would show:

   ```
   sudo neon-ultra caller 1
   ```

- **Your hotspot** is where its own settings say: `Latitude`, `Longitude` and `Location` in the section `[Info]`, which you fill in on the
  dashboard. A grid square in `Location` will do as well. Without any of these the page says `SET YOUR LOCATION`.
- **The caller** is where HamDB (api.hamdb.org) says, or if it does not know, callook.info, which has only the USA. Both are free and need no
  account. They get the callsign, and nothing about you but what every server sees, the internet address of your hotspot. An answer counts
  for a day; it is kept in `/run/neon-ultra-places.json`, which is gone after a restart. `[globe] hamdb` and `[globe] callook` take another
  address, or `off`.
- **`~` before the town and the distance, and a ring with gaps**: nobody knows the exact place. The caller is then shown in the middle of the
  state or the country the dashboard names, and the distance is rounded.
- **Which map**: the globe if you are in two countries. In the USA and Canada the whole country with its states if you are in two of them, and
  the state or province alone if you are in the same. In any other country always that country alone.
- **Clocks** below the towns are there only if it is another time at the caller's than at yours. In a country with several time zones the
  exact place must be known for that.
- **Miles** if your hotspot is in the USA, the United Kingdom or Liberia, kilometres elsewhere. `[globe] units` says it outright: `mi` or `km`.
- **`UPDATE HELPER`**: the screen and the helper are not of the same version. `neon-ultra`, `neon-ultra-maps.json` and the `.tft` on the
  screen belong together, so install all three from the same release.

To take it off again:

```
sudo rm -f /usr/local/share/neon-ultra-maps.json
```

Then the page says `NO MAPS`.

## Linked modes

On the home page of Neon-Ultra a light circles on the tile of every mode that is linked. The hotspot does not tell the screen which modes
those are, so `neon-ultra linked` does: every 30 seconds it asks the gateways, the same way as `neon-ultra status`, and writes the
answer into a hidden field for each mode, `MMDVM.lnkDStar`, `MMDVM.lnkDMR`, `MMDVM.lnkYSF`, `MMDVM.lnkP25`, `MMDVM.lnkNXDN` and
`MMDVM.lnkM17`: `ON`, or nothing. Without this no tile has a light; they keep their colours. It needs steps 1 and 2 from the top,
but not step 4.

1. On your computer, in the folder of this file:

   ```
   scp neon-ultra neon-ultra-linked.service neon-ultra-linked.timer pi-star@<hotspot>:/tmp/
   ssh pi-star@<hotspot>
   ```

2. On the hotspot, install them and try it once. It prints which modes are linked, and their tiles light up:

   ```
   sudo install -m 755 /tmp/neon-ultra /usr/local/sbin/neon-ultra
   sudo install -m 644 /tmp/neon-ultra-linked.service /tmp/neon-ultra-linked.timer /etc/systemd/system/
   sudo neon-ultra linked
   ```

3. Let it run, now and after every start of the hotspot:

   ```
   sudo systemctl daemon-reload
   sudo systemctl enable --now neon-ultra-linked.timer
   ```

- **D-STAR, YSF, P25, NXDN, M17**: linked to a reflector, a room or a talkgroup. A mode that is switched off, or whose gateway
  does not say, has no light; `sudo neon-ultra check` shows what each one says.
- **DMR**: your hotspot has a static talkgroup on BrandMeister. BrandMeister is asked at the start and then every tenth round,
  every five minutes, because it is not on the hotspot. For other networks nobody can tell, so the tile has no light.
- **POCSAG** has nothing to link, so its tile never has a light.
- LINK, UNLINK and **Unlink Reflector** on the screen change the lights at once.
- If you stop the service, the lights stay as they are until the screen is switched off.

To take it off again:

```
sudo systemctl disable --now neon-ultra-linked.timer
sudo systemctl stop neon-ultra-linked.service
sudo rm -f /etc/systemd/system/neon-ultra-linked.service /etc/systemd/system/neon-ultra-linked.timer
```

## Time zone

The clock of Neon-Ultra shows local time with its zone, and UTC. The driver of the screen sends only one of them, and does not say which. So
`neon-ultra timezone` tells the screen, every 30 seconds, what the operating system of the hotspot knows. Daylight saving time is on the
screen within a minute after it begins or ends, and a place that has none simply never changes. There is no time zone in the theme.
It needs steps 1 and 2 from the top, but not step 4.

| Variable of the screen | |
|---|---|
| `MMDVM.tz_off` | minutes that local time is ahead of UTC now, `-420` for MST |
| `MMDVM.tz_src` | what the driver of the screen writes: `1` local time, `2` UTC |
| `MMDVM.tz_ord` | its date: `1` month first, `2` day first, `3` year first, `0` not known |
| `MMDVM.tz_abbr` | the abbreviation, `MST`; it comes last |

`tz_src` and `tz_ord` come from `UTC` and `DateFormat` in `/opt/wpsd/etc/config/MMDVM-Display.ini`, or if there is no such file from
`/etc/mmdvmhost`. **These files are only read. Leave them as they are shipped**: WPSD watches them, and the screen can read the clock
as it comes, with AM and PM and in UTC.

Where the time zone itself comes from depends on what the hotspot runs. The helper finds that out, there is nothing to set:

| The hotspot runs | Its time zone | What the helper does |
|---|---|---|
| Pi-Star, or the classic WPSD | its dashboard sets the system to it; `/etc/timezone` has its name | only reads it |
| WPSD Palisade | is set on its dashboard, *Preferences > Time*, which writes it into `/opt/wpsd/etc/config/clock.env`, as `TZ=America/Denver`. The system itself is on UTC | sets the system to it, by `timedatectl set-timezone` |

WPSD Palisade puts its system back on UTC at every start. So the helper looks after it in every round: every 3 seconds in the first two
minutes, then every 30. From then on all that goes by the time of the system is in local time as well, such as `date`, `cron` and the times in
`journalctl`. The log, `journalctl -t neon-ultra`, says what was done:

| In the log | Meaning |
|---|---|
| `time zone: set the system to America/Denver (WPSD's clock.env)` | done. Once after each start, and when you choose another zone on the dashboard |
| `time zone: cannot set the system to America/Denver (WPSD's clock.env): ...` | the reason follows; the screen then shows UTC twice. `sudo neon-ultra check` says `NOT YET America/Denver` as long as that is so |
| neither, and the screen shows UTC twice | the dashboard has no time zone, or one this system does not know; choose yours under *Preferences > Time* |

1. On your computer, in the folder of this file:

   ```
   scp neon-ultra neon-ultra-timezone.service neon-ultra-timezone.timer pi-star@<hotspot>:/tmp/
   ssh pi-star@<hotspot>
   ```

2. On the hotspot, install them and try it once. It prints the zone, and the clock on the screen is right a second later:

   ```
   sudo install -m 755 /tmp/neon-ultra /usr/local/sbin/neon-ultra
   sudo install -m 644 /tmp/neon-ultra-timezone.service /tmp/neon-ultra-timezone.timer /etc/systemd/system/
   sudo neon-ultra timezone
   ```

3. Let it run, now and after every start of the hotspot:

   ```
   sudo systemctl daemon-reload
   sudo systemctl enable --now neon-ultra-timezone.timer
   ```

- **Another zone** in the settings of the hotspot is on the screen within a minute as well.
- `neon-ultra-host.service` writes the zone too, in the first two minutes, so the clock is right when the home page opens. On WPSD Palisade it
  sets the system as well, even before the screen has a port.
- **Without this** the screen shows what it can know. A clock with AM or PM is taken for UTC: the row UTC shows it, and the corner stays
  empty. One with 24 hours is taken for local time: the corner shows it without a zone, and the row UTC stays empty.
- **After Restart Display** it takes up to 30 seconds until the zone is there again.
- In a language without AM and PM, German for one, `%p` is empty and nobody can tell morning from evening in the clock as it is shipped.

To take it off again:

```
sudo systemctl disable --now neon-ultra-timezone.timer
sudo systemctl stop neon-ultra-timezone.service
sudo rm -f /etc/systemd/system/neon-ultra-timezone.service /etc/systemd/system/neon-ultra-timezone.timer
```

WPSD Palisade is back on UTC after its next start, but only if `neon-ultra-host.service` is off too, see
[WPSD or Pi-Star](#wpsd-or-pi-star).

## WPSD or Pi-Star

Neon-Ultra runs on both. The boot page says `Detecting MMDVM...` until `neon-ultra` has written what the hotspot runs, and Info then names it
in the credits. The helper writes one field for both, `WPSD.host`; the boot page is called WPSD on every hotspot.

| The hotspot has | It runs | Links go through |
|---|---|---|
| `/etc/pistar-os-release` | Pi-Star OS | nothing, see below |
| `/etc/wpsd-os-release` (since 2026.12), `/etc/WPSD-release` or `/usr/local/sbin/wpsd-version`, and its dashboard answers `/api/v1/status` with `app` WPSD and a `ui_build` | WPSD Palisade | the dashboard, `/api/v1/manage/<mode>/link` |
| one of the same three files, without that answer | WPSD | the dashboard, and if it does not know the request, as on Pi-Star |
| `/etc/pistar-release` | Pi-Star | the gateways, on the port in `[Remote Commands]` of their settings, 6073 to 6076; D-Star by `remotecontrold` |

They are looked for in this order. If there is none of these files, the answer of the dashboard decides, and if that says nothing, the
page keeps looking; set `[host] Kind` then. The host name of the hotspot is not used: `pi-star` is found on more than one of them.

`neon-ultra linked` writes the name every 30 seconds. But it starts 45 seconds after the hotspot, and then the boot page may be closed. For
the name on that page:

```
sudo install -m 644 /tmp/neon-ultra-host.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now neon-ultra-host.service
```

`sudo neon-ultra host` does it once and prints the name.

- **Pi-Star** keeps its card read-only. By hand, type `sudo mount -o remount,rw /` before you install something, and
  `sudo mount -o remount,ro /` afterwards.
- **YSF on Pi-Star**: a DG-ID cannot be sent this way; it is left out, and the log says so.
- **Last callers on Pi-Star** come from `/api/last_heard.php`. That has no names and no countries, so the helper asks HamDB for them, once a
  day for each callsign. Without the internet, or with `[globe] hamdb` off, they stay empty.
- **An old WPSD** may have no list of callers for the helper. Then the log says `NO SUCH API`, and Callers stays empty.
- **Pi-Star OS** (beta) is not supported yet; full support is planned. It is another system than Pi-Star: Alpine with OpenRC instead of
  systemd and without Python, its settings are kept by its own service, the MCP, and not in `/etc/mmdvmhost`, its gateways are linked over
  MQTT only, and an update puts back what has been installed. So `neon-ultra-install.sh` stops there and changes nothing, and the helper says
  `NOT ON THIS OS`. The theme itself works, the boot page with `Detecting MMDVM...`.

To take it off again:

```
sudo systemctl disable --now neon-ultra-host.service
sudo rm -f /etc/systemd/system/neon-ultra-host.service
```

## What the screen says

| Text | Meaning |
|---|---|
| `REF030 C`, the name of a room, a number | linked to this |
| `SENT REF030 C` | the dashboard has taken it, but after 6 seconds the link was not up, or the gateway does not say |
| `NOT LINKED` | linked to nothing |
| `STILL REF030 C` | the dashboard has taken UNLINK, but after 6 seconds this was still linked |
| `NOT KNOWN` | the gateway does not say what is linked |
| `UNLINKED` | home page: all modes that were linked are unlinked, but for DMR |
| `D-STAR UNLINKED`, `M17 UNLINKED` | home page: this one mode is unlinked |
| `2 MODES LINKED` | home page: several modes are linked and it is not clear which was heard last; unlink one from its page |
| `NO CALLER` | UNLINK on the page of a mode came without the mode; or map: nobody is in this row any more |
| `CANNOT UNLINK` | this mode has nothing to unlink |
| `FAILED: YSF`, `FAILED: 2 MODES` | home page: for these it did not work; the log says why |
| `NO ANSWER` | the screen has waited 20 seconds for `neon-ultra`; see below |
| `D-STAR IS OFF` | the mode or its network is switched off on this hotspot |
| `NOT A REFLECTOR`, `NO SUCH TALKGROUP` | there cannot be one with this name or number |
| `NO CONNECTION` | the dashboard, or BrandMeister, cannot be reached |
| `LOGIN REFUSED` | a login or a key is missing or wrong |
| `NO SUCH API` | the dashboard does not know the request; perhaps it is too old |
| `CHECK THE URL` | the dashboard sends us elsewhere; put the address it names in the log into `[api] Url` |
| `REMOTE IS OFF` | Pi-Star: the gateway takes no commands; its settings need `Enable=1` in `[Remote Commands]` |
| `GATEWAY IS OFF` | Pi-Star: the gateway of this mode does not run, or does not answer |
| `NO D-STAR GATEWAY` | Pi-Star: `remotecontrold` or the settings of ircDDBGateway are not there |
| `NOT ON THIS OS` | Pi-Star OS: linking from the screen does not work there yet |
| `REQUEST REFUSED` | the dashboard, the D-Star gateway, or BrandMeister, has said no; the log has its reason |
| `CHECK THE CONF` | a mistake in `/etc/neon-ultra.conf`; the log says where |
| `UNKNOWN COMMAND` | the theme on the screen and `neon-ultra` are not of the same version |
| `HELPER FAILED` | a mistake in `neon-ultra` itself; the log has the details |
| `NO MAPS` | map: `/usr/local/share/neon-ultra-maps.json` is missing or cannot be read; see [The map of a caller](#the-map-of-a-caller) |
| `PLACE NOT KNOWN` | map: neither the registries nor the dashboard say in which country this caller is |
| `SET YOUR LOCATION` | map: the hotspot has no latitude or longitude in its settings; put them in on its dashboard |
| `UPDATE HELPER` | map: `neon-ultra`, `neon-ultra-maps.json` and the theme on the screen are not of the same version |

DMR has no reflectors, so its page works differently:

| Text | Meaning |
|---|---|
| `TG 3100 ON BM` | is a static talkgroup of your hotspot on BrandMeister now. **It stays one**, after a restart too, until you tap UNLINK or remove it at BrandMeister |
| `TG 3100 REMOVED` | is none any more |
| `TG 91 3100` | your static talkgroups; `+`: there are more |
| `NO STATIC TG` | there are none |
| `KEY UP TG 3100` | on other networks nobody but your radio can link: key up on this talkgroup |
| `NO BM API KEY` | put your key from BrandMeister SelfCare into the dashboard, or into `[dmr] Key` |
| `HOTSPOT NOT ON BM` | BrandMeister is not switched on in the settings for DMR |

The slot counts for hotspots with two frequencies only. **Unlink Reflector** on the home page leaves DMR alone.

## If something does not work

```
journalctl -t neon-ultra -n 50
```

- **`NO ANSWER`, and no `tap:` in the log**: the command does not reach the helper. Go through step 4 again. See also whether the
  driver may use `sudo`. The first line shows as whom it runs; put that name into the second:

  ```
  ps -eo user,args | grep -i '[n]extion'
  sudo -u <name> sudo -n neon-ultra tap status dstar
  ```

  The second prints nothing if all is well. If it says that a password is required, allow this one command and no other:

  ```
  echo '<name> ALL=(root) NOPASSWD: /usr/local/sbin/neon-ultra tap *' | sudo tee /etc/sudoers.d/neon-ultra
  sudo chmod 440 /etc/sudoers.d/neon-ultra
  sudo visudo -c
  ```

- **`NO ANSWER` on the map of a caller only**: `neon-ultra` is from before 2026-12-31 and does not know this command, or after step 4c
  `neon-ultra-taps` is. Install the new ones, and `neon-ultra-maps.json`.
- **`NO ANSWER`, but there is a `tap:`**: the answer goes to the wrong port. The line `screen ...` in the log shows which; the right one
  belongs into `[screen] Port`.
- **`NO SCREEN` in the log**: that port does not exist, or cannot be opened.
- **The dashboard wants another form of request**: `[body]` in `/etc/neon-ultra.conf` has what it gets for each mode. `-n` shows it without
  sending it.

The helper does only what is listed here. A name must look like one of a reflector, a room or a talkgroup, or it is refused, and nothing the
screen sends can become an option or another command. No password and no key is written to the log.

## After an update of the hotspot

Updates look after `/usr/local/sbin` themselves. If the screen says `NO ANSWER` after one, run `sudo neon-ultra check`; if the command is
not there any more, do step 2 again, without its second line.

## Take it off again

After 4b, first put the old port back into `/etc/mmdvmhost`, then:

```
sudo systemctl disable --now neon-ultra
sudo systemctl restart nextiondriver
sudo systemctl restart mmdvmhost
```

After 4c:

```
sudo systemctl disable --now neon-ultra-taps
sudo rm -f /usr/local/sbin/neon-ultra-taps /etc/systemd/system/neon-ultra-taps.service
```

In any case:

```
sudo rm -f /usr/local/sbin/neon-ultra /etc/neon-ultra.conf /etc/sudoers.d/neon-ultra /etc/systemd/system/neon-ultra.service
sudo rm -f /usr/local/share/neon-ultra-maps.json
```

and take `sudo neon-ultra tap` and the two restart commands off the whitelist.

## Not tried on a hotspot yet

`test_fb2_panel.py` runs the helper against a pretended hotspot, and `tools/test_select.py` lets the simulated screen and the helper talk to
each other. A real one has to show the following. The step in brackets is where you will see it.

- That the dashboard takes the request without a login from the hotspot itself, and what it answers when it refuses. (2, 3)
- For YSF, that it wants the number as `YSF12345` or `FCS00290`, and the DG-ID as `dgid`. If not: `[body] ysf`. (3)
- That the gateways of YSF, P25, NXDN and M17 answer the question `host` on their ports for remote commands, 6073 to 6076, and what the
  logs of P25, NXDN and D-STAR look like. If not, the link comes up, but the screen says `SENT ...`. (2, 3)
- That a text written to `/dev/ttyNextionDriver`, or to the port of the screen itself, arrives there while the hotspot writes too. (3)
- That the driver runs our command like `sudo reboot`, and how the whitelist wants it written. (4a)
- The names `mmdvmhost` and `nextiondriver` of the services, and the places of the files in `/etc`. (4b)
- The time zone: that `UTC` and `DateFormat` are named so in `MMDVM-Display.ini`, and that the locale of our service is that of the
  driver, which decides what `%x` looks like. `sudo neon-ultra check` says what it has made of them. (Time zone)
- WPSD Palisade: that the driver of the screen notices by itself that the system has another time zone now. If the clock is still wrong two
  minutes after the log says `set the system to`, start the driver again, by **Restart Display** on Info. (Time zone)
- The two restart buttons on Info: that the driver runs their commands, that the whitelist takes the first one with its quotes and `&`,
  and that the driver comes back after it. (Restart buttons)
- What the entries of `/api/v1/mqtt/lastheard` look like: the list was empty when we looked. Open are whether it sends `Country` and
  `State`, under these names, and the form of `Start`; without a time zone it is taken as UTC. (Last callers, 4)
- WPSD Palisade: that `/api/v1/status` has a `ui_build` there and an old WPSD does not. (`sudo neon-ultra host`)
- Pi-Star: the commands are those its own dashboard sends, read in the sources of Pi-Star and of the gateways, not tried. The same goes for
  `remotecontrold`, which finds its password only as root. (3)
- The map of a caller: that its texts arrive whole, also through MMDVM-Display. One of them is not ASCII, the codes of the map in UTF-8. And
  how long the real screen takes to draw it. (tap on a row of Last Callers)
- That the name comes while the boot page is still open, also with a driver of the screen that has not started yet. (restart the hotspot)
- BrandMeister: its API version 2 with the key in `/etc/bmapi.key`, and slot 0 for hotspots with one frequency. (tap on DMR)
