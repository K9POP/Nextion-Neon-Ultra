"""The plates of the pages, cut into pieces that pages share.  For screens of 800x480 pixels: 17 whole plates take 13 of the 32 MB
there, and with the lights and the fonts that is too much.

Most of a plate is the same on other pages, the logo, the boxes, the footer, or it is nothing but the colour of the page.  So
the screen is cut with straight cuts, from edge to edge of what is left each time.  A piece that looks the same on several pages
is stored once, and where a page has only its own colour it needs none.  Of all the ways to cut, cut() finds the one that takes
the least flash.

Pages that are made alike are a family, the modes with one caller and the selectors.  Anywhere in the screen the cuts may go on
for every family by itself, and every other page is one of its own.

It is the same picture, dot for dot: share_plates() in apply_fb2.py puts the pieces of a page together again and compares.  This
module needs numpy, so that imports it only for a screen that needs it."""
import numpy as np

CELL = 16, 6                    # cuts are at multiples of this, in pixels
PRICE = 6000                    # bytes of flash that are worth a piece less on a page: each is a component, and painted by itself
APART = 1 << 14                 # a choice: from here on every family by itself.  The others: 0, no cut; n, n rows from the top; -n, n
#                                 columns from the left


def own_colour(look):
    """The commonest colour of a picture."""
    colours, count = np.unique(look, return_counts=True)
    return int(colours[count.argmax()])


def sums(there):
    """In how many cells above and left of every corner of the grid a pixel is marked: then those in any box are quick to count."""
    cells = np.add.reduceat(np.add.reduceat(there.astype(np.int32), range(0, there.shape[0], CELL[1])),
                            range(0, there.shape[1], CELL[0]), axis=1) > 0
    return np.pad(cells.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def boxes_of(table, high, wide):
    """What sums() has counted, for all boxes of so many cells, by the row and the column they begin in."""
    return table[..., high:, wide:] - table[..., :-high, wide:] - table[..., high:, :-wide] + table[..., :-high, :-wide]


def needs(looks, own, groups):
    """For all boxes of every size in cells, by group, row and column: on how many pages of the group a piece is needed there,
    and how many different ones that are."""
    order = [(page, other) for page in range(len(looks)) for other in range(page)]
    differ = np.array([sums(looks[page] != looks[other]) for page, other in order])
    filled = np.array([sums(look != colour) for look, colour in zip(looks, own)])
    before = [[(page, [n for n, (one, other) in enumerate(order) if one == page and other in group]) for page in group]
              for group in groups]
    rows, columns = filled.shape[1] - 1, filled.shape[2] - 1
    out = {}
    for high in range(1, rows + 1):
        for wide in range(1, columns + 1):
            some, same = boxes_of(filled, high, wide) > 0, boxes_of(differ, high, wide) == 0
            count = np.array([some[group].sum(axis=0) for group in groups])
            new = np.array([sum(some[page] & ~same[others].any(axis=0) for page, others in pages) for pages in before])
            out[high, wide] = count, new
    return out


def cheapest(need, rows, columns):
    """The best way to go on for every box: cost in bytes and choice.  Small boxes first, a large one is made of two of them."""
    cost, choice = {}, {}
    for high in range(1, rows + 1):
        for wide in range(1, columns + 1):
            count, new = need[high, wide]
            least = new * high * wide * CELL[0] * CELL[1] * 2 + count * PRICE
            pick = np.zeros(least.shape, np.int16)
            down, across = least.shape[1:]
            ways = [(n, cost[n, wide][:, :down] + cost[high - n, wide][:, n:]) for n in range(1, high)]
            ways += [(-n, cost[high, n][:, :, :across] + cost[high, wide - n][:, :, n:]) for n in range(1, wide)]
            for n, other in ways:
                pick[other < least] = n
                least = np.minimum(least, other)
            apart = least[1:].sum(axis=0)       # group 0 is all pages, the others are the families
            pick[0][apart < least[0]] = APART
            least[0] = np.minimum(least[0], apart)
            cost[high, wide], choice[high, wide] = least, pick
    return choice


def cut(plates, families):
    """plates: page -> picture, all of one size.  families: lists of pages that are made alike.
    Returns page -> its own colour, and page -> boxes of the pieces it needs: left, top, right, bottom, from the top down."""
    pages = list(plates)
    looks = [np.asarray(plate.convert("RGB")).astype(np.int32) @ (1 << 16, 1 << 8, 1) for plate in plates.values()]
    own = [own_colour(look) for look in looks]
    (high, wide), (right, down) = looks[0].shape, CELL
    assert high % down == 0 and wide % right == 0, f"{wide}x{high} pixels do not divide into cells of {right}x{down}"
    rows, columns = high // down, wide // right
    alone = [[page] for page in pages if not any(page in family for family in families)]
    groups = [[pages.index(page) for page in group] for group in (pages, *families, *alone)]
    choice, boxes = cheapest(needs(looks, own, groups), rows, columns), {page: [] for page in pages}

    def go(group, top, left, tall, broad):
        box = left * right, top * down, (left + broad) * right, (top + tall) * down
        there = [n for n in groups[group] if (looks[n][box[1]:box[3], box[0]:box[2]] != own[n]).any()]
        n = int(choice[tall, broad][group, top, left]) if there else 0
        if n == APART:
            for family in range(1, len(groups)):
                go(family, top, left, tall, broad)
        elif n > 0:
            go(group, top, left, n, broad)
            go(group, top + n, left, tall - n, broad)
        elif n < 0:
            go(group, top, left, tall, -n)
            go(group, top, left - n, tall, broad + n)
        else:
            for page in there:
                boxes[pages[page]].append(box)
    go(0, 0, 0, rows, columns)
    return dict(zip(pages, own)), {page: sorted(those, key=lambda box: (box[1], box[0])) for page, those in boxes.items()}
