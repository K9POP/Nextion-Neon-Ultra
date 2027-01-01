# Neon-Ultra 5.0" — experimental build for the P-series panel (NX8048P050)

**Not tested on a P-series panel yet.** This is a test build for a **Nextion NX8048P050**
(5.0", 800×480, P-series / "Intelligent": 128 MB flash, 512 KB RAM, pictures stored compressed).

The normal [Neon-Ultra-5.0](../Neon-Ultra-5.0) files are built for the **K-series**
(NX8048K050). Compiling that project for a P050 showed **"Show Picture Error!"** over the
animated neon lights (the `xpic` crops read from the big atlas sheet pictures), and the
animation ran about 8× too slow — see
[POLAND-PICTURE-ERROR.md](../POLAND-PICTURE-ERROR.md) for the evidence.

## What is different in this build

- Built for the **NX8048P050** device (screen model, P-series command set, compressed pictures).
- **Smaller atlas sheets:** the atlas is cut into **800×160** sheets (56 of them) instead of
  800×778 (12). That is the attempt at the fix: if the panel has to unpack a compressed sheet
  from its top for every crop, a crop now costs at most 160 rows instead of 778.
- Everything else is the same theme: same pages, texts, fonts, layout, host helper
  (use [Neon-Ultra-5.0/host](../Neon-Ultra-5.0/host) — same files).

## How to try it

**Flash the `.tft`** (simplest): put a FAT32 microSD card with
`Neon-Ultra-5.0-P050.tft` renamed to **`nx8048p050.tft`** in the screen's card slot and
power the screen on — it flashes itself (a few minutes), then remove the card and power on.

**Or compile the `.hmi`**: open `Neon-Ultra-5.0-P050.hmi` in Nextion Editor (Device must be
**NX8048P050**), Compile, flash the result.

**If "Show Picture Error!" is still there:** try the static variant with the lights off —
[Neon-Ultra-5.0/hmi/Neon-Ultra-5.0-nolights.hmi](../Neon-Ultra-5.0/hmi/Neon-Ultra-5.0-nolights.hmi)
(device NX8048P050 when compiling): it paints no animated lights at all, which tells us whether
the animated crops are the cause.

## Files

| File | Size | sha256 |
|---|---|---|
| `tft/Neon-Ultra-5.0-P050.tft` | 17,412,184 B | `4e87d3bf6c70b802bd16b77c083dbd4bc0b0dd2903e018729bf55010d511f920` |
| `hmi/Neon-Ultra-5.0-P050.hmi` | 30,421,529 B | `7c3740bcc1684617b4e060a2afb5e74455fd01ae7ec30b6da2e82e2c685e63e2` |
