# "Show Picture Error!" on the tester's self-compiled Neon-Ultra

## Short answer

- He compiled our K-series project for a **P-series (Intelligent)** or E-series device. We have never built or tested
  Neon-Ultra for those. They store pictures compressed; K stores them raw.
- The sheets are **in his tft, with the right numbers**. Some `xpic` crops from a sheet draw and others from the same
  sheet fail. So this is not a dropped picture or a shifted ID.
- Most likely the P firmware cannot reliably cut small pieces out of our very large compressed sheets. **This is a
  hypothesis**: why one crop fails and another works is not known.
- Stopgap: switch the lights off in the code (two lines per page, below). Candidate real fix: a P build with much
  smaller sheets, which has to be tried on his panel.
- No source file was changed. Nothing was built.

## Evidence

### Well supported

| Finding | Evidence |
|---|---|
| Compiled for P or E, not K | His log says 524288 bytes of memory. In nxwright's table (`project/screen_models.py`) only P and E Nextion models have that; NX8048K050 and K070 have 8192. |
| His pictures are compressed | P/E use picture format 4 (compressed), K uses format 0 (raw). That explains 6.2 MB of pictures and a 12.3 MB tft against our 31.3 MB (5.0"/7.0"). The smaller file is not a sign of missing sheets. |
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
- The photo also has errors inside the RX box and by the TEMP row, where I found no matching `xpic` on the home page.

### The three clues

1. **P-series memory figure:** yes, this is the key difference.
2. **Sheets dropped, or IDs shifted:** no, see above. The Editor's limit of 622,592 px is exactly 1024 x 608. Our
   800x778 sheet passes on area (622,400) but is higher than 608 rows. Whether height matters at run time is unknown.
3. **12.3 MB against 29.5 MB:** explained by compression, and the 29.5 MB file is the 3.5" one. I did not recompute the
   6,195,812 bytes: that script needed approval. It is ready in `/tmp/vidframes/p_size.py` (reads only).

## What to do

### 1. Ask the tester

- The exact model on the back of the panel (`NX8048P050`, `NX8048P070`, `NX8048K050`, ...).
- The model chosen in the Editor under **Device**, and which project he opened (5.0 or 7.0).
- Does the Editor's **Debug** simulator show the error too?

**If the panel is a K model:** set Device to that model, or flash our ready `.tft` of that size.

**If it is a P model:** our `.tft` is not the answer. It is built for K and a panel should refuse another model's file.
Use 2, then 3.

### 2. Stopgap and test: lights off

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

- Errors gone and the clock on time: the sheet crops are the cause. He has a usable, still theme meanwhile.
- A few crops remain that do not use these counters, such as the signal bars on DMR (`DMR.nx` 5622 and 5626).
- Errors still on the home page: the cause is wider than the sheets, and step 3 will not be enough.

### 3. Candidate fix: a P build with small sheets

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
MODEL, ROTATION = "NX8048P050", 0   # his exact model
SHEET = 240                         # rows per sheet; try 240 first, then 128
```

- At 240 rows the 5.0" atlas becomes about 38 pictures instead of 12, and the most the panel can have to unpack for one
  crop falls to about a third.
- `apply_fb2.py` needs no change: `cut_sheets()` and `on_sheet()` take the height from the layout and number the
  pictures. Asserts stop the build if a piece or the signal bars do not fit, so a height that is too small fails loudly.
- The generator has to run again. Cutting the PNGs by hand would leave the numbers in every `xpic` wrong.
- Regenerate with `python3 build.py` in that folder's `tools/`, in the build tree (it needs `fb1/tools`), then make the
  hmi and tft as usual. Check that the kit accepts a P model: I could not read `fb1/tools`.
- If it is still slow, raise `fxtimer.tim` or drop the RX and TX lights on P.

Do not publish it as a fix before he has seen it work.

### 4. README

Say that the files are for the **K (Enhanced)** models in the table, and that compiling the `.hmi` for a P or E panel is
untested and currently shows "Show Picture Error!".

## Still open on our side

The current 3.5" build (1024-row sheets) has not been on our own panel. Flash it once. This report says nothing against
it: K pictures are raw, and the older 1600-row sheets worked.
