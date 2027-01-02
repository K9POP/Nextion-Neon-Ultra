# "Show Picture Error!" on a P-series panel

## Short answer

- Symptom: a user compiled the K-series project in the Nextion Editor and flashed it. Wherever the animated lights are
  drawn, the screen says "Show Picture Error!".
- The project was compiled for a **P-series (Intelligent)** or E-series device. The normal Neon-Ultra files are not
  built for those. They store pictures compressed; K stores them raw.
- The sheets are **in the compiled tft, with the right numbers**. Some `xpic` crops from a sheet draw and others from
  the same sheet fail. So this is not a dropped picture or a shifted ID.
- Most likely the P firmware cannot reliably cut small pieces out of our very large compressed sheets. **This is a
  hypothesis**: why one crop fails and another works is not known.
- Workaround: switch the lights off in the code (two lines per page, below). Candidate real fix: a P build with much
  smaller sheets. It exists ([Neon-Ultra-5.0-P050](Neon-Ultra-5.0-P050/README.md)) but has not run on a P panel yet.

## Evidence

### Well supported

| Finding | Evidence |
|---|---|
| Compiled for P or E, not K | The compile log says 524288 bytes of memory. In nxwright's table (`project/screen_models.py`) only P and E Nextion models have that; NX8048K050 and K070 have 8192. |
| The pictures in that tft are compressed | P/E use picture format 4 (compressed), K uses format 0 (raw). That explains 6.2 MB of pictures and a 12.3 MB tft against our 31.3 MB (5.0"/7.0"). The smaller file is not a sign of missing sheets. |
| It is the 800x480 layout (5.0" or 7.0" project) | The error boxes in the video sit on the `xpic` coordinates of `Neon-Ultra-5.0/source/pages/MMDVM.nx`. |
| The errors on the logo come from `xpic` | In the video each new box matches one tick of `fxt0`, by its left edge and by how many letters fit (below). |

Logo crops, read from the video frames (`g001` to `g029`):

| Frame | Tick | Crop, `MMDVM.nx` | Letters that fit |
|---|---|---|---|
| g001 | 14 | `xpic 147,11,68,42,284,60,303` | 9 |
| g005 | 15 | `xpic 153,11,62,40,700,82,307` | 8 |
| g010, g015 | 16 | `xpic 172,11,43,40,700,164,307` | 6 |
| g020, g025 | 17 | `xpic 189,12,26,39,228,408,307` | 4 |
| g029 | 18 | `xpic 202,24,11,27,781,640,307` | 2 |

Two things follow:

1. **Crops fail selectively.** The strip under the callsign (`xpic 324,47,115,15,...`) shows the error on ticks 14 and
   16, where it reads sheet 304 at 259,763. It is clean on ticks 15, 17 and 18, where it reads sheet 312 at 674,742.
   The RX border is repainted every tick from sheets 304, 305, 307, 309 to 312 and 314, and shows no error in the video.
   So sheets 304 and 307 work for some crops and fail for others.
2. **The animation is far too slow.** About 4 ticks pass in the 7 s video. The timer is set to 200 ms, so about 35 were
   due: roughly 8 times too slow. (Estimate: it assumes the 29 frames are spread evenly over the 7 s.)

### Hypothesis

Compressed pixels are runs of varying length, and format 4 as nxwright documents it has no row index. To cut a piece
from row 760 of an 800x778 sheet, the panel probably has to unpack everything above it. The home page does that some
35 times or more per tick. That fits the slowness. It does not by itself explain the error text: a time or buffer limit
in the firmware is a guess.

### Not explained

- The photo shows errors on the RX border, which the video does not. It was taken at another moment (its logo box fits
  tick 1), perhaps with another build.
- The photo also has errors inside the RX box and by the TEMP row, where no matching `xpic` was found on the home page.

### Other causes checked

1. **Memory figure of the P series:** this is the key difference.
2. **Sheets dropped, or IDs shifted:** no, see above. The Editor's limit of 622,592 px is exactly 1024 x 608. Our
   800x778 sheet passes on area (622,400) but is higher than 608 rows. Whether height matters at run time is unknown.
3. **12.3 MB against 29.5 MB:** explained by compression, and the 29.5 MB file is the 3.5" one. The
   6,195,812 bytes of pictures in the compile log have not been recomputed.

## What to do

### 1. Check the panel and the Editor

- The exact model on the back of the panel (`NX8048P050`, `NX8048P070`, `NX8048K050`, ...).
- The model chosen in the Editor under **Device**, and which project is open (5.0 or 7.0).
- Whether the Editor's **Debug** simulator shows the error too.

**If the panel is a K model:** set Device to that model, or flash our ready `.tft` of that size.

**If it is a P model:** our `.tft` is not the answer. It is built for K and a panel should refuse another model's file.
Use 2, then 3.

### 2. Workaround and test: lights off

In the Nextion Editor, in the code of `fxtimer` on **every page** that has these lines, change

```
fxt0=fxs0%22
fxt1=fxs0%44
```

to

```
fxt0=100
fxt1=100
```

Leave the rest. On a page with only one of the lines, change that one. (In our source: `MMDVM.nx` lines 1565-1566,
`DMR.nx` 6400-6401, `WPSD.nx` 18-19.) Every step is inside `if(fxtN>=10) { if(fxtN<20) ...`, so 100 matches none and
those lights paint nothing. Clock, temperature, callsign and running text are separate code in the same timer and go on.

- Errors gone and the clock on time: the sheet crops are the cause, and the theme is usable, without moving lights.
- A few crops remain that do not use these counters, such as the signal bars on DMR (`DMR.nx` 5622 and 5626).
- Errors still on the home page: the cause is wider than the sheets, and step 3 will not be enough.

### 3. Candidate fix: a P build with small sheets

**Superseded by "P050 build" at the end.** The values 240 and 128 below do not work as written: one piece is 480 rows
high, and the RSSI bars need 146.

`Neon-Ultra-3.5/tools/fb2_fx.py`, line 58:

```python
SHEET = min(1600, 1024, 622592 // DW)
```

becomes

```python
SHEET = getattr(size_cfg, "SHEET", min(1600, 1024, 622592 // DW))
```

`size_cfg` is already imported there. K builds stay as they are. In the `size_cfg.py` of a new P folder:

```python
MODEL, ROTATION = "NX8048P050", 0   # the exact model of the panel
SHEET = 240                         # rows per sheet; try 240 first, then 128
```

- At 240 rows the 5.0" atlas becomes about 38 pictures instead of 12, and the most the panel can have to unpack for one
  crop falls to about a third.
- `apply_fb2.py` needs no change: `cut_sheets()` and `on_sheet()` take the height from the layout and number the
  pictures. Asserts stop the build if a piece or the signal bars do not fit, so a height that is too small fails loudly.
- The generator has to run again. Cutting the PNGs by hand would leave the numbers in every `xpic` wrong.
- Regenerate with `python3 build.py` in that folder's `tools/`, in the build tree (it needs `fb1/tools`), then make the
  hmi and tft as usual.
- If it is still slow, raise `fxtimer.tim` or drop the RX and TX lights on P.

It is not a confirmed fix until it has been seen to work on a P panel.

### 4. Which panels the files are for

The files are for the **K (Enhanced)** models in the table of the [README](README.md). Compiling the normal `.hmi` for a
P or E panel is not supported and shows "Show Picture Error!".

## P050 build

The panel that showed the error is an NX8048P050. The test build for it is in
[Neon-Ultra-5.0-P050](Neon-Ultra-5.0-P050/README.md): **built for the P050 device, not yet run on a P panel**.

### What changed (build tree)

- `fb2-3.5/tools/fb2_fx.py`, class `Atlas`: a piece higher than `SHEET` is stored in slabs of `SHEET` rows, and a crop
  that spans several slabs becomes one `xpic` per slab. `Lane.finish()` takes the list. A new assert stops the build if the
  RSSI bars do not fit on the first sheet.
- `fb2-5.0-p050/tools/size_cfg.py`: `SHEET = 160`.
- K folders set no `SHEET`, and none of their pieces is higher than a sheet. By reading the code, their atlas and crops
  come out the same; the K check below proves it or not.

### Why 160

- The 480 rows are the strips for the left and right sides of a box: `Lane.strip()` cuts them at the screen height.
  Splitting them removes that limit.
- The next limit is the RSSI bars, rows 102 to 146 of the first sheet. 160 is a round number just above.
- If the panel unpacks a sheet from its top, one crop costs at most 160 rows instead of 778, about a fifth. With
  480 it would be about three fifths.
- Price: 56 sheets instead of 12, and one to three more `xpic` for a tall side. Each of those reads a
  small sheet.

### Build commands

They run in the build tree, which is not part of this repository.

```bash
cd ~/builds/github/wpsd-nextion-fb1
NX=~/builds/nxvenv/bin/nxwright; D=fb2-5.0-p050; R=~/downloads/nextion/render/$D
(cd $D/tools && ~/builds/nxvenv/bin/python build.py) && $NX check $R &&
rsync -a --delete $R/ $D/source/ &&
$NX build $D/source $D/hmi/$D.hmi --overwrite --no-lock --no-backup &&
$NX compile $D/source $D/tft/$D.tft --overwrite
```

K check, in a throwaway copy so that `fb2-5.0` stays untouched:

```bash
cp -r fb2-5.0 fb2-5.0-kcheck
sed -i 's/^RENDER = "fb2-5.0"/RENDER = "fb2-5.0-kcheck"/' fb2-5.0-kcheck/tools/size_cfg.py
(cd fb2-5.0-kcheck/tools && ~/builds/nxvenv/bin/python build.py)
diff fb2-5.0/tools/fb2_layout.json fb2-5.0-kcheck/tools/fb2_layout.json
cmp fb2-5.0/tools/out/pic-anim.png fb2-5.0-kcheck/tools/out/pic-anim.png
```

### What to expect

- `checks: OK`, a line `atlas: pictures 303 to ...` with 56 numbers, and `screen = "NX8048P050"` in
  `$R/app.toml`. `nxwright check` should say 0/0.
- K check: `diff` shows only the `name` line, `cmp` shows nothing.

### Remaining risk

- That sheet height causes the error is still a hypothesis, and we have no P panel. If the error stays, use the
  "lights off" test in step 2 to see whether the crops are the cause at all.
- It may still be slow: the home page makes as many crops per tick as before, or a few more. Then raise `fxtimer.tim`.
- The badge that shows the answer to UNLINK is restored from the page plate, whose pieces are not made smaller. An error
  only there would point to that.

## The 3.5" K build

The previous 3.5" build (1600-row sheets) ran on our own panel. The current one (1024-row sheets) has not been flashed to
it yet. This report says nothing against it: K pictures are raw, and the larger sheets worked.
