"""A cat, for a Macintosh. It walks, sits, washes, sleeps in a ball, wiggles before it jumps, and hangs from things by its claws, in five coats.
And one real one: Eadweard Muybridge's, from 1887, running (data/running_cat.png, made by the data service's getcats.py).

It's built out of balls in a row, bigger and smaller, with a line around all of them. Its face is always toward us, since it knows that it's being looked at."""
import functools
import math
import os

import numpy as np
from PIL import Image, ImageDraw

from screen import DATA, bayer

COATS = "black", "white", "tabby", "tuxedo", "calico"
FUR = dict(black=(.06, .06), white=(1., 1.), tabby=(.62, .85), tuxedo=(.06, 1.), calico=(1., 1.))                    # the back, and the chest and feet
WIDE, HIGH, MID, FLOOR = 190, 240, 95, 130                  # what one's drawn on, and where it stands on that


class Pen:
    """Draws on the picture and on its mask at the same time."""

    def __init__(self, wide=WIDE, high=HIGH):
        self.im, self.mask = Image.new("L", (wide, high), 255), Image.new("L", (wide, high), 0)
        self.d, self.m = ImageDraw.Draw(self.im), ImageDraw.Draw(self.mask)
        self.d.fontmode = self.m.fontmode = "1"

    def ball(self, x, y, r, g, flat=1.):
        box = x - r, y - r * flat, x + r, y + r * flat
        self.d.ellipse(box, int(g * 255)); self.m.ellipse(box, 255)

    def poly(self, pts, g, edge=None):
        self.d.polygon(pts, int(g * 255), None if edge is None else int(edge * 255)); self.m.polygon(pts, 255, 255)

    def line(self, pts, g=0., wide=1, bare=False):
        self.d.line(pts, int(g * 255), wide)
        if not bare:
            self.m.line(pts, 255, wide)

    def row(self, pts, g, more=0):
        """Balls from each of these to the next: (x, y, r)."""
        for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
            n = max(int(math.hypot(x1 - x0, y1 - y0) / 1.5), 1)
            for k in range(n + 1):
                q = k / n
                self.ball(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, r0 + (r1 - r0) * q + more, g)

    def done(self):
        g = np.asarray(self.im, np.float32) / 255
        return bayer(g), np.asarray(self.mask) > 0


def bend(pts, each=6):
    """A curve through three or four of them, with their sizes."""
    p = [pts[0], *pts, pts[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(each):
            t = k / each
            out.append(tuple(.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - s) * t * t + (3 * q - o - 3 * r + s) * t ** 3) for o, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


def _face(p, x, y, coat, mood, look, tilt=0., s=1.):
    """Its head. mood: open, wide, shut, happy, angry. look: which way its eyes are, -1 to 1 each."""
    fur, _ = FUR[coat]
    dark = fur < .3
    line = .8 if dark else 0.
    c, q = math.cos(tilt), math.sin(tilt)
    P = lambda a, b: (x + s * (a * c - b * q), y + s * (a * q + b * c))
    flat = 5 if mood == "angry" else 0
    for side in (-1, 1):
        ear = [P(side * 13, -3 + flat), P(side * (12.5 + flat), -20 + flat * 1.6), P(side * 3.5, -11)]
        p.poly([P(side * 15, -1 + flat), P(side * (13.5 + flat * 1.3), -24 + flat * 1.6), P(side * 1.5, -12)], 0.)
        p.poly(ear, fur if not (coat == "calico" and side < 0) else .06)
        p.poly([P(side * 11, -7 + flat), P(side * (11.5 + flat), -15 + flat * 1.6), P(side * 6, -11)], .5 if dark else .75)
    p.ball(*P(0, 0), 15.5 * s, 0., .9); p.ball(*P(0, 0), 13.7 * s, fur, .9)
    if coat == "calico":
        p.ball(*P(-7, -5), 6.4 * s, .06, .9); p.ball(*P(7.5, -6), 4.5 * s, .55, .9)
    elif coat == "tabby":
        for a in (-4, 0, 4):
            p.line([P(a, -12), P(a * .8, -7)], 0., 2, True)
        for side in (-1, 1):
            p.line([P(side * 13, 2), P(side * 9, 2)], 0., 1, True)
    if coat in ("tuxedo", "tabby"):
        p.ball(*P(-3, 6), 4.6 * s, 1.); p.ball(*P(3, 6), 4.6 * s, 1.)
    for side in (-1, 1):
        ex, ey = P(side * 5.8, -1.5)
        if mood in ("shut", "happy"):
            turn = -1 if mood == "happy" else 1
            p.line([P(side * 5.8 - 3.5, -1.5 - turn), P(side * 5.8, -1.5 + turn), P(side * 5.8 + 3.5, -1.5 - turn)], line if not (coat == "calico" and side < 0) else .9, 2, True)
            continue
        r = 4.6 if mood == "wide" else 3.7
        p.ball(ex, ey, (r + 1) * s, 0.); p.ball(ex, ey, r * s, 1.)
        px, py = ex + look[0] * 1.6 * s, ey + look[1] * 1.4 * s
        wide = 3.1 if mood == "wide" else 1.5
        box = px - wide * s, py - 3.1 * s, px + wide * s, py + 3.1 * s
        p.d.ellipse(box, 0)
        if mood == "angry":
            p.poly([P(side * 1, -4), P(side * 11, -9), P(side * 11, -5), P(side * 2, -2)], fur if fur < .3 else 0.)
    nose = line if coat == "black" else 0.
    p.poly([P(-1.8, 3.4), P(1.8, 3.4), P(0, 5.6)], nose)
    p.line([P(0, 5), P(0, 7), P(-3, 8.4)], nose, 1, True); p.line([P(0, 7), P(3, 8.4)], nose, 1, True)
    for side in (-1, 1):
        for b in (4, 7):
            p.line([P(side * 13, b - .5), P(side * 21, b - 2 + (b - 4) * .8)], 0.)


def _body(p, parts, coat, legs=()):
    """Everything but the head, as one shape with a line around it. parts: [(balls, is it a foot or the chest?)]. legs: which of them get a line of their own, on top."""
    fur, chest = FUR[coat]
    for balls, _ in parts:
        p.row(balls, 0., 1.9)
    for n, (balls, pale) in enumerate(parts):
        if n in legs:
            p.row(balls, .35 if fur < .3 and not (pale and chest > .3) else 0., 1.3)
        p.row(balls, chest if pale else fur)
    return fur


def _marks(p, coat, spine, t=0.):
    """Stripes, or patches, along its back: spine is balls."""
    if coat == "tabby":
        for q in (.15, .32, .49, .66, .83):
            x, y, r = spine[min(int(q * len(spine)), len(spine) - 1)]
            p.line([(x, y - r + 1), (x + 2, y - r * .1)], 0., 3, True)
    elif coat == "calico":
        x, y, r = spine[len(spine) // 4]; p.ball(x, y - r * .2, r * .72, .06)
        x, y, r = spine[len(spine) * 3 // 4]; p.ball(x, y - r * .25, r * .55, .55)


POSES = "walk", "stand", "sit", "wash", "bat", "loaf", "sleep", "crouch", "leap", "stretch", "hang", "back", "roll"


@functools.lru_cache(900)
def look(pose, k=0, coat="black", mood="open", eyes=(0, 0), reach=(26, 40)):
    """(ink, mask) of it facing right, WIDE x HIGH, standing on FLOOR in the middle. k: how far along it is, in 24ths of a turn. reach: where its paw is, when it's batting at something."""
    p, a = Pen(), k / 24 * 2 * math.pi
    up, over = math.sin(a), math.cos(a)
    P = lambda u, v, r=0.: (MID + u, FLOOR - v, r) if r else (MID + u, FLOOR - v)
    leg = lambda u, v, foot, lift, bend_=0.: [P(u, v, 7), P((u + foot) / 2 + bend_, (v + lift) / 2, 5), P(foot, lift + 4, 4.2), P(foot + 3.5, lift + 3.6, 3.6)]
    if pose in ("walk", "stand"):
        parts, go = [], pose == "walk"
        sink = 1.2 * abs(up) if go else 0
        swing = lambda q: (13 * math.sin(a + q), 6 * max(math.cos(a + q), 0)) if go else (0, 0)
        far = [swing(math.pi), swing(math.pi / 2 + .3)]
        near = [swing(0), swing(-math.pi / 2 + .3)]
        tail = bend([P(-26, 38, 5), P(-39, 44, 4.4), P(-44 + 3 * up, 58, 4), P(-38 + 7 * up, 72, 3.4)])
        spine = bend([P(-22, 34 - sink, 13), P(-2, 33 - sink, 12.5), P(19, 36 - sink, 12)], 10)
        parts = [(tail, False), (leg(-20, 28, -21 + far[0][0], far[0][1], -2), True), (leg(18, 28, 18 + far[1][0], far[1][1], 1), True), (spine, False), (bend([P(17, 38, 11), P(27, 47, 9)]), False),
                 (leg(-24, 28, -25 + near[0][0], near[0][1], -2), True), (leg(21, 28, 21 + near[1][0], near[1][1], 1), True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (5, 6))
        _marks(p, coat, spine)
        _face(p, *P(33, 54 - sink), coat, mood, eyes)
    elif pose in ("sit", "wash", "bat"):
        flick = 6 * max(up, 0)
        tail = bend([P(-10, 7, 5), P(-27, 5, 4.6), P(-40, 7 + flick * .4, 4.2), P(-47, 13 + flick, 3.6)])
        spine = bend([P(-5, 15, 16), P(-1, 30, 13), P(3, 44, 10)], 10)
        parts = [(tail, False), (spine, False), ([P(-12, 5, 5), P(4, 4.6, 4.6)], True), ([P(8, 34, 6.5), P(11, 14, 5), P(12, 4.6, 4.4), P(16, 4.2, 3.8)], True)]
        head, tilt = (6, 61), 0.
        if pose == "wash":
            head, tilt = (9 + 1.5 * up, 57 + 2 * up), .32 + .1 * up
        near = [P(1, 34, 6.5), P(3, 14, 5), P(4, 4.6, 4.4), P(8, 4.2, 3.8)]
        if pose == "bat":
            near = [P(2, 38, 6.5), P(2 + (reach[0] - 2) * .5, 38 + (reach[1] - 38) * .5 - 4, 5), P(*reach, 4.8)]
        elif pose == "wash":
            near = [P(1, 34, 6.5), P(17, 34, 5), P(20, 46 + 4 * up, 5)]
        if pose != "wash":
            parts.append((near, True))
        fur = _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (2, 3, 4))
        if coat in ("tuxedo", "tabby"):
            p.ball(*P(7, 40), 6.5, 1., 1.3)
        _marks(p, coat, spine[:len(spine) * 2 // 3])
        _face(p, *P(*head), coat, mood if pose != "wash" else "shut", eyes, tilt)
        if pose == "wash":
            p.row(near, 0., 1.9); p.row(near, FUR[coat][1] if FUR[coat][1] > .3 else fur)
    elif pose in ("loaf", "sleep"):
        breath = .7 * up
        if pose == "loaf":
            tail = bend([P(-26, 10, 5), P(-30, 5, 4.6), P(-14, 4, 4.2), P(4, 4.6, 3.6)])
            spine = bend([P(-20, 15 + breath, 14.5), P(-2, 17 + breath, 16), P(14, 16 + breath, 14)], 10)
            _body(p, [(spine, False), (tail, False)], coat, (1,)); _marks(p, coat, spine); _face(p, *P(19, 29 + breath), coat, mood, eyes)
        else:                                               # in a ball, with its tail over its nose
            spine = bend([P(-14, 15 + breath, 14.5), P(-2, 19 + breath, 17.5), P(12, 15 + breath, 14)], 10)
            tail = bend([P(-22, 9, 5.4), P(-8, 4.6, 5), P(10, 5, 4.6), P(23, 8, 4)])
            _body(p, [(spine, False)], coat); _marks(p, coat, spine); _face(p, *P(14, 16 + breath), coat, "shut", eyes, .5); _body(p, [(tail, False)], coat)
    elif pose == "crouch":                                  # it's about to
        w = 2.4 * up
        tail = bend([P(-26, 22, 5), P(-40, 18, 4.4), P(-52, 20 + 5 * over, 4), P(-60, 26 + 9 * over, 3.4)])
        spine = bend([P(-20 + w, 21, 14), P(0, 15, 12), P(18, 13, 10.5)], 10)
        parts = [(tail, False), ([P(-22 + w, 14, 9), P(-16, 5, 5), P(-8, 4.4, 4)], True), (spine, False), ([P(17, 10, 7), P(29, 4.6, 4.6), P(35, 4.2, 4)], True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (3,)); _marks(p, coat, spine); _face(p, *P(29, 22), coat, mood, eyes)
    elif pose == "leap":
        rise = 9
        tail = bend([P(-34, 28, 5), P(-48, 26, 4.4), P(-60, 32, 4), P(-70, 30, 3.4)])
        spine = bend([P(-26, 28, 12), P(-2, 33 + rise * .4, 11.5), P(22, 34 + rise, 11)], 10)
        parts = [(tail, False), ([P(-28, 26, 8), P(-42, 16, 5.4), P(-54, 14, 4.4)], True), ([P(24, 38, 7), P(40, 44, 5), P(52, 47, 4.6)], True), (spine, False),
                 ([P(-24, 24, 8), P(-34, 12, 5.4), P(-47, 7, 4.4)], True), ([P(22, 34, 7), P(38, 34, 5), P(50, 37, 4.6)], True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (4, 5)); _marks(p, coat, spine); _face(p, *P(33, 54), coat, mood, eyes, -.15)
    elif pose == "stretch":
        q = .5 - .5 * over
        tail = bend([P(-24, 40, 5), P(-32, 52, 4.4), P(-28, 66, 4), P(-20, 76, 3.4)])
        spine = bend([P(-20, 36, 13), P(-2, 26 - 5 * q, 11.5), P(16, 17 - 3 * q, 10)], 10)
        parts = [(tail, False), (leg(-17, 28, -16, 0, -2), True), (spine, False), (leg(-23, 30, -24, 0, -2), True), ([P(16, 14, 7), P(30 + 6 * q, 6, 5), P(42 + 8 * q, 4.4, 4.2)], True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (3, 4)); _marks(p, coat, spine); _face(p, *P(28 + 3 * q, 27 - 4 * q), coat, "shut" if q > .4 else mood, eyes)
    elif pose == "hang":                                    # its paws are at the floor's height, and the rest is below that
        w = 5 * up
        spine = bend([P(0, -36, 10.5), P(w * .4, -14 - 42, 12), P(w, -72, 13)][::1], 10)
        down = lambda u, v, r: (MID + u, FLOOR + v, r)
        spine = bend([down(0, -58 + 84, 10), down(w * .5, -30 + 76, 12), down(w, 62, 13)], 8)
        tail = bend([down(w, 72, 5), down(w * 2, 84, 4.4), down(w * 2.6 + 6, 94, 4), down(w * 3 + 14, 96, 3.4)][:3])
        parts = [(tail, False), ([down(-8, 24, 6), down(-13, 10, 5), down(-13, 2, 5)], True), ([down(8, 24, 6), down(13, 10, 5), down(13, 2, 5)], True), (spine, False),
                 ([down(w - 7, 66, 7), down(w * 1.4 - 9, 80, 4.6)], True), ([down(w + 7, 66, 7), down(w * 1.4 + 9, 82, 4.6)], True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (4, 5)); _face(p, *down(0, 24, 0)[:2], coat, "wide" if mood == "open" else mood, eyes)
    elif pose in ("back", "roll"):                          # on its back, with its feet up
        w = 4 * up
        spine = bend([P(-20, 14, 14), P(0, 13, 13), P(18, 13, 11)], 10)
        tail = bend([P(-28, 8, 5), P(-42, 5, 4.4), P(-54, 8 + 4 * over, 4), P(-62, 14 + 6 * over, 3.4)])
        parts = [(tail, False), (spine, False), ([P(-24, 20, 7), P(-26 + w, 34, 5), P(-20 + w, 42, 4.4)], True), ([P(-14, 20, 7), P(-12 - w, 34, 5), P(-6 - w, 40, 4.4)], True),
                 ([P(10, 20, 6), P(11 - w, 32, 4.8), P(16 - w, 38, 4.4)], True), ([P(18, 20, 6), P(22 + w, 31, 4.8), P(27 + w, 36, 4.4)], True)]
        _body(p, [(b, pale and FUR[coat][1] > .3) for b, pale in parts], coat, (2, 3, 4, 5))
        _face(p, *P(33, 14), coat, mood, eyes, 2.6 if pose == "back" else 2.2)
    return p.done()


def put(f, x, foot, pose, t=0., way=1, coat="black", mood="open", eyes=(0, 0), reach=(26, 40), times=1.):
    """It, on a picture. t: seconds. times: how many times around in a second. reach is from its feet, forward and up."""
    k = int(t * times * 24) % 24
    if way < 0:
        eyes = -eyes[0], eyes[1]
    ink, mask = look(pose, k, coat, mood, (round(eyes[0]), round(eyes[1])), (round(reach[0]), round(reach[1])))
    if way < 0:
        ink, mask = ink[:, ::-1], mask[:, ::-1]
    stamp(f, ink, mask, x - (MID if way > 0 else WIDE - 1 - MID), foot - FLOOR)


def stamp(f, ink, mask, x, y):
    """Whatever of it is on the screen."""
    x, y = round(x), round(y)
    h, w = f.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + ink.shape[1], w), min(y + ink.shape[0], h)
    if x0 < x1 and y0 < y1:
        part = slice(y0 - y, y1 - y), slice(x0 - x, x1 - x)
        f[y0:y1, x0:x1] = np.where(mask[part], ink[part], f[y0:y1, x0:x1])


def blink(t, seed=0):
    return "shut" if (t + seed * 1.7) % 3.3 < .14 else "open"


# -- the one from 1887 ---------------------------------------------------------------------------

STRIDES = 23


@functools.lru_cache(1)
def _running():
    im = Image.open(os.path.join(DATA, "running_cat.png")).convert("LA")
    w, h = im.width // 6, im.height // 4
    out = []
    for n in range(1, 24):                                  # the first one has some of the floor with it
        c = im.crop((n % 6 * w, n // 6 * h, n % 6 * w + w, n // 6 * h + h))
        g, m = np.asarray(c.getchannel("L"), np.float32) / 255, np.asarray(c.getchannel("A")) > 127
        out.append((bayer(np.clip((g - .1) * 2.1, 0, .9)), m))
    return out


def running(f, x, foot, n, way=1):
    ink, mask = _running()[int(n) % STRIDES]
    if way < 0:
        ink, mask = ink[:, ::-1], mask[:, ::-1]
    stamp(f, ink, mask, x - ink.shape[1] / 2, foot - ink.shape[0] + 8)
