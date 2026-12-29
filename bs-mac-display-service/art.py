"""Little pictures: Susan Kare's originals wherever there is one, and our own in their spirit where there isn't.

Each is (ink, mask): ink is True where white, mask is True where the picture covers
what's behind it."""
import functools
import os
import numpy as np
from PIL import Image, ImageDraw
from screen import DATA, font


def _draw(w, h, paint):
    """paint(shape, line) draws on both at once: shape() fills white with a black edge."""
    ink, mask = Image.new("1", (w, h), 0), Image.new("1", (w, h), 0)
    d, m = ImageDraw.Draw(ink), ImageDraw.Draw(mask)

    def shape(pts, fill=1, kind="polygon"):
        if kind == "polygon":
            m.polygon(pts, 1, 1); d.polygon(pts, fill, 0)
        else:
            getattr(m, kind)(pts, fill=1, outline=1); getattr(d, kind)(pts, fill=fill, outline=0)

    def line(pts, color=0, width=1):
        m.line(pts, 1, width); d.line(pts, color, width)
    paint(shape, line)
    return np.asarray(ink).copy(), np.asarray(mask).copy()


def _radar(shape, line):
    shape([(1, 3), (30, 3), (30, 28), (1, 28)])
    line([(4, 25), (9, 20), (13, 23), (19, 17), (27, 15)])                  # coast
    for x, y in ((12, 6), (18, 6), (9, 9), (24, 9)):                        # cloud
        shape((x - 5, y, x + 5, y + 8), 1, "ellipse")
    line([(9, 13), (24, 13)], 1, 5)
    for x in (10, 15, 20, 25):                                              # rain
        line([(x, 18), (x - 2, 21)])


def _jet(shape, line):
    shape([(16, 0), (18, 3), (18, 11), (31, 20), (31, 23), (18, 18), (18, 26), (23, 30), (23, 31),
           (16, 29), (9, 31), (9, 30), (14, 26), (14, 18), (1, 23), (1, 20), (14, 11), (14, 3)], 0)


def _scope(shape, line):
    shape((1, 1, 30, 30), 0, "ellipse")
    line([(15, 15), (24, 6)], 1)
    for x, y in ((8, 11), (20, 21), (11, 22), (21, 13)):
        line([(x, y), (x + 1, y)], 1); line([(x, y + 1), (x + 1, y + 1)], 1)
    for x, y in ((15, 4), (15, 27), (4, 15), (27, 15), (15, 15)):
        line([(x, y), (x, y)], 1)


def _chart(shape, line):
    shape([(1, 3), (30, 3), (30, 28), (1, 28)])
    line([(5, 6), (5, 24), (27, 24)])
    line([(7, 20), (11, 16), (14, 18), (19, 11), (22, 13), (26, 7)], 0, 2)


def _news(shape, line):
    shape([(3, 1), (28, 1), (28, 30), (3, 30)])
    line([(6, 5), (25, 5)], 0, 3)
    line([(6, 9), (25, 9)])
    shape([(6, 12), (15, 12), (15, 20), (6, 20)], 0)
    for y in (12, 14, 16, 18, 20):
        line([(18, y), (25, y)])
    for y in (23, 25, 27):
        line([(6, y), (15, y)]); line([(18, y), (25, y)])


def _from_text(rows):
    """X black, . white, space see-through."""
    a = np.array([list(r.ljust(max(map(len, rows)))) for r in rows])
    return a == ".", a != " "


# The two from the keyboard's speed in Apple's own Control Panel of 1984. There the slow one was on the left and the fast one on the right,
# and they faced each other. Here it's the other way round, so they're turned round too.
def _toward(rows):
    ink = np.array([[c == "#" for c in r] for r in rows])[:, ::-1]
    return ~ink, ink


TORTOISE = _toward((".....######.....", "...#########..##", "..##############", "##############..", "...##....##.....", "....##....##...."))
RABBIT = _toward(("....##.......", "...##........", "..##.........", ".#########.#.", "############.", "###########..", "...########..", "..##......###", ".#..........."))

JET, RADAR = _draw(32, 32, _jet), _draw(32, 32, _radar)
SCOPE, CHART, NEWS = _draw(32, 32, _scope), _draw(32, 32, _chart), _draw(32, 32, _news)
# "STOCKS" in eight bars, top to bottom. Each bar lists where it's inked, across a letter 44 wide.
_O = [[(5, 39)], [(0, 44)]] + [[(0, 16), (28, 44)]] * 4 + [[(0, 44)], [(5, 39)]]
_LETTERS = {
    "S": [[(5, 44)], [(0, 44)], [(0, 16)], [(0, 40)], [(4, 44)], [(28, 44)], [(0, 44)], [(0, 39)]],
    "T": [[(0, 44)]] * 2 + [[(14, 30)]] * 6,
    "O": _O,
    "C": _O[:3] + [[(0, 16)]] * 2 + _O[5:],
    "K": [[(0, 16), (28 - 4 * k, 45 - 4 * k)] for k in (0, 1, 2, 3, 3, 2, 1, 0)]}


def stocks_logo(t):
    """A 1980s corporate logo, all stripes, t seconds after it appears. It's finished by 1.2.

    The market climbs through a globe while the name races in, a bar at a time."""
    w, h = 424, 184
    black = np.zeros((h, w), bool)
    # The globe: 13 stripes, thin above the chart line and fat below it. The chart scrolls through, slowing down.
    r, cx = 52, w // 2
    x = np.arange(w)
    ago = 300 * (1 - min(t / 1.05, 1)) ** 2
    line = np.interp(x - cx - ago, [-352, -325, -300, -270, -240, -215, -190, -160, -135, -110, -80, -52, -30, -16, 2, 14, 52],
                     [104, 90, 100, 74, 92, 66, 84, 60, 94, 72, 98, 86, 58, 70, 38, 50, 8])
    for y in range(2 * r):
        fat = np.where(line < y // 8 * 8 + 4, 6, 2)
        inside = (x + .5 - cx) ** 2 + (y + .5 - r) ** 2 < r * r
        black[y] = inside & (abs(y % 8 + .5 - 4) < fat / 2)
    # The name, leaning forward. Each bar starts a little after the one above, overshoots, and springs back.
    top, left = 2 * r + 14, 78
    for y in range(64):
        bar, lean = y // 8, round((63 - y) * .35)
        if y % 8 > 5:
            continue
        k = min(max((t - .045 * bar) / .36, 0), 1) - 1
        off = round(440 * (k * k * (2.2 * k + 1.2)))        # 440 left of home at first, then a bit past it
        start = left + lean + off
        row = np.zeros(w, bool)
        for n, letter in enumerate("STOCKS"):
            for a, b in _LETTERS[letter][bar]:
                row[max(start + n * 50 + a, 0):max(start + n * 50 + b, 0)] = True
        shine = left + lean + (t - .78) / .36 * 330         # a glint runs along it at the end
        row[(x > shine) & (x < shine + 9)] = False
        if y % 8 < 2 + bar // 2:                            # speed lines, streaming back; longer near the ground
            tail = 26 + 5 * bar + 400 * k * k               # and longest while it's moving
            streak = (x < start - 5) & (x >= start - tail)
            if t < 1.15:
                streak &= (x + int(t * 260) + bar * 23) % 46 > 7
            row |= streak
        black[top + y] = row
    return ~black, np.ones_like(black)


MOON = _from_text(["".join("X" if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 196 and (x - 21) ** 2 + (y - 11) ** 2 >= 130
                           else "." if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 225 else " " for x in range(32))
                   for y in range(32)])
# Ours: there's no padlock on the 1984 disk, in the Finder or in Cairo.
PADLOCK = _from_text(["   XXXXX   ", "  X.....X  ", "  X.XXX.X  ", "  X.X X.X  ", "  X.X X.X  ", "XXXXXXXXXXX", "X.........X",
                      "X...XXX...X", "X...XXX...X", "X....X....X", "X....X....X", "X.........X", "XXXXXXXXXXX"])
# Ours, too
NO_BELL = _from_text(["X     X      ", " X   XXX     ", "  X X...X    ", "   X.....X   ", "  X.X....X   ", "  X..X...X   ", "  X...X..X   ",
                      " X.....X..X  ", "X.......X..X ", "XXXXXXXXXXXX ", "     XXX  X  ", "           X "])
# Ours: Kare's own loudspeaker came later, with the Control Panel's sound settings, and hers has no line through it
MUTED = _from_text(["     XX        ", "    XXX        ", "   XX.X  X   X ", "XXXX..X  XX XX ", "X..X..X   XXX  ", "X..X..X    X   ", "X..X..X    X   ",
                    "X..X..X   XXX  ", "XXXX..X  XX XX ", "   XX.X  X   X ", "    XXX        ", "     XX        "])
TINY_MAC = _from_text([" XXXXXXXXX ", "X.........X", "X.XXXXXXX.X", "X.X.....X.X", "X.X.X.X.X.X", "X.X.....X.X",
                       "X.X.XXX.X.X", "X.X.....X.X", "X.XXXXXXX.X", "X.........X", "X.....XXX.X", "X.........X",
                       "XXXXXXXXXXX", " X.......X ", " XXXXXXXXX "])

# Kare's Happy Mac, which was in the Mac's ROM. The dots are from macicon.bmp in mac-se-analog, this project's first picture
_HAPPY = ["  XXXXXXXXXXXXXXXXXXXXX",
                      " X.....................X",
                      "X.......................X",
                      "X...XXXXXXXXXXXXXXXXX...X",
                      "X..X.................X..X",
                      "X..X.................X..X",
                      "X..X.................X..X",
                      "X..X....X...X..X.....X..X",
                      "X..X....X...X..X.....X..X",
                      "X..X........X........X..X",
                      "X..X........X........X..X",
                      "X..X........X........X..X",
                      "X..X.......XX........X..X",
                      "X..X.................X..X",
                      "X..X.....X....X......X..X",
                      "X..X......XXXX.......X..X",
                      "X..X.................X..X",
                      "X..X.................X..X",
                      "X...XXXXXXXXXXXXXXXXX...X",
                      "X.......................X",
                      "X.......................X",
                      "X.......................X",
                      "X.......................X",
                      "X..............XXXXXX...X",
                      "X..XX...................X",
                      "X.......................X",
                      "X.......................X",
                      "X.......................X",
                      " XXXXXXXXXXXXXXXXXXXXXXX",
                      " X.....................X",
                      " X.....................X",
                      " X.....................X",
                      " XXXXXXXXXXXXXXXXXXXXXXX"]
_FACES = {"surprised": ["XX.....XX...", "............", ".XX....XX...", "X..X..X..X..", "X..X..X..X..", ".XX....XX...", "............", ".....XX.....", "....X..X....", "....X..X....", ".....XX....."],
          "delighted": ["............", ".X.....X....", "X.X...X.X...", "....X.......", "....X.......", "...XX.......", "............", ".XXXXXXX....", ".X.....X....", "..X...X.....", "...XXX......"]}


@functools.lru_cache(None)
def happy_mac(mood="happy", times=1):
    """The Happy Mac. Its other moods, surprised and delighted, are ours."""
    rows = [list(r.ljust(25)) for r in _HAPPY]
    if mood != "happy":
        for y in range(5, 17):
            rows[y][4:21] = "." * 17
        for y, row in enumerate(_FACES[mood]):
            rows[y + 5][7:7 + len(row)] = row
    return bigger(_from_text(["".join(r) for r in rows]), times)


POINTER = _from_text(["X", "XX", "X.X", "X..X", "X...X", "X....X", "X.....X", "X......X", "X.......X", "X........X",
                      "X.....XXXXX", "X..X..X", "X.X X..X", "XX  X..X", "X    X..X", "     X..X", "      XX"])


@functools.lru_cache(None)
def original(name):
    """An icon off Apple's 1984 system disk. The names are in getfonts.py."""
    path = os.path.join(DATA, "icons.npz")
    if not os.path.exists(path):
        raise SystemExit("The Mac icons aren't here yet. Get them with: python3 bs-mac-display-service/getfonts.py")
    with np.load(path) as z:
        return tuple(z[name])


def loudspeaker():
    """The Control Panel's own icon for Sound, off the April 1987 system disk."""
    path = os.path.join(DATA, "loudspeaker.npz")
    if not os.path.exists(path):
        raise SystemExit("The Mac's sounds aren't here yet. Get them with: python3 bs-mac-display-service/getsounds.py")
    with np.load(path) as z:
        return z["ink"], z["mask"]


@functools.lru_cache(None)
def silent():
    """Apple's talking face, the one on its alerts, with nothing to say: its balloon's gone."""
    ink, mask = original("note")
    ink = ink.copy()
    ink[:, 9:] = False
    return ink, mask


def macpaint_document():
    """Not on the system disk, so it's read off a poster of Kare's icons. Everything but its cut corner is solid."""
    ink = np.asarray(Image.open(os.path.join(DATA, "macpaint_document.png")).convert("1"), bool)
    around = Image.fromarray(np.pad(ink, 1, constant_values=True)).convert("L")
    ImageDraw.floodfill(around, (0, 0), 128)
    return ink, np.asarray(around)[1:-1, 1:-1] != 128


def bomb():
    """Also not on the disk: it was in the Mac's ROM. Two enlargements of Kare's icons agree on every pixel."""
    ink = np.asarray(Image.open(os.path.join(DATA, "bomb.png")).convert("1"), bool)
    return ink, ~ink


def present():
    """Kare's present, with a card, off a sheet of her icons at twice their size: every pixel's there."""
    ink = np.asarray(Image.open(os.path.join(DATA, "present.png")).convert("1"), bool)
    around = Image.fromarray(np.pad(ink, 1, constant_values=True)).convert("L")
    ImageDraw.floodfill(around, (0, 0), 128)
    return ink, np.asarray(around)[1:-1, 1:-1] != 128


def kermit():
    """Mac Kermit's frog, by Columbia University, off a screenshot. What's inside its outline is white."""
    ink = np.asarray(Image.open(os.path.join(DATA, "kermit.png")).convert("1"), bool)
    around = Image.fromarray(np.pad(ink, 1, constant_values=True)).convert("L")
    ImageDraw.floodfill(around, (0, 0), 128)
    return ink, np.asarray(around)[1:-1, 1:-1] != 128


def cairo(char, times=1, night=False):
    """A picture from Cairo, the 1984 dingbat font, trimmed to size. "z" is the dogcow.

    Black lines filled in white, or white lines filled in black if night."""
    line = font(18, "Cairo").picture(char)
    line = line[np.ix_(line.any(1), line.any(0))]
    around = Image.fromarray(np.pad(line, 1)).convert("L")
    ImageDraw.floodfill(around, (0, 0), 128)
    mask = np.asarray(around)[1:-1, 1:-1] != 128            # what the lines enclose, lines included
    big = lambda a: a.repeat(times, 0).repeat(times, 1)
    return big(line if night else mask & ~line), big(mask)


def fitted(char, w, h, night=False):
    """A Cairo character as large as fits, in whole dots."""
    tall, wide = cairo(char)[0].shape
    return cairo(char, max(min(w // wide, h // tall), 1), night)


def bigger(pic, times=2):
    return tuple(a.repeat(times, 0).repeat(times, 1) for a in pic)


def as_icon(pic):
    """Centred on 32 x 32, standing on the bottom, with a white edge so it shows on gray."""
    ink, mask = np.zeros((32, 32), bool), np.zeros((32, 32), bool)
    h, w = pic[0].shape
    at = np.s_[31 - h:31, (32 - w) // 2:(32 - w) // 2 + w]
    ink[at], mask[at] = pic
    m = np.pad(mask, 1)
    fat = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
    return ink | (fat & ~mask), fat


def on_the_road(char):
    """A Cairo picture as an icon, its lines in white on a black road: for one that's too slight to see on gray by itself."""
    light, mask = np.zeros((32, 32), bool), np.zeros((32, 32), bool)
    mask[3:29] = True
    mask[[3, 3, 28, 28], [0, 31, 0, 31]] = False            # round corners
    light[[23, 24]] = np.arange(32) % 11 > 6                # the line down the middle
    lines, _ = cairo(char, night=True)
    h, w = lines.shape
    light[19 - h:19, (32 - w) // 2:(32 - w) // 2 + w] = lines
    return light, mask


def umbrella(w, h, panels=5):
    """An umbrella's top, seen from the side, every other panel black. Ours: there's none in Cairo."""
    y, x = np.mgrid[:h, :w]
    across, up = (x - (w - 1) / 2) / (w / 2), (h - 1 - y) / (h - 1)
    ribs = np.sin(np.linspace(-np.pi / 2, np.pi / 2, panels + 1))               # where they meet the rim
    wide = np.sqrt(np.clip(1 - up * up, 1e-9, 1))           # they come together at the top
    s = np.clip(across / wide, -.9999, .9999)
    n = np.clip(np.searchsorted(ribs, s) - 1, 0, panels - 1)
    left, right = ribs[n], ribs[n + 1]
    sag = (1 - ((s - left) / (right - left) * 2 - 1) ** 2) * .16 * np.sqrt((right - left) * 2)
    mask = (across ** 2 + (up * .98) ** 2 < 1) & (up > sag)
    p = np.pad(mask, 1)
    inside = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    seams = np.any([abs(across - r * wide) * w / 2 < max(w / 90, .6) for r in ribs[1:-1]], axis=0)
    return mask & inside & (n % 2 == 1) & ~seams, mask


def stamp(f, pic, x, y):
    """Put a picture on a frame, clipped at the edges."""
    ink, mask = pic
    h, w = ink.shape
    x0, x1, y0, y1 = max(x, 0), min(x + w, f.shape[1]), max(y, 0), min(y + h, f.shape[0])
    if x0 < x1 and y0 < y1:
        part = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
        area = f[y0:y1, x0:x1]
        area[mask[part]] = ink[part][mask[part]]
