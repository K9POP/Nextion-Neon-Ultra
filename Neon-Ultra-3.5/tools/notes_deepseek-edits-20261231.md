# DeepSeek edits 2026-12-31 (while the Claude 5h window was used up) — for Claude to read first

State on arrival: commit d569236 (WIP chunk 2 globe, Claude stopped at 90% of the window) + 0756f77 CHECKLIST.
On d569236 the host tests were FAILING (2): test_the_guide_explains_every_answer and test_flags.
After the edits below: `host/test_fb2_panel.py` **68 OK**, `host/test_fb2_host.py` **20 OK**,
`tools/run_tests.py` **437 passed, 0 failed** (362 s), `nxwright check source` **0 errors, 0 warnings**.
No tft was rebuilt or flashed after these edits.

## What was changed (all in host/, commit "local fixes ..." right after d569236)

1. **Flag list parse (was failing test_flags: 'Türkiye' -> 19 != 238).**
   `COUNTRIES` regex `(\d+) (\S+) ([^;]+)` in `host/neon-ultra` -> `(\d+)\s+(\S+)\s+([^;]+)`.
   The FLAG_LIST lines wrap after the number (`238\nTR TURKEY, …`) so entries lost to newlines were
   dropped; now flag_of("Türkiye")/("Turkey") = 238, Korea 214, Cote d'Ivoire 124, Netherlands 231, USA 246.

2. **INSTALL.md "What the screen says" table** — 3 new rows for the WIP Problem() say values:
   `NO MAPS`, `PLACE NOT KNOWN`, `SET YOUR LOCATION` (test_the_guide_explains_every_answer needs every
   Problem() text to be in the guide).

3. **Installer now installs the maps file** (was never done by the WIP): `neon-ultra-install.sh` does
   `mkdir -p $root/usr/local/share` and, if `neon-ultra-maps.json` is next to it,
   `install -m 644 … $root/usr/local/share/neon-ultra-maps.json` (that is `MAPS` in neon-ultra).
   Missing file = warning line, not a stop. Test `host/test_fb2_host.py` FILES list updated to match.

4. **US date order (Captain 12-31: USA = M/D/YY, everyone else D/M/YY).**
   - `US_ZONES` set + `hotspot_american(settings)` (reads `<root>/etc/timezone`, falls back to the
     `/etc/localtime` symlink realpath; Pi-Star has /etc/timezone = America/Denver).
   - `date_order(form, settings=None)` — with settings: `[clock] Order` (mdy/dmy/ymd) if set, else
     `mdy` when the hotspot is in a US zone, else the old locale-derived order. One-arg call keeps old
     locale behaviour (existing test untouched).
   - `show_timezone()` and the `check` line now pass settings.
   - `host/neon-ultra.conf`: new commented `[clock]` section with `#Order=`.
   - new test `test_the_date_goes_month_first_in_the_usa`.

5. **Last-caller name / state / country from HamDB on Pi-Star** (Captain: "last caller doesn't show name
   or country or flag"; Pi-Star /api/last_heard.php has no name/country keys).
   - `CALLERS` cache `/run/neon-ultra-callers.json` (200 entries, a day), `from_hamdb_name(answer)`
     (fname + name -> `person()`, state, country) and `asked_name(settings, call)` — same cache pattern as
     `looked_up()`, url from `[globe] hamdb` (REGISTRIES["hamdb"]), "off" skips.
   - `caller(entry, now, settings=None)`; when settings given, call present, name or country empty **and
     `marked(settings) == PISTAR`** (this condition is deliberate: keeps the unit tests from hitting the
     network — their Hotspot root has no release file) -> look up the home call (`re.split` on non
     alnum, longest part with a digit) and fill name/state/country, `flag_of(country)` then works.
   - `last_callers()` passes settings through.
   - a failed/timeout lookup is cached as an empty result for the day, like a miss (later: do not cache errors).
   - NOT yet tested against the live Pi-Star 10.0.0.146 (VE9LS -> Lorne Sutton, NB, Canada from HamDB).

6. **EAGAIN retry in `send()`** (Pi-Star log had occasional
   `NO SCREEN: /dev/ttyNextionDriver: [Errno 11] Resource temporarily unavailable` when several helpers
   wrote at once): the non-blocking write now loops on `BlockingIOError` (0.02 s sleeps, up to 3 s total,
   then raises "the port did not take all of it") instead of failing on the first EAGAIN.

7. **`host/k9pop-nextion-helper.sh`** added (Captain's name for it; "runs on the computer" script that asks
   the hotspot IP, whether the password is still the default raspberry, detects WPSD/Pi-Star on the box
   via release files, copies the host files to /tmp/k9pop-nextion-helper, runs `*-install.sh --host …`,
   prints check, installs `-taps` on WPSD). It uses SSH_ASKPASS (SSH_ASKPASS_REQUIRE=force) + one
   ControlMaster connection. Tested live on the Pi-Star box (10.0.0.146) with the pre-rename fb2-panel
   set; not yet with the neon-ultra named set. `test_for_any_operator` now skips this one file (its name
   contains K9POP; it is not installed on the hotspot).

## Still open for Claude / next pass

- **Chunk 2 globe screen is unfinished** (Claude's own WIP): the helper grew a globe/Map page stack —
  read host/neon-ultra lines ~1280-1560 (maps, places, zone_of, distance_text, caller_place, …) and
  tools/fb2_earth.py / fb2_map.py / tools/maps. Check whether the Map page is really wired in
  apply_fb2.py/source, whether auto-build + nxwright compile of the WIP produce a good tft (nothing was
  compiled after d569236), and add tests for the new globe functions (there are none yet).
- **Document in INSTALL.md**: the `[globe] units` (mi/km), `[globe] hamdb` / `[globe] callook` options,
  the Map/caller-detail screen, `[clock] Order`. (settings in backticks `[section] option` in INSTALL.md
  are checked to exist in neon-ultra.conf by test_the_guide_explains_every_answer.)
- **Verify on Pi-Star 10.0.0.146** (still on the pre-rename fb2-panel set + the 7ca78cb3 tft):
  last-caller name/country via HamDB; date should flip to M/D/YY now (timezone America/Denver).
  The box: D-Star enabled (module H, ircddbgateway + repeaterBand1=H), DMR + YSF enabled (SelfOnly=0),
  M17 enabled but stock Pi-Star MMDVMHost has no M17 (0 M17 strings) — needs the M17-Project fork build.
  Modem Hardware=mmdvmhsdualhatgpio, ScreenLayout=3, IdleBrightness=100.
- Rename phase 2 (folders fb2-3.5 -> Neon-Ultra-3.5, tools/fb2_*.py module names), other sizes, push.

## Added 15:50 MST — WPSD Palisade last callers showed the OLDEST caller (N4LSP) instead of the newest (M0JBF)
- Cause: Palisade's `/api/v1/mqtt/lastheard` list has the time in `timestamp` (Pi-Star: time_utc, classic WPSD:
  start). `begun()` did not know it -> moment() None -> all sort keys 0 -> newest_first() kept the API's
  ascending order -> row 1 was the oldest of the returned window (and the list looked stale).
- Fix: `begun()` returns `entry.get("start") or entry.get("time_utc") or entry.get("timestamp") or entry.get("ended_at")`.
- Test: test_the_mqtt_list_of_palisade (LastHeard class, 18 tests OK).
- Live check of the API from Kai (no login needed): curl -k "https://10.0.0.146/api/v1/mqtt/lastheard?limit=5"
  -> newest 5, ascending order, caller {name, city, state, country, country_code} nested under "caller".
