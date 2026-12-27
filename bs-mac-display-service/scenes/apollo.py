"""One more thing that can happen to the moon (lunacy.py): down to Tranquility Base, July 20, 1969, where somebody's having his picture taken.

The way down is real: the Lunar Reconnaissance Orbiter's maps, seven of them, each four times as fine as the last (NASA, by way of Moon Trek).
In the last one there's the bottom half of the lander, and the path Neil Armstrong walked to the crater. So is the photograph, AS11-40-5874."""
import functools
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

import art
from engraved import turned
from paint import black, halo, large, pen, shape, words
from scenes.lunacy import Brush, CX, CY, R, burst, egg, go, says, star
from screen import DATA, H, W, atkinson, bayer, font

LAT, LON = .674, 23.473                                     # Tranquility Base
WIDEST, MILES = 64., 18.85                                  # degrees across the first map, and miles in one
SITE = [(512, 350)] * 5 + [(516, 343), (536, 399)]          # where it is in each map
GOING, DOWN, SEEN, FLASH, OUT, HELD, LEAN, LONG = 2., 11.2, 12.2, 16.6, 17.5, 20.4, 24.6, 31.5        # when each part begins
PAPER = 268, 322                                            # the photograph with its frame


@functools.lru_cache(8)
def _map(n):
    return Image.open(os.path.join(DATA, "apollo", f"{n}.jpg")).convert("L")


@functools.lru_cache(2)
def _photo():
    im = Image.open(os.path.join(DATA, "apollo", "photo.jpg")).convert("L").resize((236, 236), Image.LANCZOS)
    return np.asarray(ImageEnhance.Contrast(ImageOps.autocontrast(im, 1)).enhance(1.15)) / 255.


def _over(wide):
    """The ground from above, that many degrees across: the finest map that's wide enough, and the one before it showing through at first."""
    n = min(max(int(np.log(WIDEST / wide) / np.log(4)), 0), 6)
    layers = []
    for m in ((n - 1, n) if n else (n,)):
        k, (x, y) = wide / (WIDEST / 4 ** m), SITE[m]
        w, h = 1024 * k, 1024 * k * H / W
        im = _map(m).transform((W, H), Image.EXTENT, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), Image.BILINEAR)
        layers.append(np.asarray(im, np.float32) / 255)
    if len(layers) == 1:
        return layers[0]
    fade = min(np.log(WIDEST / 4 ** n / wide) / np.log(4) * 4, 1)
    return layers[0] * (1 - fade) + layers[1] * fade


def _height(miles):
    if miles >= 1:
        return f"{miles:,.0f} mile" + "s" * (round(miles) != 1)
    feet = miles * 5280
    return f"{round(feet, -2 if feet > 1000 else -1):,.0f} feet"


# -- on the ground -----------------------------------------------------------------------------


@functools.lru_cache(1)
def _ground():
    f = black()
    rng = np.random.default_rng(1969)
    for _ in range(70):
        f[rng.integers(0, 190), rng.integers(0, W)] = True
    y, x = np.mgrid[:H, :W]
    edge = 214 + 3 * np.sin(np.arange(W) / 60) + 2 * np.sin(np.arange(W) / 17)
    land = y > edge
    f[land] = bayer(np.clip(.62 - (y - 214) / 420 + .05 * np.sin(x / 40 + y / 11), 0, 1))[land]
    f[(y > edge) & (y < edge + 2)] = True
    with pen(f) as d:
        d.ellipse((398, 26, 446, 74), 1)                    # home
        for land in ([(404, 40), (414, 32), (426, 34), (420, 44), (412, 48)], [(414, 52), (424, 52), (428, 58), (420, 70), (414, 62)], [(436, 36), (444, 46), (443, 56), (434, 52), (432, 42)]):
            d.polygon(land, 0)
        for x0, y0, a in ((150, 300, 22), (232, 322, 16), (60, 322, 26), (470, 252, 12), (330, 246, 9)):       # craters
            d.ellipse((x0 - a, y0 - a * .3, x0 + a, y0 + a * .3), 0); d.arc((x0 - a, y0 - a * .3, x0 + a, y0 + a * .3), 10, 170, 1, 2)
        for k in range(9):                                  # where they've been
            px, py = 176 + k * 17, 288 + (k % 2) * 7 - k * 3
            d.ellipse((px - 4, py - 2, px + 4, py + 2), 0)
        b = Brush(d, 74, 250, 0, 1.)                        # the Eagle
        for u, w in ((-52, -30), (52, 30), (20, 12)):
            b.line([(w, 42), (u, 4)], 4); b.line([(w * .5, 24), (u, 6)], 2); b.oval(u, 3, 11, 4)
        b.box(-38, 36, 38, 66); b.box(-34, 40, 34, 62, 0, 0)
        for u in range(-30, 34, 8):
            b.line([(u, 40), (u + 5, 62)], 1, 1, 0)
        b.blob([(-30, 68), (30, 68), (40, 92), (28, 124), (-28, 124), (-40, 92)])
        b.blob([(-22, 104), (-6, 104), (-10, 92)], 0, 0); b.blob([(22, 104), (6, 104), (10, 92)], 0, 0); b.box(-8, 70, 8, 86, 0, 0)
        b.line([(20, 124), (26, 140)], 2); b.oval(28, 143, 9, 4); b.line([(-16, 124), (-16, 136)], 2)
        for v in range(8, 62, 9):                           # the ladder
            b.line([(24 + (62 - v) * .28, v), (34 + (62 - v) * .28, v)], 2, 1, 1)
    return f


def _suit(b, reach, other, back=False, sway=0., step=0.):
    """An astronaut, facing right, 70 high. reach, other: the hands. back: from behind, so it's mostly what he breathes."""
    b.line([(-5, 24), (-8 - 3 * step, 4)], 11); b.line([(5, 24), (8 + 3 * step, 4)], 11)
    b.box(-14 - 3 * step, 0, -1 - 3 * step, 6); b.box(2 + 3 * step, 0, 16 + 3 * step, 6)
    if not back:
        b.box(-24, 24, -9, 56)
        b.line([(-22, 40), (-10, 40)], 1, 0, 0)
    b.line([(-8, 47), ((other[0] - 8) / 2 - 3, (other[1] + 47) / 2 - 3), other], 8)
    b.blob([(-12, 20), (12, 20), (13, 48), (8, 53), (-8, 53), (-13, 48)])
    b.line([(-10, 26), (10, 26)], 1, 0, 0)
    if not back:
        b.box(1, 33, 11, 42); b.line([(3, 37), (9, 37)], 1, 0, 0)
    b.oval(sway, 62, 13, 13)
    if back:
        b.box(-16, 22, 16, 56); b.line([(-16, 46), (16, 46)], 1, 0, 0); b.box(-5, 30, 5, 38, 0, 0); b.line([(-14, 56), (-18, 78)], 1)
    else:
        b.oval(sway + 5, 62, 8, 9, 0, 0); b.line([(sway + 2, 67), (sway + 7, 68)], 2, 1, 0)
    b.line([(8, 47), ((reach[0] + 8) / 2 + 3, (reach[1] + 47) / 2 - 3), reach], 8)


def _flag(d, x, y, t):
    d.line((x, y, x, y - 118), 0, 6); d.line((x, y, x, y - 118), 1, 3)
    wave = lambda u: 3 * np.sin(u / 11) + 1.5 * np.sin(u / 5)                  # there's no wind. It was folded
    top = [(x - u, y - 116 + wave(u) * u / 70) for u in range(0, 71, 5)]
    low = [(x - u, y - 72 + wave(u + 9) * u / 60) for u in range(70, -1, -5)]
    d.polygon(top + low, 1, 0)
    for k in range(1, 7):
        d.line([(a, b + (low[len(low) - 1 - n][1] - b) * k / 7) for n, (a, b) in enumerate(top)], 0, 2)
    d.polygon([*top[:7], *[(a, b + 24) for a, b in top[6::-1]]], 0)
    for a in range(3):
        for b in range(2):
            star(Brush(d, x - 6 - a * 10, y - 98 + b * 11), 0, 0, 3.4, 1, 0)


def _taking(f, t):
    """t: seconds since we landed."""
    f[:] = _ground()
    flash = FLASH - SEEN
    with pen(f) as d:
        _flag(d, 226, 262, t)
        salute = go(t, .8, 1.3)
        _suit(Brush(d, 300, 268, 0, 1.55, -1), (14 + 2 * salute, 26 + 38 * salute), (-13, 24), sway=0)
        lift, x = go(t, .3, 1.), 440
        b = Brush(d, x, 346 + 3 * np.sin(t * 2), 0, 2.5, -1)
        _suit(b, (22, 36 + 20 * lift), (12, 34 + 20 * lift), step=.4)
        b.box(16, 36 + 20 * lift, 34, 52 + 20 * lift); b.box(18, 39 + 20 * lift, 30, 45 + 20 * lift, 0, 0)
        b.oval(35, 46 + 20 * lift, 5, 5); b.oval(35, 46 + 20 * lift, 2, 2, 0, 0); b.box(24, 52 + 20 * lift, 32, 58 + 20 * lift)
        if 1.4 < t < flash - .2:
            says(d, 330, 44, "Say cheese!", (408, 160), 36)
        if 0 < t - flash < .5:
            burst(d, 356, 206, 14, 60 - 40 * (t - flash), 13, 4)
    if 0 < t - flash < .16:
        f[:] = ~f


# -- the photograph -------------------------------------------------------------------------------


@functools.lru_cache(32)
def _print(k):
    """The photograph in its frame, (ink, mask), when that much of it has come up, 0 to 24."""
    w, h = PAPER
    ink = np.ones((h, w), bool)
    a, q = _photo(), k / 24
    ink[16:252, 16:252] = atkinson(a) if k >= 24 else bayer(np.clip(.45 * (1 - q) + (.45 + (a - .45) * q ** .7) * q, 0, 1))
    with pen(ink) as d:
        d.rectangle((0, 0, w - 1, h - 1), None, 0, 2); d.rectangle((14, 14, 253, 253), None, 0, 1)
        if k >= 24:                                         # somebody has written on it already
            words(d, 100, 262, "July 20, 1969", font(24, "New York"), 0, .5)
    return ink, np.ones((h, w), bool)


def _glove(d, x, y):
    """Neil's, from the right, with a thumb on the paper."""
    b = Brush(d, x, y, 0, 1.)
    b.line([(150, -120), (104, -66)], 74); b.line([(112, -34), (74, -84)], 6, 0, 0); b.line([(124, -24), (84, -76)], 3, 0, 0)      # the cuff
    b.soft([(96, -10), (74, 10), (46, 22), (24, 20), (14, 4), (24, -14), (40, -52), (76, -84), (112, -56)])
    b.line([(66, -26), (32, -4), (4, 12)], 30)              # the thumb
    b.line([(12, 22), (2, 14), (-2, 4)], 2, 0, 0)
    for u, v in ((44, 0), (54, -8), (34, 8)):
        b.line([(u - 6, v - 9), (u + 3, v + 9)], 2, 0, 0)


def _camera(f, t):
    """Out it comes. They'd really brought a Hasselblad."""
    q = min(t / 2.1, 1)
    ink, mask = _print(0)
    y = round(150 + (H - 150 + 20 - 322) * 0 - 322 + 330 * q)
    art.stamp(f, (ink, mask), 256 - PAPER[0] // 2, y)
    with pen(f) as d:
        d.rectangle((70, 0, 442, 150), 1, 0, 3); d.rectangle((70, 118, 442, 150), 0); d.rectangle((108, 130, 404, 138), 1); d.rectangle((112, 133, 400, 136), 0)
        d.ellipse((196, -34, 316, 86), 0); d.ellipse((206, -24, 306, 76), 1); d.ellipse((216, -14, 296, 66), 0); d.arc((226, -4, 286, 56), 190, 250, 1, 4)
        d.rectangle((90, 14, 150, 50), 0); d.rectangle((96, 20, 144, 44), 1)
        for k in range(5):
            d.line((352 + k * 14, 14, 352 + k * 14, 50), 0, 6)
        words(d, 256, 90, "Instant Moon", font(24, "New York", "bold"), 0, .5)
    if q < 1 and int(t * 14) % 2:
        f[:] = np.roll(f, 2, 1)


def _helmet(b, name, look, t):
    """A head and shoulders, 150 or so across, facing right."""
    b.soft([(-96, -160), (-88, -84), (-52, -58), (46, -58), (84, -84), (96, -160)], 1, 3)
    b.box(-48, -74, 44, -52, 1, 3); b.line([(-46, -63), (42, -63)], 2, 0, 0)
    b.oval(0, 6, 70, 70, 1, 3)
    b.oval(20, 6, 52, 50, 0, 0)
    b.arc(20, 6, 42, 40, 110, 165, 6)                       # the sun in it
    for u in (-6, 0, 6):                                    # and what he's looking at
        b.line([(46 + u * 1.6, -14 + look), (46 + u * 1.6, 12 + look)], 3, 1, 0)
    b.box(-6, -112, 54, -90, 0, 0)
    d, (x, y) = b.d, b.at(24, -101)
    words(d, x, y - 9, name, font(18, "New York", "bold"), 1, .5)


def _looking(f, t):
    """t: seconds since it's in his hand."""
    k = min(int(t / 3.4 * 24), 24)
    lean = LEAN - HELD
    wag = 4 * np.sin(t * 9) * (t < 2.4)
    pic, w, h = turned(_print(k), -2 - wag, 1.)
    x, y = 256 + wag * 2, 168 + 2 * np.sin(t * 1.3) + 260 * (1 - go(t, 0, .5))
    art.stamp(f, pic, round(x - w), round(y - h))
    with pen(f) as d:
        _glove(d, x + 88, y + 134)
        a, c = go(t, lean, lean + .8), go(t, lean + .5, lean + 1.3)
        if a > 0:
            _helmet(Brush(d, -100 + 150 * a, 212 + 4 * np.sin(t * 2), 14 * a, 1.), "NEIL", 3 * np.sin(t), t)
        if c > 0:
            _helmet(Brush(d, 612 - 146 * c, 196 + 4 * np.sin(t * 2 + 1), -14 * c, 1., -1), "BUZZ", 3 * np.sin(t + 1), t)
        if t > lean + 2:
            says(d, 256, 28, "My eyes were closed.", (420, 128), 36)


@egg(LONG)
def apollo(s, f, t):
    """All the way down."""
    if t <= 0 or t >= LONG:
        f[:] = s.bare
        return
    if t < GOING:                                           # toward it, until the first map's as wide as the screen
        q = go(t, 0, GOING)
        r = R * (W / WIDEST * 180 / np.pi / R) ** q
        x, y = R * np.cos(np.radians(LAT)) * np.sin(np.radians(LON)), -R * np.sin(np.radians(LAT))
        at = CX + x * (1 - q), CY + y * (1 - q)
        s.orb(f, at[0] - x * r / R, at[1] - y * r / R, r, lit=min(q * 2, 1))
    elif t < SEEN:
        q = min((t - GOING) / (DOWN - GOING), 1)
        q = q * .85 + .15 * q * q * (3 - 2 * q)
        wide = WIDEST * (.0032 / WIDEST) ** q
        a = _over(wide)
        near = go(t, GOING, GOING + 1)                      # plain gray down there, so it's made plainer
        a = np.clip(a + near * ((a - a.mean()) * np.clip(.17 / a.std(), 1, 3) + .44 - a), 0, 1)
        f[:] = bayer(a)
        g = black()
        with pen(g) as d:
            where = "Tranquility Base" if wide < .06 else "Sea of Tranquility" if wide < 12 else ""
            large(d, 256, 8, where, 500, (36,), 1, .5, style="bold")
            words(d, 256, H - 50, _height(wide * MILES), font(36, "New York", "bold"), 1, .5)
        halo(f, g, 4)
        if t > DOWN:                                        # and there they are
            down = black()
            _taking(down, 0)
            f[:] = np.where(np.random.default_rng(11).random((H // 2, W // 2)).repeat(2, 0).repeat(2, 1) < (t - DOWN) / (SEEN - DOWN), down, f)
    elif t < OUT:
        _taking(f, t - SEEN)
    elif t < HELD:
        f[:] = False
        _camera(f, t - OUT)
    else:
        f[:] = False
        _looking(f, t - HELD)
        left = LONG - t
        if left < .8:
            f[:] = np.where(np.random.default_rng(12).random((H // 2, W // 2)).repeat(2, 0).repeat(2, 1) > left / .8, s.bare, f)
