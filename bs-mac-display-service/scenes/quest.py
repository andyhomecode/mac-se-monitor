"""There and Back: The Lord of the Rings as a Macintosh game from 1986, in the manner of Dark Castle. Rooms of stone and torchlight,
something moving in each, and what somebody famously said there, in Venice.

Three rooms at a time, dealt like cards. The knob goes through all of them. A click says who said it, and where."""
import functools
import random

import numpy as np

import art
import icons
import macui
from paint import black, fill, halo, large, pattern, pen, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS, EACH, ROOMS = 15, 13, 3                                # ROOMS: how many come round each time
FLOOR, BAR = 296, 318                                       # where they stand, and where the strip with the score starts
SPEAK, LETTER = 2.2, .055                                   # seconds until the words begin, and for each letter


# -- how things look ---------------------------------------------------------------

@functools.lru_cache(4)
def stones(seed=1):
    """A wall of rough blocks, lit from the upper left."""
    rng, f = np.random.default_rng(seed), np.zeros((H, W))
    y = -6
    while y < H:
        high, x = int(rng.integers(20, 32)), -int(rng.integers(0, 40))
        while x < W:
            wide = int(rng.integers(30, 66))
            a, b = max(y, 0), max(x, 0)
            f[a:y + high - 3, b:x + wide - 3] = rng.uniform(.1, .26)
            f[a:max(y + 2, 0), b:x + wide - 5] = .75
            f[a:y + high - 6, b:max(x + 2, 0)] = .6
            for _ in range(3):                              # chips
                cx, cy = int(rng.integers(x, x + wide)), int(rng.integers(y, y + high - 4))
                f[max(cy, 0):max(cy + 2, 0), max(cx, 0):max(cx + 5, 0)] = .5
            x += wide
        y += high
    return bayer(f)


@functools.lru_cache(4)
def stars(seed=1):
    f, rng = black(), np.random.default_rng(seed)
    for x, y, big in zip(rng.integers(2, W - 3, 70), rng.integers(2, 200, 70), rng.random(70)):
        f[y:y + 1 + (big > .8), x:x + 1 + (big > .8)] = True
    return f


def torch(f, x, y, t):
    """On the wall, with its light on the stones."""
    gy, gx = np.ogrid[:H, :W]
    away = np.hypot(gx - x, gy - y + 14)
    glow = np.clip(1 - away / (66 + 5 * np.sin(t * 13 + x)), 0, 1) * .55
    f |= bayer(np.broadcast_to(glow, (H, W))) & (away < 74)
    with pen(f) as d:
        d.polygon([(x - 8, y), (x + 8, y), (x + 4, y + 30), (x - 4, y + 30)], 1, 0); d.rectangle((x - 9, y - 3, x + 9, y + 3), 1, 0)
        for size, ink in ((1.2, 0), (1, 1), (.45, 0)):
            lean = 5 * np.sin(t * 9 + x) * size
            d.polygon([(x - 9 * size, y - 4), (x - 10 * size, y - 14 * size - 2), (x - 3 * size, y - 20 * size), (x + lean, y - 38 * size), (x + 6 * size, y - 19 * size), (x + 10 * size, y - 12 * size - 2), (x + 8 * size, y - 4)], ink)


def fires(f, x0, x1, foot, tall, t, dark=0):
    """A row of flames."""
    with pen(f) as d:
        for size, ink in ((1, 1), (.55, 0)) if not dark else ((1, 1),):
            pts = [(x0, foot)]
            for k, x in enumerate(range(int(x0), int(x1) + 1, 9)):
                up = tall * size * (.35 + .65 * abs(np.sin(t * 6 + k * 1.9))) if k % 2 else tall * size * .18
                pts.append((x, foot - up))
            d.polygon(pts + [(x1, foot)], ink)


def piece(f, points, gray=1., edge=0):
    fill(f, shape(points), gray, edge)


def wizard(f, x, foot, way, t, staff=True, up=0.):
    """In gray, with a hat. way: 1 looks right. up: how far the staff's raised."""
    P = lambda *p: [(x + way * a, foot - b) for a, b in p]
    with pen(f) as d:
        d.polygon(P((-26, -2), (24, -2), (18, 60), (10, 84), (-12, 84), (-20, 58)), 0)
    piece(f, P((-23, 0), (21, 0), (15, 58), (8, 80), (-9, 80), (-17, 56)), .55)
    with pen(f) as d:
        for a in (-12, -3, 6):                              # folds
            d.line(P((a, 2), (a * .5, 56)), 0, 2)
        d.line(P((-18, 40), (17, 40)), 0, 4)
        d.ellipse((x + way * 2 - 11, foot - 100, x + way * 2 + 11, foot - 76), 1, 0)            # head
    piece(f, P((-7, 92), (13, 90), (15, 72), (9, 40), (2, 56), (-6, 74)), 1.)                   # beard
    with pen(f) as d:
        d.polygon(P((11, 91), (18, 87), (11, 84)), 1, 0); d.rectangle((x + way * 6 - 1, foot - 91, x + way * 6 + 2, foot - 88), 0)
    piece(f, P((-26, 96), (-12, 104), (-8, 122), (-16, 146), (6, 130), (14, 104), (27, 94), (12, 98), (-10, 99)), .35)
    hx, hy = x + way * 30, foot - 62 - 18 * up
    with pen(f) as d:                                       # sleeve and staff
        d.line((x + way * 4, foot - 70, hx, hy), 0, 18); d.line((x + way * 4, foot - 70, hx - way * 3, hy + 1), 1, 11); d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), 1, 0)
        if staff:
            d.line((hx - way * 4, hy + 62 + 18 * up * 0, hx + way * 4, hy - 62), 0, 9); d.line((hx - way * 4, hy + 60, hx + way * 4, hy - 60), 1, 5)
            tip = hx + way * 4, hy - 66
            for k in range(8):
                a = k * np.pi / 4 + t
                r = (13 if k % 2 else 22) + 5 * np.sin(t * 11 + k)
                d.line((*tip, tip[0] + r * np.cos(a), tip[1] + r * np.sin(a)), 1, 2)
            d.ellipse((tip[0] - 7, tip[1] - 7, tip[0] + 7, tip[1] + 7), 1, 0)


def hobbit(f, x, foot, way, t, walk=True, cloak=.4, pack=False):
    """Small, with hair on his feet."""
    s = 7 * np.sin(t * 7) if walk else 5
    y = foot - (abs(np.cos(t * 7)) * 2 if walk else 0)
    P = lambda *p: [(x + way * a, y - b) for a, b in p]
    with pen(f) as d:
        for k in (-1, 1):                                   # legs, and those feet
            fx = x + k * s * way
            d.line((x + k * 4, y - 20, fx, foot - 4), 0, 11); d.line((x + k * 4, y - 20, fx, foot - 4), 1, 6)
            d.ellipse((fx - 6 + way * 3, foot - 8, fx + 8 + way * 3, foot), 1, 0)
        if pack:
            d.rounded_rectangle((x - way * 14 - 11, y - 50, x - way * 14 + 11, y - 20), 5, 1, 0); d.ellipse((x - way * 14 - 9, y - 58, x - way * 14 + 9, y - 46), 1, 0); d.line((x - way * 14, y - 46, x - way * 14, y - 24), 0)
    piece(f, P((-13, 14), (12, 14), (9, 46), (-9, 46)), cloak)
    with pen(f) as d:
        d.line((x, y - 38, x + way * 13, y - 28), 0, 9); d.line((x, y - 38, x + way * 13, y - 28), 1, 5)
        d.ellipse((x - 11, y - 66, x + 11, y - 44), 1, 0)
        for a, b in ((-9, 60), (-5, 66), (1, 68), (7, 65), (-11, 54), (-9, 49)):             # curls
            d.ellipse((x + way * a - 5, y - b - 5, x + way * a + 5, y - b + 5), 0, 1)
        d.rectangle((x + way * 5 - 1, y - 57, x + way * 5 + 1, y - 54), 0)


# -- the rooms ----------------------------------------------------------------------
# Each is drawn whole, t seconds after somebody walked in. The upper third is left dark, for the words.

def bridge(t):
    """The Bridge of Khazad-dum. It doesn't hold."""
    f = stones(7) & (np.arange(H)[:, None] > 0)
    gy, gx = np.mgrid[0:H, 0:W]
    f &= ~((gy < 128) | (gy > 140) & (np.abs(gx - 262) < 246 - np.clip(gy - 250, 0, 99) * .3) | (gy >= 128) & (np.abs(gx - 262) < 200 + (gy - 128) * .5))
    fires(f, 18, 500, BAR, 34, t)
    down = max(t - 6.5, 0)
    drop = 190 * down * down
    # the balrog
    bx, by = 392, FLOOR - 44 + drop
    beat = 8 * np.sin(t * 3)
    if by < 560:
        flame = shape([(bx + 66 * np.cos(a) * (1 + .16 * np.sin(t * 9 + k * 2.3)), by - 70 + 92 * np.sin(a) * (1 + .16 * np.sin(t * 8 + k * 1.7))) for k, a in enumerate(np.linspace(0, 2 * np.pi, 27)[:-1])])
        fill(f, flame, .42)
        for side in (-1, 1):                                # wings, or the shadow of them
            w = shape([(bx + side * 20, by - 92), (bx + side * 70, by - 168 - beat), (bx + side * 112, by - 140 - beat), (bx + side * 96, by - 108), (bx + side * 104, by - 66 + beat), (bx + side * 74, by - 78), (bx + side * 66, by - 38), (bx + side * 34, by - 56)])
            fill(f, w, 0., 1)
        body = shape([(bx - 34, by), (bx - 40, by - 60), (bx - 46, by - 98), (bx - 20, by - 116), (bx + 20, by - 116), (bx + 46, by - 98), (bx + 40, by - 60), (bx + 34, by)]) | shape((bx - 21, by - 148, bx + 21, by - 104), "ellipse")
        fill(f, body, .1, 1)
        with pen(f) as d:
            for side in (-1, 1):
                d.polygon([(bx + side * 14, by - 142), (bx + side * 34, by - 164), (bx + side * 26, by - 186), (bx + side * 46, by - 160), (bx + side * 20, by - 130)], 1, 0)
                d.polygon([(bx + side * 5, by - 128), (bx + side * 15, by - 134), (bx + side * 13, by - 126)], 1)
            d.polygon([(bx - 11, by - 116), (bx + 11, by - 116), (bx, by - 108)], 1)
            hand = (bx - 58, by - 104 + beat)
            d.line((bx - 40, by - 94, *hand), 1, 17); d.line((bx - 40, by - 94, *hand), 0, 11)
            q = np.linspace(0, 1, 22)                       # its whip, of many thongs
            for n in range(3):
                d.line([(hand[0] - 120 * a, hand[1] - 34 * np.sin(np.pi * a) + (26 + n * 8) * a * np.sin(t * 5 - a * 6 + n) + 26 * a) for a in q], 1, 3 - n // 2)
    with pen(f) as d:                                       # the bridge
        for k in range(12):
            x = 60 + k * 34
            fall = max(down - abs(k - 9) * .05, 0) if k > 5 else 0
            y = FLOOR - 44 + 190 * fall ** 2 + (2 * np.sin(t * 40 + k) if 5.6 < t < 6.5 and k > 5 else 0)
            d.polygon([(x, y), (x + 34, y), (x + 34, y + 16 - 3 * (k % 2)), (x, y + 16 - 3 * ((k + 1) % 2))], 1, 0); d.line((x + 5, y + 9, x + 26, y + 8), 0)
        for side, x in ((0, 0), (1, 468)):
            d.polygon([(x, FLOOR - 44), (x + 60 - side * 16, FLOOR - 44), (x + 44, BAR), (x, BAR)] if not side else [(x, FLOOR - 44), (W, FLOOR - 44), (W, BAR), (x + 14, BAR)], 1, 0)
    wizard(f, 178, FLOOR - 44, 1, t, up=min(max(t - 4.8, 0) * 2, 1) * (t < 6.2))
    if 5.5 < t < 5.8:
        f[:BAR] ^= True
    return f


def mordor(t):
    """The dark tower, the mountain, and two small people with a long way to go."""
    f = stars(3).copy()
    f[116:] &= np.random.default_rng(1).random((H - 116, W)) > .6
    smoke = shape([(372 + 30 * np.sin(k * .8 + t) + k * 9, 176 - k * 7) for k in range(9)] + [(330 + 26 * np.sin(k * .9 + t * 1.2) + k * 4, 176 - k * 7) for k in range(8, -1, -1)])
    fill(f, smoke, .4)
    piece(f, [(216, BAR), (300, 214), (340, 176), (366, 176), (408, 222), (508, BAR)], .22, 1)      # Mount Doom
    with pen(f) as d:
        for k in range(9):                                  # and what it's throwing about
            q = (t * .55 + k * .37) % 1
            a = -np.pi / 2 + (k - 4) * .22
            x, y = 353 + 130 * q * np.cos(a), 174 + 120 * q * np.sin(a) + 130 * q * q
            d.ellipse((x - 3, y - 3, x + 3, y + 3), 1)
        flow = [(353, 178), (348, 200), (362, 224), (352, 252), (372, 284), (366, BAR)]
        d.line(flow, 1, 9, "curve"); d.line(flow, 0, 3, "curve")
    tower = [(96, BAR), (108, 196), (98, 190), (104, 170), (112, 176), (114, 134), (104, 112), (116, 122), (122, 138), (146, 138), (152, 122), (164, 112), (154, 134), (156, 176), (164, 170), (170, 190), (160, 196), (172, BAR)]
    piece(f, tower, .12, 1)
    with pen(f) as d:
        for y in range(160, BAR, 22):
            d.line((128, y, 128, y + 8), 1, 3); d.line((142, y + 10, 142, y + 18), 1, 3)
        x, y, look = 134, 130, 9 * np.sin(t * .9)            # the Eye
        for k in range(18):
            a = k * np.pi / 9
            r = 29 + 5 * np.sin(t * 9 + k * 2)
            d.line((x + 20 * np.cos(a), y + 13 * np.sin(a), x + r * np.cos(a), y + r * .68 * np.sin(a)), 1, 2)
        d.ellipse((x - 24, y - 15, x + 24, y + 15), 1, 0); d.ellipse((x + look - 4, y - 13, x + look + 4, y + 13), 0)
    beam = shape([(134, 134), (134 + 900 * np.cos(1.0 + look * .05), 134 + 900 * np.sin(1.0 + look * .05)), (134 + 900 * np.cos(.86 + look * .05), 134 + 900 * np.sin(.86 + look * .05))])
    f |= beam & pattern(.18) & (np.arange(H)[:, None] > 140)
    ground = shape([(0, BAR), (0, 300), (60, 292), (150, 302), (260, 294), (380, 304), (512, 296), (512, BAR)])
    fill(f, ground, .7, 0)
    x = 16 + t * 15
    hobbit(f, x + 46, FLOOR + 6, 1, t); hobbit(f, x, FLOOR + 6, 1, t + .3, pack=True, cloak=.7)
    return f


def cave(t):
    """Somebody thin, on a rock in a dark lake."""
    f = stones(11) & False
    rng = np.random.default_rng(5)
    for k in range(17):                                     # stalactites
        x, wide, long = k * 32 + int(rng.integers(-8, 8)), int(rng.integers(12, 24)), int(rng.integers(20, 58)) if 3 < k < 13 else int(rng.integers(90, 190))
        fill(f, shape([(x - wide, -2), (x + wide, -2), (x + 2, long), (x - 2, long)]), .3, 1)
    water = np.arange(H)[:, None] >= 262
    gy, gx = np.mgrid[0:H, 0:W]
    wave = np.sin(gx * .05 + np.sin(gy * .4) * 2 + t * 1.5) * np.sin(gy * .9 - t) > .72
    f[262:BAR] = wave[262:BAR]
    fill(f, shape([(136, 300), (164, 262), (214, 244), (300, 242), (352, 260), (384, 300), (330, 308), (190, 308)]), .3, 1)
    x, y = 252, 246 + 2 * np.sin(t * 1.6)
    with pen(f) as d:                                       # him
        for ink, more in ((0, 6), (1, 0)):
            d.line([(x - 34, y - 4), (x - 38, y - 44), (x - 10, y - 24)], ink, 11 + more, "curve"); d.line([(x - 6, y - 4), (x - 20, y - 46), (x + 6, y - 30)], ink, 11 + more, "curve")
            d.line([(x - 18, y - 26), (x - 10, y - 64), (x + 16, y - 78)], ink, 22 + more, "curve")
            d.ellipse((x - 2 - more / 2, y - 116 - more / 2, x + 46 + more / 2, y - 72 + more / 2), ink)
            reach = [(x + 6, y - 64), (x + 30, y - 40), (x + 56, y - 56)]
            d.line(reach, ink, 9 + more, "curve")
            d.ellipse((x - 46 - more / 2, y - 9 - more / 2, x - 18 + more / 2, y + 2), ink); d.ellipse((x - 14 - more / 2, y - 9 - more / 2, x + 14 + more / 2, y + 2), ink)
        for k in range(5):                                  # you could count his ribs
            d.line((x - 14 + k * 3, y - 40 - k * 6, x + 2 + k * 3, y - 36 - k * 6), 0, 2)
        shut = t % 4.1 > 3.9
        for ex in (12, 33):
            if shut:
                d.line((x + ex - 7, y - 94, x + ex + 7, y - 94), 0, 2)
            else:
                d.ellipse((x + ex - 9, y - 104, x + ex + 9, y - 86), 1, 0); d.ellipse((x + ex - 1, y - 99, x + ex + 7, y - 90), 0)
        d.arc((x + 12, y - 94, x + 40, y - 76), 30, 150, 0, 2); d.line((x + 24, y - 88, x + 22, y - 83, x + 26, y - 83), 0, 2)
        for a in (-6, 0, 7, 14):
            d.line((x + 12 + a, y - 114, x + 6 + a * 1.5, y - 124 - abs(a)), 1, 1)
        rx, ry = x + 64, y - 62                              # and the Ring
        d.ellipse((rx - 11, ry - 11, rx + 11, ry + 11), 1, 0, 1); d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), 0)
        d.ellipse((x + 50, y - 60, x + 60, y - 50), 1, 0)
        for k in range(8):
            a, r = k * np.pi / 4 + t * .4, 19 + 7 * np.sin(t * 4 + k * 3)
            d.line((rx + 15 * np.cos(a), ry + 15 * np.sin(a), rx + r * np.cos(a), ry + r * np.sin(a)), 1, 2)
    return f


def hearth(t):
    """A comfortable hole: a round door, a fire, and something on the floor."""
    f = black()
    wall = np.arange(H)[:, None] >= 116
    f |= wall & pattern(.2)
    for k in range(9):                                      # beams
        fill(f, shape([(k * 64 - 6, 110), (k * 64 + 6, 110), (k * 64 + 6, FLOOR), (k * 64 - 6, FLOOR)]), .5, 0) if k in (0, 3, 5, 8) else None
    fill(f, shape((0, 108, 511, 122), "rectangle"), .6, 0)
    fill(f, shape((0, FLOOR, 511, BAR), "rectangle"), .75, 0)
    with pen(f) as d:
        for x in range(-20, W, 74):
            d.line((x, FLOOR, x - 16, BAR), 0, 2)
        x, y, r = 96, 214, 76                               # the door
        d.ellipse((x - r - 9, y - r - 9, x + r + 9, y + r + 9), 1, 0, 2); d.ellipse((x - r, y - r, x + r, y + r), 0)
    fill(f, shape((26, 144, 166, 284), "ellipse"), .55, 0)
    with pen(f) as d:
        for k in range(-2, 3):
            h = (70 ** 2 - (k * 26) ** 2) ** .5
            d.line((x + k * 26, y - h, x + k * 26, y + h), 0, 2)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), 1, 0, 2)     # with its knob exactly in the middle
        d.rectangle((0, FLOOR, 190, FLOOR + 1), 0)
        d.rectangle((336, 148, 500, FLOOR), 1, 0); d.rectangle((326, 138, 510, 152), 1, 0)      # the fireplace
        for r_ in range(158, FLOOR, 16):
            for c in range(336 + (r_ // 16 % 2) * 14, 500, 28):
                d.line((c, r_, c, r_ + 16), 0)
            d.line((336, r_, 500, r_), 0)
        d.pieslice((366, 170, 470, 290), 180, 360, 0); d.rectangle((366, 230, 470, FLOOR), 0)
        d.rectangle((352, 118, 366, 138), 1, 0); d.ellipse((400, 112, 428, 138), 1, 0, 2); d.line((414, 126, 414, 117), 0, 2); d.line((414, 126, 421, 126), 0, 2)          # a clock
        d.line((380, FLOOR - 6, 456, FLOOR - 2), 1, 7); d.line((380, FLOOR - 2, 456, FLOOR - 7), 1, 7)
    fires(f, 378, 458, FLOOR - 6, 54, t)
    hobbit(f, 256, FLOOR + 10, 1 if t % 9 < 5 else -1, t, walk=False, cloak=1.)
    rx, ry = 306, FLOOR + 6                                 # where Bilbo let it drop
    with pen(f) as d:
        d.ellipse((rx - 12, ry - 7, rx + 12, ry + 7), 1, 0, 2); d.ellipse((rx - 6, ry - 3, rx + 6, ry + 3), 0)
        for k in range(6):
            a, r = -np.pi * k / 5, 20 + 7 * np.sin(t * 5 + k * 2)
            d.line((rx + 16 * np.cos(a), ry + 12 * np.sin(a) - 3, rx + r * np.cos(a), ry + r * .8 * np.sin(a) - 3), 0, 3)
            d.line((rx + 16 * np.cos(a), ry + 12 * np.sin(a) - 3, rx + r * np.cos(a), ry + r * .8 * np.sin(a) - 3), 1, 1)
    return f


def gate(t):
    """Before the Black Gate. He's looked round once, and now he's running."""
    f = stars(9).copy(); f[110:] = False
    f[118:BAR] |= stones(4)[118:BAR]
    with pen(f) as d:
        d.rectangle((300, 134, 430, BAR), 0)
        d.polygon([(0, 118), (0, 106)] + [p for k in range(17) for p in ((k * 32, 106), (k * 32 + 16, 106), (k * 32 + 16, 118), (k * 32 + 32, 118))] + [(W, 118)], 1, 0)
    for side in (0, 1):                                     # its doors, open a little way
        x0, x1 = (300, 340) if not side else (390, 430)
        fill(f, shape((x0, 134, x1, BAR), "rectangle"), .4, 1)
        with pen(f) as d:
            for y in range(150, BAR, 30):
                d.line((x0, y, x1, y), 0, 5); [d.ellipse((x - 2, y - 2, x + 2, y + 2), 1) for x in range(x0 + 6, x1, 14)]
    rng = np.random.default_rng(8)                          # who's inside: eyes, and spears
    with pen(f) as d:
        for x, y in zip(rng.integers(346, 384, 9), rng.integers(200, 280, 9)):
            if (t * 2 + x) % 5 > .4:
                d.rectangle((x - 4, y, x - 2, y + 2), 1); d.rectangle((x + 2, y, x + 4, y + 2), 1)
        for x in range(346, 388, 9):
            y = 170 + 7 * np.sin(t * 6 + x)
            d.line((x, y, x, y + 60), 1, 2); d.polygon([(x - 4, y), (x, y - 14), (x + 4, y)], 1)
    fill(f, shape([(0, 300), (512, 296), (512, BAR), (0, BAR)]), .7, 0)
    torch(f, 278, 190, t); torch(f, 456, 190, t + 1)
    run = max(t - SPEAK - 1.2, 0)
    warrior(f, 96 + min(run * 34, 150), FLOOR + 8, t, run > 0)
    for k in range(3):                                      # and everybody after him
        x = -60 - k * 52 + max(run - .7, 0) * 38
        if x > -30:
            hobbit(f, min(x, 190 - k * 52), FLOOR + 8, 1, t * 1.3 + k, cloak=(.4, .8, .55)[k])
    return f


def warrior(f, x, foot, t, running):
    """A king, more or less, with his sword up."""
    s = 20 * np.sin(t * 9) if running else 9
    y = foot - (4 * abs(np.cos(t * 9)) if running else 0)
    P = lambda *p: [(x + a, y - b) for a, b in p]
    wave = 5 * np.sin(t * 7)
    piece(f, P((-6, 92), (-34, 60 + wave), (-46 - 12 * running, 18 - wave), (-22, 24), (-6, 40)), .3, 1)             # cloak
    with pen(f) as d:
        for k in (-1, 1):
            d.line([(x, y - 40), (x + k * s * .7 + 5, y - 20), (x + k * s, foot - 4)], 0, 17, "curve"); d.line([(x, y - 40), (x + k * s * .7 + 5, y - 20), (x + k * s, foot - 4)], 1, 11, "curve")
            d.polygon([(x + k * s - 7, foot), (x + k * s + 14, foot), (x + k * s + 6, foot - 9), (x + k * s - 7, foot - 9)], 1, 0)
    piece(f, P((-15, 34), (15, 34), (18, 84), (-14, 86)), .8)
    with pen(f) as d:
        for k in range(4):                                  # mail
            d.line(P((-12, 44 + k * 9), (15, 44 + k * 9)), 0)
        d.line(P((-15, 42), (16, 42)), 0, 4)
        ax, ay = x + 34, y - 112 + 6 * np.sin(t * 5)
        d.line([(x + 8, y - 80), (x + 30, y - 82), (ax, ay)], 0, 16, "curve"); d.line([(x + 8, y - 80), (x + 30, y - 82), (ax, ay)], 1, 10, "curve")
        tip = ax + 22, ay - 64
        d.line((ax - 4, ay + 12, *tip), 0, 11); d.line((ax - 4, ay + 12, *tip), 1, 6); d.line((ax - 10, ay - 6, ax + 14, ay + 2), 0, 9); d.line((ax - 10, ay - 6, ax + 14, ay + 2), 1, 4)
        if t % 1.4 < .25:
            d.line((tip[0] - 13, tip[1], tip[0] + 13, tip[1]), 1, 2); d.line((tip[0], tip[1] - 13, tip[0], tip[1] + 13), 1, 2)
        d.ellipse((x - 12, y - 112, x + 14, y - 84), 1, 0)
        d.polygon(P((-14, 84), (-17, 104), (-8, 116), (8, 117), (13, 108), (0, 107), (-3, 96)), 0, 1)             # hair, to his shoulders
        d.rectangle((x + 7, y - 101, x + 9, y - 98), 0); d.polygon(P((4, 92), (14, 92), (12, 84), (5, 85)), 0)


def slope(t):
    """The side of Mount Doom. One of them can't go any farther."""
    f = black()
    glow = np.clip((np.mgrid[0:H, 0:W][0] - 120) / 420, 0, 1)
    f |= bayer(glow * .3)
    fill(f, shape([(0, BAR), (0, 300), (120, 288), (260, 258), (380, 206), (450, 150), (512, 128), (512, BAR)]), .3, 1)
    rng = np.random.default_rng(6)
    with pen(f) as d:
        for x, y in zip(rng.integers(10, 500, 26), rng.integers(150, BAR, 26)):
            top = np.interp(x, (0, 120, 260, 380, 450, 512), (300, 288, 258, 206, 150, 128))
            if y > top + 14:
                d.polygon([(x - 9, y + 5), (x - 4, y - 5), (x + 7, y - 4), (x + 11, y + 5)], 1, 0)
        for k in range(12):                                 # ash, coming down
            x, y = (k * 47 + t * 11 + 12 * np.sin(t + k)) % W, (k * 71 + t * 34) % BAR
            d.rectangle((x, y, x + 2, y + 2), 1)
        lava = [(470, 142), (452, 176), (470, 214), (440, 252), (462, BAR)]
        d.line(lava, 0, 20, "curve"); d.line(lava, 1, 13, "curve")
        for k in range(8):
            q = (k / 8 + t * .12) % 1
            y = 150 + q * 160
            x = np.interp(y, [p[1] for p in lava], [p[0] for p in lava])
            d.line((x - 4, y, x + 3, y + 3), 0, 2)
    up = min(max(t - 1, 0) * 15, 176)
    x = 96 + up
    y = np.interp(x, (0, 120, 260, 380), (300, 288, 258, 206)) + 10
    hobbit(f, x, y, 1, t if up < 176 else 0, walk=up < 176, cloak=.75)
    with pen(f) as d:                                       # Frodo, over his shoulder
        sway = 2 * np.sin(t * 7)
        for ink, more in ((0, 7), (1, 0)):
            d.line([(x + 16, y - 52), (x - 10, y - 62 + sway), (x - 30, y - 42 + sway), (x - 38, y - 20 + sway)], ink, 14 + more, "curve")
        d.ellipse((x + 6, y - 60, x + 28, y - 38), 1, 0)
        for a, b in ((8, 58), (14, 62), (21, 62), (27, 57), (6, 50)):
            d.ellipse((x + a - 5, y - b - 5, x + a + 5, y - b + 5), 0, 1)
        d.ellipse((x - 46, y - 26 + sway, x - 30, y - 17 + sway), 1, 0)
    return f


def road(t):
    """The Shire, late in the day, and somebody who's exactly on time."""
    f = black()
    gy, gx = np.mgrid[0:H, 0:W]
    f |= bayer(np.clip((gy - 90) / 260, 0, 1) * .5) & (gy >= 116)
    f[np.hypot(gx - 404, gy - 176) < 34] = True
    for y0, a, b, tone in ((232, 24, 90, .3), (262, 16, 62, .55)):
        fill(f, gy > y0 - a * np.sin(gx / b + y0) - 5 * np.sin(gx / 23), tone, 0)
    f[BAR:] = False
    with pen(f) as d:                                       # somebody's front door, in the hill
        d.ellipse((58, 224, 106, 272), 1, 0, 2); d.ellipse((66, 232, 98, 264), 0, 1); d.ellipse((80, 246, 84, 250), 1)
        d.ellipse((124, 238, 142, 256), 1, 0, 2); d.line((133, 238, 133, 256), 0); d.line((124, 247, 142, 247), 0)
        d.rectangle((90, 194, 100, 214), 1, 0)
        for k in range(4):
            q = (t * .22 + k / 4) % 1
            x, y, r = 95 + 22 * q + 5 * np.sin(q * 8), 190 - 56 * q, 3 + 8 * q
            d.ellipse((x - r, y - r, x + r, y + r), None, 1, 2)
    fill(f, gy > 286 + 4 * np.sin(gx / 40), .85, 0)
    f[BAR:] = False
    x = W + 60 - min(t * 38, 268)
    bob = 2 * abs(np.sin(t * 6)) * (t * 38 < 268)
    with pen(f) as d:                                       # a cart, with fireworks in it
        d.rectangle((x - 14, 246 - bob, x + 92, 272 - bob), 1, 0); d.line((x - 14, 259 - bob, x + 92, 259 - bob), 0, 2)
        for k, (a, up) in enumerate(((40, 26), (52, 34), (64, 24), (78, 30))):
            d.rectangle((x + a - 4, 246 - up - bob, x + a + 4, 246 - bob), k % 2, 1 - k % 2); d.polygon([(x + a - 7, 246 - up - bob), (x + a, 234 - up - bob), (x + a + 7, 246 - up - bob)], 1, 0)
    wizard(f, x + 4, 262 - bob, -1, t, staff=False)
    with pen(f) as d:
        for cx in (x + 6, x + 74):
            d.ellipse((cx - 21, 262, cx + 21, 304), 1, 0, 3); d.ellipse((cx - 14, 269, cx + 14, 297), 0)
            for k in range(3):
                a = k * np.pi / 3 - x / 21
                d.line((cx - 17 * np.cos(a), 283 - 17 * np.sin(a), cx + 17 * np.cos(a), 283 + 17 * np.sin(a)), 1, 3)
            d.ellipse((cx - 5, 278, cx + 5, 288), 1, 0)
        px, going = x - 64, t * 38 < 268                     # and what pulls it
        for k, a in enumerate((-26, -18, 16, 24)):
            s = 9 * np.sin(t * 6 + k * 1.7) * going
            d.line((px + a, 270 - bob, px + a + s, 302), 0, 11); d.line((px + a, 270 - bob, px + a + s, 302), 1, 6)
        d.ellipse((px - 36, 240 - bob, px + 36, 278 - bob), 1, 0, 2)
        d.polygon([(px - 24, 262 - bob), (px - 46, 224 - bob), (px - 62, 232 - bob), (px - 74, 226 - bob), (px - 72, 214 - bob), (px - 50, 202 - bob), (px - 44, 194 - bob), (px - 40, 204 - bob), (px - 16, 244 - bob)], 1, 0)
        d.line([(px - 40, 206 - bob), (px - 26, 224 - bob), (px - 14, 243 - bob)], 0, 6); d.rectangle((px - 57, 211 - bob, px - 54, 214 - bob), 0)
        d.line([(px + 34, 250 - bob), (px + 46, 262 - bob), (px + 42, 284 - bob)], 0, 7, "curve")
        d.line((px + 20, 262 - bob, x - 12, 262 - bob), 0, 4); d.line((x - 14, 214 - bob, px - 50, 218 - bob), 0, 1)
    hobbit(f, 150, FLOOR + 8, 1, t, walk=False, cloak=.9)
    return f


def door(t):
    """The west door of Moria. It only shows by moonlight."""
    f = stones(21) & (np.arange(H)[:, None] > 112)
    fill(f, shape([(150, BAR), (150, 200), (176, 156), (256, 128), (336, 156), (362, 200), (362, BAR)]), 0., 0)
    show = np.clip((t - .8) / 2.6, 0, 1)
    g = black()
    with pen(g) as d:
        for r in (0, 9):                                    # the arch, with its two pillars
            d.arc((162 + r, 136 + r, 350 - r, 324 - r), 180, 360, 1, 3)
        for x in (162, 171, 341, 350):
            d.line((x, 230, x, BAR), 1, 3)
        for side in (-1, 1):                                # two trees
            x = 256 + side * 56
            d.line((x, BAR, x, 226), 1, 4)
            for k in range(5):
                y, long = 292 - k * 16, 25 - k * 3
                for s in (-1, 1):
                    d.arc((x - long if s < 0 else x, y - 18, x if s < 0 else x + long, y + 6), 180 if s < 0 else 270, 270 if s < 0 else 360, 1, 2)
                    d.ellipse((x + s * long - 4, y - 8, x + s * long + 4, y), 1)
        for k in range(7):                                  # seven stars, a crown, a hammer and an anvil
            a = np.pi * (1.12 + k * .127)
            x, y = 256 + 72 * np.cos(a), 232 + 72 * np.sin(a)
            for b in range(4):
                d.line((x - 6 * np.cos(b * np.pi / 4), y - 6 * np.sin(b * np.pi / 4), x + 6 * np.cos(b * np.pi / 4), y + 6 * np.sin(b * np.pi / 4)), 1)
        d.polygon([(240, 222), (238, 206), (247, 214), (256, 202), (265, 214), (274, 206), (272, 222)], None, 1, 2)
        d.polygon([(236, 252), (278, 252), (266, 260), (264, 272), (274, 280), (238, 280), (248, 272), (246, 260)], None, 1, 2)
        d.line((256, 248, 256, 230), 1, 3); d.rectangle((246, 228, 266, 236), None, 1, 2)
        if t > 9.5:                                         # he's remembered the word
            d.line((256, 146, 256, BAR), 1, 2 + int(min((t - 9.5) * 9, 18)))
    gy, gx = np.mgrid[0:H, 0:W]
    f |= g & (gy > BAR - (BAR - 130) * show)
    fill(f, shape([(0, 304), (512, 304), (512, BAR), (0, BAR)]), .65, 0)
    with pen(f) as d:                                       # the moon that does it, and something in the pool
        d.ellipse((446, 122, 482, 158), 1, 0)
    wizard(f, 92, FLOOR + 10, 1, t, up=.4)
    hobbit(f, 416, FLOOR + 10, -1, t, walk=False); hobbit(f, 462, FLOOR + 10, -1, t, walk=False, cloak=.8, pack=True)
    return f


BOOKS = "The Fellowship of the Ring", "The Two Towers", "The Return of the King"
# (the room, the words, who says them, where they're from, and what else there is to know)
SAID = [
    (bridge, "Fly, you fools!", "Gandalf", "The Bridge of Khazad-d\u00fbm", BOOKS[0], "He\u2019s hanging from the edge of it by then. The others run, up the great stair and out into the sun, and think that\u2019s the last of him."),
    (bridge, "You cannot pass.", "Gandalf", "The Bridge of Khazad-d\u00fbm", BOOKS[0], "He says it to a balrog, and then he breaks the bridge under both of them. In the movie it\u2019s \u201cYou shall not pass!\u201d"),
    (mordor, "One does not simply walk into Mordor.", "Boromir", "The Council of Elrond", "The movie, 2001", "It isn\u2019t in the book. And two of them do walk in, by the back way, with a guide who can\u2019t be trusted."),
    (mordor, "I will take the Ring, though I do not know the way.", "Frodo", "The Council of Elrond", BOOKS[0], "Everybody else has been arguing. It\u2019s about 1,800 miles on foot, counting from his own front door."),
    (cave, "My precious.", "Gollum", "Riddles in the Dark", "The Hobbit, 1937", "He was called Sm\u00e9agol once. He had the Ring for almost five hundred years, under a mountain, and lived on fish."),
    (hearth, "After all, why not? Why shouldn\u2019t I keep it?", "Bilbo", "A Long-expected Party", BOOKS[0], "It was his 111th birthday, and he\u2019d just disappeared in the middle of his speech. He left it behind in the end. Hardly anybody ever did."),
    (hearth, "What about second breakfast?", "Pippin", "On the road from Bree", "The movie, 2001", "Then there\u2019s elevenses, luncheon, afternoon tea, dinner and supper. In the book it\u2019s six meals a day, when they can get them."),
    (gate, "For Frodo.", "Aragorn", "At the Black Gate", "The movie, 2003", "There are ten times as many on the other side. It\u2019s only meant to keep the Eye looking the wrong way."),
    (slope, "I can\u2019t carry it for you, but I can carry you!", "Sam", "Mount Doom", BOOKS[2], "He\u2019s surprised at how light Frodo is. He\u2019s a gardener, and he brought his cooking pots most of the way there."),
    (road, "A wizard is never late. He arrives precisely when he means to.", "Gandalf", "The road to Hobbiton", "The movie, 2001", "In the book he is late, once, by weeks. He\u2019s been locked up on top of a tower, and it nearly ruins everything."),
    (road, "Not all those who wander are lost.", "A poem about Aragorn", "Strider", BOOKS[0], "Bilbo made it up. It\u2019s in a letter that Gandalf left at an inn, and that the innkeeper forgot to send."),
    (door, "Speak, friend, and enter.", "Written on the doors of Durin", "A Journey in the Dark", BOOKS[0], "It isn\u2019t a riddle at all. The word that opens them is \u201cfriend,\u201d in Elvish: mellon. It takes a wizard all evening to see it."),
]


class Quest(Slides):
    name, fps = "quest", FPS
    uses = needs = ()
    box, enter, title = None, "iris", "There and Back"
    loading = "Second breakfast first\u2026", art.bigger(icons.RING)
    deck = []                                               # what's left to come round

    def __init__(self, sample=False, when=None):
        self.score = random.randrange(100, 900) * 10
        self._deal()

    def _deal(self):
        """Three rooms that aren't the same, and then the rest of what's been said."""
        if len(Quest.deck) < ROOMS:
            some = random.sample(range(len(SAID)), len(SAID))
            again = {k: sum(SAID[j][0] is SAID[k][0] for j in some[:n]) for n, k in enumerate(some)}
            Quest.deck = sorted(some, key=again.get)        # each room once, before any comes again
        now, Quest.deck = Quest.deck[:ROOMS], Quest.deck[ROOMS:]
        self.order = now + [k for k in range(len(SAID)) if k not in now]
        self.lay_out([lambda t, k=k: self._room(k, t) for k in now], EACH)
        self.fresh = True

    def begin(self):
        if not self.fresh:
            self._deal()
        self.fresh = False

    def _room(self, k, t):
        room, said, *_ = SAID[k]
        f = room(t)
        if t > SPEAK:
            self._speak(f, said, int((t - SPEAK) / LETTER))
        return self._strip(f, k, t)

    @staticmethod
    def _speak(f, said, many):
        """The words, a letter at a time, over the dark."""
        for size in (42, 28):
            g = font(size, "Venice")
            rows = wrapped(said, g, W - 24)
            if len(rows) * g.line <= 118:
                break
        wide = W - 24
        while len(rows) > 1 and wide > 200 and len(wrapped(said, g, wide - 12)) == len(rows):          # no word by itself on the last line
            wide -= 12
        rows = wrapped(said, g, wide)
        ink = black()
        with pen(ink) as d:
            y = max(3, 50 - len(rows) * g.line // 2)
            for r in rows:
                words(d, (W - g.getlength(r)) // 2, y, r[:max(many, 0)], g)
                many -= len(r) + 1
                y += g.line
        halo(f, ink, 2)

    def _strip(self, f, k, t):
        """The score, along the bottom, as they all had."""
        f[BAR - 2:] = True
        with pen(f) as d:
            d.rectangle((0, BAR - 2, W, BAR - 1), 0)
            for x, what in ((14, f"Score  {self.score + int(t * 3) * 10:06,}"), (150, "Lives  9"), (238, "Rocks  42")):
                words(d, x, BAR + 4, what, font(12), 0)
            words(d, W - 14, BAR + 4, SAID[k][3], font(12), 0, 1)
        return f

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(SAID)

    def pick(self, n, opened, t, age):
        k = self.order[n % len(SAID)]
        return self.more(n, age) if opened else self._room(k, age % 40 if SAID[k][0] in (cave, hearth) else min(age, EACH - .1) if SAID[k][0] in (bridge, door) else age % EACH)

    def more(self, n, age):
        """Who said it, on a page of the book."""
        _, said, who, where, book, note = SAID[self.order[n % len(SAID)]]
        f = stones(3).copy()
        with pen(f) as d:
            d.rectangle((22, 14, 496, 332), 0); d.rectangle((14, 8, 490, 326), 1, 0, 2); d.rectangle((20, 14, 484, 320), None, 0)
            g = font(42, "Venice")
            large(d, 252, 20, who, 440, (42, 28), 0, .5, "Venice")
            y = 20 + g.line
            words(d, 252, y, where, font(24, "New York"), 0, .5); words(d, 252, y + 30, book, font(18, "New York"), 0, .5)
            d.line((60, y + 60, 444, y + 60), 0, 2); d.polygon([(252, y + 54), (260, y + 60), (252, y + 66), (244, y + 60)], 0)
            y += 72
            g = font(24, "New York")
            for r in wrapped(note, g, 436)[:(318 - y) // g.line]:
                words(d, 34, y, r, g, 0)
                y += g.line
        return f
