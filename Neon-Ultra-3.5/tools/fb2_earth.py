"""The maps of the page Map: where a caller is, seen from the hotspot.  Pictures, a font, and a file for the helper.

How far away the caller is decides which map it is: the globe, from the side that shows both ends; the USA or Canada with
their states; or one country, one state, one province alone.  All are drawn here, from data in the public domain, see
maps/SOURCES.md:

  - By day it is the Earth as satellites see it.  That is a picture for each side of the globe, and for the USA and Canada.
  - By night there is land a little lighter than the sea, thin borders, and the lights of the towns.  These are layers of
    one colour each, so they are not pictures but letters of a font, the "map font": a screen is 3 x 2 of them, and
    what is empty costs nothing.  The panel writes them with xstr, and paints the day over it, row by row, where the sun is.
  - A country, a state or a province alone is drawn by its letters only, in colours for day or for night.  So there is room
    for all of them, about 300.  By day its land has two tones, which come from the picture of the satellites.

The helper knows where things are on a map from the file neon-ultra-maps.json, which is written here as well: the middle and
the scale of each map, its letters, and coarse outlines, by which it finds out in which state the hotspot is.  Letters and
file belong together, so both have the number of the build.

The globe takes up the one in the footer (fb2_globe.py): its rim and its light.  It shows a bit more than half of the
Earth, so that two places can always be seen together, however far apart.

build() draws all of it, half a minute with many processors, and does nothing if it has been done from the same data by the
same code.  The page itself is in fb2_map.py.
"""
import hashlib
import json
import math
import multiprocessing
import os
import random
import struct
import zlib
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import PIL
import scipy
from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage

TOOLS = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(TOOLS, "maps")
DW, DH = 480, 320               # the screen
TILE = 160                      # a letter of the map font, square: as high as the fonts of the editor of Nextion get
FINE = 3                        # samples per pixel and direction
LAYERS = LAND, TONE, LINES, LIGHTS = range(4)
FIRST_LETTER = 0x4E00           # code of the first letter: where the panel expects large fonts, those of Chinese

# ------------------------------------------------------------------------ the globe ----
REACH = 105                     # degrees from the middle of the globe to its rim: 90 would be half of the Earth
RADIUS = 156                    # of the globe, in pixels
MIDDLE = DW / 2, DH / 2
GLOBE_X = 80                    # a picture of it begins here and ends as far from the right side
NIGHT_SEA = 0, 4, 16
# The sides it is seen from: latitude and longitude of its middle.  From one of them any two places are seen on which people
# live; test_map.py looks at that.
VIEWS = [(lat, lon) for lat, first, count in ((38, -100, 6), (-28, -70, 6)) for lon in range(first, first + 360, 360 // count)]

# -------------------------------------------------------------------- the countries ----
# ISO codes of the shapes of ne_50m_admin_0_countries, in their order; "-": what nobody lives on.
CODES = """AW AF AO AI AL AX AD AE AR AM AS AQ - TF AG AU AT AZ BI BE BJ BF BD BG BH BS BA BL BY BZ BM BO BR BB BN BT BW CF CA CH
CL CN CI CM CD CG CK CO KM CV CR CU CW KY CY CY CZ DE DJ DM DK DO DZ EC EG ER ES EE ET FI FJ FK FR FO FM GA GB GE GG GH GN GM GW
GQ GR GD GL GT GU GY HK HM HN HR HT HU ID IM IN CX IO IE IR IQ IS IL IT JM JE JO JP - KZ KE KG KH KI KN KR XK KW LA LB LR LY LC
LI LK LS LT LU LV MO MF MA MC MD MG MV MX MH MK ML MT MM ME MN MP MZ MR MS MU MW MY NA NC NE NF NG NI NU NL NO NP NR NZ OM PK PA
PN PE PH PW PG PL PR KP PT PY PS PF QA RO RU RW EH SA SD SS SN SG GS SH SB SL SV SM SO SO PM RS ST SR SK SI SE SZ SX SC SY TC TD
TG TH TJ TM TL TO TT TN TR TW TZ UG UA UY US UZ VA VC VE VG VI VN VU WF WS YE ZA ZM ZW""".split()
NO_MAP = {"-", "AQ", "TF", "HM", "GS", "IO", "VA", "US", "CA"}   # the last two have pictures; the Vatican is a dot in the data
# What the data have as a part of another country, or not at all: a town there.  They have no map of their own.
ELSEWHERE = {"GI": (36.14, -5.35), "TV": (-8.52, 179.2), "TK": (-9.38, -171.25), "GF": (4.93, -52.33), "GP": (16.24, -61.53),
             "MQ": (14.61, -61.07), "RE": (-20.88, 55.45), "YT": (-12.78, 45.23), "BQ": (12.15, -68.27), "CC": (-12.19, 96.83),
             "SJ": (78.22, 15.65), "UM": (28.21, -177.37), "BV": (-54.42, 3.36), "AQ": (-77.85, 166.67), "TF": (-49.35, 70.22),
             "HM": (-53.1, 73.5), "GS": (-54.28, -36.51), "IO": (-7.31, 72.41), "VA": (41.90, 12.45)}

# The states of the USA and the provinces of Canada: a town in each, or in every part of one that others or water divide.
STATES = {"US": {
    "AL": (32.4, -86.3), "AK": ((61.2, -149.5), (58.4, -134.2)), "AZ": (33.4, -112.1), "AR": (34.7, -92.3),
    "CA": (38.6, -121.5), "CO": (39.7, -105.0), "CT": (41.7, -72.7), "DE": (39.1, -75.5), "DC": (38.95, -77.05),
    "FL": (30.4, -84.3), "GA": (33.8, -84.4), "HI": (19.6, -155.5), "ID": (43.6, -116.2), "IL": (39.8, -89.6),
    "IN": (39.8, -86.2), "IA": (41.6, -93.6), "KS": (39.0, -95.7), "KY": (38.2, -84.9), "LA": (30.6, -91.2),
    "ME": (44.4, -69.8), "MD": ((39.3, -76.7), (38.4, -75.6)), "MA": (42.3, -71.8), "MI": ((42.7, -84.5), (46.4, -87.4)),
    "MN": (45.0, -93.2), "MS": (32.3, -90.2), "MO": (38.6, -92.2), "MT": (46.6, -112.0), "NE": (40.8, -96.7),
    "NV": (39.2, -119.8), "NH": (43.2, -71.5), "NJ": (40.2, -74.7), "NM": (35.6, -106.0), "NY": (42.7, -73.9),
    "NC": (35.8, -78.6), "ND": (46.8, -100.8), "OH": (40.0, -83.0), "OK": (35.5, -97.5), "OR": (44.9, -123.0),
    "PA": (40.3, -77.0), "RI": (41.8, -71.5), "SC": (34.0, -81.0), "SD": (44.4, -100.3), "TN": (36.2, -86.8),
    "TX": (30.3, -97.7), "UT": (40.7, -111.9), "VT": (44.2, -72.6), "VA": ((37.5, -77.5), (37.5, -75.85)),
    "WA": (46.6, -120.5), "WV": (38.4, -81.6), "WI": (43.1, -89.4), "WY": (41.2, -104.9)}, "CA": {
    "AB": (53.5, -113.5), "BC": ((54.0, -123.0), (49.6, -125.5)), "MB": (49.9, -97.2), "NB": (46.1, -66.6),
    "NL": ((48.5, -55.6), (53.3, -61.5)), "NS": ((44.8, -63.4), (46.1, -60.5)), "NT": ((62.5, -114.4), (71.0, -117.0)),
    "NU": ((64.3, -96.1), (69.2, -105.1)), "ON": (45.4, -76.0), "PE": (46.3, -63.2), "QC": (46.8, -71.6),
    "SK": (50.5, -104.6), "YT": (60.8, -135.1)}}
STATE_NAMES = {"US": dict(zip(STATES["US"], """Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware
District_of_Columbia Florida Georgia Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts
Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada New_Hampshire New_Jersey New_Mexico New_York North_Carolina
North_Dakota Ohio Oklahoma Oregon Pennsylvania Rhode_Island South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia
Washington West_Virginia Wisconsin Wyoming""".split())), "CA": dict(zip(STATES["CA"], """Alberta British_Columbia Manitoba
New_Brunswick Newfoundland_and_Labrador Nova_Scotia Northwest_Territories Nunavut Ontario Prince_Edward_Island Quebec
Saskatchewan Yukon""".split()))}
# An island belongs to the state it is nearest to, but for these, by their middles; two are parts that a river cuts off.
ISLANDS = {"US": {(40.82, -73.19): "NY", (40.59, -74.15): "NY", (41.53, -71.28): "RI", (40.57, -80.58): "WV", (39.56, -79.04): "MD"},
           "CA": {(47.44, -61.80): "QC", (51.23, -79.61): "ON"}}
ARCTIC = 66, -110               # islands north of this belong to Nunavut if they are east of it, else to the Northwest Territories
HUDSON = 51.5, -95, -64.4       # and so do all in Hudson Bay and round it: north of this, between these longitudes


# ------------------------------------------------------------------------- the data ----
@lru_cache(maxsize=None)
def shapes(name):
    """A .pn2 file of Marble, which has the data of Natural Earth: a list of shapes, each the colour it has there and its
    parts, (is a hole, [longitude and latitude of its points]).  Big endian: version 2, number of parts, whether there are
    colours; then the parts: a flag (0 line, 1 ring, 2 outline, 3 hole, 4 the shape has several parts), number, colour,
    number of points.  A point is latitude, longitude, and how many follow that say how far from it they are, 1/120 degree."""
    with open(os.path.join(SOURCES, name + ".pn2"), "rb") as fh:
        data = fh.read()
    version, _, coloured = struct.unpack_from(">BIB", data)
    assert version == 2, name
    at, out = 6, []

    def take(form):
        nonlocal at
        values = struct.unpack_from(">" + form, data, at)
        at += struct.calcsize(">" + form)
        return values

    def points():
        ring = []
        for _ in range(*take("I")):
            lat, lon, more = take("hhh")
            ring.append((lon, lat))
            ring += [(lon + east, lat + north) for north, east in (take("bb") for _ in range(more))]
        return np.array(ring, float) / 120
    while at < len(data):
        flag, number = take("BI")
        colour = take("B")[0] if coloured and flag != 3 else 0
        if flag == 4:
            parts = []
            for _ in range(*take("B")):
                kind, _ = take("BI")
                parts.append((kind == 3, points()))
            out.append((colour, parts))
        elif flag == 3:
            out[-1][1].append((True, points()))
        else:
            out.append((colour, [(False, points())]))
    assert at == len(data), name
    return out


@lru_cache(maxsize=None)
def countries():
    """ISO code -> the parts of a country."""
    all_, out = shapes("ne_50m_admin_0_countries"), {}
    assert len(all_) == len(CODES)
    for code, (_, parts) in zip(CODES, all_):
        out.setdefault(code, []).extend(parts)
    return out


@lru_cache(maxsize=None)
def picture(name):
    """A picture of the whole Earth, as numbers: rows from north to south."""
    im = Image.open(os.path.join(SOURCES, name + ".jpg")).convert("RGB")
    return np.asarray(im, np.float32)


# ----------------------------------------------------------- a piece of the flat Earth ----
class Sheet:
    """A mask of a piece of the Earth, `scale` pixels per degree, on which parts are drawn as they are in the data."""

    def __init__(self, west, south, east, north, scale):
        self.west, self.north, self.scale = west, north, scale
        self.im = Image.new("L", (math.ceil((east - west) * scale), math.ceil((north - south) * scale)), 0)
        self.d = ImageDraw.Draw(self.im)

    def at(self, ring, shift=0):
        return [(x, y) for x, y in zip((ring[:, 0] + shift - self.west) * self.scale, (self.north - ring[:, 1]) * self.scale)]

    def shifts(self, ring):
        """How often round the Earth a part has to be moved to be on the sheet: some are, on both sides of 180 degrees."""
        east = self.west + self.im.width / self.scale
        return [shift for shift in (-360, 0, 360) if ring[:, 0].min() + shift < east and ring[:, 0].max() + shift > self.west]

    def fill(self, parts, value=255, hole=0):
        for is_hole, ring in parts:
            for shift in self.shifts(ring):
                self.d.polygon(self.at(ring, shift), fill=hole if is_hole else value)
        return self

    def line(self, ring, value, width=1, ends=0):
        for shift in self.shifts(ring):
            points = self.at(ring, shift)
            self.d.line(points, fill=value, width=width, joint="curve")
            for x, y in (points[0], points[-1]) if ends else ():
                self.d.ellipse((x - ends, y - ends, x + ends, y + ends), fill=value)
        return self

    def sample(self, lat, lon):
        """Its values at these places, 0 to 1."""
        x = (lon - self.west) % 360 * self.scale - 0.5
        y = (self.north - lat) * self.scale - 0.5
        return ndimage.map_coordinates(np.asarray(self.im, np.float32) / 255, (y, x), order=1, mode="constant")


def bounds(parts):
    points = np.concatenate([ring for hole, ring in parts if not hole])
    return *points.min(axis=0), *points.max(axis=0)


# -------------------------------------------------------------------- the projections ----
class Chart:
    """Where a place is on the screen, and which place is there.  The middle of the map is at `at`; `size` is for a globe
    its radius, else the pixels of a radian.  The helper has the same formulas."""

    def __init__(self, lat, lon, size, at=MIDDLE, globe=False):
        self.lat, self.lon, self.size, self.at, self.globe = lat, lon, size, at, globe

    def out(self, angle):
        """How many pixels from the middle something is that is so far away from it, in radians."""
        return self.size * (np.sin(angle * 90 / REACH) if self.globe else 2 * np.sin(angle / 2))

    def place(self, lat, lon):
        """x, y and the distance from the middle in degrees."""
        lat, east, lat0 = np.radians(lat), np.radians(np.asarray(lon) - self.lon), math.radians(self.lat)
        x = np.cos(lat) * np.sin(east)
        y = math.cos(lat0) * np.sin(lat) - math.sin(lat0) * np.cos(lat) * np.cos(east)
        z = math.sin(lat0) * np.sin(lat) + math.cos(lat0) * np.cos(lat) * np.cos(east)
        angle, flat = np.arctan2(np.hypot(x, y), z), np.maximum(np.hypot(x, y), 1e-12)
        far = self.out(angle) / flat
        return self.at[0] + x * far, self.at[1] - y * far, np.degrees(angle)

    def seen(self, x, y):
        """Latitude and longitude of a place on the screen, and its distance from the middle, in degrees."""
        x, y = np.asarray(x, float) - self.at[0], self.at[1] - np.asarray(y, float)
        far = np.hypot(x, y)
        if self.globe:
            angle = np.arcsin(np.minimum(1, far / self.size)) * REACH / 90
        else:
            angle = 2 * np.arcsin(np.minimum(1, far / self.size / 2))
        lat0, far = math.radians(self.lat), np.maximum(far, 1e-9)
        lat = np.arcsin(np.clip(np.cos(angle) * math.sin(lat0) + y / far * np.sin(angle) * math.cos(lat0), -1, 1))
        east = np.arctan2(x * np.sin(angle), far * math.cos(lat0) * np.cos(angle) - y * math.sin(lat0) * np.sin(angle))
        return np.degrees(lat), (self.lon + np.degrees(east) + 180) % 360 - 180, np.degrees(angle)

    @lru_cache(maxsize=4)
    def samples(self, fine=FINE):
        """The same for the samples of the whole screen."""
        y, x = np.mgrid[0:DH * fine, 0:DW * fine]
        return self.seen((x + 0.5) / fine, (y + 0.5) / fine)


FINEST = 360 * 180 / math.pi    # the largest scale, 360 pixels a degree: a point of the data is 3 of them wide then
LEAST = 110                     # but no country is narrower than this many pixels, coarse as it is


def fitting(points, room=(DW - 24, DH - 24)):
    """The map without a globe on which these places fill the screen, if they are not too small for that.  points:
    longitude and latitude."""
    lon, lat = np.radians(points[:, 0]), np.radians(points[:, 1])
    middle = np.array([(np.cos(lat) * np.cos(lon)).mean(), (np.cos(lat) * np.sin(lon)).mean(), np.sin(lat).mean()])
    chart = Chart(math.degrees(math.atan2(middle[2], math.hypot(*middle[:2]))),
                  math.degrees(math.atan2(middle[1], middle[0])), 1, (0, 0))
    for _ in range(6):
        x, y, _ = chart.place(points[:, 1], points[:, 0])
        lat0, lon0, _ = chart.seen((x.min() + x.max()) / 2, (y.min() + y.max()) / 2)
        chart = Chart(float(lat0), float(lon0), 1, (0, 0))
    x, y, _ = chart.place(points[:, 1], points[:, 0])
    wide, high = x.max() - x.min(), y.max() - y.min()
    size = min(room[0] / wide, room[1] / high, max(FINEST, LEAST / max(wide, high)))
    return Chart(round(chart.lat, 3), round(chart.lon, 3), round(size, 1), (
        round(DW / 2 - (x.min() + x.max()) / 2 * size, 1), round(DH / 2 - (y.min() + y.max()) / 2 * size, 1)))


def rings_of(parts):
    """The outer rings of a country, the largest first."""
    return sorted((ring for hole, ring in parts if not hole), key=area, reverse=True)


def area(ring):
    """In square degrees, as they are at the equator."""
    x, y = ring[:, 0] * math.cos(math.radians(ring[:, 1].mean())), ring[:, 1]
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def main_part(parts):
    """The points of a country without what is far away from it, as Reunion is from France: beginning with its largest part,
    those that make the map little larger, or are large themselves."""
    rings = rings_of(parts)
    whole, chosen = sum(map(area, rings)), rings[0]
    for ring in rings[1:]:
        old, new = (fitting(points, (1, 1)).size for points in (chosen, np.concatenate((chosen, ring))))
        wider, share = old / new, area(ring) / whole
        if wider < 1.12 or wider < 1.6 and share > 0.03 or wider < 2.6 and share > 0.12:
            chosen = np.concatenate((chosen, ring))
    return chosen


# ----------------------------------------------------------------- states and provinces ----
COARSE = 40                     # pixels per degree of the map that says which state is where: Washington DC is 6 wide


@lru_cache(maxsize=None)
def borders(country):
    """The border lines of its states.  In the data every country has another colour."""
    return [ring for colour, parts in shapes("ne_50m_admin_1_states_provinces_lines") for _, ring in parts
            if colour == {"US": 1, "CA": 2}[country]]


def dense(ring, step=0.02):
    """A line with points at least so close together, in degrees."""
    parts = [np.linspace(a, b, max(1, math.ceil(np.hypot(*(b - a)) / step)), endpoint=False) for a, b in zip(ring, ring[1:])]
    return np.concatenate(parts + [ring[-1:]])


@lru_cache(maxsize=None)
def gaps(country):
    """Not every border reaches the coast, or the next one.  Short lines from such an end to the nearest point of either."""
    lines = [dense(ring) for ring in borders(country)]
    coast = np.concatenate([dense(np.concatenate((ring, ring[:1]))) for _, ring in countries()[country]])
    out = []
    for n, line in enumerate(lines):
        others = np.concatenate(lines[:n] + lines[n + 1:])
        for end in (line[0], line[-1]):
            near = [points[np.hypot(*(points - end).T).argmin()] for points in (others, coast)]
            if np.hypot(*(near[0] - end)) > 0.03:
                goal = min(near, key=lambda point: np.hypot(*(point - end)))
                assert np.hypot(*(goal - end)) < 0.6, f"{country}: a border ends in the middle of the land, {end}"
                out.append(np.array([end, goal]))
    return out


def regions(country, sheet_box, scale, wide):
    """The land of a country in pieces, as its state borders cut it: number of each pixel's piece, 0 for none, and the land.
    The borders are drawn `wide` pixels wide, and the coast as well: a river mouth may be narrower than a pixel."""
    land = Sheet(*sheet_box, scale).fill(countries()[country])
    cut = Sheet(*sheet_box, scale)
    cut.im.paste(land.im)
    for ring in borders(country) + gaps(country):
        cut.line(ring, 0, wide, wide / 2)
    for _, ring in countries()[country]:
        cut.line(np.concatenate((ring, ring[:1])), 0, 1)
    return ndimage.label(np.asarray(cut.im) > 0)[0], np.asarray(land.im) > 0


def nearest(values, known):
    """The value of the nearest pixel that is known, for every pixel."""
    rows, columns = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
    return values[rows, columns]


@lru_cache(maxsize=None)
def state_map(country):
    """Which state is where: its box, the names, and for every pixel the number of a name, 0 for none."""
    box = (-180, 18, -52, 84) if country == "US" else (-142, 41, -52, 84)
    pieces, land = regions(country, box, COARSE, 2)
    names, owner = ["", *STATES[country]], np.zeros(pieces.max() + 1, np.int16)

    def pixel(lat, lon):
        return int((box[3] - lat) * COARSE), int((lon - box[0]) * COARSE)
    for number, name in enumerate(names[1:], 1):
        towns = STATES[country][name]
        for lat, lon in towns if isinstance(towns[0], tuple) else (towns,):
            piece = pieces[pixel(lat, lon)]
            assert piece and owner[piece] in (0, number), f"{name}: {lat}, {lon} is in {names[owner[piece]] or 'the water'}"
            owner[piece] = number
    found = set()
    for piece, (row, column) in enumerate(ndimage.center_of_mass(pieces > 0, pieces, range(1, len(owner))), 1):
        if owner[piece]:
            continue
        lat, lon = box[3] - row / COARSE, box[0] + column / COARSE
        for (north, east), name in ISLANDS[country].items():
            if math.hypot(lat - north, lon - east) < 0.35:
                owner[piece] = names.index(name)
                found.add((north, east))
        if country == "CA" and lat > ARCTIC[0]:
            owner[piece] = names.index("NU" if lon > ARCTIC[1] else "NT")
        elif country == "CA" and lat > HUDSON[0] and HUDSON[1] < lon < HUDSON[2]:
            owner[piece] = names.index("NU")
    assert found == set(ISLANDS[country]), f"{country}: islands that are not there: {set(ISLANDS[country]) - found}"
    known = owner[pieces]
    # An island belongs to the state it is nearest to, as a whole; then what the borders cover goes to both sides.
    close = nearest(known, known > 0)
    for piece in np.flatnonzero(owner == 0)[1:]:
        owner[piece] = np.bincount(close[pieces == piece]).argmax()
    known = owner[pieces]
    return box, names, np.where(land, nearest(known, known > 0), 0)


def state_sheet(country, name):
    """One state as a mask, in fine: its pieces are those that are in it on the coarse map."""
    box, names, where = state_map(country)
    rows, columns = np.nonzero(where == names.index(name))
    west, east = box[0] + columns.min() / COARSE - 0.3, box[0] + columns.max() / COARSE + 0.3
    north, south = box[3] - rows.min() / COARSE + 0.3, box[3] - rows.max() / COARSE - 0.3
    scale = min(400, 1500 / max(east - west, north - south))
    pieces, land = regions(country, (west, south, east, north), scale, 5)
    row, column = (np.arange(n) for n in land.shape)
    coarse = where[np.clip(((box[3] - north + (row + 0.5) / scale) * COARSE).astype(int), 0, where.shape[0] - 1)][
        :, np.clip(((west - box[0] + (column + 0.5) / scale) * COARSE).astype(int), 0, where.shape[1] - 1)]
    votes = np.zeros((pieces.max() + 1, len(names)), int)
    np.add.at(votes, (pieces.ravel(), coarse.ravel()), 1)
    votes[:, 0] = 0
    owner = votes.argmax(axis=1)
    owner[0] = 0
    known = owner[pieces]
    sheet = Sheet(west, south, east, north, scale)
    mine = land & (nearest(known, known > 0) == names.index(name))
    sheet.im = Image.fromarray((mine * 255).astype(np.uint8))
    sheet.d = ImageDraw.Draw(sheet.im)
    return sheet


# --------------------------------------------------------------------------- the maps ----
def reduced(samples):
    """The samples of a layer, FINE times as large, as pixels."""
    return samples.reshape(DH, FINE, DW, FINE).mean(axis=(1, 3))


def blurred(light, sigma):
    return ndimage.gaussian_filter(light, sigma)


def edge_light(mask, width=1.4, halo=0.42):
    """A line round a mask, with a halo, 0 to 1.  mask: samples."""
    size = max(3, round(width * FINE)) | 1
    line = reduced(ndimage.maximum_filter(mask, size) - ndimage.minimum_filter(mask, size))
    return np.maximum(np.minimum(1, line * 1.1), halo * np.minimum(1, blurred(line, 1.4) * 1.5))


def city_lights(chart, inside, urban):
    """The lights of the towns, 0 to 1.  From far away they are what satellites have seen; from near by, where that would be
    a blur, the built-up areas of Natural Earth.  inside: where they may be."""
    lat, lon, _ = chart.samples()
    seen = picture("citylights")[:, :, 0]                       # red: ice and deserts are as bright as a village, but blue
    scale = seen.shape[1] / 360
    coordinates = (90 - lat) * scale - 0.5, (lon + 180) * scale - 0.5
    raw = ndimage.map_coordinates(seen, coordinates, order=1, mode="grid-wrap") / 255
    raw = np.clip((raw - 0.2) / 0.6, 0, 1)
    if urban is None:
        light = reduced(raw * inside) ** 0.8
    else:
        towns = reduced(urban.sample(lat, lon) * inside)
        near = min(1, chart.size / 57.3 / scale / 12)           # 0 far away, 1 when a pixel of that picture is as large as 12
        soft = reduced(raw * inside)
        light = np.maximum(np.maximum(towns * 0.95, blurred(towns, 2.2) * 0.55), soft * (1 - 0.7 * near))
    return np.clip(light, 0, 1)


def levels(light):
    """As the panel's fonts have it, 0 to 7."""
    return np.clip(np.round(light * 7), 0, 7).astype(np.uint8)


@lru_cache(maxsize=None)
def world_sheets():
    """The whole Earth: land without its lakes, and borders."""
    box, scale = (-180, -90, 180, 90), 20
    land = Sheet(*box, scale)
    for parts in countries().values():
        land.fill(parts)
    for _, parts in shapes("ne_50m_lakes"):
        if area(parts[0][1]) > 0.15:
            land.fill(parts, 0, 255)
    lines = Sheet(*box, scale)
    for _, parts in shapes("ne_50m_admin_0_boundary_lines_land"):
        for _, ring in parts:
            lines.line(ring, 255, 5)
    return land, lines


def globe_layers(chart):
    lat, lon, angle = chart.samples()
    land, lines = world_sheets()
    on = angle < REACH - 0.2
    mask = land.sample(lat, lon) * on
    light = city_lights(chart, on, None)
    land = levels(reduced(mask))
    return [land, np.zeros_like(land), levels(reduced(lines.sample(lat, lon) * on) * 0.9), levels(light)]


def lakes_off(sheet, least):
    """Take the lakes out of a sheet that have at least so many square degrees: a small one would only be a blot of neon."""
    for _, parts in shapes("ne_50m_lakes"):
        if area(parts[0][1]) > least:
            box = bounds(parts)
            if box[2] > sheet.west and box[0] < sheet.west + sheet.im.width / sheet.scale and box[1] < sheet.north:
                before = sheet.im.copy()
                sheet.fill(parts, 0, 255)
                sheet.im.paste(ImageChops.darker(sheet.im, before))     # an island in a lake is land only if it was before
    return sheet


def towns_on(sheet):
    """The built-up areas on a sheet of the same size."""
    out = Sheet(0, 0, 1, 1, 1)
    out.west, out.north, out.scale = sheet.west, sheet.north, sheet.scale
    out.im = Image.new("L", sheet.im.size, 0)
    out.d = ImageDraw.Draw(out.im)
    for _, parts in shapes("ne_50m_urban_areas"):
        out.fill(parts)
    return out


def country_sheet(code, chart, points):
    """A country as a mask, in fine, on both sides of 180 degrees if it is there."""
    lon = (points[:, 0] - chart.lon + 180) % 360 - 180 + chart.lon
    west, east, south, north = lon.min() - 0.3, lon.max() + 0.3, points[:, 1].min() - 0.3, points[:, 1].max() + 0.3
    scale = min(max(400, chart.size / 40), 1500 / max(east - west, north - south))
    return Sheet(west, south, east, north, scale).fill(countries()[code])


def two_tones(chart, land):
    """How a country alone looks by day: the layer of its lighter parts, and the colours of the others and of these.  land:
    its first layer.  The picture of the satellites is cut in two along what varies most in it."""
    lat, lon, _ = chart.samples()
    look, inside = shrunk(daylight(lat, lon, dry())), land >= min(6, land.max())
    pixels = look[inside]
    middle = pixels.mean(axis=0)
    _, axes = np.linalg.eigh(np.cov((pixels - middle).T))
    axis = axes[:, -1] * (np.sign(axes[:, -1].sum()) or 1)
    along = (look - middle) @ axis
    spread, soft = along[inside].std(), blurred(np.where(land > 0, along, 0), 1.5)
    cut = np.median(soft[inside])
    if spread < 1:                                              # one colour, on an island of a few pixels
        return np.zeros_like(land), (middle, middle)
    tone = levels(np.clip((soft - cut) / (0.12 * spread) + 0.5, 0, 1) * (land / 7))
    return tone, tuple(pixels[side].mean(axis=0) for side in (soft[inside] < cut, soft[inside] >= cut))


def alone_layers(chart, sheet):
    """A country or a state alone: its land, the lighter parts of it, its border in neon, its towns; and its two colours."""
    lat, lon, _ = chart.samples()
    sheet = lakes_off(sheet, 0.012 * np.count_nonzero(sheet.im) / sheet.scale ** 2)
    mask = sheet.sample(lat, lon)
    land = levels(reduced(mask))
    light = city_lights(chart, mask, towns_on(sheet))
    share = light[land > 0].mean()
    if share > 0.4:                                             # a town that is a country: not a flat yellow spot
        light *= 0.4 / share
    tone, colours = two_tones(chart, land)
    return [land, tone, levels(edge_light(mask)), levels(light)], colours


def states_layers(chart, country):
    """The USA or Canada with their states: land, borders, towns."""
    lat, lon, _ = chart.samples()
    west, south, east, north = {"US": (-180, 18, -52, 73), "CA": (-142, 41, -52, 84)}[country]
    sheet = lakes_off(Sheet(west, south, east, north, 25).fill(countries()[country]), 1.5)
    lines = Sheet(west, south, east, north, 25)
    for ring in borders(country):
        lines.line(ring, 255, 3)
    mask = sheet.sample(lat, lon)
    inner = reduced(lines.sample(lat, lon) * mask) * 0.75
    land = levels(reduced(mask))
    return [land, np.zeros_like(land), levels(np.maximum(edge_light(mask, 1.2, 0.4), inner)), levels(city_lights(chart, mask, None))]


# ------------------------------------------------------------------- the sides by day ----
@lru_cache(maxsize=None)
def dry():
    """The Earth by day without its water, which has the colour of the nearest land: else a coast or a small island is blue.
    Islands far away from all land are as green as others."""
    marble = picture("bluemarble")
    land = np.asarray(world_sheets()[0].im.resize(marble.shape[1::-1], Image.BOX)) > 250
    known = ndimage.binary_erosion(land) & ((marble[:, :, 2] < 1.15 * marble[:, :, 0]) | (marble[:, :, 0] > 150))
    far = ndimage.distance_transform_edt(~known) > 6 * marble.shape[1] / 360
    return np.where(far[:, :, None], np.float32((72, 98, 44)), nearest(marble, known))


def daylight(lat, lon, marble=None):
    """The Earth as satellites see it, a bit brighter: a small panel is dark.  Colours from 0 to 255."""
    marble = picture("bluemarble") if marble is None else marble
    scale = marble.shape[1] / 360
    at = (90 - lat) * scale - 0.5, (lon + 180) * scale - 0.5
    look = np.stack([ndimage.map_coordinates(marble[:, :, i], at, order=1, mode="grid-wrap") for i in range(3)], axis=-1)
    look = 255 * (look / 255) ** 0.80 * 1.08
    grey = look.mean(axis=2, keepdims=True)
    return np.clip(grey + (look - grey) * 1.18, 0, 255)


def shrunk(look):
    return look.reshape(DH, FINE, DW, FINE, 3).mean(axis=(1, 3))


def as_picture(look):
    """Colours of the panel, RGB565, mixed from two where they are in between: a sea in few blues has no edges then."""
    steps = np.array([255 / 31, 255 / 63, 255 / 31])
    order = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
    row, column = np.mgrid[0:look.shape[0], 0:look.shape[1]]
    level = np.floor(look / steps + order[row % 4, column % 4][:, :, None])
    return Image.fromarray(np.clip(np.round(level * steps), 0, 255).astype(np.uint8))


@lru_cache(maxsize=None)
def space():
    """What is behind the globe, and the globe where it is dark and there is only sea: samples, colours from 0 to 255."""
    y, x = np.mgrid[0:DH * FINE, 0:DW * FINE]
    far = np.hypot((x + 0.5) / FINE - MIDDLE[0], (y + 0.5) / FINE - MIDDLE[1])
    out = np.maximum(far - RADIUS, 0)[:, :, None]
    look = np.array([0, 0, 10]) + np.array([28, 92, 200]) * (0.62 * np.exp(-out / 3.0) + 0.24 * np.exp(-out / 16))
    dice = random.Random(38)
    for _ in range(170):
        left, top = dice.randrange(DW), dice.randrange(DH)
        if math.hypot(left - MIDDLE[0], top - MIDDLE[1]) > RADIUS + 10:
            star = np.array(dice.choice([(200, 220, 255), (255, 255, 255), (255, 232, 200)])) * dice.uniform(0.2, 0.75) ** 1.4
            look[top * FINE:(top + 1) * FINE, left * FINE:(left + 1) * FINE] += star
    rim = np.clip(far / RADIUS, 0, 1)[:, :, None]
    sea = np.array(NIGHT_SEA) + np.array([16, 60, 128]) * rim ** 14
    return np.clip(np.where((far < RADIUS)[:, :, None], sea, look), 0, 255)


def globe_day(chart):
    """A side of the globe in the sun.  Outside of the globe it is the same as space(), so the panel can take whole rows."""
    lat, lon, angle = chart.samples()
    look = daylight(lat, lon)
    _, lines = world_sheets()
    border = lines.sample(lat, lon)[:, :, None] * 0.35
    look = look * (1 - border) + np.array([250, 240, 200]) * border
    far = np.clip(angle / REACH, 0, 1)
    look *= (1 - 0.55 * far ** 6)[:, :, None]                       # round: darker towards its edge
    haze = np.clip((far - 0.62) / 0.38, 0, 1)[:, :, None] ** 2.2    # and in the blue of its air
    look = look * (1 - 0.62 * haze) + np.array([96, 176, 248]) * 0.62 * haze
    return as_picture(shrunk(np.where((angle < REACH - 0.01)[:, :, None], look, space()))).crop((GLOBE_X, 0, DW - GLOBE_X, DH))


def states_day(chart, country):
    """The USA or Canada in the sun, what is around it darker, and the borders of its states."""
    lat, lon, _ = chart.samples()
    west, south, east, north = {"US": (-180, 18, -52, 73), "CA": (-142, 41, -52, 84)}[country]
    sheet = lakes_off(Sheet(west, south, east, north, 25).fill(countries()[country]), 1.5)
    lines = Sheet(west, south, east, north, 25)
    for ring in borders(country):
        lines.line(ring, 255, 3)
    mask = sheet.sample(lat, lon)
    look = shrunk(daylight(lat, lon) * (0.42 + 0.72 * mask)[:, :, None])
    for light, colour in ((reduced(lines.sample(lat, lon) * mask) * 0.8, (255, 248, 216)),
                          (edge_light(mask, 1.2, 0.4) * 0.9, (120, 216, 255))):
        look = look * (1 - light[:, :, None]) + np.array(colour) * light[:, :, None]
    return as_picture(np.clip(look, 0, 255))


# ----------------------------------------------------------------------- the map font ----
def packed(levels):
    """A letter as the stream of a .zi font, the same as pack_glyph() in fb2_fonts.py writes, but from an array and quicker.
    levels: 0 to 7, in the order of the panel."""
    flat = levels.ravel()
    ends = np.append(np.flatnonzero(np.diff(flat)) + 1, len(flat))
    values, lengths = flat[ends - 1].tolist(), np.diff(ends, prepend=0).tolist()
    out, i, last = bytearray(b"\x03"), 0, len(values)
    while i < last:
        value, run = values[i], lengths[i]
        single, alone = 0x20 if value else 0, 1 if value else 7     # so many go into a byte with what follows
        if value in (0, 7) and run > alone:
            whole, run = divmod(run, 31)
            out += bytes([single | 31]) * whole
            if run > alone:
                out.append(single | run)
                run = 0
            lengths[i] = run
            i += not run
        elif value == 0 and i + 1 < last:
            out.append(0x80 | run << 3 | values[i + 1])
            lengths[i + 1] -= 1
            i += 1 if lengths[i + 1] else 2
        elif value == 0:
            out.append(run)
            i += 1
        elif run > 1:
            out += bytes([0xC0 | value << 3 | value]) * (run // 2)
            lengths[i] = run % 2
            i += not run % 2
        elif i + 1 < last:
            out.append(0xC0 | value << 3 | values[i + 1])
            lengths[i + 1] -= 1
            i += 1 if lengths[i + 1] else 2
        else:
            out.append(0x80 | value)
            i += 1
    return bytes(out)


# ----------------------------------------------------------- outlines for the helper ----
def simpler(ring, error):
    """A ring with fewer points, nowhere further from it than `error` degrees (Douglas and Peucker)."""
    ring = np.concatenate((ring, ring[:1]))
    keep, todo = np.zeros(len(ring), bool), [(0, len(ring) - 1)]
    keep[0] = True
    while todo:
        begin, end = todo.pop()
        if end - begin < 2:
            continue
        way, between = ring[end] - ring[begin], ring[begin + 1:end] - ring[begin]
        along = np.clip(between @ way / max(way @ way, 1e-12), 0, 1)
        far = np.hypot(*(between - along[:, None] * way).T)
        if far.max() > error:
            middle = begin + 1 + int(far.argmax())
            keep[middle] = True
            todo += [(begin, middle), (middle, end)]
    return ring[keep]


def traced(mask):
    """The outlines of a mask: rings along the sides of its pixels, column and row."""
    inside, follow = np.pad(mask, 1), {}
    for (down, right), (start, end) in {(-1, 0): ((0, 0), (1, 0)), (0, 1): ((1, 0), (1, 1)),
                                        (1, 0): ((1, 1), (0, 1)), (0, -1): ((0, 1), (0, 0))}.items():
        rows, columns = np.nonzero(inside & ~np.roll(inside, (-down, -right), (0, 1)))
        for x, y in zip((columns - 1).tolist(), (rows - 1).tolist()):
            follow.setdefault((x + start[0], y + start[1]), []).append((x + end[0], y + end[1]))
    out = []
    while follow:
        first = at = next(iter(follow))
        ring = []
        while at in follow:
            ring.append(at)
            ways = follow[at]
            goal = ways.pop()
            if not ways:
                del follow[at]
            at = goal
        assert at == first
        out.append(np.array(ring, float))
    return out


def outlines():
    """Name of a map -> its rings, for the helper: longitude and latitude in turn, in hundredths of a degree.  Holes are
    among them: who is inside of an even number of rings is outside."""
    def packed_up(rings, error, least):
        rings = sorted(rings, key=area, reverse=True)
        rings = [simpler(ring, error) for n, ring in enumerate(rings) if n < 3 or area(ring) > least]
        return [np.round(ring * 100).astype(int).ravel().tolist() for ring in rings if len(ring) > 2]
    out = {code: packed_up([ring for _, ring in parts], 0.05, 0.02) for code, parts in countries().items() if code != "-"}
    for country in STATES:
        box, names, where = state_map(country)
        for number, box_of in enumerate(ndimage.find_objects(where), 1):
            corner = np.array([box_of[1].start, box_of[0].start])
            rings = [ring + corner for ring in traced(where[box_of] == number)]
            out[f"{country}-{names[number]}"] = packed_up(
                [np.stack((box[0] + ring[:, 0] / COARSE, box[3] - ring[:, 1] / COARSE), axis=1) for ring in rings], 0.03, 0.01)
    return out


# ------------------------------------------------------------------------------- all ----
FONT, FILE, SPACE, DAY = "map.zi", "neon-ultra-maps.json", "map-space.png", "map-day-{:02d}.png"


def everything():
    """All maps, kind and name, in the order of their letters.  Those before the ones that are alone have a picture for the
    day.  "US" is the USA without Alaska and Hawaii, which make the others small, "US+" with them."""
    return ([("globe", str(n)) for n in range(len(VIEWS))] + [("states", name) for name in ("US", "US+", "CA")]
            + [("alone", code) for code in sorted(set(CODES) - NO_MAP)]
            + [("alone", f"{country}-{name}") for country in STATES for name in STATES[country]])


def tiles(layers):
    """The streams of the letters of a map, nothing for an empty one: layer by layer, row by row."""
    out = []
    for layer in layers:
        for top in range(0, DH, TILE):
            for left in range(0, DW, TILE):
                tile = layer[top:top + TILE, left:left + TILE]
                out.append(packed(tile.T[:, ::-1]) if tile.any() else b"")      # columns from the left, each bottom up
    return out


def middle_of(chart, land):
    """A place on the land of a map, as near as can be to the middle of it."""
    rows, columns = np.nonzero(land >= min(6, land.max()))
    n = np.hypot(rows - rows.mean(), columns - columns.mean()).argmin()
    lat, lon, _ = chart.seen(columns[n] + 0.5, rows[n] + 0.5)
    return [round(float(lat), 2), round(float(lon), 2)]


def draw(kind, name):
    """A map: its layers, its chart, its two colours by day if it is alone, and its picture if it has one."""
    colours = day = None
    if kind == "globe":
        chart = Chart(*VIEWS[int(name)], RADIUS, globe=True)
        layers, day = globe_layers(chart), globe_day(chart)
    elif kind == "states":
        country = name[:2]
        parts = countries()[country]
        chart = fitting(rings_of(parts)[0] if name == "US" else main_part(parts))
        layers, day = states_layers(chart, country), states_day(chart, country)
    elif "-" in name:
        sheet = state_sheet(*name.split("-"))
        rows, columns = np.nonzero(np.asarray(sheet.im))
        chart = fitting(np.stack((sheet.west + columns / sheet.scale, sheet.north - rows / sheet.scale), axis=1)[::7])
        layers, colours = alone_layers(chart, sheet)
    else:
        points = main_part(countries()[name])
        chart = fitting(points)
        layers, colours = alone_layers(chart, country_sheet(name, chart, points))
    return layers, chart, colours, day


def made(kind, name):
    """The same as it is needed in the end."""
    layers, chart, colours, day = draw(kind, name)
    return tiles(layers), [chart.lat, chart.lon, chart.size, *chart.at], colours and [
        [round(float(v)) for v in colour] for colour in colours], day, middle_of(chart, layers[LAND])


def key():
    """What the maps are made from and by, as one number."""
    known = hashlib.sha256(repr((np.__version__, scipy.__version__, PIL.__version__)).encode())
    for path in [__file__, *sorted(os.path.join(SOURCES, name) for name in os.listdir(SOURCES))]:
        with open(path, "rb") as fh:
            known.update(hashlib.sha256(fh.read()).digest())
    return known.hexdigest()


def rgb565(colour):
    """A colour from 0 to 255 as the number the panel has for it."""
    red, green, blue = colour
    return round(red * 31 / 255) << 11 | round(green * 63 / 255) << 5 | round(blue * 31 / 255)


def build(model, folder):
    """Draw all maps into a folder, unless they are there: the map font, the pictures, and the file for the helper.
    model: a panel font, for the head of the new one."""
    import fb2_fonts
    stamp, now = os.path.join(folder, "map.key"), key()
    if os.path.exists(stamp):
        with open(stamp) as fh:
            if fh.read() == now:
                return
    all_ = everything()
    fork = multiprocessing.get_context("fork")      # any other kind of process would run build.py once more
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1), fork) as pool:
        outline = pool.submit(outlines)
        maps = list(pool.map(made, *zip(*all_)))
        outline = outline.result()
    letters, codes = [(0x20, packed(np.zeros(TILE * TILE, np.uint8)))], {b"": 0x20}
    file = {"number": 0, "globe": [REACH, RADIUS, *MIDDLE], "sides": [], "states": {}, "alone": {},
            "middle": {code: list(place) for code, place in ELSEWHERE.items()}, "names": {
                country: {long.replace("_", " "): name for name, long in names.items()} for country, names in STATE_NAMES.items()}}
    for number, ((kind, name), (streams, chart, colours, day, middle)) in enumerate(zip(all_, maps)):
        for stream in streams:
            if stream not in codes:                             # letters that are the same are there once: all land, for one
                codes[stream] = FIRST_LETTER + len(letters) - 1
                letters.append((codes[stream], stream))
        text = "".join(chr(codes[stream]) for stream in streams)
        if day:
            day.save(os.path.join(folder, DAY.format(number)))
        if kind == "globe":
            file["sides"].append([*chart[:2], text])
        else:
            file[kind][name] = [*chart, *map(rgb565, colours or ()), text]
            if name != "US+":
                file["middle"][name] = middle
    file["outline"] = outline
    said = json.dumps(file, separators=(",", ":"))
    file["number"] = 10000 + zlib.crc32(said.encode() + b"".join(stream for _, stream in letters)) % 90000
    as_picture(shrunk(space())).save(os.path.join(folder, SPACE))
    with open(os.path.join(folder, FONT), "wb") as fh:
        fh.write(fb2_fonts.zi_file(model, "map", TILE, [(code, TILE, 0, 0, stream) for code, stream in letters]))
    with open(os.path.join(folder, FILE), "w", encoding="ascii") as fh:
        fh.write(json.dumps(file, separators=(",", ":")).replace('],"', '],\n"') + "\n")
    with open(stamp, "w") as fh:
        fh.write(now)
    print(f"maps: {len(all_)}, {len(letters)} letters, {sum(len(stream) for _, stream in letters)} bytes; number {file['number']}")
