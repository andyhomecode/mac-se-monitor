"""Bits of the 1984 Mac, shared by the scenes. Drawn from scratch to its proportions."""
import numpy as np
from screen import font

TITLE_H, SCROLL_H = 19, 16


def title_bar(d, x, y, w, title):
    """White bar, six pinstripes, close box, title in a gap in the middle."""
    d.rectangle((x, y, x + w - 1, y + TITLE_H - 1), 1, 0)
    for i in range(6):
        d.line((x + 2, y + 4 + i * 2, x + w - 3, y + 4 + i * 2), 0)
    d.rectangle((x + 8, y + 3, x + 20, y + 15), 1)
    d.rectangle((x + 9, y + 4, x + 19, y + 14), 1, 0)
    tw = int(d.textlength(title, font(12)))
    tx = x + (w - tw) // 2
    d.rectangle((tx - 7, y + 3, tx + tw + 6, y + 15), 1)
    d.text((tx, y + 3), title, 0, font(12))


def scroll_bar(d, x, y, w, where):
    """Horizontal scroll bar with the thumb at 0..1."""
    s = SCROLL_H
    d.rectangle((x, y, x + w - 1, y + s - 1), 1, 0)
    for yy in range(y + 1, y + s - 1):                       # light gray track
        for xx in range(x + s, x + w - s):
            if (xx + 2 * (yy % 2)) % 4 == 0:
                d.point((xx, yy), 0)
    for bx, way in ((x, 1), (x + w - s, -1)):
        d.rectangle((bx, y, bx + s - 1, y + s - 1), 1, 0)
        tip, back = (bx + 4, bx + 8) if way > 0 else (bx + 11, bx + 7)
        d.polygon([(tip, y + 7), (back, y + 3), (back, y + 5), (back + 3 * way, y + 5),
                   (back + 3 * way, y + 9), (back, y + 9), (back, y + 11)], 1, 0)
    tx = x + s + round(where * (w - 3 * s))
    d.rectangle((tx, y, tx + s - 1, y + s - 1), 1, 0)


def alert(d, w, h):
    """The modal dialog box: thin line, white gap, thick line."""
    d.rectangle((0, 0, w - 1, h - 1), 1, 0)
    d.rectangle((3, 3, w - 4, h - 4), 1, 0, 2)


def button(d, x, y, w, label, default=True, pressed=False):
    h = 20
    if default:
        d.rounded_rectangle((x - 4, y - 4, x + w + 3, y + h + 3), 9, 1, 0, 3)
    d.rounded_rectangle((x, y, x + w - 1, y + h - 1), 5, 0 if pressed else 1, 0)
    d.text((x + (w - int(d.textlength(label, font(12)))) // 2, y + 3), label, int(pressed), font(12))


def round_corners(f, r=5):
    """The Mac's screen had rounded corners, drawn in software."""
    y, x = np.mgrid[0:r, 0:r]
    cut = (r - x - .5) ** 2 + (r - y - .5) ** 2 > r * r
    f[:r, :r][cut] = f[:r, -r:][cut[:, ::-1]] = False
    f[-r:, :r][cut[::-1]] = f[-r:, -r:][cut[::-1, ::-1]] = False
    return f
