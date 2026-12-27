"""More of what can happen to the moon (lunacy.py): games, planets, some of the type foundries' engravings, and Andy's own ideas."""
import functools
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
import bigfoot
import creatures
import engraved
from engraved import turned
from paint import black, pattern, pen, shape, words
from scenes.lunacy import CX, CY, R, STEP, TAU, _X, _Y, Brush, EGGS, burst, egg, fade, fat, fellow, fingers, go, on, round_, says, star, there
from scenes.visitors import saucer
from screen import DATA, H, W, atkinson, font


# -- pictures ---------------------------------------------------------------------------


@functools.lru_cache(40)
def cut(name, wide, tall, night=False, box=None, wipe=()):
    """An engraving to put in front of things: (ink, mask), as large as fits. It has a white edge, so it shows on black.
    night: white where it was black, for one that's all ink. box: only that part of it. wipe: circles (x, y, r) to leave out."""
    im = Image.open(os.path.join(DATA, "cuts", f"cut_{name}.png")).convert("L")
    d = ImageDraw.Draw(im)
    for x, y, r in wipe:
        d.ellipse((x - r, y - r, x + r, y + r), 255)
    im = im.crop(box) if box else im
    k = min(wide / im.width, tall / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    ink = np.pad(atkinson(np.asarray(im) / 255.), 4, constant_values=True)
    if night:
        return ~ink, fat(~ink, 2)
    mask = engraved.solid(ink)
    big = fat(mask, 2)
    return ink & mask | big & ~mask, big


def flipped(pic):
    return tuple(a[:, ::-1] for a in pic)


def put(f, pic, x, y, turn=0., size=1., foot=False):
    """A picture with its middle there, or with its feet there. turn: degrees clockwise."""
    p, w, h = turned(pic, -turn, size)
    art.stamp(f, p, round(x - w), round(y - (2 * h if foot else h)))


@functools.lru_cache(8)
def _planet(name):
    """Its picture as large as the moon's, 0 to 255, out to its edge."""
    im = Image.open(os.path.join(DATA, "planets", name + ".png")).convert("L")
    m, half = im.width / 2, im.width * (.19 if name == "saturn" else .478)                     # without its rings
    return np.asarray(im.crop((round(m - half), round(m - half), round(m + half), round(m + half))).resize((2 * R, 2 * R), Image.BICUBIC))


_balls = {}


def ball(s, f, x, y, r, turn=0., name="moon"):
    """A small moon, or another planet. The same few pictures are used again, so there can be many."""
    r, turn = max(round(r), 2), round(turn / 12) % 30 * 12
    key = r, turn, name
    if key not in _balls:
        if len(_balls) > 500:
            _balls.clear()
        im = Image.fromarray(np.asarray(s.full if name == "moon" else _planet(name), np.uint8)).rotate(-turn, Image.BILINEAR).resize((2 * r, 2 * r), Image.BOX)
        yy, xx = np.mgrid[0:2 * r + 6, 0:2 * r + 6] + .5 - r - 3
        far = np.hypot(xx, yy)
        a = np.asarray(im) / 255.
        lo, hi = np.percentile(a, (4, 96))
        a = np.clip((a - lo) / max(hi - lo, .01), 0, 1) * .85 + .15
        ink = np.pad(atkinson(a), 3) & (far < r) | (abs(far - r + .6) < .8)
        _balls[key] = ink, far < r + 2.5
    art.stamp(f, _balls[key], round(x) - r - 3, round(y) - r - 3)


@functools.lru_cache(8)
def saturn(size):
    """With its rings, size dots across: (ink, mask)."""
    im = Image.open(os.path.join(DATA, "planets", "saturn.png")).convert("L")
    im = im.crop((0, im.height * 3 // 10, im.width, im.height * 7 // 10)).resize((size, round(size * .4)), Image.LANCZOS)
    a = np.pad(np.asarray(im) / 255., 3)
    mask = fat(a > .12, 1)
    return atkinson(np.clip(a * 1.25, 0, 1)) & mask, fat(mask, 2)


def small(s, f, t, name, start, end=None):
    """The moon goes to where it's needed, as (x, y, how large), and comes back at the end. Is it time for what happens in between? Then the egg draws the moon."""
    long = EGGS[name][0]
    if t < STEP or t > long - STEP:
        k = go(t, 0, STEP) if t < STEP else 1 - go(t, long - STEP, long)
        x, y, r = start if t < STEP else end or start
        if k <= 0:
            f[:] = s.bare
        else:
            s.orb(f, CX + (x - CX) * k, CY + (y - CY) * k, R + (r - R) * k, lit=k)
        return False
    return True


def paddle(b, u, v, tilt):
    x, y = np.sin(tilt), np.cos(tilt)
    b.line([(u - 5 * x, v - 5 * y), (u + 14 * x, v + 14 * y)], 5)
    b.oval(u + 26 * x, v + 26 * y, 14, 15)
    b.line([(u + 15 * x - 9 * y, v + 15 * y + 9 * x), (u + 15 * x + 9 * y, v + 15 * y - 9 * x)], 2, 0, 0)


# -- Andy's -----------------------------------------------------------------------------


@egg(14)
def abducted(s, f, t):
    """They come for the dogcow, and they bring him back."""
    at = s.back(f, t, "abducted", CX, 285, 110)
    if not .9 < t < 13.1:
        return
    top, high = at[1] - at[2], 52
    zap, aboard, back, drop = 3.6, 6, 8.6, 10
    pic = art.cairo("z", 3)
    tall = pic[0].shape[0]
    x = CX
    if t < 3:
        x = -60 + 316 * min((t - .9) / 1.6, 1)
        put(f, flipped(pic), x, top + max((abs(x - CX) / at[2]) ** 2 * 60, 0) - 10 * abs(np.sin(t * 9)) * (x < CX), foot=True)
    elif t < aboard:
        up = go(t, zap, aboard)
        put(f, pic if int(t * 6) % 2 or t < zap else flipped(pic), CX + 8 * np.sin(t * 9) * (up > 0), top - (top - high - 20) * up, 0, 1 - .7 * up, True)
    elif drop < t:
        fall = min((t - drop) / .55, 1)
        put(f, pic, CX, high + 40 + (top - high - 40) * fall * fall - 14 * abs(np.sin((t - drop - .55) * 7)) * np.exp(-3 * max(t - drop - .55, 0)) * (fall >= 1), foot=True)
    if zap - .2 < t < aboard:
        g = black()
        w = 34 + 26 * (int(t * 10) % 2)
        beam = shape([(CX - 18, high + 16), (CX + 18, high + 16), (CX + w + 34, top + 6), (CX - w - 34, top + 6)])
        g[beam] = pattern(.35)[beam]
        f |= g
    if 1.6 < t < 6.6 or t > back:
        if t < 6.6:
            q = go(t, 1.6, 3.2)
            away = max(t - 6, 0)
            sx, sy = W + 90 - (W + 90 - CX) * q + 900 * away ** 2, high - 260 * away ** 2 + 4 * np.sin(t * 3)
        else:                                               # not as steady as it was
            q, away = go(t, back, back + 1), max(t - 12, 0)
            sx, sy = -90 + (CX + 90) * q + 700 * away ** 2 + 9 * np.sin(t * 13), high + 9 * np.sin(t * 17) - 220 * away ** 2
        saucer(f, sx, sy, t)
        if t > back:
            with pen(f) as d:
                for n in range(4):                          # and it smokes
                    u = (t * .9 + n / 4) % 1
                    Brush(d, sx + 34 + 12 * np.sin(u * 7 + n), sy - 8 - 60 * u).oval(0, 0, 4 + 10 * u, None, 1, 2)
    with pen(f) as d:
        if 4 < t < 5.8:
            says(d, 420, 170, "Moof!", (CX + 34, top - 30 - (top - high - 20) * go(t, zap, aboard)), 36)
        if drop + .4 < t < 12.1:
            says(d, 420, 190, "He ate the\ncontrols.", (CX + 54, high + 12), 36)


@egg(13)
def pingpong(s, f, t):
    if not small(s, f, t, "pingpong", (112, 176, 24), (CX, 60, 24)):
        return
    hits = [1.2, 2.3, 3.3, 4.2, 5, 5.7, 6.3, 6.85, 7.35, 7.8]                          # faster and faster
    ends, table = (112, 400), 254
    with pen(f) as d:
        d.polygon([(96, table), (416, table), (452, table + 26), (60, table + 26)], 1); d.line((60, table + 29, 452, table + 29), 1, 3)
        d.line((CX, table, CX, table + 26), 0, 2); d.line((60, table + 22, 452, table + 22), 0, 2)
        for x in (92, 420):
            d.line((x, table + 28, x, H), 1, 5)
        d.rectangle((CX - 3, table - 30, CX + 3, table + 4), 1)
    miss = t > hits[-1]
    if t < hits[0]:
        x, y, k = ends[0], 176, 0
    elif not miss:
        k = max(n for n, h in enumerate(hits) if h <= t)
        u = (t - hits[k]) / (hits[k + 1] - hits[k])
        a, b = ends[k % 2], ends[(k + 1) % 2]
        x = a + (b - a) * u
        y = 176 - 46 * np.sin(np.pi * u / .68) + 54 * (u / .68) if u < .68 else 230 - 54 * np.sin(np.pi / 2 * (u - .68) / .32)
    else:
        u, k = t - hits[-1], len(hits) - 1                  # right past the one on the right
        x, y = 400 + 420 * u, 176 - 180 * u + 60 * u * u
    with pen(f) as d:
        for side in (0, 1):
            swing = min(abs(t - h) for n, h in enumerate(hits) if n % 2 == side and (n < len(hits) - 1))
            tilt = .9 * max(1 - swing / .22, 0) + .15
            if side and miss:
                tilt = 1.2 - 1.4 * go(t, 7.8, 8.2)
            b = Brush(d, 40 if not side else W - 40, 322, 0, 1.5, 1 if not side else -1)
            gone = go(t, 11, 12)
            b.y += 160 * gone
            happy = miss and t > 8.6 and not side
            paddle_ = (30, 62 if happy else 40)
            fellow(b, t, 1, (-18, 62 + 5 * np.sin(t * 12)) if happy else (-17, 8), paddle_, .8 if t < 8.4 or not side else -1, True, side == 1 and miss)
            paddle(b, *paddle_, tilt)
        if 8.7 < t < 10.8:
            says(d, 120, 90, "21 to 0.", (38, 208), 36)
    if t < 9:
        ball(s, f, x, y, 24, t * 300 * (1 if k % 2 == 0 else -1))
    elif t > 11.2:                                          # it's found again
        ball(s, f, CX + 250 * (1 - go(t, 11.2, 12)), 60, 24, t * 200)


@egg(11)
def slamdunk(s, f, t):
    """The hoop is one of Saturn's rings."""
    hoop = 408, 118
    if not small(s, f, t, "slamdunk", (96, 250, 26), (408, 292, 26)):
        return
    run, leap, dunk = go(t, 1, 4.2), (t - 4.2) / 1.1, 5.3
    x = 44 + 220 * run
    if t < 4.2:
        y, bx = 330, x + 52
        by = 200 + 98 * abs(np.cos((t - .9) * 5.2)) if t > 1.1 else 250
    elif t < dunk:
        q = min(leap, 1)
        x, y = 264 + 84 * q, 330 - 178 * np.sin(np.pi / 2 * q)
        bx, by = x + 40, y - 100
    else:
        q = min((t - dunk) / .8, 1)
        hang = there(t, dunk, dunk + 1.7, .1)
        x, y = 350, 152 + (0 if hang > .5 else 178 * go(t, dunk + 1.7, dunk + 2.2))
        bx, by = hoop[0], 92 + (292 - 92) * min((t - dunk) / .5, 1) ** 1.5 - 46 * abs(np.sin((t - dunk - .5) * 5)) * np.exp(-1.2 * max(t - dunk - .5, 0)) * (t > dunk + .5)
    up = there(t, 1, 10, .6)
    shake = 5 * np.sin(t * 40) * np.exp(-3 * max(t - dunk, 0)) * (t > dunk)
    hx, hy = hoop[0] + 240 * (1 - up), hoop[1] + shake
    ball(s, f, hx + 34, hy - 38, 46, 0, "saturn")
    with pen(f) as d:
        d.arc((hx - 46, hy - 12, hx + 46, hy + 12), 180, 360, 1, 6)
    if t >= dunk:
        ball(s, f, bx, by, 26, t * 60)
    with pen(f) as d:
        d.arc((hx - 48, hy - 14, hx + 48, hy + 14), 0, 180, 0, 10); d.arc((hx - 46, hy - 12, hx + 46, hy + 12), 0, 180, 1, 6)
        swish = 7 * np.sin((t - dunk) * 16) * np.exp(-2 * max(t - dunk, 0)) * (t > dunk)
        for n in range(6):                                  # the net
            a, b = hx - 40 + 16 * n, hx - 24 + 9.6 * n + swish
            d.line((a, hy + 10, b + 9, hy + 52), 1, 2); d.line((a, hy + 10, b - 6, hy + 52), 1, 2)
        if t < 9.8:
            b = Brush(d, x, y + 120 * go(t, 9, 9.8), 0, 1.5)
            if t < 4.2:
                hold = (28, (330 - max(by - 30, 236)) / 1.5) if t > 1.1 else (28, 40)
                fellow(b, t, 1, (-20, 10 + 10 * np.sin(t * 9)), (32, min(hold[1], 58)), .8, True)
            elif t < dunk + 1.7:
                fellow(b, t, 1, (-22, 4), (30, 66) if t < dunk else (24, 34), .8, True, True)
            else:
                fellow(b, t, 1, (-18, 60 + 5 * np.sin(t * 12)), (18, 60 + 5 * np.cos(t * 12)), 0, True)
        if dunk + .1 < t < dunk + .5:
            burst(d, hx, hy + 6, 60, 88, 11, 4)
        if dunk + 2.3 < t < 9.4:
            says(d, 130, 60, "Nothing but\nring.", None, 36)
    if t < dunk:
        ball(s, f, bx, by, 26, t * 200)


@egg(12)
def volleyball(s, f, t):
    """Bump, set, spike."""
    if not small(s, f, t, "volleyball", (60, 60, 34), (420, 290, 34)):
        return
    spots = [(0.9, 60, 60), (2.2, 76, 206), (3.7, 160, 190), (5.1, 226, 96), (5.6, 420, 252)]
    if t < 5.6:
        k = max(n for n, p in enumerate(spots) if p[0] <= t)
        (a, x0, y0), (b, x1, y1) = spots[k], spots[k + 1]
        u = (t - a) / (b - a)
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - (0, 130, 96, 0)[k] * np.sin(np.pi * u)
        y = y0 + (y1 - y0) * u * u if k == 0 else y
    else:
        x, y = 420, 252 + 38 * go(t, 6.2, 6.4)
    flat = t > 5.6
    with pen(f) as d:
        floor = 332
        d.line((0, floor, W, floor), 1, 3)
        d.line((290, floor, 290, 128), 1, 5)
        for v in range(132, 210, 13):
            d.line((284, v, 300, v), 1, 2)
        d.line((300, 128, 300, 206), 1, 2)
        out = 150 * (1 - there(t, .9, 11, .5))
        jump = 92 * np.sin(np.pi * min(max((t - 4.5) / 1.2, 0), 1))
        bump, set_ = there(t, 2, 2.5, .12), there(t, 3.4, 4, .12)
        cheer = there(t, 6, 10.6, .3)
        wave = lambda n: 60 + 6 * np.sin(t * 12 + n)
        fellow(Brush(d, 60, floor + out, 0, 1.4), t, 1, (-17 + 33 * bump, 6 + 30 * bump) if not cheer else (-18, wave(0)), (17 + 13 * bump, 6 + 32 * bump) if not cheer else (18, wave(1)), .7, True)
        fellow(Brush(d, 152, floor + out, 0, 1.4), t, 1, (-12, 52 + 12 * set_) if not cheer else (-18, wave(2)), (12, 52 + 12 * set_) if not cheer else (18, wave(3)), .7, True)
        fellow(Brush(d, 236, floor + out - jump, 0, 1.4), t, 1, (-18, wave(4) if cheer else 6), (18, wave(5)) if cheer else (24, 66 - 30 * go(t, 5, 5.2)) if t > 4.4 else (17, 6), .7, True)
        if not flat:
            fellow(Brush(d, 420, floor + out, 0, 1.4), t, 1, (-14, 60) if t > 5 else (-17, 6), (14, 60) if t > 5 else (17, 6), -.7, True, t > 5)
    ball(s, f, x, y, 34, t * 160 if t < 5.6 else 160)
    with pen(f) as d:
        if flat and t < 10.6:                               # what there is to see of the other side
            b = Brush(d, 420, floor, 0, 1.4)
            for side in (-1, 1):
                b.line([(side * 18, 3), (side * 34, 5 + 3 * np.sin(t * 20) * (t < 7))], 5); b.line([(side * 34, 5), (side * 38, 12)], 3)
        if 5.6 < t < 5.95:
            burst(d, 420, 290, 46, 84, 12, 5)
        if 6.8 < t < 9.4:
            says(d, 440, 180, "Mine.", (472, 316), 36)


@egg(14)
def snowman(s, f, t):
    if not small(s, f, t, "snowman", (CX, 98, 35)):
        return
    roll = go(t, 1, 2.8)
    away = go(t, 12.2, 13)
    ball(s, f, CX - 360 * (1 - roll) - 420 * away, 270, 72, -440 * (1 - roll) - 400 * away, "jupiter")
    k = go(t, 2.8, 4.2)
    pic = saturn(236)
    put(f, pic, CX + 400 * away + 420 * (1 - k), 168 - 70 * np.sin(np.pi * k), 8 * (1 - k) * np.sin(t * 9), 1)
    settle = 60 * (1 - go(t, 4.3, 4.8)) if t < 4.8 else 0
    ball(s, f, CX, 98 - settle if t > 4.2 else 38 + 60 * (1 - go(t, 2.8, 3.6)), 35)
    if t > 12.2:
        return
    with pen(f) as d:
        b = Brush(d, CX, 98)
        for n, (u, v, a) in enumerate(((-12, 9, 4.5), (12, 9, 4.5), (-15, -12, 2.6), (-8, -17, 2.6), (0, -19, 2.6), (8, -17, 2.6), (15, -12, 2.6), (0, -52, 5), (0, -72, 5), (0, -132, 6), (0, -160, 6))):
            if t > 5.2 + n * .18:
                b.oval(u, v, a, a, 0, 2)
        if t > 7.4:                                         # the carrot
            q = go(t, 7.4, 7.8)
            b.blob([(120 * (1 - q), 4), (120 * (1 - q), -5), (30 + 120 * (1 - q), -3)]); b.line([(9 + 120 * (1 - q), 2), (9 + 120 * (1 - q), -2)], 1, 0, 0)
        for n in range(26):                                 # it snows, of course
            x, y = (n * 97 + 14 * np.sin(t * 1.3 + n)) % W, (n * 61 + t * (38 + n % 5 * 7)) % (H + 20) - 10
            if t > 1.4:
                d.ellipse((x - 2, y - 2, x + 2, y + 2), 1)
    if t > 8:
        q = go(t, 8, 8.7)
        put(f, cut("top_hat", 84, 62, True), CX - 2 + 3 * np.sin(t * 20) * (8.7 < t < 8.9), 74 - 130 * (1 - q), -6 * q, foot=True)
    if 9.4 < t < 11.8:
        with pen(f) as d:
            says(d, 110, 44, "Brrr.", (222, 104), 36)


@functools.lru_cache(4)
def _noodles(n):
    rng = np.random.default_rng(3)
    return [(rng.uniform(-150, 150), rng.uniform(0, 34), rng.uniform(26, 64), rng.uniform(0, TAU), rng.uniform(.8, 2)) for _ in range(n)]


@egg(13)
def spaghetti(s, f, t):
    """On top of it."""
    if not small(s, f, t, "spaghetti", (CX, 110, 62)):
        return
    up = go(t, 1, 2.6) * (1 - go(t, 11.2, 12.1))
    rim = 226 + 190 * (1 - up)
    drop = go(t, 2.6, 3.1)
    twirl, spear, lift = there(t, 4.6, 6.6, .3), go(t, 7.2, 7.6), go(t, 8.2, 9.4)
    x, y = CX, 110 + 56 * drop
    fx, fy = 0, 0
    if t < 6.8:
        q = go(t, 3.8, 4.6) * (1 - go(t, 6.5, 6.8))
        fx, fy = 380 + 60 * (1 - q), 214 - 260 * (1 - q)     # the end of the fork
    else:
        q = go(t, 6.8, 7.2)
        fx, fy = CX + 40 + 60 * (1 - q), 60 - 90 * (1 - q) + 70 * spear - 330 * lift
        if t > 7.6:
            y = 166 - 330 * lift
    with pen(f) as d:
        def noodle(u, v, long, turn, bend, dy=0):
            pts = [(CX + u + (k - 8) / 8 * long, rim - v + dy + 9 * np.sin(k * .55 * bend + turn) - 10 * (1 - (u / 160) ** 2)) for k in range(17)]
            d.line(pts, 0, 9, joint="curve"); d.line(pts, 1, 5, joint="curve")
        for n in _noodles(34):
            noodle(*n)
    if t < 9.4:
        ball(s, f, x, y, 62, 0)
    elif t > 11:                                            # and there's another where that one came from
        ball(s, f, CX, 110 - 200 * (1 - go(t, 11, 12)), 62)
    with pen(f) as d:
        for n, (u, v, r) in enumerate(((-112, 26, 21), (104, 22, 18))):                # ordinary ones
            b = Brush(d, CX + u, rim - v)
            b.oval(0, 0, r, r * .92, 0, 2)
            for a in range(26):                             # brown, as near as it gets
                far, way = r * .84 * ((a + .5) / 26) ** .5, a * 2.4
                b.oval(far * np.cos(way), far * np.sin(way) * .92, 1.2, None, 1, 0)
            b.arc(0, 0, r * .74, r * .68, 195, 250, 3, 1)
        for n in _noodles(48)[34:]:
            noodle(n[0], n[1] * .25, *n[2:])
        b = Brush(d, CX, rim)
        b.blob([(196 * np.cos(a), 4 - 120 * np.sin(a) ** .8) for a in np.linspace(0, np.pi, 40)])
        b.box(-206, -6, 206, 8)
        for u in range(-160, 170, 40):
            b.line([(u - 12, -30), (u, -44), (u + 12, -30)], 4, 0, 0)
        if 3.8 < t < 9.4:
            k = Brush(d, fx, fy, 24 if t < 6.8 else 28)
            if twirl > 0 or 6.6 <= t < 6.8:                 # some to begin with
                for n in range(5):
                    w = 22 * min(max((t - 4.8) / 1.2, 0), 1) * (1 - abs(n - 2) * .2)
                    if w > 2:
                        k.arc(0, 6 + n * 7, w, 6, 180 + t * 700 % 360, 540 + t * 700 % 360, 4, 1, 2)
            wide = np.cos(t * 9) if twirl > .5 else 1
            for u in (-15, -5, 5, 15):
                k.line([(u * wide, 0), (u * wide, 44)], 4)
            k.line([(-15 * wide, 44), (0, 62), (15 * wide, 44)], 6); k.line([(0, 60), (0, 300)], 9)
        if 9.6 < t < 11:
            says(d, CX, 60, "Needs salt.", None, 36)


@egg(14)
def pizza(s, f, t):
    """Tossed by hand."""
    if not small(s, f, t, "pizza", (CX, 196, 44)):
        return
    tosses, flat = ((3, 1.3), (4.7, 1.5), (6.6, 1.8)), go(t, 1.6, 2.6)
    show = there(t, 1, 12.8, .6)
    r, y, air = 44 + 14 * flat, 196, 0
    for since, long in tosses:
        if since < t:
            r += 13 * go(t, since, since + .5)
        if since < t < since + long:
            u = (t - since) / long
            air = 4 * u * (1 - u)
            y = 196 - (92 + 20 * long) * air
    done = go(t, 8.8, 9.4)                                  # held up to be seen
    tall = (1 - .72 * flat) + .5 * done + .1 * air * np.sin(t * 11)
    back = go(t, 12, 13)
    r, tall, y = r + (44 - r) * back, tall + (1 - tall) * back, y - 26 * done * (1 - back)
    spin = 330 * max(t - 1.6, 0) if t < 8.8 else 0
    if r * tall + 60 < y + 400:
        s.orb(f, CX, y, r, turn=spin % 360, tall=min(tall, 1))
    with pen(f) as d:
        b = Brush(d, CX, 352 + 260 * (1 - show), 0, 2.1)
        up = min(max((352 - y) / 2.1 - 10, 40), 74)
        hold = t < 8.8 and air < .12 or done > 0
        reach = min(r / 2.1 * .62, 34)
        fellow(b, t, 1, (-reach, up if hold else 60), (reach, up if hold else 60), 0, True, air > .3)
        for side in (-1, 1):                                # a moustache, and the hat
            b.blob([(0, 33), (side * 7, 35), (side * 15, 38), (side * 9, 30)], 0, 1)
        b.soft([(-12, 53), (-19, 62), (-13, 72), (0, 75), (13, 72), (19, 62), (12, 53)]); b.box(-12, 49, 12, 56)
        if done > 0 and back <= 0:                          # toppings, from above
            for n, (u, v) in enumerate(((-.5, -.2), (.1, -.5), (.55, -.1), (-.15, .15), (.35, .45), (-.45, .5), (.02, .72), (-.78, .1))):
                q = go(t, 9.4 + n * .12, 9.8 + n * .12)
                if q > 0:
                    x_, y_ = CX + u * r, y + v * r * tall - 240 * (1 - q)
                    Brush(d, x_, y_).oval(0, 0, 10, 10 * tall, 0, 2); Brush(d, x_ - 2, y_ - 2).oval(0, 0, 2, 1.5, 1, 0)
        if 2 < t < 3:
            says(d, 100, 60, "One large.", None, 36)
        if 10.6 < t < 12:
            says(d, 410, 300, "Plain?", (320, 262), 36)
            says(d, 96, 40, "Half craters.", None, 36) if t > 11.2 else None


# -- engravings -------------------------------------------------------------------------


@egg(13)
def glasses(s, f, t):
    """So that's better. A hand puts them on it, not quite straight, and comes back to see to that."""
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    s.orb(f, CX, CY, R, lit=k, still=k >= 1)
    if t < 1:
        return
    pic = cut("all_seeing_glasses", 330, 90)
    half = 165
    come, straight, off = go(t, 1, 3), go(t, 5.6, 6.8), go(t, 10.6, 12)
    tilt = 13 * (1 - straight) - 13 * (1 - go(t, 2.4, 3.2)) + 2 * np.sin(t * 25) * (6.8 < t < 7.1)
    x, y = CX + 460 * (1 - come) + 480 * off, 142 - 50 * (1 - come) + 6 * (1 - straight) - 40 * off
    put(f, pic, x, y, tilt)
    a = np.radians(tilt)
    end = x + (half - 10) * np.cos(a), y + (half - 10) * np.sin(a)
    away = go(t, 3.4, 4.3) * (1 - go(t, 4.7, 5.6)) + go(t, 7.1, 8) * (1 - go(t, 9.8, 10.6))
    fingers(f, end[0] + 300 * away, end[1] + 30 * away)
    if 8.2 < t < 9.8:
        with pen(f) as d:
            says(d, 84, 296, "Oh! Hello.", (190, 250), 36)


@egg(12)
def juggler(s, f, t):
    if not small(s, f, t, "juggler", (CX, 44, 32)):
        return
    show = there(t, 1, 11, .7)
    # his own are left out: he's got better ones
    pic = cut("juggler", 170, 226, True, None, ((37, 22, 16), (134, 21, 16), (167, 60, 16), (36, 78, 15), (175, 116, 16), (10, 155, 14)))
    put(f, pic, CX, 340 + 250 * (1 - show) - 5 * abs(np.sin(t * 5)), 3 * np.sin(t * 5), foot=True)
    for n, (name, r) in enumerate((("moon", 32), ("mars", 27), ("venus", 27), ("jupiter", 38), ("earth", 27))):
        since = 1.6 + n * .75
        if n and t < since:
            continue
        q = ((t - 1.6) * .42 - n / 5) % 1 if t > 1.6 else 0
        a = -np.pi / 2 + TAU * q
        # round and round, high over his head and low past his hands
        x, y = CX + 168 * np.cos(a), 150 + 106 * np.sin(a)
        off = go(t, 10, 10.8)
        if n:
            x += 400 * off * (1 if x > CX else -1)
            x += 300 * (1 - go(t, since, since + .6)) * (1 if x > CX else -1)
        else:
            x, y = x + (CX - x) * off, y + (44 - y) * off
        ball(s, f, x, y, r, t * 120, name)


TUSKER = (14, 84, 20, 70, 17, 46, 19, 25, 30, 18, 42, 11, 55, 13, 85, 24, 102, 23, 120, 10, 140, 2, 165, 0, 280, 4, 310, 20, 340, 42, 357, 65, 369, 75, 371, 95, 361, 107, 353, 120, 345, 145, 345, 170,
          342, 186, 314, 186, 311, 165, 303, 145, 295, 140, 286, 155, 287, 172, 295, 183, 250, 183, 247, 170, 256, 155, 250, 122, 210, 122, 205, 145, 196, 165, 198, 184, 176, 184, 172, 165, 145, 175, 120, 165,
          126, 140, 145, 115, 147, 95, 135, 78, 117, 78, 95, 83, 70, 83, 50, 70, 55, 59, 90, 58, 55, 33, 34, 32, 31, 45, 33, 70, 30, 76)


@functools.lru_cache(1)
def _elephant(wide=278):
    """Cut out of its picture by hand: its back is a broken line, and it doesn't need the palms."""
    im = Image.open(os.path.join(DATA, "cuts", "cut_white_elephant.png")).convert("L")
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).polygon(TUSKER, 255)
    mask = mask.filter(ImageFilter.MaxFilter(5))
    size = wide, round(im.height * wide / im.width)
    mask = np.pad(np.asarray(mask.resize(size, Image.BOX)) > 128, 4)
    ink = np.pad(atkinson(np.asarray(im.resize(size, Image.LANCZOS)) / 255.), 4, constant_values=True)
    big = fat(mask, 2)
    return ink & mask | big & ~mask, big


@egg(12)
def elephant(s, f, t):
    """A white one, and it's been to the circus."""
    k = there(t, 0, 12, .9)
    if k <= 0:
        f[:] = s.bare
        return
    roll = 84 * np.sin((t - 1.8) * 1.1) * there(t, 1.8, 10.4, 1)
    x, y, r = CX + roll, CY + (246 - CY) * k, R + (90 - R) * k
    s.orb(f, x, y, r, lit=k, turn=np.degrees(roll / 90), still=k >= 1 and abs(roll) < .5)
    if not 1 < t < 11:
        return
    come, gone = go(t, 1, 1.8), go(t, 10.3, 11)
    pic = _elephant()
    tilt = 9 * np.cos((t - 1.8) * 1.1) * there(t, 1.8, 10.4, 1)
    q, half = np.radians(tilt), pic[0].shape[0] / 2 - 9       # it leans about its feet
    put(f, pic, x - 12 + half * np.sin(q), y - r - half * np.cos(q) - 260 * (1 - come) - 300 * gone, tilt)
    with pen(f) as d:
        if 4.8 < t < 6.4:
            says(d, 430, 250, "Whoa.", None, 36)
        if 8 < t < 9.6:
            says(d, 84, 250, "Ta-da!", None, 36)


@egg(12)
def strongman(s, f, t):
    if not small(s, f, t, "strongman", (CX, 66, 58), (330, 282, 58)):
        return
    drop = 6.6
    show = there(t, 1, 10.9, .7)
    shake = 5 * np.sin(t * 34) * go(t, 3, 6.4)
    hop = 16 * abs(np.sin((t - drop) * 9)) * there(t, drop + .3, 9, .4)
    man = cut("stout_man", 200, 216)
    x = CX - 420 * (1 - show)
    put(f, man, x + shake * .5, 340 - hop, shake * .4, foot=True)
    if t < drop:
        y = 66 + (8 * abs(np.sin(t * 9)) if 3 < t else 0)
        ball(s, f, CX + shake, y, 58, shake)
    else:
        q = min((t - drop) / .4, 1)
        ball(s, f, CX + 74 * q, 66 + 216 * q * q, 58, 90 * q)
    with pen(f) as d:
        if drop + .4 < t < drop + .8:
            burst(d, 330, 282, 66, 98, 12, 5)
        if 2.4 < t < 4.6:
            says(d, 420, 60, "Hup!", None, 36)
        if drop + .7 < t < 9.6:
            says(d, 424, 130, "My foot!", (316, 176), 36)


@egg(12)
def stork(s, f, t):
    """There's a new one."""
    k = there(t, 0, 12, .9)
    if k <= 0:
        f[:] = s.bare
        return
    x, y, r = CX + (150 - CX) * k, CY + (200 - CY) * k, R + (116 - R) * k
    s.orb(f, x, y, r, lit=k, still=k >= 1)
    if not 1 < t < 11.1:
        return
    show = there(t, 1, 11, .8)
    put(f, flipped(cut("stork", 130, 330)), 440 + 170 * (1 - show), 342, foot=True)
    born, up = 4.4, go(t, 9.6, 10.8)
    bx, by = 322 + 200 * (1 - show), 150 + 150 * go(t, 3.2, 3.8)
    with pen(f) as d:
        b = Brush(d, bx, by, 0, 1.15)
        if t < born:                                        # as it comes: in a napkin
            if t < 3.2:
                b.line([(6, 40), (60, 56)], 3)
            b.blob([(-34, -6), (-28, -28), (0, -38), (28, -28), (34, -6), (10, 24), (18, 44), (0, 34), (-18, 44), (-10, 24)])
            b.line([(-10, 24), (10, 24)], 3, 0, 0); b.line([(-14, 8), (-20, -20)], 2, 0, 0); b.line([(12, 8), (18, -18)], 2, 0, 0)
    if t >= born:
        r2 = 34
        bob = 6 * abs(np.sin(t * 6))
        ball(s, f, bx, by - bob - 330 * up, r2)
        with pen(f) as d:
            b = Brush(d, bx, by - bob - 330 * up)
            cry = t < 7
            for u in (-12, 12):
                b.arc(u, 4, 7, 5, 200, 340, 3, 0) if cry else b.oval(u, 6, 4, 6, 0, 1)
            b.oval(0, -14, 9 if cry else 1, 8 + 2 * np.sin(t * 20) if cry else 1, 0, 1) if cry else b.arc(0, -8, 12, 9, 200, 340, 3, 0)
            if not cry:                                     # a pacifier would be too much, but not a curl
                b.arc(3, 38, 6, 6, 90, 400, 2, 1)
    with pen(f) as d:
        if born + .3 < t < 6.8:
            says(d, 330, 50, "Waaaah!", (326, 256), 48)
        if 7.4 < t < 9.4:
            says(d, 300, 50, "It's a crescent.", (404, 90), 36)


def chick(b, t):
    b.line([(-5, 8), (-6, 0), (-1, 0)], 2); b.line([(5, 8), (6, 0), (11, 0)], 2)
    b.oval(0, 20, 17, 14); b.oval(9, 40, 12, 12); b.oval(0, 22, 14, 11, 1, 0)
    b.blob([(20, 42), (30, 38), (20, 35)], 1); b.oval(12, 42, 2.4, 3, 0, 0)
    b.blob([(-10, 26), (4, 24), (-4, 12 + 6 * np.sin(t * 16)), (-16, 14 + 8 * np.sin(t * 16))], 1, 1)


@egg(12.5)
def henhouse(s, f, t):
    k = there(t, 0, 12.5, .9)
    if k <= 0:
        f[:] = s.bare
        return
    x, y, r = CX, CY + (252 - CY) * k, R + (90 - R) * k
    hatch, shut = 6.4, 11
    rock = 4 * np.sin(t * 40) * (4.6 < t < 5 or 5.5 < t < hatch)
    g = f.copy()
    disc = s.orb(g, x + rock, y, r, lit=k, still=k >= 1 and not rock)
    level = y + 3 - 18 * abs((np.arange(W) - CX + 72) / 9 % 2 - 1)[None, :]                       # the crack, up and down
    lid = round(76 * go(t, hatch, hatch + .3) * (1 - go(t, shut - .6, shut)))
    hen = cut("hen", 190, 176)
    fly = go(t, 5.2, 6.1)
    if 1 < t < 6.2:                                         # she sits on it, until it moves
        sit = go(t, 1, 2)
        put(f, hen, CX + 330 * fly, y - r + 18 - 240 * (1 - sit) - 60 * np.sin(np.pi * fly) - 5 * abs(np.sin(t * 8)) * (4.6 < t), foot=True)
    if lid:
        with pen(f) as d:
            chick(Brush(d, CX, y + 8 - 6 * abs(np.sin(t * 7)), 0, 1.7), t)
        low, high = disc & (_Y >= level), np.roll(disc & (_Y < level), -lid, 0)
        f[low], f[high] = g[low], np.roll(g, -lid, 0)[high]
    else:
        near = np.hypot(_X + .5 - x - rock, _Y + .5 - y) < r + 3
        f[near] = g[near]
        if t > 5.4 and t < hatch or shut < t < 11.5:
            with pen(f) as d:
                d.line([(px, y - 6 + (9 if (px // 9) % 2 else -9)) for px in range(CX - 72, CX + 72, 9)], 0, 3)
    with pen(f) as d:
        if 2.4 < t < 4.2:
            says(d, 422, 60, "Cluck.", (330, 90), 36)
        if 7.4 < t < 10.2:
            says(d, 420, 150, "Mama?", (306, 210), 36)


@egg(12)
def chompers(s, f, t):
    """False teeth, and they're hungry."""
    if not small(s, f, t, "chompers", (150, 250, 46), (CX, 250, 46)):
        return
    way = 1 if t < 5.6 else -1
    if t < 5.6:
        x = 150 + 520 * go(t, 2.4, 5) ** 1.2
        tx = -160 + 210 * go(t, 1, 2.2) + 640 * go(t, 2.6, 5.4) ** 1.2
    else:
        x = 640 - 780 * go(t, 5.8, 8.4)
        tx = 860 - 1080 * go(t, 6, 9)
    if t < 9:
        upper = cut("false_teeth", 200, 100, True)
        lower = tuple(a[::-1] for a in upper)
        bite = 26 * abs(np.sin(t * 12))
        for pic, y in ((upper, 205 - bite), (lower, 262 + bite)):
            put(f, pic if way > 0 else flipped(pic), tx, y)
    if t < 9:
        ball(s, f, x, 250 - 34 * abs(np.sin(t * 8)) * (t > 2.3), 46, x * 1.25)
        with pen(f) as d:
            if t < 5.6 or t < 9:
                b = Brush(d, x, 250 - 34 * abs(np.sin(t * 8)) * (t > 2.3), 0, 1, -way)                        # it's seen them
                if t > 1.7:
                    for u in (-2, 22):
                        b.oval(u, 10, 8, 11); b.oval(u + 3, 10, 3, 5, 0, 0)
                    b.oval(12, -16, 7, 8, 0, 0)
    else:
        ball(s, f, -60 + 316 * go(t, 9, 10.4), 250, 46, 396 * go(t, 9, 10.4) - 396)
        with pen(f) as d:
            if 9.6 < t < 10.9:
                says(d, 400, 110, "Phew.", (300, 220), 36)


@egg(13)
def santa(s, f, t):
    """December only."""
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    s.orb(f, lit=k, still=k >= 1)
    if not 1 < t < 12.2:
        return
    fell = 3.6
    hx, hy = 262, 214                                       # the crater
    with pen(f) as d:
        q = (t - 1) / 5.2
        if q < 1:                                           # as everybody's seen them, in front of the moon
            x0, y0 = -260 + 900 * q, 120 - 60 * np.sin(np.pi * q)
            for n in range(3):
                b = Brush(d, x0 + 100 + n * 56, y0 - 7 * n + 4 * np.sin(t * 9 + n), -6, 1.1)
                run = 9 * np.sin(t * 13 + n)
                for u in (-14, 12):
                    b.line([(u, 4), (u - 6 + run, -16)], 3, 0); b.line([(u + 4, 4), (u + 10 - run, -16)], 3, 0)
                b.oval(0, 8, 21, 9, 0); b.line([(16, 12), (25, 27)], 8, 0); b.oval(29, 28, 9, 5, 0)
                b.line([(23, 32), (18, 46), (10, 50)], 2, 0, 1); b.line([(19, 42), (26, 48)], 2, 0, 1)
                if n == 2:
                    b.oval(39, 28, 4, 4, 1, 1)              # you know who
            b = Brush(d, x0, y0, -6, 1.1)
            b.line([(30, 8), (190, 24)], 1, 0, 1)
            b.blob([(-34, 26), (-28, 0), (26, 0), (36, 16), (24, 12), (-14, 14), (-24, 30)], 0); b.line([(-38, -8), (30, -8), (42, 2)], 4, 0)
            if t < fell:
                b.oval(-2, 22, 14, 16, 0); b.oval(4, 42, 9, 9, 0); b.blob([(-6, 46), (12, 48), (-8, 64)], 0); b.oval(-9, 63, 4, 4, 1, 1)
            b.oval(-22, 26, 15, 18, 0)
        if fell - .4 < t:
            Brush(d, hx, hy).oval(0, 0, 44 * go(t, fell - .4, fell) * (1 - go(t, 11.4, 12)) + .1, 15 * go(t, fell - .4, fell) * (1 - go(t, 11.4, 12)) + .1, 0, 3)
        if fell < t < fell + .7:
            q = (t - fell) / .7
            b = Brush(d, 210 + 52 * q, 80 + 120 * q * q, 160 * q, 1.2)
            b.oval(0, 0, 18, 20, 0); b.oval(0, 24, 10, 10, 0); b.blob([(-10, 30), (10, 30), (2, 52)], 0)
        elif fell + .7 < t < 11.4:                          # he's not used to craters
            out = go(t, 10.7, 11.4)
            for side in (-1, 1):
                kick = 13 * np.sin(t * 11 + side) * (t < 10.7)
                b = Brush(d, hx + side * 15, hy + 4 + 60 * out, kick, 1.3)
                b.line([(0, 0), (0, 44 * (1 - out) + 1)], 15, 1); b.line([(0, 40 - 44 * out), (0, 50 - 48 * out)], 19, 1)
                b.blob([(-9, 46 - 46 * out), (9, 46 - 46 * out), (9, 66 - 60 * out), (20, 70 - 64 * out), (20, 78 - 70 * out), (-9, 78 - 70 * out)], 0)
        if 5.4 < t < 7.6:
            says(d, 90, 290, "Ho, ho...", (228, 226), 36)
        if 7.9 < t < 10.4:
            says(d, 100, 290, "...hoist me.", (228, 226), 36)
    if fell - .4 < t and t < 11.4:                          # its near edge is in front of him
        near = shape((hx - 60, hy + 11, hx + 60, hy + 60), "rectangle") & ~round_(hx, hy - 200, 214)
        h = s.sky.copy()
        s.orb(h, lit=1, still=True)
        low = near & (((_X - hx) / 47) ** 2 + ((_Y - hy) / 18) ** 2 >= 1)
        if t > fell + .7:
            f[low] = h[low]


@egg(12)
def atlas(s, f, t):
    """His usual one is the Earth."""
    ax, base = CX, 344
    pic = cut("atlas", 230, 300)
    ph, pw = pic[0].shape
    k_ = (ph - 8) / 560                                     # of the engraving
    gx, gy, gr = ax + (205 - 187.5) * k_, base - ph + 4 + 118 * k_, 100 * k_                                 # where he holds it
    if not small(s, f, t, "atlas", (gx, 80, 62)):
        return
    up = there(t, 1, 11, .9)
    sag = 14 * go(t, 5, 5.4) * (1 - go(t, 8.6, 9)) + 3 * np.sin(t * 22) * there(t, 3.4, 8.6, .4)
    down = 320 * (1 - up) + sag
    put(f, pic, ax, base + down, foot=True)
    on_ = go(t, 1.6, 2)
    y = gy + sag - 4
    if t > 10:
        y += (80 - y) * go(t, 10, 11)
    elif t < 2:
        y = 80 + (y - 80) * on_
    ball(s, f, gx, y, 62, 0)
    with pen(f) as d:
        if 3 < t < 4.8:
            says(d, 86, 60, "Got it.", (190, 130), 36)
        if 5.4 < t < 7.4:
            says(d, 410, 70, "Lift with\nyour legs,\nthey said.", (310, 140), 36)
        if 7.6 < t < 9.6:
            says(d, 92, 70, "My back!", (196, 140), 36)


@egg(13)
def dentist(s, f, t):
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    x, y, r = CX + (352 - CX) * k, CY + (176 - CY) * k, R + (142 - R) * k
    shake = 3 * np.sin(t * 60) * (5.4 < t < 7.8)
    s.orb(f, x + shake, y, r, lit=k, still=k >= 1 and not shake)
    if not 1 < t < 12.1:
        return
    out = there(t, 1, 12, .7)
    swing = 14 * np.sin(t * 4) * np.exp(-.5 * (t - 1))      # his sign
    with pen(f) as d:
        d.line((94, -10, 94 - 40 * np.sin(np.radians(swing)), 40), 1, 3)
    put(f, cut("dentist", 186, 150), 96 - 30 * np.sin(np.radians(swing)), 112 - 220 * (1 - out), swing)
    cx, cy = 300, 196
    fill = go(t, 8.4, 9.4)
    with pen(f) as d:
        b = Brush(d, cx + shake, cy)
        b.oval(0, 0, 27 * out + .1, 23 * out + .1, 0, 3); b.oval(2, 3, 19 * out + .1, 15 * out + .1, 0, 0)
        if fill > 0:
            b.oval(0, 0, 27 * fill * out + .1, 23 * fill * out + .1, 1, 0)
            if 9.4 < t < 10.4:
                size = 30 * np.sin(np.pi * (t - 9.4))
                Brush(d, cx + 16, cy - 14).blob([(size * (1 if q % 2 == 0 else .2) * np.cos(q * np.pi / 4), size * (1 if q % 2 == 0 else .2) * np.sin(q * np.pi / 4)) for q in range(8)])
        near = go(t, 4, 5.2) * (1 - go(t, 7.9, 8.5))
        if near > 0:                                        # the drill
            b = Brush(d, cx - 6 - 260 * (1 - near) + shake, cy + 4 + 130 * (1 - near), -118)
            for n in range(4):
                b.line([(-4, -12 - 7 * n), (4, -16 - 7 * n + 3 * np.sin(t * 50 + n))], 3)
            b.line([(0, 0), (0, -44)], 4); b.box(-10, -74, 10, -44); b.box(-15, -220, 15, -74); b.line([(-15, -90), (15, -90)], 2, 0, 0); b.line([(-15, -100), (15, -100)], 2, 0, 0)
            if 5.4 < t < 7.8:
                burst(d, cx, cy, 34, 48 + 8 * np.sin(t * 40), 9, 3, 1, t * 5)
        if 2 < t < 4.4:
            says(d, 130, 262, "This crater\nneeds filling.", None, 36)
        if 5.6 < t < 7.6:
            says(d, 130, 268, "BZZZZZ", None, 36)
        if 9.6 < t < 11.8:
            says(d, 130, 262, "No cheese for\nan hour.", None, 36)


@egg(13)
def hypnotist(s, f, t):
    """It has a watch case that fits."""
    if not small(s, f, t, "hypnotist", (336, 206, 74)):
        return
    long = 196
    wide = there(t, 1.4, 11.8, 1)
    a = 24 * np.sin((t - 1.4) * 2.5) * wide
    q = np.radians(a)
    top = 10
    x, y = 336 + long * np.sin(q), top + long * np.cos(q)
    on_ = there(t, .9, 12, .5)
    # the watch without its face: only the crown and the ring
    crown = cut("watch", 104, 146, False, (110, 0, 300, 178))
    with pen(f) as d:
        for v in np.arange(-16, long - 118, 9):
            px, py = 336 + v * np.sin(q), top + v * np.cos(q) - 200 * (1 - on_)
            d.ellipse((px - 4, py - 4, px + 4, py + 4), None, 1, 2)
    v = long - 104
    put(f, crown, 336 + v * np.sin(q), top + v * np.cos(q) - 200 * (1 - on_), -a)
    with pen(f) as d:
        if on_ > .9:
            d.ellipse((x - 88, y - 88, x + 88, y + 88), 1); d.ellipse((x - 83, y - 83, x + 83, y + 83), 0); d.ellipse((x - 80, y - 80, x + 80, y + 80), 1)
    ball(s, f, x, y, 74, a)
    with pen(f) as d:
        for since, until, text in ((2.6, 5.2, "You are getting\nsleepy..."), (5.6, 7.8, "Very sleepy..."), (8.4, 10.8, "When you wake,\nyou will like\nbroccoli.")):
            if since < t < until:
                says(d, 118, 280 if text.count("\n") == 2 else 300, text, None, 36)


@functools.lru_cache(8)
def _owl(turn):
    """turn: how far round its head is, 0 to 7 eighths."""
    ink, mask = (a.copy() for a in cut("little_owl", 110, 236))
    h, w = ink.shape
    n = round(h * .27)                                      # its head, ears and all
    head, cover = ink[:n].copy(), mask[:n].copy()
    ink[:n], mask[:n] = False, False
    k = np.cos(turn * np.pi / 4)
    many = max(round(w * (.62 + .38 * abs(k))), 2)
    cols = (np.arange(many) * w / many).astype(int)
    head, cover = head[:, cols], cover[:, cols]
    if turn in (2, 6):                                      # from the side: one eye
        head = head.copy()
        half = slice(0, many // 2) if turn == 2 else slice(many // 2, None)
        head[n * 45 // 100:, half] = ~pattern("stripes")[n * 45 // 100:n, :many][:, half]
    elif 2 < turn < 6:                                      # from behind: feathers
        head = head.copy()
        head[n * 45 // 100:] = pattern("stripes")[n * 45 // 100:n, :many]
    x = (w - many) // 2
    ink[:n, x:x + many] = head & cover
    mask[:n, x:x + many] = cover
    return ink, mask


@egg(11)
def owl(s, f, t):
    """It turns its head all the way round, as they say it can."""
    if 1 < t < 10.2:
        put(f, _owl(int(8 * go(t, 4.4, 7)) % 8), CX, 246 - 250 * (1 - there(t, 1, 10.1, .8)), foot=True)
    s.back(f, t, "owl", CX, 342, 120)
    with pen(f) as d:
        if 2.4 < t < 4:
            says(d, 420, 80, "Hoo.", (296, 70), 48)
        if 7.4 < t < 9.4:
            says(d, 416, 80, "Hoo else?", (296, 70), 36)


# -- games --------------------------------------------------------------------------------


@egg(12)
def muncher(s, f, t):
    """It eats stars. It always has."""
    if not small(s, f, t, "muncher", (70, 186, 44), (70, 186, 44)):
        return
    row, r = 186, 44
    if t < 6:
        x, way = 70 + 520 * min(max(t - 1.6, 0) / 3.8, 1), 1
    else:
        x, way = 600 - 530 * min((t - 6) / 4.6, 1), -1
    run = x - 116 - 30 * max(1 - max(t - 6.8, 0) / 2.4, 0) if way < 0 else -90
    caught = way < 0 and t > 9.2
    dots = [(n, 130 + 62 * n) for n in range(6)]
    score = sum(10 for n, u in dots if way < 0 or u < x + 10) + (50 if t > 5.4 else 0) + 200 * caught
    with pen(f) as d:
        d.rectangle((-4, row - 62, W + 4, row + 62), 0)
        for y in (row - 62, row + 62):
            d.line((0, y - 4, W, y - 4), 1, 2); d.line((0, y + 4, W, y + 4), 1, 2)
        if way > 0:
            for n, u in dots:
                if u > x + 10 and u < W:
                    star(Brush(d, u, row), 0, 0, 11 if n < 5 else 21 + 3 * np.sin(t * 9))
        words(d, 14, 8, f"SCORE {score:>4}", font(24, "Monaco"))
        if way < 0 and not caught:                          # one of the locals, who'd been chasing it
            fellow(Brush(d, x - 130 + 60 * min((t - 6) / 3.2, 1), row + 44, 0, 1.25, -1), t, 1, (-20, 46 + 9 * np.sin(t * 20)), (20, 46 + 9 * np.cos(t * 20)), 0, True, True)
        elif caught and t < 10.2:
            words(d, x + 90, row - 20, "200", font(36, "New York", "bold"), 1, .5)
    if x > W + 60 and t < 8 or x < -60:
        return
    mouth = 38 * abs(np.sin(t * 11)) * (1.5 < t < 10.6)
    g = f.copy()
    ball(s, g, x, row, r, 0)
    ang = np.degrees(np.arctan2(_Y + .5 - row, (_X + .5 - x) * way))
    m = (np.hypot(_X + .5 - x, _Y + .5 - row) < r + 2) & (abs(ang) > mouth)
    f[m] = g[m]
    if mouth > 2:
        with pen(f) as d:
            for side in (-1, 1):
                q = np.radians(mouth * side)
                d.line((x, row, x + way * r * np.cos(q), row + r * np.sin(q)), 1, 2)


def pin(b, lean=0.):
    b.blob(creatures.smooth([(-6, 0), (6, 0), (9, 14), (5, 30), (4, 36), (7, 44), (4, 52), (-4, 52), (-7, 44), (-4, 36), (-5, 30), (-9, 14)], n=4))
    b.line([(-4, 33), (4, 33)], 2, 0, 0); b.line([(-4, 37), (4, 37)], 1, 0, 0)


@egg(12)
def bowling(s, f, t):
    if not small(s, f, t, "bowling", (CX, 262, 70)):
        return
    hit = 3.9
    show = there(t, 1, 11, .6)
    foot, far = 342, 148
    with pen(f) as d:
        d.polygon([(CX - 210, foot + 200 * (1 - show)), (CX + 210, foot + 200 * (1 - show)), (CX + 108, far + 200 * (1 - show)), (CX - 108, far + 200 * (1 - show))], 1)
        for n in range(-2, 3):
            d.line((CX + 84 * n, foot + 200 * (1 - show), CX + 43 * n, far + 200 * (1 - show)), 0, 1)
        for n in range(-1, 2):
            x, y = CX + 60 * n, 262 - 14 * (n == 0) + 200 * (1 - show)
            d.polygon([(x - 5, y + 12), (x + 5, y + 12), (x, y - 6)], 0)
    q = min(max((t - 2) / (hit - 2), 0), 1) ** .8
    bx, by, r = CX - 34 * np.sin(np.pi * q), 262 - 122 * q, 70 - 46 * q
    if t > hit:                                             # and off the end
        by, r = 140, 24
    order = [(row, n) for row in range(3, -1, -1) for n in range(row + 1)]
    if t > hit and t < hit + .35:
        ball(s, f, bx, by - 6, r, t * 500)
    with pen(f) as d:
        for row, n in order:
            x, y = CX + (n - row / 2) * 52, far + 14 - row * 7 - 340 * (1 - go(t, .9, 1.5)) - 340 * go(t, 10.4, 11)
            split = row == 3 and n in (0, 3)
            if t < hit or split:
                pin(Brush(d, x, y, 6 * np.sin(t * 14) * np.exp(-2 * (t - hit)) * (t > hit), 1.25))
            elif t < hit + 1.3:
                u = t - hit
                pin(Brush(d, x + (x - CX + 9 * (n % 2) - 4) * 3 * u, y - 260 * u * (1 + row % 2 * .4) + 420 * u * u, (300 + 90 * n) * u * (1 if x > CX else -1), 1.25))
        if hit < t < hit + .3:
            burst(d, CX, far - 20, 40, 92, 12, 5)
        if 5.6 < t < 7.6:
            says(d, CX, 262, "A 7-10 split.", None, 48)
        if 8 < t < 10.2:
            says(d, CX, 262, "Every time.", None, 48)
    if t < hit:
        ball(s, f, bx, by, r, 0 if t < 2 else -t * 400)
    elif t > 10.2:
        ball(s, f, CX, 262 + 160 * (1 - go(t, 10.2, 11)), 70)


@egg(12)
def billiards(s, f, t):
    """In off Mars."""
    start = 150, 230
    if not small(s, f, t, "billiards", (*start, 27), (*start, 27)):
        return
    show = there(t, 1, 11, .5)
    x0, y0, x1, y1 = 30, 30, 482, 312
    table = shape((x0, y0, x1, y1), "rectangle")
    if show >= 1 or show > 0:
        dy = round(330 * (1 - show))
        cloth = np.roll(table, dy, 0)
        cloth[:dy] = False
        f[cloth] = pattern(.18)[cloth]
        with pen(f) as d:
            for wide, ink in ((22, 1), (4, 0)):
                d.rectangle((x0 - 14, y0 - 14 + dy, x1 + 14, y1 + 14 + dy), None, ink, wide)
            for x in (x0 + 6, CX, x1 - 6):
                for y in (y0 + 4, y1 - 4):
                    Brush(d, x, y + dy).oval(0, 0, 23, 23, 0, 3)
    if show < 1:
        ball(s, f, *start, 27)
        return
    hit, touch, sunk = 3.6, 4.1, 5.2
    mars = 330, 120
    path = lambda pts, u: tuple(a + (b - a) * u for a, b in zip(*pts))
    along = np.array(mars) - start
    meet = np.array(mars) - along / np.hypot(*along) * 52
    if t < sunk:
        q = 1 - (1 - go(t, touch, sunk)) if t > touch else 0
        q = min(max((t - touch) / (sunk - touch), 0), 1) ** .7
        ball(s, f, *path((mars, (x1 - 8, y0 + 6)), q), 27 - 9 * (q > .97), q * 400, "mars")
    # and the moon goes off three cushions, slower and slower, and in the side
    legs = [(touch, meet), (5.6, (430, 280)), (7, (300, 58)), (8.6, (CX, y1 - 6))]
    if t < hit:
        mx, my = start
    elif t < touch:
        mx, my = path((start, meet), (t - hit) / (touch - hit))
    elif t < 8.6:
        k = max(n for n, p in enumerate(legs) if p[0] <= t)
        (a, p), (b, q) = legs[k], legs[k + 1]
        mx, my = path((p, q), (t - a) / (b - a))
    else:
        mx, my = (None, None) if t < 9.8 else start
    if mx is not None:
        ball(s, f, mx, my, 27, (t - hit) * 220 if hit < t < 8.6 else 0)
    with pen(f) as d:
        back = there(t, 1.6, 4.6, .4)
        if back > 0:                                        # the cue
            pull = 34 * abs(np.sin((t - 1.8) * 2.4)) if t < hit - .25 else 34 * (1 - go(t, hit - .25, hit))
            a = np.degrees(np.arctan2(along[1], along[0])) + 90
            c = Brush(d, *start, a)
            v = -32 - pull - 300 * (1 - back)
            c.blob([(-3, v), (3, v), (8, v - 330), (-8, v - 330)]); c.line([(-3, v - 7), (3, v - 7)], 2, 0, 0)
        if 8.7 < t < 10.6:
            says(d, CX, CY, "Scratch.", None, 48)


@egg(13)
def gumballs(s, f, t):
    if not small(s, f, t, "gumballs", (146, 128, 30), (344, 286, 46)):
        return
    show = there(t, 1, 12, .7)
    x0, dy = 124, 360 * (1 - show)
    coin, crank, out = go(t, 2.4, 3.2), go(t, 3.8, 5.6), 5.8
    jig = 3 * np.sin(t * 38) * (3.8 < t < 5.6)
    with pen(f) as d:
        b = Brush(d, x0, 338 + dy)
        b.blob([(-74, 0), (74, 0), (58, 106), (-58, 106)]); b.box(-84, -4, 84, 8); b.box(-66, 104, 66, 118)
        b.oval(0, 208, 94, 94); b.oval(0, 208, 89, 89, 0, 0); b.box(-34, 298, 34, 310); b.oval(0, 316, 10, 8)
    names = "mars", "moon", "venus", "jupiter", "earth", "moon", "mars", "venus", "moon", "jupiter", "earth", "moon", "venus"
    n = 0
    for v, us in ((57, (-32, 0, 32)), (26, (-50, -17, 17, 50)), (-4, (-64, -32, 0, 32, 64))):
        for u in us:
            if not (n == 1 and t > 5.4):
                ball(s, f, x0 + u + jig * (1 if n % 2 else -1), 130 + v + dy + jig * (n % 3 - 1), 16, n * 60 + t * 200 * (3.8 < t < 5.6), names[n])
            n += 1
    if t < 1.6:
        ball(s, f, 146, 128, 30 - 14 * go(t, .9, 1.6))
    with pen(f) as d:
        b = Brush(d, x0, 338 + dy)
        b.arc(-26, 214, 48, 60, 110, 165, 5, 1)             # the shine on the glass
        c = Brush(d, *b.at(0, 74), 360 * crank)
        c.oval(0, 0, 24, 24); c.oval(0, 0, 20, 20, 0, 0); c.line([(-17, 0), (17, 0)], 8, 1, 0)
        b.box(26, 82, 44, 98, 1, 2); b.line([(35, 85), (35, 95)], 3, 0, 0)
        b.blob([(-24, 0), (24, 0), (20, 36), (-20, 36)], 0, 1)
        lift = there(t, 5.6, 7, .3)
        b.blob([(-19, 34), (19, 34), (22, 4 + 26 * lift), (-22, 4 + 26 * lift)], 1, 1)
        if 1.8 < t < 3.3:
            c = Brush(d, x0 + 35 + 190 * (1 - coin), 338 - 90 - 60 * (1 - coin))
            c.oval(0, 0, 15 * abs(np.cos(t * 6)) + 2, 15); c.oval(0, 0, 9 * abs(np.cos(t * 6)) + .5, 9, 0, 0)
        if 3.2 < t < 3.8:
            says(d, 330, 150, "Clink.", None, 36)
        if 8 < t < 10.6:
            says(d, 400, 110, "Aw. I wanted\na blue one.", None, 36)
    if t > out:
        q = go(t, out, out + 1.4)
        ball(s, f, x0 + 220 * q, 322 - 36 * q - 24 * abs(np.sin(q * 6)) * (1 - q), 14 + 32 * go(t, out + .5, out + 1.8), 420 * q)


@functools.lru_cache(1)
def _skyline():
    """New York, 270 wide: (ink, mask). Two buildings everybody knows, and some of Kare's."""
    f, m = black(), black()
    for (g, ink, edge) in ((m, 1, 2), (f, 1, 0)):
        with pen(g) as d:
            def box(x0, y0, x1, y1, on=ink):
                d.rectangle((x0 - edge, H - y1 - edge, x1 + edge, H), on)
            for x, w, h in ((0, 34, 54), (36, 26, 78), (64, 30, 46), (164, 24, 66), (190, 30, 92), (222, 22, 58), (246, 30, 74)):
                box(x, 0, x + w, h)
            box(96, 0, 132, 92); box(101, 0, 127, 116); box(106, 0, 122, 132); d.line((114, H - 170, 114, H - 130), ink, 3 + 2 * edge)          # the Empire State
            box(138, 0, 160, 96); d.polygon([(136 - edge, H - 96), (162 + edge, H - 96), (149, H - 150 - edge)], ink)                        # and the Chrysler
            if not edge:
                for x, w, h in ((0, 34, 54), (36, 26, 78), (64, 30, 46), (96, 36, 88), (138, 22, 94), (164, 24, 66), (190, 30, 92), (222, 22, 58), (246, 30, 74)):
                    for u in range(x + 5, x + w - 4, 7):
                        for v in range(6, h - 5, 10):
                            if (u * 3 + v) % 4:
                                d.rectangle((u, H - v - 5, u + 2, H - v), 0)
                for r in (6, 11, 16):
                    d.arc((149 - r, H - 108 - r, 149 + r, H - 108 + r), 200, 340, 0)
    return f[H - 172:, :278], m[H - 172:, :278]


@egg(13)
def snowglobe(s, f, t):
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    shaken = there(t, 3, 5.4, .3)
    dx, dy, tilt = 26 * np.sin(t * 17) * shaken, 9 * np.sin(t * 23) * shaken, 0
    x, y, r = CX + dx, CY + (146 - CY) * k + dy, R - 28 * k
    g = f.copy()
    s.orb(g, x, y, r, lit=k, still=k >= 1 and not shaken)
    clear = there(t, 1.2, 12, .9)
    if clear > 0:
        inside = round_(x, y, r)
        h = f.copy()
        h[inside] = False
        ink, mask = _skyline()
        art.stamp(h, (ink, mask), round(x - 139), round(y + 82 - ink.shape[0]))
        with pen(h) as d:
            d.ellipse((x - 150, y + 74, x + 150, y + 170), 1)                           # lying snow
            fall = max(t - 5.2, 0)
            rng = np.random.default_rng(8)
            for n in range(120):
                u, v, w = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.6, 1.4)
                if t < 3:
                    continue
                if t < 5.4:
                    px, py = x + r * np.sin(u * 9 + t * 11 * w), y + r * np.cos(v * 9 + t * 9 * w)
                else:
                    px, py = x + r * u + 9 * np.sin(t * 2 * w + n), y - r + ((v + 1) * r + fall * 26 * w)
                    if py > y + 90:
                        continue
                d.ellipse((px - 2, py - 2, px + 2, py + 2), 1)
        h[~inside] = f[~inside]
        with pen(h) as d:
            d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3)
            d.arc((x - r + 14, y - r + 14, x + r - 14, y + r - 14), 200, 250, 1, 5)
            b = Brush(d, x, y + r - 14)
            b.blob([(-86, 0), (86, 0), (108, -56), (-108, -56)]); b.line([(-94, -18), (94, -18)], 3, 0, 0)
            words(d, x, y + r + 4, "New York", font(36, "New York", "bold"), 0, .5)
        fade(g, h, clear)
    f[:] = g
    reach = there(t, 2, 6.4, .8)
    if reach > 0:
        fingers(f, x + r - 12 + 300 * (1 - reach), y + 40, 170)


@egg(13)
def bubblegum(s, f, t):
    if not small(s, f, t, "bubblegum", (196, 214, 14)):
        return
    fx, foot = 120, 372
    show = there(t, .9, 12, .5)
    pop = 8.4
    r = 8 + 14 * go(t, 3, 3.6) + 26 * go(t, 4, 4.8) + 32 * go(t, 5.2, 6) + 34 * go(t, 6.4, 7.4) + 5 * np.sin(t * 30) * (t > 7.4)
    with pen(f) as d:
        b = Brush(d, fx, foot + 330 * (1 - show), 0, 4.2)
        face_ = Brush(d, *b.at(0, 10), 0, 4.2)               # it's that much higher with legs
        fellow(b, t if t < 6 else .5, 1, (-16, 18), (15, 14), .9 if t < pop else 0, True, t > 6)
        if t < 1.9:
            face_.oval(9 * (1 - go(t, 1.6, 1.9)) + 4, 30, 4, 4, 0, 1)
        elif t < 2.9:                                       # chewing
            face_.line([(-4 + 2 * np.sin(t * 14), 29 + np.sin(t * 28)), (6 + 2 * np.sin(t * 14), 29)], 2, 0, 0)
        mx, my = face_.at(6, 29)
    if t < 1.9:
        q = go(t, .9, 1.8)
        ball(s, f, 196 + (mx - 196) * q, 214 + (my - 214) * q - 40 * np.sin(np.pi * q), 14)
    elif 2.9 < t < pop:
        ball(s, f, mx + r * .92, my - r * .1, r)
    with pen(f) as d:
        if pop < t < pop + .4:
            burst(d, mx + 100, my - 10, 60, 130, 16, 6)
            says(d, 380, 60, "POP!", None, 72)
        if t > pop and t < 12:                              # it's everywhere, except where there's an eye
            b = Brush(d, *b.at(0, 10), 0, 4.2)
            sag = 10 * go(t, pop, 10.5)
            b.soft([(-19, 40), (-14, 52), (-4, 50), (4, 57), (13, 50), (20, 44), (16, 34), (19, 27 - sag * .4), (12, 26), (8, 16 - sag), (3, 25), (-4, 20 - sag * .5), (-8, 28), (-17, 26 - sag * .3), (-15, 34)], 1, 3)
            for u, v, a in ((-9, 44, 1.4), (4, 48, 1.8), (11, 36, 1.3), (-2, 30, 1.6), (13, 45, 1), (-12, 34, 1)):
                b.oval(u, v, a, a * .8, 0, 0)
            if t % 1.3 > .16 and t > pop + .6:
                for side in (-1, 1):
                    b.oval(side * 6.5, 39, 4.6, 6.5, 1, 1); b.oval(side * 6.5, 39, 2.6, 4, 0, 0)
        if 9.6 < t < 11.4:
            says(d, 380, 100, "Worth it.", (192, 176), 48)
    if t > 11.2:
        ball(s, f, 196 + 250 * (1 - go(t, 11.2, 12.1)), 214, 14)


# -- the eclipse ----------------------------------------------------------------------------


def mothman(b, t, stop):
    flap = 9 * np.sin(t * (5 if stop else 11))
    for side in (-1, 1):
        b.soft([(side * 8, 62), (side * 34, 86 + flap), (side * 66, 80 + flap), (side * 74, 44 + flap * .5), (side * 58, 30), (side * 50, 38), (side * 40, 18), (side * 30, 30), (side * 18, 12), (side * 8, 30)], 0)
        b.line([(side * 12, 58), (side * 40, 74 + flap)], 1, 1, 0); b.line([(side * 12, 54), (side * 54, 52 + flap * .5)], 1, 1, 0); b.line([(side * 12, 46), (side * 40, 30)], 1, 1, 0)
        b.line([(side * 6, 18), (side * 7, 1), (side * 13, 1)], 6, 0)
        b.line([(side * 5, 88), (side * 14, 103)], 3, 0)
    b.soft([(-13, 66), (-10, 26), (0, 14), (10, 26), (13, 66), (0, 72)], 0)
    b.oval(0, 78, 16, 15, 0)
    for side in (-1, 1):
        b.oval(side * 7, 79, 5.5, 6.5, 1, 0); b.oval(side * 7, 79, 1.8, 2.4, 0, 0)


@functools.lru_cache(8)
def _yeti(n):
    """Bigfoot's cousin, who's white, and has small horns."""
    ink, mask = (np.pad(a, 6) for a in bigfoot.picture(n))
    p = np.pad(mask, 1)
    core = mask & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    y, x = np.mgrid[:ink.shape[0], :ink.shape[1]]
    white = core & ~((x * 3 + y * 5) % 11 == 0)
    top = np.flatnonzero(mask.any(1))[0]
    mid = round(np.flatnonzero(mask[top + 4]).mean())
    head = np.zeros_like(mask)
    head[top + 7:top + 14, mid - 4:mid + 5] = True
    white[head & core] = False
    for u in (-2, 2):
        white[top + 9:top + 11, mid + u:mid + u + 2] = True
    for u in (-6, 6):
        for v in range(5):
            white[top + 3 - v, mid + u + (v // 2) * (1 if u > 0 else -1):][:2] = True
    return white, fat(white | mask, 1)


WHO = ("bigfoot", "Oh! Sorry."), ("nessie", "Pardon me."), ("mothman", "My mistake."), ("yeti", "So sorry."), ("moof", "Moof.")
CROSS = 3.4                                                 # seconds each of them takes


@egg(2 + CROSS * len(WHO))
def eclipse(s, f, t):
    """Of a kind that isn't in the almanac. They hadn't seen you there."""
    long = EGGS["eclipse"][0]
    k = there(t, 0, long, .9)
    if k <= 0:
        f[:] = s.bare
        return
    s.orb(f, lit=k, still=k >= 1)
    n = int((t - 1) // CROSS)
    if t < 1 or n >= len(WHO):
        return
    who, sorry = WHO[n]
    u = t - 1 - n * CROSS
    q = .5 * go(u, 0, 1) + .5 * go(u, CROSS - 1, CROSS)
    if u < 1:
        q = .5 * (1 - (1 - u) ** 2)
    elif u > CROSS - 1:
        q = .5 + .5 * (u - CROSS + 1) ** 2
    stop = 1 <= u <= CROSS - 1
    reach = 480
    x = CX + reach * (2 * q - 1)
    step = (0, 1, 2, 1)[int(u * 7) % 4]
    if who in ("bigfoot", "yeti"):
        look = bigfoot.picture if who == "bigfoot" else _yeti
        put(f, art.bigger(look(bigfoot.STAND if stop else step), 4), x, 352 - 5 * (step == 1) * (not stop), foot=True)
    elif who == "nessie":
        ink, mask, _ = creatures.monster(t)
        put(f, art.bigger((ink, mask), 2), x - 40, 372 + 5 * np.sin(t * 3), foot=True)
        with pen(f) as d:                                   # she comes with some of the loch
            d.rectangle((0, 318, W, H), 0)
            for v in (318, 329):
                d.line([(p, v + 4 * np.sin(p * .07 + t * 5 + v)) for p in range(0, W + 8, 8)], 1, 3)
    elif who == "mothman":
        with pen(f) as d:
            mothman(Brush(d, x, 318 + 9 * np.sin(t * 5), 0, 2.7), t, stop)
    else:
        pic = art.cairo("z", 8)
        put(f, pic if stop else flipped(pic), x, 334 - 24 * abs(np.sin(u * 9)) * (not stop), foot=True)
    if stop and u > 1.15:
        with pen(f) as d:
            says(d, 400, 42, sorry, (330 if who != "nessie" else 352, 104), 36)
