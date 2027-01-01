# fb2 — "Digital Hotspot" dashboard, page notes

fb2 follows the reference picture `ref-fb2.jpg`. It shows the same fields as fb1 and is built on
the same kit. The fields of the host, the build commands, the RSSI bar and the traps are described in
`fb1/tools/fb_notes.md`; they hold for fb2 as well. Its chapter on the lights of the top box does not:
fb2 has lights of its own, see the entries of 2026-12-28 below. This file is about what is different.

**Tested on glass:** only the 3.5" panel (NX4832K035), and only the version before the rework of
December 2026. The rework was written without running it; see `FB-REWORK-REPORT.md`. The size folders
are drafts until somebody has built them.

## Files

| File | What it does |
|---|---|
| `fb2_plate.py` | the pages of fb2, on the kit in `fb1/tools` |
| `fb2_fx.py` | the lights on the borders, neon tubes; the atlas, the checks, the previews and GIFs, `run()` |
| `fb2_clock.py` | local date and time, time zone and UTC row, from `t2` and what the helper says about the zone: the panel code and its mirror `cells()` |
| `fb2_driver.py` | what the driver of the screen writes and the theme does not show: `S0`, `cpuload`, `msg1`, `msg2`, readings on the pages that open while it is idle |
| `fb2_trials.py` | the lettering in steel and the neon texts of all pages; run on its own it writes close-ups, `trial-*` |
| `fb2_fonts.py` | the letters of Europe for the fonts of the kit, and the `.zi` files of all fonts |
| `fb2_globe.py` | the turning globe with the light behind it |
| `fb2_select.py` | the selectors: what each mode lets you choose, the panel code, the commands for the hotspot |
| `fb2_host.py` | WPSD or Pi-Star: the field on the boot page, the line on Info and its panel code |
| `fb2_restart.py` | the buttons Restart Display and Restart Radio on Info: words, commands, the panel code for two taps |
| `fb2_map.py` | the page Map, where a caller is: what the helper writes, the panel code, the fonts of the arc, the banner and the twilight |
| `fb2_earth.py`, `maps/` | the maps of that page, from free data: pictures, the map font, and `../host/neon-ultra-maps.json`; `SOURCES.md` |
| `map_previews.py` | its previews, `preview-Map.png` and `preview-maps.png`; run it with the Python of nxwright, after the build |
| `../host/` | what the hotspot needs: the helper `fb2-panel`, its settings and services, `install.sh`, tests, and `INSTALL.md` |
| `fb2_temp.py` | the temperature with its degree sign, red above `TEMP_MAX`: the panel code and its mirrors `is_hot()` and `shown()` |
| `logos/` | official logos of the modes, `SOURCES.md`, and `prepare.py`, which makes the `tile-*.png` |
| `fb2_scroll.py` | texts too long for their box: which fields, the panel code and its mirror `Marquee` |
| `apply_fb2.py` | the kit's patcher with the lights, the clock and the running texts of fb2; found before the one in fb1 |
| `test_utc.py`, `test_lights.py`, `test_scroll.py`, `test_select.py`, `test_temp.py`, `test_host.py`, `test_restart.py`, `test_letters.py`, `test_driver.py`, `test_map.py` | tests; with the Python of nxwright they run the panel code on its simulator |
| `run_tests.py` | runs all of these and those of `../host`, many at the same time: minutes instead of an hour |
| `size_cfg.py`, `build.py` | as in fb1 |
| `apply_fb2theme.py` | only the patch step of the 3.5" build |
| `ref-fb2.jpg` | the reference picture |
| `fb2_layout.json`, `fields.md`, `out/`, `../previews/` | written by the build |

Build with `D=fb2-3.5` in the commands of `fb1/tools/fb_notes.md`. Files of earlier passes (`out-fb2/`,
`v1/`), if they are still there, are not used.

## Look

- **Mode tiles** in the colour of the mode: DMR sky blue, D-STAR violet, YSF orange, P25 red, NXDN
  teal, POCSAG yellow, M17 red. A second line names a fact about the mode (TIER II, C4FM, …).
  The same tiles stand on MMDVM, the voice pages, Info, the boot page and in the footer.
- **MODE band** under the top box of the mode pages: name of the mode in its colour, then the
  destination.
- Logo and titles are steel, with a reflection that runs over them.
- Callsigns are yellow neon, the owner's call in the top box of MMDVM is red neon, the frequencies there are green and
  red neon. Names and countries are white, RSSI and BER green.

## Pages

`fields.md` has the box, the font and the room of every field.

- **MMDVM.** Top box: steel logo, call `own` (from `t4`) in neon over ON THE AIR, local date and time (`loc_date`, `loc_time`,
  zone `loc_tz`). RX `rxf` (from `t30`) and TX `txf` (from `t32`) in large type, Unlink `b0` and Callers `b1` between them. Left: LAST CALLER
  (`lc1` to `lc3`), below it SYSTEM STATUS with IP `t3`, TEMP `t20`, DMR ID `t5`, STATUS `t1`, UTC (`utc_mm` to
  `utc_ms`) and the button Info `b2`. Right, down to the bottom: DIGITAL MODES, seven tiles, four with a logo.
  A tap on a tile opens the selector of its mode. `ans`, in the title strip of SYSTEM STATUS, is the answer to Unlink.
  There is no footer. The host also sends `t0`, `t2`, `t21`, `t22`, `t23` and `t31`; they are on the page, hidden
  (`PARKED` in fb2_plate.py), in the title strip of LAST CALLER.
- **DStar, YSF, P25, NXDN, M17.** Band: destination `t1` with its caption (UR on DStar, else DEST).
  Green frame: MY CALL or SOURCE `t0`, flag, country. Below: RSSI, BER, and VIA `t2` (DStar), ORIGIN `t2`
  (YSF) or a grey line about the mode. Strip of tiles, this mode lit.
- **DMR.** Band: destinations of both slots, `t1` and `t3`. One card per slot: talkgroup name, country,
  flag, caller with RSSI beside it, alias with BER beside it.
- **Footer of the voice pages.** The SIGNAL bar: RSSI once more, as in fb1. On DMR one bar per slot.
- **POCSAG.** Band: `t0`. Message panel: `t1`, wrapped.
- **Info, WPSD.** As in fb1, with the tiles of fb2. On Info the credit "Designed by K9POP" is pink neon and HOME is a
  tile with a house.
- **Selectors**, `SelDStar`, `SelDMR`, `SelYSF`, `SelP25`, `SelNXDN`, `SelM17`. Band: `now`, what is linked or the answer of the
  hotspot. Wheels: up to three columns `sa`, `sb`, `sc`. LINK `b1`, UNLINK `b2`, HOME `b0`.
- **Map**, from a tap on a row of Callers. No fields to see: the helper writes into variables, and the page paints, see `fb2_map.py`.
- **Top box** of all pages but WPSD: local date, time and zone at the right end (`loc_date`, `loc_time`, `loc_tz`).

`SHOW_OWNER_ID = False` in `fb1/tools/fb_plate.py` takes the DMR ID (`t0`, `t5`) off the page here too.

## Changed on purpose

- The frame of the caller said **ON AIR** all the time, also while nobody was talking. It now says
  what `t0` is: SOURCE, or MY CALL on DStar.
- The **dots under the tiles of MMDVM** were green, like a lamp for "mode enabled". The host does not
  send that, so they are gone. On the voice pages the green dot stays: that
  page is open because its mode is active.

## Drawn, not received

As in fb1: the small signal glyph, `MODE ACTIVE`, progress bar. Also the second
line of the tiles, the grey line on P25, NXDN and M17, and the mast. The reference picture shows more
that has no field: uptime, network state, BrandMeister, LAST HEARD and LOSS. They are left out.

## 2026-12-28: one light per box, and UTC

Not on glass yet. Checked on nxwright's simulator, see "Tests".

**Lights.** The blue and the red light of the top box are gone, on the boot page too. Instead a single
light, a lighter head with a fading tail, runs clockwise on the border of:

| Page | Always | Only during a call |
|---|---|---|
| MMDVM | RX box (green), TX box (red) | |
| DStar, YSF, P25, NXDN, M17 | tile of the mode in the strip | caller box, `t0` |
| DMR | the DMR tile in the footer, the only one there | slot 1 `t0` (green), slot 2 `t2` (blue) |
| POCSAG | the POCSAG tile in the footer | message box, `t1` (blue) |
| Info, WPSD | nothing, and no `fxtimer` | |

- **Idle is not empty.** After a call the host writes "Listening" ("1 Listening", "2 Listening" on DMR)
  into the caller field; it never empties it. On POCSAG it writes "Waiting" into `t0` and empties `t1`.
  `IDLE` in `fb2_fx.py` lists these texts; they close the gate just as an empty field does.
- **When a gate closes**, the next tick (200 ms) paints the plain border once: `plain` in the layout.
- **Speed.** (RX and TX are faster since the second revision, see below.) Every lap takes 88 ticks of 200 ms, 17.6 s, as round the top box. So a light on a small
  box moves fewer pixels a second: about 7 px a step on the RX box, 2 px on a tile.
- **Colour.** From the border's colour, 62 % of the way to white at the head (`HEAD_LIGHT`). M17 is
  nearly white itself: the border of its lit tile is a darker silver (`EDGE`), or nothing would be seen.
- **Atlas.** `pic-anim.png`, picture 296: strips for the straight sides, one small piece per position in
  a round corner, plain strips, and the RSSI bars where the kit expects them.

**UTC row.** The host sends only local time. `fxtimer` compares `t2` with its last text and works out
UTC when it has changed, so the row is at most 200 ms behind. Date and hour are written only when they
change. `DATE_ORDER = "MDY"` in `fb2_clock.py` is for other places; the time zone is `TIME_ZONE` since the
third revision, see below. A
text that is not 17 characters long leaves the row empty. Both rows are in Roboto Mono, 7 px for every
character at 16 px, with "/" and ":" in the font; the digits of Jost differ in width (6 to 8 px), so the
clock no longer uses it. The WiFi and WPSD marks made room for the row on MMDVM; they were only drawn.

**Instructions used**, as in https://nextion.tech/instruction-set/ (read 2026-12-28):

| Form | Used as |
|---|---|
| `substr <src>,<dest>,<start>,<count>`, start 0 = first character | `substr t2.txt,scr.txt,0,2` |
| `covx <src>,<dest>,<length>,<format>`, text to number, length ignored | `covx scr.txt,um.val,0,0` |
| the same, number to text, padded with zeros to `length` | `covx um.val,utc_mm.txt,2,0` |
| `strlen <txt>,<len>` | `strlen t2.txt,un.val` |
| `xpic <destx>,<desty>,<w>,<h>,<srcx>,<srcy>,<picid>` | `xpic 2,56,2,56,472,131,296` |
| `%` "Numeric Modulo" | `un.val=uy.val%4` |
| `+=` `-=` `++` `--` on numbers | `uh.val+=7` |
| `if(...)`, no sums inside; `&&` or `\|\|`, not both; texts only `==` and `!=`; `{` alone on its line | |

`cov` is marked as deprecated there, so `covx` it is.

**Event code**, bytes of source text, at that time. The rest of the voice pages is the flag table.

| Page | `fxtimer` | whole page | before |
|---|---|---|---|
| MMDVM | 20,231 | 20,498 | 10,776 |
| DMR | 35,365 | 169,987 | 148,489 |
| DStar | 24,243 | 91,737 | 79,700 |
| YSF | 24,489 | 91,979 | 79,696 |
| P25 | 24,502 | 91,980 | 79,684 |
| NXDN | 24,521 | 92,001 | 79,686 |
| POCSAG | 22,241 | 22,294 | 10,562 |
| M17 | 24,519 | 91,997 | 79,684 |
| Info | none | 23 | 10,584 |
| WPSD | none | 88 | 6,620 |

**Tests.** `python3 fb2-3.5/tools/test_utc.py` checks the calculation. With `~/builds/nxvenv/bin/python` it
also runs the panel's code, and `test_lights.py` plays calls that come and go, looks for anything left on
a border, and compares the simulated screen with the previews.

**Size folders.** They share this code, but have not been built again: their files still show the old
lights. The generator passes its checks for all six; the next build there brings the change.

## 2026-12-28, second revision: RX and TX, colours, running texts

Not on glass yet. Checked on nxwright's simulator.

**Lights.** On MMDVM the lights of RX and TX take 44 ticks for a lap, 8.8 s; all others keep 88. Both
start side by side in the middle of the screen, RX in the middle of its right edge, TX in the middle of
its left edge. RX runs clockwise, TX counter-clockwise, so they mirror each other. `Lane()` takes `lap`,
`start` and `ccw` for that. `fxs0` still counts 88 ticks on all pages; a shorter lap must divide 88 and
takes the remainder, `fxt0=fxs0%44`.

The host does not tell the home page which mode is on. So its tiles have either all a light, as since the ninth
revision, or none.

**Colours.** The call `t4`: that of YSF, #F8A838. (Clock and UTC row have others since the third revision.) The RX and TX boxes have a tint, `rx_glow` and `tx_glow`, brightest at the top and faint along
the other sides (`lit_frame()`). It ends at the box of the frequency, which needs the plain fill under
it; that box is 4 px less high for it, the digits did not move.

**Running texts.** A text that is wider than its box runs through it: it stands for 2.4 s, then moves a
character every 0.4 s, and comes round again after four blanks. `fields.md` lists the fields that can
run. The likely cause of the LOCATION that was cut off in the grid square: the host sends town and grid square as
one text, "<town> FN31pr", and that was wider than the 146 px of the field.

- **The field of the host is not touched.** The moving text is in a second component with the same box
  (`mq1` over `t1`), below it in the list. So gates, flags, RSSI bars, the UTC row and the global fields
  of MMDVM go on working with the whole text. It relies on the panel drawing a component alone, over what
  is there, when its text changes; that is how nxwright describes the Enhanced screens.
- **What fits stands still.** Roboto Mono: characters are counted. Jost: up to the number of W that fit it
  is certain; of a longer text the panel adds up the widths of the letters, once, when it is new. It finds
  a letter with `spstr` in a list sorted by width. A letter that is not in the list counts as the widest.
- **Room.** LOCATION took 64 characters (35 before) while it was shown; it is hidden now. The talkgroup names on DMR take 48 (30). Longer ones
  are cut by the panel before anything can run.
- **Without it** (`FIXED`): readings with a unit, the names of the flag table (all of them are measured in
  `test_scroll.py`), the clock, which the host writes anew every second and which always has 17
  characters, and the message of POCSAG. That one is wrapped: 200 characters take 4 to 5 of its 6 lines.
  Only a message of 200 very wide letters would lose its end. Info and WPSD have no live fields.

**Instructions used**, besides those above, from the same list:

| Form | Used as |
|---|---|
| `spstr <src>,<dest>,<key>,<index>`: the part before the first `key` | `spstr "W%M...",mqw.txt,mqs.txt,0` |
| `for(init;condition;step)` | `for(mqn.val=0;mqn.val<mqe1.val;mqn.val++)` |
| `+=` on texts, append | `mqw.txt+=t1.txt` |
| `strlen`, `substr` with numbers from variables | `substr t1.txt,mqw.txt,mqn.val,mql.val` |

The list shows `spstr` with its key in quotes only; nxwright builds and runs it with a variable. Should the
panel not find the letter, it counts as the widest: a text may then run although it fits, but none is cut.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page | before |
|---|---|---|---|
| MMDVM | 24,578 | 24,845 | 20,498 |
| DMR | 46,299 | 180,921 | 169,987 |
| DStar | 26,607 | 94,101 | 91,737 |
| YSF | 26,853 | 94,343 | 91,979 |
| P25 | 26,087 | 93,565 | 91,980 |
| NXDN | 26,106 | 93,586 | 92,001 |
| POCSAG | 23,112 | 23,165 | 22,294 |
| M17 | 26,184 | 93,662 | 91,997 |
| Info, WPSD | none | 23, 88 | 23, 88 |

**Memory** of the pages: 928 (WPSD) to 2,700 bytes (DMR) of the panel's 8,192; MMDVM 2,072.

## 2026-12-28, third revision: time zone, thicker tiles, larger RX and TX

Not on glass yet. Checked on nxwright's simulator.

**Tiles.** The border is 3 px (`BORDER`) on the home page and on every tile with a light: the tile of
the mode in the strip of a voice page, and the badge in the footer of DMR and POCSAG. It was 1.4 there, 2
under a light. That is one pixel more than RX and TX have, because a tile is so much smaller. The light
is as wide as the border. Tiles without a light on other pages keep 1.4.

**RX and TX** are 80 px high (`RX_H`), 8 more than before. The panel below begins at 130 and is 123 high.
The status strip did not move.

**Colours.** Local time with its zone: `green`, #40F840. UTC row with its caption: `yellow`, #F8F800.

**Time zone.** `TIME_ZONE = "America/Denver"` in `fb2_clock.py`. The host does not send the zone to the
display, so **this has to be the same as `time_zone` in the settings of the WPSD dashboard, and a change
there needs a new build**. A name that is not in the table `ZONES` stops the build with a message.

- The new component `loc_tz`, left of `t2`, shows MST or MDT; the caption UTC is below it in the same font.
- The panel finds the season in the text of `t2`: it makes one number of month, day and hour, MMDDHH, and
  compares it with the first and last moment of daylight saving time of the year. Then UTC is local time
  plus 7 hours, or 6 in summer. The moments come from a table for 2024 to 2045 (`YEARS`), written by the
  generator; there are only seven different pairs. Outside these years it shows standard time.
- A zone without daylight saving time (`America/Phoenix`, `Pacific/Honolulu`, `UTC`) gets code without
  the table, and always the same abbreviation.
- **To add a zone** add a line to `ZONES`: abbreviation in winter and in summer, UTC minus standard time in
  whole hours, and the rule, `"US"`, `"UK"` or `None`. Other dates need a line in `RULES`. Zones off by
  half an hour, and summers that go over New Year (south of the equator), are not possible yet.
- **One hour a year is ambiguous.** On the night daylight saving time ends, 01:00 to 01:59 comes twice, and
  the text of the host is the same both times. The panel takes it for summer time, so in the second pass it
  shows MDT, and UTC one hour behind. From 02:00 it is right again.
- `t2` is now exactly 17 characters wide, to make room for the zone.

**Instructions used**, besides those above: `*=` "Numeric Multiplication to Self", `un.val*=100`. Sums are
worked out strictly from left to right, so every step has a line of its own.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page | before |
|---|---|---|---|
| MMDVM | 25,578 | 25,845 | 24,845 |
| DMR | 46,412 | 181,034 | 180,921 |
| DStar | 26,702 | 94,196 | 94,101 |
| YSF | 26,934 | 94,424 | 94,343 |
| P25 | 26,202 | 93,680 | 93,565 |
| NXDN | 26,205 | 93,685 | 93,586 |
| POCSAG | 23,397 | 23,450 | 23,165 |
| M17 | 26,210 | 93,688 | 93,662 |
| Info, WPSD | none | 23, 88 | 23, 88 |

**Tests.** `test_utc.py` compares every hour of 2024 to 2045 in every zone of the table with Python's time zone
database, and runs the panel's code around all changes, and for Phoenix, London, New York and UTC.

## 2026-12-29: page Callers, pills, lights all the way round

Not on glass yet, and not run on nxwright's simulator. `nxwright check` is clean.

**Page Callers**, number 10, after WPSD (`page_callers()`). Four rows, per row n: `c<n>` callsign, `a<n>` age,
`m<n>` mode, `r<n>` reflector or talkgroup, `n<n>` name. The host has no such page; **a feeder has to be
written** and sends texts only. `m<n>` must be one of DMR, D-STAR, YSF, P25, NXDN, POCSAG, M17: `fxtimer`
gives it the colour of the mode (`tints` in the layout), anything else is white. `r` and `n` run when they
are too long. The fields are local: they are empty each time the page opens, until the feeder writes.

- The patcher works on a copy of src35 that has the empty page already (`add_pages()`), so the kit fills
  it like the others. The picture of its button comes last in the list, after the atlas.
- `b1` of MMDVM opens it. **There is no restart button any more.** fb1 still has it: `home_buttons()` and
  `about()` draw the pills only with `pills=True`, because the patcher of fb1 leaves the reboot on `b1`.

**Pills.** 34 px high, y 284 to 318: that is all the footer has. The words are part of the button pictures (2 to 4,
replaced as before), so the captions `t203` to `t205` are hidden now, with `t200` to `t202` in the title strip of
DIGITAL MODES.

**Lights.** The light is as long as the ring and fades evenly, from 95 % white at the head to the colour of
the border, so the head meets the end of its own tail. Every tick paints the whole border, 8 to 13 crops a
lane instead of the few under a short light. The strips are cut to the size of the screen; the atlas
is 480x828 now (274 high before). RX and TX have a border of 3 px (`BORDER`), like the tiles.

**Tiles** of MMDVM: 52x40, 57 px apart (49x36 before).

**Fonts** come from `lcars3/`: `LCARS-Ultra/` was renamed, and fonts 24 to 28 of LCARS-Ultra-3.5 are others now.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page | before |
|---|---|---|---|
| MMDVM | 50,969 | 51,167 | 25,845 |
| DMR | 112,907 | 247,529 | 181,034 |
| DStar | 60,969 | 128,463 | 94,196 |
| YSF | 61,148 | 128,638 | 94,424 |
| P25 | 60,369 | 127,847 | 93,680 |
| NXDN | 60,356 | 127,836 | 93,685 |
| POCSAG | 59,285 | 59,338 | 23,450 |
| M17 | 60,369 | 127,847 | 93,688 |
| Callers | 58,250 | 58,327 | |
| Info, WPSD | none | 23, 88 | 23, 88 |

**Tests** can run on the folder the build has written, before it is copied to `source/`: name it in `FB2_SOURCE`.

## 2026-12-29, second revision: logos, narrow RX and TX, last caller

Not on glass yet, and not run on nxwright's simulator.

**Tiles** of MMDVM: 64x99, 68 px apart, no dots. DMR, YSF, NXDN and M17 show their logo, the others their name.
The logos are drawn into the plate. They are made for white paper, so `logos/prepare.py` adapts them: black
and grey became white, the teal of DMR is lighter. Small print that would be 2 to 6 px high is left out (the
strapline of DMR, "-Forum" of NXDN), and the radio of System Fusion stands above its words, not beside them.
M17 is red (#F83030) on all pages; P25 (#F85050) is close to it.

**RX and TX** are 188 px wide (`RX_W`, 236 before): ten characters in Roboto Mono 40 are 180 px. The frequency is
centred. One of eleven characters (1296.000000) runs.

**TEMP and IP** stand between them, 96 px wide. An address alone fits. If the host sends `wlan0:` in front it is
too long and runs. The temperature is red above `TEMP_MAX = 60` °C, or 140 if the text has an F in it.

**Last caller**, right of the pills: `lc1` callsign, `lc2` name, `lc3` country. **A feeder has to be written.** It must
leave out the owner's own calls; the panel does not check. The fields are global like the others of MMDVM.

**Pills.** Unlink is red, Info has the blue of DMR and is 50 px wide (75 before).

## 2026-12-29, third revision: home page v3

Not on glass yet. `nxwright check` is clean. The tests have been run in plain Python only; the parts that run the
panel's code on nxwright's simulator were updated for this page, but **not run**. Where the entries above say
something else about MMDVM, this one holds.

**Places**, x,y wxh. Columns: 2 to 238 and 242 to 478. `fields.md` has every field.

| What | Box | Lettering |
|---|---|---|
| Logo, call `t4`, ON THE AIR | in the top box; 144,2 170x28; 144,30 170x12 | drawn; `neon-0` to `neon-3`, `neon-hot`; drawn |
| `loc_date`, `loc_time` | 368,2 110x20; 368,22 110x19 | Roboto Mono 24 (16 before) |
| RX, TX | 2,47 188x80; 290,47 188x80 | Roboto Mono 40, as before |
| Unlink `b0`, Callers `b1` | 194,47 92x38; 194,89 92x38 | |
| LAST CALLER | 2,130 236x66 | Roboto Mono 32; Jost 24 |
| SYSTEM STATUS | 2,199 236x119 | Jost 24; TEMP Jost 28; UTC Roboto Mono 24 |
| Info `b2` | 172,236 60x36 | |
| DIGITAL MODES | 242,130 236x188 | tiles 113x52 (four), 74x52 (three) |

RX and TX moved up by one pixel, and the title strips on this page are 17 px high (`HEAD`), not 19: the five rows of
SYSTEM STATUS need that for the strong 24 px font. The descenders of STATUS need three rows more than digits do, so UTC,
the only row in another typeface, stands below a rule.

**Steel logo and neon call** (`fb2_trials.py`), on the home page only; the other pages keep the blue logo. Both go round in
22 ticks, 4.4 s. The logo and ON THE AIR are `Frames`, moving boxes cut from the atlas like the lights. The call is a
text component in one of four fonts, one per strength of the glow; `neon_code()` changes `t4.font`, and draws the
hot middle over it with `xstr` in a fifth font, without a background: once for each new text (`neonlast` keeps the last
one) and once after each change of the font, because drawn twice its soft edges get brighter. It stands at the end of `fxtimer`,
because the running text has to be painted first; when a call is too long it works on `mq4`. The build draws the five
fonts into `out/`; `fonts` in the layout tells the patcher of the kit where they are.

**Clock.** `t2` is hidden. The panel splits it at the blank: the first part goes into `loc_date`, the rest into
`loc_time`. A clock of another form is shown too, up to ten characters of each part, but has no UTC, as before.

**Last caller.** A country wider than 126 px runs (UNITED STATES just fits, UNITED KINGDOM runs).

**Colours of the buttons** (`PILLS` in `fb_plate_all.py`): Unlink orange, Callers yellow, Info blue. The legend on Info follows
them. The page Callers keeps its orange frame.

**Logo of System Fusion:** the radio stands left of the words again, for the wide tile.

**Event code** of MMDVM: `fxtimer` 58,647 bytes, whole page 58,838 (50,969 and 51,167 on the first of the three revisions of this day).

**Size folders.** The page is laid out for 480x320. A dry run for 2.4" and 3.2" gives warnings on MMDVM (clock on the frame of
the top box, the rule above UTC), so they need places of their own before they are built again. The folders for
4.3" and 7.0" stop earlier: their panel fonts are not those the kit expects.

## 2026-12-29, fourth revision: more neon, one flicker, YSF on its tile

Not on glass yet. Where the entry above says something else about neon, this one holds.

**Neon** on MMDVM, each in its own colour; `anim.neon.MMDVM` in the layout is a list now:

| Field | Box | Tube, hot middle | Fonts |
|---|---|---|---|
| call `t4` | 144,2 170x28 | #F81820, #F8A898 | `neon-0` to `neon-3`, `neon-hot` |
| RX `t30` | 6,77 180x41 | #20E040, #B0F8B8 | `neon-freq-0` to `-3`, `neon-freq-hot` |
| TX `t32` | 294,77 180x41 | #F83030, #F8B0A8 | the same: a font has levels, no colours |
| last caller `lc1` | 10,148 222x26 | #F8F800, #F8FCC8 | `neon-last-0` to `-3`, `neon-last-hot` |
| ON THE AIR | 144,30 170x12 | as `t4` | none, pieces of the atlas |

- **To light another field** call `fb2_trials.neon_text()` after it is on the page. Its fonts are made from the panel font that
  `fit()` has found, so it keeps its letters. The capitals move to the middle of the box, for the halo: `lc1` stands 4 px
  higher than before, the frequencies did not move. `lc1` has 2 px more between its letters; 13 fit, as before.
- **One flicker.** `neonstep` = `fxs0 % 22` gives `neonglow`, 0 to 3, from `PULSE`; every field takes its font from that.
  It is worked out anew at every tick, so a field that comes back from Info or from its running text is in step at once.
- **The hot middle** is drawn after a new text and after a new font, never else. `neonlast4`, `neonlast30`, `neonlast32` and
  `neonlastlc1` keep the text that has it. Until the scroller has looked at a new text (every other tick), the running text
  is not touched: a new font would draw the old text over the new one.

**YSF tile.** The name YSF stands above "System Fusion", right of the radio, C4FM below as before (`LOGO_NAME`).

**Event code** of MMDVM: `fxtimer` 60,207 bytes, whole page 60,398.

## 2026-12-29, fifth revision: the other pages in the look of the home page

Not on glass yet. Where the entries above say something else about lights, neon or Info and WPSD, this one holds.
MMDVM looks exactly as before.

**Steel** (`steel()`, `STEEL` in `fb2_plate.py`): the logo in every top box and on the boot page, DIGITAL HOTSPOT, LAST
CALLERS, and the large WPSD. The reflections of a page start together and take 18 of 22 ticks. `title_bar()` and `splash()` of
the kit take what draws the logo and the title as arguments; fb1 gives none and keeps the blue chrome.

**Neon callsigns** in the yellow of the last caller (`call_sign()` in `fb2_plate.py`): `t0` on DStar, YSF, P25, NXDN and M17, `t0` and
`t2` on DMR, `c1` to `c4` on Callers. "Listening" stands in the same field, so it glows too. The fonts are named after what they
are made of, `neon-call-<panel font>-<height>-<extra pixels between letters>`, and pages with the same letters share them.
There are up to 2 px more between the letters, fewer where the longest call would not fit: none on DMR. The strength of the
glow comes from `fxs0`, which all pages share, so the flicker goes on in step from page to page.

**Lights.** One treatment for all: head in the colour of the box, tail down to dark, border 3 px (`BORDER`), a lap of 44
ticks, 8.8 s (`TURN` in `fb2_fx.py`). Before, the boxes of callers and messages had 2 px, and all but RX, TX and the tiles 88 ticks.

| Page | Always | Only during a call |
|---|---|---|
| MMDVM | RX (green), TX (red) | |
| DStar, YSF, P25, NXDN, M17 | tile of the mode | caller box, `t0` (green) |
| DMR | DMR tile | slot 1 `t0` (green), slot 2 `t2` (blue) |
| POCSAG | POCSAG tile | message box, `t1` (blue) |
| Callers | the box of the list (orange) | |
| WPSD | box of the logo (blue), new | |
| Info | none, only the steel moves | |

`t0` of the voice pages is one pixel lower and one less high (90,91 380x45), because of the thicker border.

**Info and WPSD have an `fxtimer` now.** The `loadend` event of WPSD fades the screen in and takes some 3 s; the panel does
one event at a time, so on glass the lights there probably start after that.

**Atlas** 480x1417 (909 high before), 39 fonts (24 before).

**Event code**, bytes of source text. The shorter laps save more than the neon takes.

| Page | `fxtimer` | whole page |
|---|---|---|
| MMDVM | 60,117 | 60,308 |
| DMR | 77,527 | 212,149 |
| DStar | 45,369 | 112,863 |
| YSF | 45,604 | 113,094 |
| P25 | 44,823 | 112,301 |
| NXDN | 44,813 | 112,293 |
| POCSAG | 41,743 | 41,796 |
| M17 | 44,825 | 112,303 |
| Info | 3,450 | 3,525 |
| WPSD | 20,806 | 20,931 |
| Callers | 43,141 | 43,218 |

**Previews.** New: `info.gif` and `wpsd-boot.gif`.

**Tests.** `test_lights.py` compares the neon of all pages with the stills and with the flicker of the home page, and looks for the
reflection on every page. The parts that run the panel's code on nxwright's simulator were extended for this, but **not run yet**.

## 2026-12-29, sixth revision: clock on every page, footer lights, neon credit, HOME tile

Not on glass yet. Where the entries above say something else about these, this one holds. MMDVM looks exactly as before.

**Footer tile.** Its light circles on all seven mode pages (`mode_footer()` in `fb2_plate.py`), in step with the tile in the strip.

**Info.** The credit is "Designed by K9POP" (`F.CREDIT`), made like ON THE AIR: `neon_sign()` in `fb2_trials.py`, #F838A8 with
#F8C0E8, pieces of the atlas that follow the same `PULSE`. The button `b0` is a tile, 5,284 104x34, with house and word in its
picture; the caption `t200` is hidden.

**Clock** on all pages but WPSD, in the same place as on MMDVM, instead of the WiFi and WPSD marks. The title is 6 px further
left for it and at most 172 px wide.

- **`t2` cannot be read there.** The host writes the clock only while it is idle, into `t2` of the page that is open. On the
  mode pages `t2` is another field, on DMR the caller of slot 2. (That is how MMDVMHost works, not measured on this hotspot.)
- MMDVM therefore leaves the time it has read in integers of `program.nx`, `clkmo` to `clkss` (`HANDS` in `fb2_clock.py`). On the
  other pages `fxtimer` counts them on, a second every five ticks, with the ends of months and years (`corner_code()`).
- **Info and Callers** open while the host is idle. They have a hidden `t2`, which it goes on writing, so they are set right
  every second.
- **A mode page relies on its own ticks.** If the panel is too busy for one every 200 ms, its clock falls behind during a long
  call; it is right again when the home page comes back.
- Before the host has sent a time, and after a clock of another form, the place is empty.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page |
|---|---|---|
| MMDVM | 60,768 | 60,959 |
| DMR | 80,424 | 215,046 |
| DStar | 63,948 | 131,442 |
| YSF | 64,169 | 131,659 |
| P25 | 63,496 | 130,974 |
| NXDN | 63,482 | 130,962 |
| POCSAG | 44,662 | 44,715 |
| M17 | 63,494 | 130,972 |
| Info | 8,652 | 8,727 |
| WPSD | 20,869 | 20,994 |
| Callers | 46,605 | 46,682 |

Atlas 480x1579 (1417 high before).

**Tests.** `test_utc.py` has a class `OtherPages` for the clock of the other pages. It needs nxwright's simulator and was
**not run yet**; the code was checked in a small interpreter of its own against Python's calendar and `season()`.

## 2026-12-29, seventh revision: light on HOME, turning globe, names of the buttons

Not on glass yet. Where the entries above say something else about these, this one holds.

**HOME** on Info has a light on its border like the footer tile of the mode pages: 3 px, 44 ticks, in the blue of the button
(lane `HOME tile`). Pressing the button paints its picture, with the plain border; the next tick brings the light back.

**Globe** (`fb2_globe.py`), on the seven mode pages and Info with 24 px and on the boot page with 16 px. It turns from west to
east, once in 44 ticks, 8.8 s, as long as a lap of the lights. Continents are coarse outlines in degrees, with a meridian every
45 degrees. It is a `Frames` in `pl.lanes`: 44 pieces of the atlas per size. `tagline()`, `mode_footer()`, `about()` and
`splash()` of the kit take what draws the globe as `earth`; fb1 gives none and keeps the one that stands still.
MMDVM and Callers have no globe.

**Buttons** of MMDVM, with the actions they had, on two lines each (`pill()` begins a new line at "\n"):

| Button | Says | Before | Does |
|---|---|---|---|
| `b0` | Unlink Reflector | Unlink | sends UNLINK to the host |
| `b1` | Last Heard | Callers | opens the page Callers |
| `b2` | Info | Info | opens the page Info |

The legend on Info has the same names, with shorter explanations beside them. The page Callers keeps its name and its title.

## 2026-12-29, eighth revision: neon on the buttons of MMDVM

Not on glass yet. Where the entries above say something else about these, this one holds.

**The words** of `b0`, `b1` and `b2` are neon in the colour of their button, with the flicker of all neon. They are made like ON THE
AIR: `neon_label()` in `fb2_plate.py` calls `neon_sign()` in `fb2_trials.py`, and `pill()` of the kit takes it as `label`. Hot
middles: `HOT_PILL`. The pill Home on Callers gives no `label` and looks as before.

- **At rest** they are on the plate and so in pictures 2 to 4, with the weakest glow. Button and pressed button use the same picture.
- **The glow** is in pieces of the atlas, lanes `Unlink Reflector`, `Last Heard` and `Info` of `fxtimer`, 22 steps from `PULSE`.
- **A press** paints the picture, so the words have the weakest glow until the next tick, 200 ms at most.

`neon_sign()` takes several lines ("\n", `pitch`) and lets the light fall on what is on the plate already, so it needs no `ground`.

**Event code** of MMDVM: `fxtimer` 65,984 bytes, whole page 66,175. Atlas 480x1779.

## 2026-12-30, ninth revision: neon tubes, light behind the globe, reflector selectors

Not on glass yet. Where the entries above say something else about these, this one holds.

### Neon tubes

The border of every box with a light is a tube in the colour of the box now (`Lane` in `fb2_fx.py`): a hot line in its middle and
a halo on both sides. Lap, direction and start are those of before. The halo goes with the light, strongest at the head; it does
not flicker by itself. That is the look of `trial_txneon.py`, with the same numbers. Nothing uses that script any more, and run
now it would draw its halo on top of the new one.

| Page | Always | Only during a call |
|---|---|---|
| MMDVM | RX, TX, all seven tiles | |
| DStar, YSF, P25, NXDN, M17 | tile of the mode in the strip, tile in the footer | caller box, `t0` |
| DMR | tile in the footer | slot 1 `t0`, slot 2 `t2` |
| POCSAG | tile in the footer | message box, `t1` |
| Info | HOME | |
| Callers | the box of the list | |
| WPSD | the box of the logo | |
| selectors | the box of the wheels, HOME | |

- **How far the halo goes** (`make_room()`): `REACH` = 7 px, 5 round the tiles (`SHINE`), less where something is in its way. xpic
  paints whole rectangles, so there is light only where nothing changes: it ends before the next thing on the plate, halfway to
  another light, and outside the fields inside the box. They fill their box with one colour when their text changes. That is why
  there is no halo beside the frequencies.
- **What a tick paints.** Along a side where the plate looks the same from end to end, one strip as long as the ring does for all
  ticks (`Lane.slide()`). Corners, and places with lettering in the light, have a picture per tick.
- **Words in a lit box** (`Lane.signs`): the names in the footer tiles, and the house with HOME, are neon with the flicker of all
  neon (`PULSE`). The lane paints them together with its tube, because the light of both falls on the same pixels.
- A lit tile is darker inside than it was and has no line of shine under its upper border: both would hide the halo.
- The checks of the build (`check_lanes()`) look for halos on fields and on each other, for seams between two pieces, and for
  anything left on the plate when a light goes out.

### Light behind the globe

`fb2_globe.py`: it comes out all round the edge of the globe and fades within 8 px (`SPREAD`). It flickers with the neon, twice in a
turn. The slogan beside it stays in front.

### The atlas is several pictures

It is 480x9109 now (480x1779 before), 9,363 pieces. No theme here has had a picture of that height on a real panel; the highest that
is known to work is the 480x1600 of Nextion-Matrix. So `cut_sheets()` in `apply_fb2.py` makes pictures 303 to 308 of it, `SHEET` = 1600
rows each, and `on_sheets()` gives every crop the number of its own. The build, the layout and the tests go on seeing one atlas.

### Selectors

A tap on a tile of MMDVM opens a page of its own for the mode, number 11 to 16, after Callers. POCSAG has none. `SELECT` in
`fb2_select.py` says what is on each:

| Mode | Wheels | Command |
|---|---|---|
| D-STAR | REF, XRF, DCS or XLX; 3 digits; module | `link dstar REF030 C` |
| DMR | BM, TGIF or DMR+; 7 digits; slot | `link dmr BM 3100 2` |
| YSF | YSF or FCS; 5 digits; DG-ID, 00 is none | `link ysf YSF12345 00` |
| P25, NXDN | 5 digits | `link p25 10200` |
| M17 | M17- or URF; 3 signs; module | `link m17 M17-M17 C` |

- **The panel turns the wheels alone.** What they are turned to is kept in integers of `program.nx`, because the host opens another
  page for every call. An arrow that is held goes on after 0.45 s, every 0.15 s (timer `held`).
- **A column is one text component**, also with seven digits: the letters of its font are as far apart as the arrows (`spread` in
  `neon_text()`). The arrows glow, but do not flicker: they are on the plate, or each would need a lane.
- **Places to touch** (`touch` in the layout) are components of type hotspot, at least 36 px in both directions, 5.5 mm (`FINGER`).
- **Commands.** The panel sends `2A F1`, `sudo fb2-panel tap ` and one of the commands above, `FF FF FF`, as the base theme did for
  `sudo reboot`. When a page opens it asks `status`. The helper writes its answer into `now`. Without one for 20 s the panel shows
  NO ANSWER (`PATIENCE`).
- **Unlink Reflector** (`b0` of MMDVM) sends `unlink all` in the same way, no longer the bare word `UNLINK`. The answer comes into
  `ans` and stays for 8 s. DMR is left out: there a link is a lasting setting at BrandMeister.
- On MMDVM the title strip of DIGITAL MODES says TAP TO LINK. The hidden fields and captions that were there are in that of LAST CALLER.

**The helper** `../host/fb2-panel` runs on the hotspot. It has the dashboard link the mode, `POST /api/v1/manage/<mode>/link`, asks the
gateway or its log what is linked, and writes that on the screen. It is written and tested against a pretended hotspot only.
**`../host/INSTALL.md` says how to install it and what a real hotspot has to show.** Commands and fields are in both `fb2_select.py`
and the helper; `test_select.py` lets both talk to each other, so they cannot drift apart.

### Sizes

Nothing has been compiled. The memory is nxwright's own calculation, which gives exactly what the `.tft` of the version before has. The
size of the new `.tft` is worked out from its pictures, fonts and code, in proportion to that version.

| | Before | Now | Limit |
|---|---|---|---|
| Memory of the largest page, DMR | 3,120 | 3,212 | 8,192 |
| MMDVM; a selector | 2,384 | 2,516; 1,672 to 1,736 | 8,192 |
| `.tft`, MB | 9.3 | about 19.4 | 32 |

The pictures are 16.3 MB of that; they are stored uncompressed.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page |
|---|---|---|
| MMDVM | 202,669 | 203,105 |
| DMR | 105,894 | 240,516 |
| DStar | 64,473 | 131,967 |
| YSF | 62,745 | 130,235 |
| P25 | 62,089 | 129,567 |
| NXDN | 62,164 | 129,644 |
| POCSAG | 52,084 | 52,137 |
| M17 | 62,220 | 129,698 |
| Info | 18,658 | 18,733 |
| WPSD | 38,741 | 38,866 |
| Callers | 61,266 | 61,343 |
| SelDStar | 39,030 | 44,152 |
| SelDMR | 39,061 | 47,672 |
| SelYSF | 39,101 | 46,539 |
| SelP25 | 38,608 | 43,467 |
| SelNXDN | 38,583 | 43,446 |
| SelM17 | 39,074 | 45,071 |

**Look at this first on glass:** a tick paints more than before, about 31,000 px on MMDVM, a fifth of the screen, five times a second.
If its lights stutter, fewer of the seven tiles should have one.

### Tests

`python3 build.py`, then copy the folder it names to `../source`, then `run_tests.py`: 226 tests of the panel and 34 of the helper. They
look at every tick of a lap on every page, so one after the other they take more than an hour.

## 2026-12-30, tenth revision: lights only on linked modes, names on their slots

Not on glass yet. Where the entries above say something else about these, this one holds.

**Tiles of MMDVM.** The light circles only on the tiles of the modes that are linked, one or more. The others keep colour and border.
The host does not say what is linked, so the helper does: `fb2-panel linked` writes `ON` or nothing into a hidden field per mode,
`lnkDStar`, `lnkDMR`, `lnkYSF`, `lnkP25`, `lnkNXDN` and `lnkM17` (`LINK_FIELD` in `fb2_select.py`). Each is the `gate` of its lane. Without the
helper they are empty and no tile has a light. They are global, so the helper can write them while another page is open.
What counts as linked, and how to install it: "Linked modes" in `../host/INSTALL.md`. POCSAG has nothing to link, so no field and no lane.

**DMR.** `t8` is the talker alias of slot 1 and `t9` that of slot 2; they were crossed (`SLOTS` in `fb1/tools/fb_plate_all.py`, with an
`assert`; `test_dmr_fields_are_on_the_card_of_their_slot`). Source: `writeDMRTAInt()` in `Nextion.cpp` of g4klx/Display-Driver. Its
`sendTGName()` also writes names of talkgroups into these two, and crossed: slot 1 into `t9`, slot 2 into `t8`. It does so only with
`ScreenLayout=3` and a `GroupsFile`; the name of a talkgroup then shows on the other card until an alias takes its place.

## 2026-12-30, eleventh revision: Neon Ultra, for WPSD and Pi-Star

Not on glass yet, and no real hotspot has run it. Where the entries above say something else about these, this one holds.

**Boot page** (still `WPSD`, number 9). "Neon Ultra" and below it "a design by K9POP", both pink neon. Below the rule `host`, cyan:
`Detecting MMDVM...` until the helper writes what the hotspot runs: `WPSD Palisade`, `WPSD`, `Pi-Star` or `Pi-Star OS`. There is no logo
of any of them in `logos/`, so it is the name.

**Info.** The plate names neither system (`check_plate()` in `fb2_host.py` looks). The line `hostby` under the design credit is made on
the panel from `WPSD.host`, which is global: "WPSD by W0CHP" or "Pi-Star by MW0MWZ", nothing while it is not known.

**Helper.** `fb2-panel host` finds out what the hotspot runs, and `linked` writes it too. Files decide, in this order:
`/etc/pistar-os-release`, `/etc/WPSD-release` or `wpsd-version`, `/etc/pistar-release`. `/api/v1/status` with a `ui_build` makes WPSD a
Palisade. WPSD links by its dashboard; Pi-Star, and a WPSD whose dashboard cannot, by the ports of the gateways and `remotecontrold`.
On Pi-Star OS the helper cannot run (no Python, no systemd, gateways on MQTT). Sources: `pistar-update` and the dashboard of Pi-Star
(AndyTaylorTweet), MW0MWZ/Pi-Star_OS, WPSD-Scripts, and the g4klx gateways before MQTT. `ui_build` has not been seen in any source.

**Installer** `../host/install.sh`: finds out the same way, and asks "Are you running WPSD or Pi-Star?" only if it cannot.

**Event code**, bytes of source text, whole page: Info 21,066, WPSD 39,659, MMDVM 211,304. Fonts and number of pictures are as before.

## 2026-12-30, twelfth revision: modes in neon that stands still, blue light round MMDVM, neon footers

Not on glass yet. Where the entries above say something else about these, this one holds.

**Tubes without a light** (`Still` in `fb2_fx.py`): the neon border of the ninth revision, equally bright all the way round. It is on
the plate, so it moves nothing and costs no tick. `REST` = 0.65 is its brightness, `FULL` = 1 that of a mode that is linked or in use.

| Page | Stands still | Circles |
|---|---|---|
| MMDVM | all seven tiles, and the frame of DIGITAL MODES (blue) | box with the logo (blue) while a mode is linked; RX, TX always |
| DStar, YSF, P25, NXDN, M17 | tile of the mode in the strip, tile in the footer | caller box, `t0`, during a call |
| DMR, POCSAG | tile in the footer | the boxes of the calls and of the message, as before |
| Info | frame of Credits (pink) | HOME |

- **Linked modes.** The border of their tile is brighter. The fields `lnk...` are the gates as before, but the panel paints a border only when
  its field changes (`standing()` in `apply_fb2.py`; the variables `still0` to `still5` are of the page, so 0 whenever it opens).
- **The MMDVM box** is the whole top box of the home page. All six fields together are its gate; one is enough. With no mode linked its tube
  stands still. Its halo is only inside, where the fields leave room. The box is one pixel higher, so call and clock are one pixel lower.
- **Room for the frame.** The tiles of the home page are 108x49 and 70x49 (113x52 and 74x52 before), the title strip of DIGITAL MODES 20 px.
  The words on the tiles are neon that does not flicker; the logos are as they were, with a halo in the colour of their mode behind them.
- **The strip of the mode pages** has no box round it, so it got none.

**Footers.** The slogan beside the globe and the word Home on Callers are neon that flickers with the rest. The eighth revision says
that Home has no `label`; it has one now. The boot page looks as before.

**Credits on Info.** `hostby` ("WPSD by W0CHP", "Pi-Star by MW0MWZ") is a text field in pink neon with the common flicker, fonts
`neon-call-00-18-0`; a name that is too long runs. The two lines below it are neon that stands still. The strokes of so small a font are one
pixel wide, and with the usual threshold no pixel of them got a hot middle; `THIN` in `fb2_trials.py` is a lower one for them.

**The button `b2`** says Info, on the home page and in the legend on Info. The colour is the same (`PILLS` in `fb1/tools/fb_plate_all.py`).

**People in the samples.** All calls in samples are made up: N0CALL, SP0DEMO, 9V0DEMO, VA0DEMO, K0DEMO. A made-up name must not stand beside the
call of a real operator. The build refuses the calls in `REAL` of `fb2_fx.py` on plates, in samples, in the longest texts and in the GIFs;
the owner's is allowed in the two credits only. The close-ups `trial-neon` and `trial-logo` do not come from the build: after a
change of the samples run `fb2_trials.py` as well.

**Build with `build.py`, not with `apply()` alone.** The clock cells of MMDVM become global only if generator and patcher run in one process.
Without that the clock is empty for a tick after every visit to another page; `test_home_shows_the_time_again_at_once` looks for it.

**Sizes.** Atlas 480x6064, 6,390 pieces, pictures 303 to 306 (480x9109, 303 to 308 before); 64 fonts, five more.

| | Before | Now | Limit |
|---|---|---|---|
| Memory of the largest page, DMR | 3,212 | 3,316 | 8,192 |
| Memory of MMDVM | 2,516 | 2,656 | 8,192 |
| `.tft`, bytes | 19,500,132 | 16,504,324 | 32 MB |

The memory in the column Before is that of the ninth revision.

**Event code**, bytes of source text:

| Page | `fxtimer` | whole page |
|---|---|---|
| MMDVM | 138,631 | 139,067 |
| DMR | 97,884 | 232,506 |
| DStar | 49,557 | 117,051 |
| YSF | 49,555 | 117,045 |
| P25 | 48,794 | 116,272 |
| NXDN | 48,779 | 116,259 |
| POCSAG | 43,714 | 43,767 |
| M17 | 48,816 | 116,294 |
| Info | 23,149 | 23,224 |
| WPSD | 39,568 | 39,693 |
| Callers | 62,037 | 62,114 |
| SelDStar | 39,995 | 45,117 |
| SelDMR | 40,000 | 48,611 |
| SelYSF | 39,872 | 47,310 |
| SelP25 | 39,265 | 44,124 |
| SelNXDN | 39,386 | 44,249 |
| SelM17 | 39,858 | 45,855 |

## 2026-12-30, thirteenth revision: boot page with all modes in neon, and a notice

Not on glass yet. Where the entries above say something else about these, this one holds. Only the boot page has changed.

**Modes.** One frame along the bottom instead of seven small tiles: `DMR   D-STAR   YSF   P25   NXDN   POCSAG   M17`, pink like the other
neon words of the page, in a blue tube that stands still (`Still`, brightness `REST`), like the frame of DIGITAL MODES on the home page. The
words flicker with the rest. Frame and words are on the plate and have no gate, so they are there without the helper.

**Name of the hotspot's software.** `host` is neon now, cyan as before, with the common flicker (fonts `neon-call-03-44-1`). It is the same
field, global, with the same texts: `Detecting MMDVM...` until the helper writes a name. Its box is 320x44 (300x42 before), for the halo.

**Notice** (`NOTICE` in `fb2_plate.py`): "WORK IN PROGRESS — some features may not work yet", dim amber, below the frame. It does not flicker.

**Places.** The rule, the line below it and `host` are 5 to 12 px higher. Logo, name, credit, slogan and globe are where they were. "WPSD by
W0CHP" and "Pi-Star by MW0MWZ" are on Info only; the plate of the boot page still names neither system.

**Sizes.** Atlas 480x6157, 6,398 pieces, pictures 303 to 306 as before; 69 fonts, five more.

| | Before | Now | Limit |
|---|---|---|---|
| Memory of the largest page, DMR | 3,316 | 3,316 | 8,192 |
| Memory of the boot page | | 1,348 | 8,192 |
| `.tft`, bytes | 16,504,324 | 16,639,692 | 32 MB |

Event code of the boot page: `fxtimer` 41,098 bytes, whole page 41,223. On the other pages only places in the atlas have changed.

**Tests.** New: `test_modes_on_the_boot_page`, `test_the_plate_of_the_boot_page`; the tests of the fields in neon take in the boot page.
When this was written the tests that run the panel's code on the simulator had not been run on this revision: `../source` was still that of
the twelfth. Copy the build there first, then run `run_tests.py`.

## 2026-12-30, fourteenth revision: the still of the boot page

`test_neon_against_the_still` failed on `host` of the boot page. The plate was not the reason: it has never had anything under that field.
The still was. `page_wpsd()` had no sample text for `host`, so `preview-WPSD.png` showed it with the weakest glow and without its hot middle,
and the panel, which has both, differed from it by 135. It has the sample now. The panel's code, pictures and fonts are the same as before,
byte for byte, and so are `.hmi` and `.tft`; only previews and GIFs have changed.

- Eight more tests failed (seven more pages of the same test, and `test_long_caller_and_the_end_of_the_call`), by 30 to 38 where 24 is
  allowed. `out/`, the layout and the previews were from a later run of the generator than `source/`, with fonts that differ in a few pixels
  by one level. **Generator, patcher and copy to `../source` belong together**: after a run of `fb2_plate.py` alone, compare or build again.
- New: `test_neon_fields_are_dark_on_the_plate`, on every page with neon.
- **Open, seen on the simulator only:** when the helper writes the *same* name into `host` again, as `host --boot` does every three seconds,
  the field paints itself and its hot middle is gone until the glow changes next, up to a second later. The panel cannot see that a text was
  written again. A way out would be a hidden field for the helper and a second one that is shown, as with `hostby` on Info.

## 2026-12-30, fifteenth revision: Restart Display and Restart Radio on Info

**On glass: PENDING.** The MMDVM box is unplugged, so no real screen and no real driver has seen this yet; it has run on nxwright's simulator
only. **What to expect:** after the second tap on Restart Display the screen goes dark for about 2 s and the branded boot animation plays
again. After Restart Radio MMDVMHost starts anew. Neither reboots the operating system.

| Button | Says | Sends after the second tap |
|---|---|---|
| `b1` | Restart Display | `sudo sh -c 'sleep 1; systemctl restart nextiondriver' &` |
| `b2` | Restart Radio | `sudo systemctl restart mmdvmhost` |

- **The way** is that of the old RESTART button: `2A F1`, the text, `FF FF FF`. The helper `fb2-panel` is not involved. WPSD runs only what is
  on its whitelist: "Restart buttons" in `../host/INSTALL.md`.
- **Two taps.** The first one only makes the button say `Tap again`. The second one within 5 s sends. After that time (timer `again`), after a
  tap on the other button, or when the page closes, the first tap is forgotten. The hotspot has no part in that.
- **Restart Display ends the driver that runs the command.** So the command goes to the background and waits a second, and the driver is done with
  it by then. systemd should do the restart by itself, also when the shell that asked for it ends together with the driver.
- **Look.** Beside HOME in the footer, 98x34, in its blue: border (`Still`, `FULL`) and words are neon that stands still. No tick paints there.
  All that moved on Info moves as before.
- **Two pictures per button** (326 to 329): what it says is in the picture, and `pic` and `pic2` are always the same one, so no press or release
  can paint the wrong words. The generator cuts the second ones from a page with `again=True`; the previews show the first ones only.
- The hidden fields `t200` and `t2` of Info are now in the box at the top: the host writes `t2` every second, and that paints its box.

**Sizes.** `.tft` 16,710,592 bytes (16,639,692 before) of 32 MB; memory of Info 2,020 of 8,192 bytes; the largest page is still DMR, 3,316.
Atlas 480x6165. Event code of Info: `fxtimer` 23,145 bytes, whole page 24,176.

**Tests.** New: `test_restart.py`.

## 2026-12-30, sixteenth revision: the letters of Europe, project in UTF-8

**On glass: PENDING.** This has run on nxwright's simulator only. **Only the 3.5" has it.** The other sizes are as they were, see "Size
rollout order" at the end.

**What is covered.** ASCII, the letters of Latin-1, Latin Extended-A but for the long s, and Ș ș Ț ț: Polish, Czech, Slovak, German, French,
Spanish, Portuguese, Italian, Nordic, Hungarian, Croatian, Slovenian, Romanian, Baltic, Turkish. **Cyrillic and Greek are not included**, nor
are Asian scripts: a letter the fonts lack is a blank. There is nothing to choose and nothing to detect, one build has them all.

**Fonts** (`fb2_fonts.py`). What a font had is the same, dot for dot. A new letter is the plain letter of that font with the mark from the
typeface. Accents above capitals are made lower where the cell has no room. In Roboto Mono ď, ľ, ť and Ľ come from the typeface as a whole, and are
narrowed into their cell. The hot middle of the neon has no accents where they are too thin for one, the glow has them all.

**UTF-8.** `encoding = "utf-8"` in `app.toml`. The host sends UTF-8 anyway; in Latin-1 the panel showed every such letter as two wrong ones.

- `strlen`, `substr` and `spstr` count letters in such a project, so the running texts move by whole letters. Only `txt_maxl` counts bytes and
  can cut a letter in half. So fields with names have twice the room (`FREE` in `fb2_scroll.py`), and a running text is cut by `substr`
  before it is set. The aliases, `t8` and `t9` of DMR, keep 40 bytes: DMR carries 31 at most.
- The list of characters by width is longer now than one text of the panel should be. The code looks through it in parts of 96 bytes.
- The clock and the selectors measure only digits and ASCII of their own; nothing had to change there.
- **The degree sign.** The host sends the temperature with the sign as the single byte B0, which is no character in UTF-8. So `t20` is hidden
  now, and the panel shows number and unit in a field of its own, `cputemp`, which also has the colour. If a host sends the sign in UTF-8
  that works as well.
- **`fb2-panel`** sends `name` with its letters, and all else in ASCII as before. It belongs together with this `.tft`: on an older one such a name
  has two wrong characters for each letter.

**Watch on glass:** the temperature and its degree sign; a long name with accents while it runs; and whether the lights hesitate for a moment
when a new long text arrives, because measuring one takes more steps than before.

**Sizes.**

| | Before | Now | Limit |
|---|---|---|---|
| `.tft`, bytes | 16,710,592 | 19,097,800 | 32 MB |
| `.hmi`, bytes | 27,459,571 | 29,860,304 | |
| fonts, bytes | 985,218 | 3,355,180 | |
| memory of DMR, the largest page | 3,316 | 4,264 | 8,192 |
| memory of Callers | 2,980 | 3,700 | 8,192 |
| memory of MMDVM | 2,656 | 3,156 | 8,192 |
| event code of MMDVM, whole page | 138,769 | 147,305 | |

The K series has the 32 MB. **A Basic (T) model with 16 MB cannot take this build**; it was 66 KB below that before.

| Font | Height | Glyphs before | Glyphs now | Bytes before | Bytes now | |
|---|---|---|---|---|---|---|
| `font-00` | 16 | 95 | 288 | 3,171 | 10,571 | +7,400 |
| `font-01` | 24 | 95 | 288 | 4,462 | 15,662 | +11,200 |
| `font-02` | 32 | 95 | 288 | 6,026 | 21,915 | +15,889 |
| `font-03` | 40 | 95 | 288 | 7,807 | 27,782 | +19,975 |
| `font-04` | 16 | 95 | 288 | 3,167 | 10,934 | +7,767 |
| `font-05` | 24 | 95 | 288 | 4,925 | 17,109 | +12,184 |
| `font-06` | 32 | 95 | 288 | 7,130 | 24,884 | +17,754 |
| `font-07` | 40 | 95 | 288 | 8,870 | 30,997 | +22,127 |
| `font-09` | 28 | 224 | 297 | 6,471 | 11,679 | +5,208 |
| `neon-0` | 28 | 95 | 288 | 16,388 | 55,301 | +38,913 |
| `neon-1` | 28 | 95 | 288 | 16,947 | 56,706 | +39,759 |
| `neon-2` | 28 | 95 | 288 | 17,314 | 57,701 | +40,387 |
| `neon-3` | 28 | 95 | 288 | 17,643 | 58,561 | +40,918 |
| `neon-call-00-18-0-0` | 18 | 95 | 288 | 3,903 | 12,922 | +9,019 |
| `neon-call-00-18-0-1` | 18 | 95 | 288 | 4,025 | 13,281 | +9,256 |
| `neon-call-00-18-0-2` | 18 | 95 | 288 | 4,104 | 13,532 | +9,428 |
| `neon-call-00-18-0-3` | 18 | 95 | 288 | 4,197 | 13,822 | +9,625 |
| `neon-call-00-18-0-hot` | 18 | 95 | 288 | 2,525 | 8,201 | +5,676 |
| `neon-call-03-44-1-0` | 44 | 95 | 288 | 15,093 | 53,909 | +38,816 |
| `neon-call-03-44-1-1` | 44 | 95 | 288 | 15,739 | 56,064 | +40,325 |
| `neon-call-03-44-1-2` | 44 | 95 | 288 | 15,929 | 56,825 | +40,896 |
| `neon-call-03-44-1-3` | 44 | 95 | 288 | 16,316 | 58,034 | +41,718 |
| `neon-call-03-44-1-hot` | 44 | 95 | 288 | 7,629 | 25,422 | +17,793 |
| `neon-call-06-31-2-0` | 31 | 95 | 288 | 13,449 | 45,960 | +32,511 |
| `neon-call-06-31-2-1` | 31 | 95 | 288 | 14,122 | 48,085 | +33,963 |
| `neon-call-06-31-2-2` | 31 | 95 | 288 | 14,449 | 49,145 | +34,696 |
| `neon-call-06-31-2-3` | 31 | 95 | 288 | 14,849 | 50,404 | +35,555 |
| `neon-call-06-31-2-hot` | 31 | 95 | 288 | 5,936 | 19,666 | +13,730 |
| `neon-call-06-38-0-0` | 38 | 95 | 288 | 12,842 | 44,040 | +31,198 |
| `neon-call-06-38-0-1` | 38 | 95 | 288 | 13,407 | 46,027 | +32,620 |
| `neon-call-06-38-0-2` | 38 | 95 | 288 | 13,674 | 46,808 | +33,134 |
| `neon-call-06-38-0-3` | 38 | 95 | 288 | 14,042 | 47,890 | +33,848 |
| `neon-call-06-38-0-hot` | 38 | 95 | 288 | 5,989 | 19,711 | +13,722 |
| `neon-call-07-38-2-0` | 38 | 95 | 288 | 18,567 | 64,541 | +45,974 |
| `neon-call-07-38-2-1` | 38 | 95 | 288 | 19,535 | 67,652 | +48,117 |
| `neon-call-07-38-2-2` | 38 | 95 | 288 | 20,024 | 68,879 | +48,855 |
| `neon-call-07-38-2-3` | 38 | 95 | 288 | 20,670 | 70,686 | +50,016 |
| `neon-call-07-38-2-hot` | 38 | 95 | 288 | 7,934 | 26,159 | +18,225 |
| `neon-call-07-38-20-0` | 38 | 95 | 288 | 22,173 | 76,639 | +54,466 |
| `neon-call-07-38-20-1` | 38 | 95 | 288 | 23,280 | 80,182 | +56,902 |
| `neon-call-07-38-20-2` | 38 | 95 | 288 | 23,982 | 82,192 | +58,210 |
| `neon-call-07-38-20-3` | 38 | 95 | 288 | 24,846 | 84,925 | +60,079 |
| `neon-call-07-38-20-hot` | 38 | 95 | 288 | 10,041 | 32,535 | +22,494 |
| `neon-call-07-38-28-0` | 38 | 95 | 288 | 23,098 | 79,437 | +56,339 |
| `neon-call-07-38-28-1` | 38 | 95 | 288 | 24,191 | 82,942 | +58,751 |
| `neon-call-07-38-28-2` | 38 | 95 | 288 | 24,911 | 85,004 | +60,093 |
| `neon-call-07-38-28-3` | 38 | 95 | 288 | 25,779 | 87,742 | +61,963 |
| `neon-call-07-38-28-hot` | 38 | 95 | 288 | 10,967 | 35,356 | +24,389 |
| `neon-call-07-38-38-0` | 38 | 95 | 288 | 24,269 | 82,983 | +58,714 |
| `neon-call-07-38-38-1` | 38 | 95 | 288 | 25,380 | 86,535 | +61,155 |
| `neon-call-07-38-38-2` | 38 | 95 | 288 | 26,088 | 88,584 | +62,496 |
| `neon-call-07-38-38-3` | 38 | 95 | 288 | 26,949 | 91,297 | +64,348 |
| `neon-call-07-38-38-hot` | 38 | 95 | 288 | 12,148 | 38,930 | +26,782 |
| `neon-call-07-45-2-0` | 45 | 95 | 288 | 18,794 | 65,322 | +46,528 |
| `neon-call-07-45-2-1` | 45 | 95 | 288 | 19,764 | 68,549 | +48,785 |
| `neon-call-07-45-2-2` | 45 | 95 | 288 | 20,262 | 69,861 | +49,599 |
| `neon-call-07-45-2-3` | 45 | 95 | 288 | 21,009 | 72,348 | +51,339 |
| `neon-call-07-45-2-hot` | 45 | 95 | 288 | 8,362 | 27,280 | +18,918 |
| `neon-freq-0` | 41 | 95 | 288 | 17,614 | 61,354 | +43,740 |
| `neon-freq-1` | 41 | 95 | 288 | 18,394 | 63,748 | +45,354 |
| `neon-freq-2` | 41 | 95 | 288 | 18,839 | 64,706 | +45,867 |
| `neon-freq-3` | 41 | 95 | 288 | 19,501 | 66,578 | +47,077 |
| `neon-freq-hot` | 41 | 95 | 288 | 7,840 | 25,825 | +17,985 |
| `neon-hot` | 28 | 95 | 288 | 7,078 | 23,464 | +16,386 |
| `neon-last-0` | 26 | 95 | 288 | 12,902 | 43,744 | +30,842 |
| `neon-last-1` | 26 | 95 | 288 | 13,579 | 45,757 | +32,178 |
| `neon-last-2` | 26 | 95 | 288 | 13,891 | 46,759 | +32,868 |
| `neon-last-3` | 26 | 95 | 288 | 14,281 | 47,915 | +33,634 |
| `neon-last-hot` | 26 | 95 | 288 | 5,736 | 19,220 | +13,484 |

**Tests.** New: `test_letters.py`, which looks for the letters of nine languages in every font, for "Andrzej Wólka" (SP0DEMO, made up) in the
preview of Callers and on the simulated screen, and for half letters in a running text. `test_scroll.py` and `test_temp.py` have texts in UTF-8.
The tests of `../host` work with real waiting times: next to a full run of the others a few of them can fail, alone they pass.

## 2026-12-30, seventeenth revision: MMDVM-Display, steady call and frequencies, a clock for every time zone

**On glass: PENDING.** This has run on nxwright's simulator only; `.hmi` and `.tft` have not been built. Only the 3.5" has it. Where the
entries above say something else about the clock, about `t4`, `t30` and `t32`, or about `TIME_ZONE`, this one holds.

WPSD 2026.12.62 has a new driver of the screen, MMDVM-Display, in place of NextionDriver. What it writes was read in the public source
it is related to, `Nextion.cpp` of g4klx/Display-Driver, and in the strings of the program; not measured on the line.

**Errors, "0x02 invalid component ID"** (`fb2_driver.py`). After every `MMDVM.status.val=...` the driver sends `click S0,1`, to the page
that is open. No page had an `S0`, and that is what a panel answers with 0x02; a value for a variable that is not there gives 0x1A.
Every page has one now, a touch area of 2x2 in the corner without code, last in the list, so no component has another number.

- `status` was there already, global, from the base project. New on MMDVM: `cpuload`, `msg1`, `msg2`.
- Info, Callers and the selectors open without the driver knowing. It goes on writing its readings there, so they have `t20` to `t23` and
  `cpuload` as variables.
- **The simulator says nothing to a `click` that leads nowhere.** `test_driver.py` looks for the component itself.
- **Not done:** a page `FM`. The driver opens it by name, `page FM`, and writes `t0` and the RSSI into `t2`. As long as there is none the panel
  answers 0x03 and stays where it is. And `A1` to `A6`, `N0` to `N6`: the related source sets their colours, for the layouts of ON7LDS.

**Call and frequencies stand still** (`STEADY` in `fb2_trials.py`). Their glow changed its font ten times in 4.4 s, and each time the whole
field was drawn anew, which flashes on a real panel. Now they have one font, the glow of strength 2 of 0 to 3, and are drawn when their text changes, never else.
`t4`, `t30` and `t32` are hidden, like `t2` and `t20`: the panel takes a text over into `own`, `rxf` and `txf` only if it is another one. NextionDriver
writes the frequencies again every few seconds, so without that they would flash there and lose their hot middle.
ON THE AIR, the last caller, the words on the buttons and all lights move as before. Six fonts are gone, `neon-0`, `-1`, `-3` and `neon-freq-0`, `-1`, `-3`.

**Clock** (`fb2_clock.py`). The panel reads `t2` in every form `%x` has with numbers, two or four digits for the year, month, day or year first, and
the time with 24 hours or with AM and PM. It shows 24 hours and two digits, in the order of the driver.

- **No time zone in the theme.** `TIME_ZONE`, `ZONES` and the table of the years are gone. `fb2-panel timezone` writes `tz_off`, `tz_src`, `tz_ord` and
  `tz_abbr` into global variables of MMDVM, every 30 seconds and while the hotspot starts; see "Time zone" in `../host/INSTALL.md`.
- **UTC or local.** The driver as shipped sends UTC (`UTC=1`), so local time is `t2` plus `tz_off`; MMDVMHost sends local time, and UTC is `t2` minus
  `tz_off`. `tz_src` says which. The helper reads it from the settings of the driver and never writes them.
- **Half and quarter hours** work, and so do summers that go over New Year. The hour that comes twice in autumn is right with a driver that sends UTC.
  With one that sends local time UTC may be an hour off for up to 30 seconds after a change.
- **On the page of a mode** the clock counts by itself, as before; if `tz_off` changes meanwhile it moves by the difference, once.
- **Without the helper**: AM and PM count as UTC, and the corner stays empty; 24 hours count as local time, without a zone, and the UTC row stays empty.
- **Colours**: UTC with its caption yellow, local time and its zone green.

**Sizes.** Memory in bytes, nxwright's calculation, of 8,192: DMR, the largest page, 4,400 (4,264 before); MMDVM 3,396 (3,156); Callers 3,936
(3,700). The fonts are 2,992,932 bytes (3,355,180). The size of the `.tft` is not known until it is built; it should be smaller.

**Tests.** `test_utc.py` is new: eleven places from Honolulu to Kiritimati against the time zone database, in every form. New: `test_driver.py`, and
`Zone` in `../host/test_fb2_panel.py`.

**Build with one Python.** `python3 build.py`, the one of the system (Pillow 12.1.1), for `../source` and for the previews. The Python of nxwright
(Pillow 13.0.0) is for the tests: with it 21 neon fonts come out a little different, a few dots one level of the glow up or down. Previews from
the one and `../source` from the other, and nine tests fail with 32 or 38 where 24 is allowed: `test_neon_against_the_still` and
`test_long_caller_and_the_end_of_the_call`. Then build again and copy; the tolerance is right.

## 2026-12-31, eighteenth revision: Last Callers with flags, one light on the steel, steady names of the modes

**On glass: PENDING.** Seen on nxwright's simulator only. The nine points are the Captain's list of 2026-12-31. Only the 3.5" has it. Where the
entries above say something else about these places, this one holds.

- **Info on the home page** (`b2`) has a tube round it, like the tiles beside it. The tube stands still, the word breathes in step with those of the
  other two buttons.
- **Boot page.** NOTICE says now that some features may or may not work; larger, and in full amber.
- **Info page.** Five lines in the first panel instead of four, 17 px apart. The new one is the address of the designer, with the remark that
  the call in it is their old one. `check_people()` lets the address through on Info and nowhere else. The page is drawn by `about()` in
  `fb2_plate.py` now, that of the kit has no room for the line. The seven modes on it are neon tiles that stand still.
- **Last Callers.** The button that unlinked the last mode is gone, with its answer. New per row: the flag `f1` to `f4` and the country `k1` to
  `k4`. In the footer the slogan and the globe. A picture field of a new page is made by `add_pages()` in `apply_fb2.py`, the kit can add text
  fields only. **An `/etc/fb2-panel.conf` from before needs two changes, see "Last callers" in `../host/INSTALL.md`,** or flags and countries stay empty.
- **DMR** has the slogan too. The place of the answer to UNLINK was there, and nothing else on this page is free. So the answer stands on the button
  itself, in the place of its lettering: `say` is hidden, and `badge_code()` in `fb2_select.py` paints its text when it changes, over a crop of the
  badge without lettering; when it is gone, the badge as it is on the plate. The other mode pages have their field as before.
- **Names of the modes stand still**: in the button of the footer, and in the band under the top box, which is neon now as well.
- **One light on the steel.** The reflection ran over the logo and the title at the same time. Now it goes over the logo first, and when it has left
  that, over the title: `FIRST` and `SECOND` in `fb2_trials.py`, 18 and 22 ticks, then 4 ticks of rest. A round takes 8.8 s, as the lights do. Home
  page and boot page have the logo alone, with the round of 4.4 s they had.

**Sizes.** `.tft` 18,973,240 bytes (18,985,192 before) of 32 MB. Memory in bytes, nxwright's calculation, of 8,192: DMR, the largest page, 4,492 (4,400);
Callers 4,328 (3,936); MMDVM 3,392. Atlas 480x6148.

**Tests.** New: the answer on the button of DMR, UNLINK on every page of a mode, the order of the light on the steel.

## 2026-12-31, nineteenth revision: the page Map, where a caller is

**On glass: PENDING.** Seen on nxwright's simulator only. Only the 3.5" has it. `../previews/preview-maps.png` shows every kind of map.

A tap on a row of Last Callers opens the page `Map`, a tap anywhere on that goes back. It shows the hotspot and the caller with an arc in neon
between them, both towns, the distance, both local times if they differ, and where it is day and night.

**Who does what.** The panel has the maps and draws; it can look up nothing. So it sends `caller <row> <callsign>`, and the helper finds out where
the caller is, chooses the map, works out the sun, the arc and the places of the labels, and writes eight fields, 300 to 1,550 bytes in all. What
they mean is at the top of `fb2_map.py`. `fb2_earth.py` draws the maps.

- **The `.tft` and the helper belong together.** The maps have a number, 40001 now. It is in the page and in `../host/neon-ultra-maps.json`; if the
  two differ the page says `UPDATE HELPER`. The number changes with `fb2_earth.py`, with the data in `maps/` and with the versions of numpy, scipy
  and Pillow. A hotspot then needs the new `neon-ultra-maps.json` with the new `.tft`.
- **Which map**: two countries, the globe, from one of twelve sides; the USA or Canada with their states if both are there, in two states; the same state
  or province alone; any other country alone, never nearer.
- **What is a picture and what a font.** The day is a picture for each side of the globe, for the USA with and without Alaska and Hawaii, and for Canada:
  numbers 330 to 345, with the one of the empty space. The night, and everything that is shown alone, are letters 160 pixels high in `map.zi`, a layer of
  one colour each. So there is room for all 293 countries, states and provinces.
- **Day and night.** The helper says for every 5 rows from where to where it is day. Night is painted first, the day over it, with the twilight in a
  font of its own. It is that of the moment of the tap; only the clocks go on.
- **The banner** hides less than half of what is under it. It is at the top, in the middle or at the bottom, wherever it hides least of the arc, and it
  never touches an end of it: 1,500 contacts at random. Its small texts have a shadow, or snow and borders would make them hard to read.
- **Nothing moves.** The arc, the rings and the callsign only glow, and are painted once. The callsign has the weakest glow there is and a darker yellow.
- **The rows of Last Callers are global** now, so that this page can read them and they are still there when it goes back. However else that page opens,
  they are empty at first, as before. `maprow` in `program.nx` tells the two apart.

**Where a caller is.** HamDB, then callook.info, which has only the USA. Kept for a day in `/run`. If neither knows, the middle of the state or country
that the dashboard names: then the ring has gaps, and the town and the distance, which is rounded, have a `~`.

**What the tests have found, now put right:**

- **On a WPSD with MMDVM-Display no tap on a row reached the helper**: `neon-ultra-taps` let only `link`, `unlink` and `status` through. Now a test
  takes every command out of the pages. And both `k9pop-nextion-helper` scripts start that service anew; before, an old one went on after an update.
- Seven countries had no flag and no code, on Last Callers too, because `FLAG_LIST` has a line break in their names: Bosnia-Herzegovina, El Salvador,
  the Falkland Islands, French Guiana, Hong Kong, the Slovak Republic, Great Britain.
- Countries without an outline, Monaco and Macau for two, and overseas parts such as Reunion, were taken for their neighbours. Guadeloupe had the time of Paris.
- Germany had no clock if only the country was known: it has two zones on paper, with the same time.

**Sizes.** `.tft` 29,532,788 bytes of 32 MB (18,973,264 without the maps): pictures 17,158,284, fonts 9,852,395, code 2,269,808. At 115200 baud that is some
100 minutes, by what 19 MB took. Memory in bytes, nxwright's calculation, of 8,192: DMR, the largest page, 5,296; Map 5,004; Callers 4,336; MMDVM 4,196. Of that
2,360 are global.

**Tests.** `test_map.py` is new: the finger on a row, what the panel sends, and what it draws from the answer, for nine kinds of map. In
`../host/test_fb2_panel.py` the classes `Globe`, where a caller is and which map that needs, and `Taps`. `map_previews.py` makes the previews of
this page; `build.py` does not, because it needs the simulator.

**Open.** How long the real panel takes to draw a map. Whether the letters of the maps, which are not ASCII, get through MMDVM-Display. Weather on the
map is for later, by the Captain's word.

## 2026-12-31, twentieth revision: local time on WPSD Palisade, one moment for the steel

The build with the maps has been on the glass of the 3.5". Two things came back from there. **On glass: PENDING** for both answers.

- **Both clocks showed UTC.** Not the theme: WPSD Palisade keeps the system of the hotspot on UTC and puts it back to that at every start, so the
  driver and the helper both took UTC for local time. The zone of the dashboard is in `/opt/wpsd/etc/config/clock.env`. `neon-ultra` now sets the
  system to it, in every round of its two services (`set_zone()`, see "Time zone" in `../host/INSTALL.md`). On Pi-Star and the classic WPSD it
  reads `/etc/timezone` and `/etc/localtime` as before and sets nothing: there the dashboard has set the system already, and a stale
  `/etc/timezone` would undo that. `TZ=` in that file is checked before it is used: it must look like a name of a zone, and the system must have it.
- **Logo and title shine together again**, by the Captain's word. This replaces "One light on the steel" of the eighteenth revision. `FIRST` and
  `SECOND` are gone from `fb2_trials.py`: all steel of a page begins with the round and is through after `SWEEP`, 18 of 22 ticks. A round takes 4.4 s on
  all pages, as it did on the home page. Both are at full light at the same ticks, 3 to 15; the title, which is wider, begins a tick earlier.

**Sizes.** `.tft` 29,514,196 bytes of 32 MB (29,532,788 before). Atlas 480x6119. Memory as before. Maps 40001, as before.

**Tests.** `test_lights.py`: both are lit at the same ticks, and both rest at the same. In `../host/test_fb2_panel.py` the class `Zone`.

## Design ruling — restart buttons only (Captain, 2026-12-30, final)
Existing screens keep their animations as-is (tile swirl, MMDVM orbit,
RX/TX running edges stay).  The two NEW Info-page restart pills get neon
glow on text AND border, static — no swirling light on those two.
Other new controls: ask the Captain before adding or removing motion.

## Size rollout order (Captain, 2026-12-30, standing)
Everything — fonts, UTF-8, restart pills, selectors — must work on OUR 3.5"
glass first.  Only when the 3.5" is proven good do we roll out to the other
screen-size families.  Do not queue or start other-family passes until the
Captain says go.

**He has said go on 2026-12-31**: the same Neon-Ultra for 2.4", 2.8", 3.2", 4.3", 5.0" and 7.0", with the helper and the guides in each folder.
