"""Little pictures, drawn for this project in the spirit of Susan Kare's.

Each is (ink, mask): ink is True where white, mask is True where the picture covers
what's behind it."""
import numpy as np
from PIL import Image, ImageDraw
from screen import font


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


def _disk(shape, line):
    shape([(1, 9), (30, 9), (30, 22), (1, 22)])
    line([(2, 23), (31, 23), (31, 10)])
    line([(4, 19), (8, 19)]); line([(4, 12), (4, 12)])
    line([(12, 14), (27, 14)]); line([(12, 16), (27, 16)])


def _trash(shape, line):
    shape([(6, 6), (25, 6), (24, 30), (7, 30)])
    shape([(4, 3), (27, 3), (27, 6), (4, 6)])
    line([(12, 2), (12, 1), (19, 1), (19, 2)])
    for x in (11, 15, 19):
        line([(x, 10), (x + (x > 15) - (x < 15) + 0, 26)])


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


def _hand(shape, line):
    shape([(0, 8), (6, 8), (6, 25), (0, 25)], 0)                            # cuff
    shape([(6, 10), (13, 7), (29, 9), (31, 11), (29, 13), (18, 14), (20, 17), (19, 20), (18, 23),
           (14, 25), (6, 23)])
    line([(13, 14), (18, 14)]); line([(13, 17), (19, 17)]); line([(13, 20), (18, 20)])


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


def _note(shape, line):
    shape([(5, 1), (20, 1), (27, 8), (27, 30), (5, 30)])
    line([(20, 1), (20, 8), (27, 8)])


def _terminal(shape, line):
    shape([(1, 4), (30, 4), (30, 27), (1, 27)])
    shape([(4, 7), (27, 7), (27, 24), (4, 24)], 0)
    line([(7, 10), (10, 13), (7, 16)], 1)
    line([(13, 17), (18, 17)], 1)


def _from_text(rows):
    """X black, . white, space see-through."""
    a = np.array([list(r.ljust(max(map(len, rows)))) for r in rows])
    return a == ".", a != " "


DISK, TRASH, JET = _draw(32, 32, _disk), _draw(32, 32, _trash), _draw(32, 32, _jet)
RADAR, HAND = _draw(32, 32, _radar), _draw(32, 32, _hand)
SCOPE, CHART = _draw(32, 32, _scope), _draw(32, 32, _chart)
NEWS, NOTE, TERMINAL = _draw(32, 32, _news), _draw(32, 32, _note), _draw(32, 32, _terminal)
MOON = _from_text(["".join("X" if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 196 and (x - 21) ** 2 + (y - 11) ** 2 >= 130
                           else "." if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 225 else " " for x in range(32))
                   for y in range(32)])
TINY_MAC = _from_text([" XXXXXXXXX ", "X.........X", "X.XXXXXXX.X", "X.X.....X.X", "X.X.X.X.X.X", "X.X.....X.X",
                       "X.X.XXX.X.X", "X.X.....X.X", "X.XXXXXXX.X", "X.........X", "X.....XXX.X", "X.........X",
                       "XXXXXXXXXXX", " X.......X ", " XXXXXXXXX "])


POINTER = _from_text(["X", "XX", "X.X", "X..X", "X...X", "X....X", "X.....X", "X......X", "X.......X", "X........X",
                      "X.....XXXXX", "X..X..X", "X.X X..X", "XX  X..X", "X    X..X", "     X..X", "      XX"])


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


def as_icon(pic):
    """Centred on 32 x 32, standing on the bottom, with a white edge so it shows on gray."""
    ink, mask = np.zeros((32, 32), bool), np.zeros((32, 32), bool)
    h, w = pic[0].shape
    at = np.s_[31 - h:31, (32 - w) // 2:(32 - w) // 2 + w]
    ink[at], mask[at] = pic
    m = np.pad(mask, 1)
    fat = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
    return ink | (fat & ~mask), fat


def stamp(f, pic, x, y):
    """Put a picture on a frame, clipped at the edges."""
    ink, mask = pic
    h, w = ink.shape
    x0, x1, y0, y1 = max(x, 0), min(x + w, f.shape[1]), max(y, 0), min(y + h, f.shape[0])
    if x0 < x1 and y0 < y1:
        part = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
        area = f[y0:y1, x0:x1]
        area[mask[part]] = ink[part][mask[part]]
