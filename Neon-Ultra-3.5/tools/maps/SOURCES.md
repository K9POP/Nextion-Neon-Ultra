# The Earth — sources of the maps (fetched 2026-12-31)

What the page Map is drawn from, by `../fb2_earth.py`. All of it is in the public domain.

| What | File here | Origin |
|---|---|---|
| Countries | `ne_50m_admin_0_countries.pn2` | Natural Earth, 1:50 million |
| Borders on land | `ne_50m_admin_0_boundary_lines_land.pn2` | Natural Earth, 1:50 million |
| Borders of the states of the USA and the provinces of Canada | `ne_50m_admin_1_states_provinces_lines.pn2` | Natural Earth, 1:50 million |
| Lakes | `ne_50m_lakes.pn2` | Natural Earth, 1:50 million |
| Built-up areas | `ne_50m_urban_areas.pn2` | Natural Earth, 1:50 million |
| The Earth by day | `bluemarble.jpg` | Blue Marble, NASA Goddard Space Flight Center, Earth Observatory |
| The lights at night | `citylights.jpg` | Marc Imhoff (NASA GSFC), Christopher Elvidge (NOAA NGDC), Craig Mayhew and Robert Simmon (NASA GSFC); from DMSP OLS |

## Where the files are from
The repository of KDE Marble, a globe for the desktop, which has these data in small files:
https://github.com/KDE/marble, commit `362c1534dcfaee011cfcc17a973c896094512f47`.
- `data/naturalearth/<name>.pn2`: Natural Earth in Marble's own format, `shapes()` in `fb2_earth.py` reads it.
  Points are exact to 1/120 degree.
- `data/maps/earth/bluemarble/bluemarble.jpg` and `data/maps/earth/citylights/citylights.jpg`, 2700 x 1350 pixels. The files
  beside them (`.dgml`) say "License: Public Domain" and name the sources above.

No code of Marble is used here, only these data.

## Checksums (sha256)
```
ad8ee28186459fe441f8b3c34e0f8930fa4890137563e6fc5a58d50fde05bd7b  ne_50m_admin_0_countries.pn2
210d6133238225049a739f48db08a3efd89a772c0d5db0793d58737a69c69305  ne_50m_admin_0_boundary_lines_land.pn2
4c44094407cd7a081323228c1dfa3ff84df40b84349ce77e5119049d043c15be  ne_50m_admin_1_states_provinces_lines.pn2
fb5f8f87e97d937d009a9f6620f7a718b3bb0ff724e2d650641b70a787fddce0  ne_50m_lakes.pn2
f84334335b637d8364de5bbf217ad88fbd75bd05767b760a1f9c4abe0a0f79fa  ne_50m_urban_areas.pn2
66992f97214d76aa2572050d4993d399ad193e0efa429fdb9975a51ba04bff52  bluemarble.jpg
c79ca569cd514d8bcd48f103723eafe0655ad4d8003f00ec30b75d0790cc8d9a  citylights.jpg
```

## What to know about them
- The outlines are coarse: a border may be some kilometres off, and a country as small as Singapore has a handful of corners.
  So the maps say in which part of a country somebody is, not in which street, and small countries do not fill the screen.
- Borders are those Natural Earth draws, which shows who controls an area, not who claims it.
- The country file has no names. `CODES` in `fb2_earth.py` says which shape is which country, in the order of the file.
