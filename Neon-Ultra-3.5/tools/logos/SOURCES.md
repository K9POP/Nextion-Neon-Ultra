# Official digital-mode logos — sources (researched 2026-12-29)

| Mode | File here | Source (official) | Colours |
|---|---|---|---|
| **M17** | `m17-project-logo.svg` | https://github.com/M17-Project/m17-web/blob/master/public/images/logo.svg (the M17 Project website repo; same asset as m17project.org) | black "M1" + red **#FF0000** "7" |
| **YSF / System Fusion** | `yaesu-system-fusion.webp` | https://www.yaesu.com/assets/system-fusion.webp (Yaesu's own site asset) | orange radio **#E95D0D**, blue "System Fusion" |
| **DMR** | `dmr-association-logo.png` | https://commons.wikimedia.org/wiki/File:DMR-Logo.png — the **DMR Association** logo (dmrassociation.org's own file 403s from here) | grey **#3A3A3C** "DMR" + teal **#006C74** strapline "DIGITAL MOBILE RADIO ASSOCIATION" |
| **NXDN** | `nxdn-forum-logo.gif` | http://www.nxdn-forum.com/images/logo-nxdn-forum.gif (NXDN Forum = Kenwood/Icom's body; nxdn.org is a parked domain) | black "NXDN™-Forum", 192×60 incl. reflection |

## No official logo found → keep the text label
| Mode | Why |
|---|---|
| **D-STAR** | Icom's D-STAR pages (icomamerica.com /explore/d-star, /lineup/amateur/D-STAR) expose only product photos/screens; the "D-STAR" wordmark is plain text in their brochures (cover of D-STAR-System-Introduction.pdf). No standalone logo file published. |
| **P25** | TIA/APCO standard — no logo file found. |
| **POCSAG** | protocol name (Philips/Royal Signals) — no logo. |

## Notes for the tile work
- M17's SVG is 189.5×117.3 mm (2.5:1.55); the red is pure #FF0000 on black.
- DMR logo is square 500×500 with big white margins (text spans the middle band).
- Yaesu's webp is 355×77 with transparent bg; the orange is the radio glyph, the text is blue on a dark plate.
- NXDN forum logo includes "™" and a grey reflection band under the word; crop above the mirror.

## What the tiles use
`python3 prepare.py` writes `tile-M17.png`, `tile-DMR.png`, `tile-NXDN.png` and `tile-YSF.png` from the originals, which
stay as they are. For the dark tiles black and grey became white and the teal of DMR lighter; the strapline of
DMR and "-Forum" of NXDN are left out, too small to read on a tile; the Yaesu radio is larger and closer to "System Fusion", which stands
lower than in the original: the build writes YSF above it.
