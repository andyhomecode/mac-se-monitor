"""The museum's rooms, each with a sculpture on the left and space on the wall for a picture on the right.

The first two are photographs (getrooms.py says whose). Then there are dozens of statues, each cut out of a photograph and stood on a plinth in one
of seven halls we've drawn: data/rooms/statues.json says which, and data/rooms/statues/README.md whose photographs. The mobile and the cubist head are our own: Calder's and Picasso's are still in copyright."""
import functools
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

from paint import black, fill, pen, shape, words, wrapped
from screen import DATA, H, W, atkinson, font


@functools.lru_cache(None)
def _photo(name):
    with Image.open(os.path.join(DATA, "rooms", name + ".png")) as im:
        return atkinson(np.asarray(im.convert("L"), float) / 255)


def louvre(t):
    return _photo("louvre").copy()


def accademia(t):
    return _photo("accademia").copy()


@functools.lru_cache(None)
def _white_room():
    f = black()
    fill(f, shape((0, 0, W, 286), "rectangle"), .88)
    fill(f, shape((0, 286, W, H), "rectangle"), .5)
    fill(f, shape((66, 300, 246, 330), "ellipse"), .2)      # the mobile's shadow
    with pen(f) as d:
        d.rectangle((0, 280, W, 286), 1, 0)
        d.rectangle((0, 0, W, 9), 0)
        for x in (60, 250, 440):                            # the lights
            d.polygon([(x - 9, 9), (x + 9, 9), (x + 13, 22), (x - 13, 22)], 0)
    return f


# our mobile, from the top: how far to the leaf, how far to the next rod, the leaf's size, the string below, and how it turns
_RODS = ((100, 52, 46, 34, .33, .4), (92, 48, 40, 34, -.41, 2.4), (84, 42, 33, 30, .52, .9), (66, 36, 26, 26, -.63, 3.4), (50, 40, 21, 0, .8, 1.5))


def mobile(t):
    f = _white_room().copy()
    x, y = 160, 28
    with pen(f) as d:
        d.line((x, 9, x, y), 0, 2)
        for k, (long, short, size, drop, speed, start) in enumerate(_RODS):
            a = start + speed * t
            c = math.cos(a)
            tip, end = (x + long * c, y + 12 + 3 * math.sin(a)), (x - short * c, y + 7)
            d.line([(x + (tip[0] - x) * q, y + (tip[1] - y) * q * q) for q in (0, .25, .5, .75, 1)], 0, 3)
            d.line([(x + (end[0] - x) * q, y + (end[1] - y) * q * q) for q in (0, .5, 1)], 0, 3)
            leaves = [(tip, size)] + ([(end, size * .8)] if not drop else [])
            for (lx, ly), s in leaves:                      # a leaf's thinner when it's edge on
                wide = s * (.22 + .78 * abs(math.cos(a + .5)))
                pts = [(lx + wide * math.sin(q) * (1 - .35 * math.cos(q)), ly + s * .62 - s * .62 * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 28)]
                d.polygon(pts, 1 if k == 2 else 0, 0)
                if k == 2:                                  # one's white, with a hole in it
                    d.line(pts, 0, 3)
                    d.ellipse((lx - wide * .3, ly + s * .6, lx + wide * .3, ly + s * .95), 0)
            x, y = end[0], end[1] + drop
            if drop:
                d.line((end[0], end[1], x, y), 0, 2)
    return f


@functools.lru_cache(None)
def _cubist():
    """A face from the front and from the side at once, folded out of sheet metal."""
    f = black()
    fill(f, shape((0, 0, W, 290), "rectangle"), .3)
    fill(f, shape([(118, 0), (186, 0), (292, 290), (20, 290)]), .5)              # a spotlight
    fill(f, shape((0, 290, W, H), "rectangle"), .12)
    with pen(f) as d:
        d.rectangle((0, 286, W, 291), 0); d.line((0, 292, W, 292), 1)
        d.rectangle((92, 268, 216, H), 1, 0, 2)                                    # the pedestal
        d.rectangle((84, 256, 224, 270), 1, 0, 2)
    fill(f, shape((190, 272, 214, H), "rectangle"), .5)
    for points, gray in (
            ([(176, 40), (246, 78), (232, 118), (254, 160), (222, 214), (186, 190)], "stripes"),       # the hair
            ([(132, 190), (176, 196), (186, 256), (120, 256)], .3),                                   # the neck
            ([(150, 24), (206, 60), (212, 150), (182, 218), (136, 206), (150, 120)], .55),           # the front of it, in the shade
            ([(150, 24), (92, 44), (74, 98), (98, 108), (52, 150), (90, 162), (78, 180), (94, 188), (84, 206), (136, 222), (150, 206), (138, 130)], 1.)):   # and the side, in the light
        fill(f, shape(points), gray)
        with pen(f) as d:
            d.line(points + points[:2], 0, 4)
    with pen(f) as d:
        d.polygon([(96, 78), (118, 62), (138, 80), (116, 92)], 1); d.line([(96, 78), (118, 62), (138, 80), (116, 92), (96, 78), (118, 62)], 0, 3); d.ellipse((108, 69, 124, 85), 0)
        d.ellipse((160, 92, 200, 128), 1, 0, 3); d.ellipse((174, 100, 192, 118), 0)  # her other eye's lower, and round
        d.line((84, 52, 140, 44), 0, 4); d.line((158, 84, 202, 76), 0, 4)
        d.line((96, 183, 128, 180), 0, 3)
        d.arc((58, 134, 84, 158), 20, 160, 0, 3)
        for k in range(4):
            d.line((158 + k * 9, 150 + k * 3, 152 + k * 8, 190 + k * 3), 0, 2)
    return f


def cubist(t):
    return _cubist().copy()


# -- halls we've drawn ourselves, in grays, for the statues in data/rooms/statues ----------------------------------------

FLOOR, LEFT = 286, 132                                      # where the wall ends, and the middle of the statue


def _gray(draw):
    """A hall drawn twice as large, so its slanted edges are soft. draw(d, line): d draws with grays 0 to 1, by the screen's own dots."""
    im = Image.new("L", (W * 2, H * 2))
    pencil = ImageDraw.Draw(im)

    def put(kind, points, gray, wide=0):
        flat = [round(p * 2) for q in points for p in (q if isinstance(q, tuple) else (q,))]
        if kind == "line":
            pencil.line(flat, round(gray * 255), max(round(wide * 2), 1))
        elif kind == "ellipse":
            pencil.ellipse(flat, round(gray * 255))
        elif kind == "box":
            pencil.rectangle(flat[:2] + [flat[2] - 1, flat[3] - 1], round(gray * 255))
        else:
            pencil.polygon(flat, round(gray * 255))
    draw(put)
    return np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255


def _boards(put, light, dark, far=FLOOR):
    """A wooden floor going away from us."""
    put("box", (0, far, W, H), light)
    for k in range(-16, 17):
        put("line", (256 + k * 34, far, 256 + k * 88, H), dark, 1)


def _checks(put, light, dark, far=FLOOR):
    """A marble floor in squares."""
    rows = [far + (H + 8 - far) * (k / 5) ** 1.6 for k in range(6)]
    for r in range(5):
        a, b = rows[r], rows[r + 1]
        for k in range(-9, 9):
            at = lambda x, y: 256 + x * (44 + (y - far) * 1.25)
            put("polygon", ((at(k, a), a), (at(k + 1, a), a), (at(k + 1, b), b), (at(k, b), b)), dark if (r + k) % 2 else light)


def _stones(put):
    """Old stone, and a round arch to stand in."""
    put("box", (0, 0, W, FLOOR), .8)
    for r, y in enumerate(range(-10, FLOOR, 37)):
        put("line", (0, y, W, y), .45, 1)
        for x in range(r % 2 * 46, W + 1, 92):
            put("line", (x, y, x, y + 37), .45, 1)
    put("ellipse", (4, -6, 260, 250), .95); put("box", (4, 122, 260, FLOOR), .95)
    put("ellipse", (16, 6, 248, 238), .2); put("box", (16, 122, 248, FLOOR), .2)
    _checks(put, .75, .3)


def _columns(put):
    """A temple's columns, and the dark behind them."""
    put("box", (0, 0, W, FLOOR), .16)
    put("box", (270, 0, W, FLOOR), .88)
    for x in (22, 242):
        put("box", (x - 20, 30, x + 20, FLOOR - 12), .8)
        for k in range(5):
            put("line", (x - 14 + k * 7, 34, x - 14 + k * 7, FLOOR - 14), .3, 1.5)
        put("box", (x - 27, 18, x + 27, 30), .95); put("box", (x - 27, FLOOR - 12, x + 27, FLOOR), .95)
        put("line", (x - 27, 30, x + 27, 30), .1, 1); put("line", (x - 27, FLOOR - 12, x + 27, FLOOR - 12), .1, 1)
    put("box", (0, 0, W, 18), .92); put("line", (0, 18, W, 18), .1, 2); put("line", (0, 9, W, 9), .35, 1)
    _checks(put, .85, .4)


def _salon(put):
    """Dark silk walls with a dado and a gilded cornice, as in a palace."""
    put("box", (0, 0, W, FLOOR), .2)
    for y in range(24, 232, 26):                            # the pattern in the silk
        for x in range(13 if y // 26 % 2 else 0, W + 20, 26):
            put("polygon", ((x, y - 4), (x + 3, y), (x, y + 4), (x - 3, y)), .38)
    put("box", (0, 0, W, 16), .92); put("line", (0, 16, W, 16), .0, 2); put("line", (0, 8, W, 8), .4, 1)
    for x in range(4, W, 12):
        put("box", (x, 10, x + 6, 15), .3)
    put("box", (0, 238, W, FLOOR), .82); put("line", (0, 238, W, 238), .0, 2); put("line", (0, 244, W, 244), .4, 1)
    for x in range(8, W, 84):
        for a, g in ((0, .35), (2, .92)):
            put("box", (x + a, 251 + a, x + 72 - a, 279 - a), g)
    _boards(put, .5, .15)


def _spots(put):
    """A dark room, with a light on the statue and one on the picture."""
    put("box", (0, 0, W, H), .0)
    put("polygon", ((118, 0), (146, 0), (268, FLOOR), (-4, FLOOR)), .2)
    put("polygon", ((380, 0), (400, 0), (506, FLOOR), (274, FLOOR)), .42)
    put("box", (0, FLOOR, W, H), .06); put("ellipse", (-14, 292, 280, 350), .55); put("line", (0, FLOOR, W, FLOOR), .6, 1)


def _white(put):
    """Downtown: white walls, pipes and a poured floor."""
    put("box", (0, 0, W, FLOOR), .97)
    put("box", (0, 0, W, 9), .25)
    for x in (70, 194, 390):                                # the lights on their track
        put("polygon", ((x - 8, 9), (x + 8, 9), (x + 12, 21), (x - 12, 21)), .1)
    put("line", (270, 9, 270, FLOOR), .7, 1)                # a corner
    put("polygon", ((270, FLOOR), (W, FLOOR), (W, FLOOR + 10)), .97)
    put("box", (0, FLOOR, W, H), .62); put("box", (0, FLOOR - 5, W, FLOOR), .3)


def _windows(put):
    """A long gallery beside a park, with the light coming in."""
    put("box", (0, 0, W, FLOOR), .9)
    put("box", (0, 0, W, 12), .7); put("line", (0, 12, W, 12), .2, 2)
    for x in (22, 142):                                     # tall windows, with trees outside
        put("ellipse", (x - 6, 26, x + 106, 138), .3); put("box", (x - 6, 82, x + 106, 244), .3)
        put("ellipse", (x, 32, x + 100, 132), 1.); put("box", (x, 82, x + 100, 238), 1.)
        for k in range(7):
            put("ellipse", (x + k * 14 - (4 if k else 0), 176 + k * 37 % 22, x + 14 + k * 14, 238), .78)
        put("box", (x, 222, x + 100, 238), .86)
        put("box", (x + 48, 32, x + 52, 238), .45)
        for y in (82, 134, 186):
            put("box", (x, y - 1, x + 100, y + 2), .45)
        put("box", (x - 12, 240, x + 112, 247), .5)
    put("box", (0, FLOOR - 9, W, FLOOR), .5)
    _boards(put, .72, .4)


def _court(put):
    """A courtyard with a glass roof, for the ones that are too large for a room."""
    put("box", (0, 0, W, FLOOR), .97)
    put("box", (0, 0, W, 54), 1.)
    for k in range(-8, 9):
        put("line", (256 + k * 34, 54, 256 + k * 80, 0), .3, 1.5)
    for y in (6, 22, 36, 47):
        put("line", (0, y, W, y), .3, 1.5)
    put("box", (0, 52, W, 64), .95); put("line", (0, 52, W, 52), .1, 2); put("line", (0, 64, W, 64), .2, 2)
    for x in (-24, 58, 140, 222):                           # an arcade
        put("ellipse", (x + 5, 92, x + 77, 164), .1); put("box", (x + 5, 128, x + 77, FLOOR), .1)
        put("ellipse", (x + 7, 94, x + 75, 162), .8); put("box", (x + 7, 128, x + 75, FLOOR), .8)
    put("box", (304, 65, W, FLOOR), .85); put("line", (304, 65, 304, FLOOR), .2, 2)
    _checks(put, .92, .6)


HALLS = {"stones": _stones, "columns": _columns, "salon": _salon, "spots": _spots, "white": _white, "windows": _windows, "court": _court}
DARK = "stones", "columns", "salon", "spots"               # these for marble, and the others for bronze
SPACE = {                                                   # the middle of the space for a picture, and how large it can be
    "stones": ((388, 140), (190, 210)), "columns": ((394, 148), (200, 220)), "salon": ((390, 126), (200, 206)), "spots": ((390, 152), (180, 214)),
    "white": ((392, 150), (200, 214)), "windows": ((388, 140), (200, 206)), "court": ((410, 174), (180, 200))}


@functools.lru_cache(4)
def _stood(file, name, by, hall):
    """A statue on its plinth in one of our halls, with its name on the plinth."""
    big, small = font(24, "New York"), font(18, "New York")
    g = _gray(HALLS[hall]).copy()
    with Image.open(os.path.join(DATA, "rooms", "statues", file + ".png")) as im:
        a = np.asarray(im.convert("LA"), float) / 255
    h, w = a.shape[:2]
    dark, x = hall in DARK, LEFT - w // 2
    f, high = (big, 30) if big.getlength(name) <= 236 else (small, 20)
    rows = wrapped(name, f, 236)
    tall = high * len(rows) + 24
    top = min(H - tall - 8, 276) - max(min((214 - h) // 2, 60), 0)              # a small one stands higher
    wide = max([f.getlength(r) for r in rows] + [small.getlength(by), min(w, 230)]) / 2 + 9
    x0, x1 = round(LEFT - wide), round(LEFT + wide)
    stone, ink = (1., 0) if dark else (.0, 1)
    g[top:, x0:x1] = stone
    g[top:, x1 - 5:x1] = .5 if dark else .35                # its side
    part = g[max(top + 1 - h, 0):top + 1, x:x + w]
    a = a[-len(part):]
    part[:] = part * (1 - a[..., 1]) + a[..., 0] * a[..., 1]
    out = atkinson(g)
    with pen(out) as d:
        for y in (top, top + 6):
            d.line((x0 - (6 if y == top else 0), y, x1 + (5 if y == top else -1), y), 0 if dark else 1)
        d.line((x0, top, x0, H), 0 if dark else 1); d.line((x1, top, x1, H), 0 if dark else 1)
        y = top + 7 + (H - top - 7 - tall) // 2
        for r in rows:
            words(d, LEFT, y, r, f, ink, .5)
            y += high
        words(d, LEFT, y, by, small, ink, .5)
    return out


def _statues():
    with open(os.path.join(DATA, "rooms", "statues.json"), encoding="utf-8") as f:
        for s in json.load(f):
            if os.path.exists(os.path.join(DATA, "rooms", "statues", s["file"] + ".png")):
                yield (lambda t, a=(s["file"], s["name"], s["by"], s["hall"]): _stood(*a).copy()), *SPACE[s["hall"]]


ROOMS = (                                                   # the room, the middle of the space for a picture, and how large it can be
    (louvre, (388, 134), (180, 200)),
    (mobile, (396, 146), (180, 210)),
    (accademia, (424, 142), (132, 190)),
    (cubist, (394, 142), (180, 204)),
    *_statues())
