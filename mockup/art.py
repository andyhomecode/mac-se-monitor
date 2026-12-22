"""Little pictures, drawn for this project in the spirit of Susan Kare's.

Each is (ink, mask): ink is True where white, mask is True where the picture covers
what's behind it."""
import numpy as np
from PIL import Image, ImageDraw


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


def _from_text(rows):
    """X black, . white, space see-through."""
    a = np.array([list(r.ljust(max(map(len, rows)))) for r in rows])
    return a == ".", a != " "


DISK, TRASH, JET = _draw(32, 32, _disk), _draw(32, 32, _trash), _draw(32, 32, _jet)
RADAR, HAND = _draw(32, 32, _radar), _draw(32, 32, _hand)
MOON = _from_text(["".join("X" if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 196 and (x - 21) ** 2 + (y - 11) ** 2 >= 130
                           else "." if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 225 else " " for x in range(32))
                   for y in range(32)])
TINY_MAC = _from_text([" XXXXXXXXX ", "X.........X", "X.XXXXXXX.X", "X.X.....X.X", "X.X.X.X.X.X", "X.X.....X.X",
                       "X.X.XXX.X.X", "X.X.....X.X", "X.XXXXXXX.X", "X.........X", "X.....XXX.X", "X.........X",
                       "XXXXXXXXXXX", " X.......X ", " XXXXXXXXX "])


def stamp(f, pic, x, y):
    """Put a picture on a frame, clipped at the edges."""
    ink, mask = pic
    h, w = ink.shape
    x0, x1, y0, y1 = max(x, 0), min(x + w, f.shape[1]), max(y, 0), min(y + h, f.shape[0])
    if x0 < x1 and y0 < y1:
        part = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
        area = f[y0:y1, x0:x1]
        area[mask[part]] = ink[part][mask[part]]
