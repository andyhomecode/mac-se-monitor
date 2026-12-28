"""What every game at the NYC Party is made with: a pen, New Yorkers, subway signs, subway tokens and the clock.

A game is a Mini. It's told of every click of a knob (turn: "L" or "R", and -1 or 1) and every press, and that time has gone by (step), and it draws itself.
It says finish(tokens, what to say) when it's over, or the clock does, with time_up(). It can play by itself: bot() is what somebody pretty good would do now."""
import functools
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import art
import cryptids
from paint import plain, wrapped
from screen import H, W, bayer, font

LEAST, MOST = -2, 10                                        # tokens in one game
GUESTS = .25                                                # how often somebody in a game isn't a person (cryptids.py)


class Pen:
    """Draws on a picture with 256 grays, and outlines everything. Grays are 0 to 1, and dots() makes them black and white."""

    def __init__(self, g=1., wide=W, high=H, im=None):
        self.im = im or Image.new("L", (wide, high), int(g * 255))
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"

    @staticmethod
    def g(v):
        return None if v is None else int(min(max(v, 0), 1) * 255)

    def poly(self, pts, g=1., edge=0., w=2):
        self.d.polygon([(round(x), round(y)) for x, y in pts], self.g(g), self.g(edge), w if edge is not None else 0)

    def box(self, x0, y0, x1, y1, g=1., edge=0., w=2, r=0):
        b = round(min(x0, x1)), round(min(y0, y1)), round(max(x0, x1)), round(max(y0, y1))
        if r:
            self.d.rounded_rectangle(b, min(r, (b[2] - b[0]) // 2, (b[3] - b[1]) // 2), self.g(g), self.g(edge), w if edge is not None else 0)
        else:
            self.d.rectangle(b, self.g(g), self.g(edge), w if edge is not None else 0)

    def oval(self, x0, y0, x1, y1, g=1., edge=0., w=2):
        self.d.ellipse((round(min(x0, x1)), round(min(y0, y1)), round(max(x0, x1)), round(max(y0, y1))), self.g(g), self.g(edge), w if edge is not None else 0)

    def disc(self, x, y, r, g=1., edge=0., w=2):
        self.oval(x - r, y - r, x + r, y + r, g, edge, w)

    def line(self, pts, g=0., w=2):
        self.d.line([(round(x), round(y)) for x, y in pts], self.g(g), max(round(w), 1), joint="curve" if w > 2 else None)

    def arc(self, x, y, r, a, b, g=0., w=2):
        """From a to b, in degrees, clockwise from three o'clock."""
        self.d.arc((round(x - r), round(y - r), round(x + r), round(y + r)), a, b, self.g(g), w)

    def cap(self, x0, y0, x1, y1, a, b, g=0., edge=0., w=1):
        self.d.chord((round(x0), round(y0), round(x1), round(y1)), a, b, self.g(g), self.g(edge), w)

    def limb(self, pts, g, w, edge=0., by=2):
        """A thick line with round ends and an outline."""
        for wide, c in ((w + 2 * by, edge), (w, g)):
            self.line(pts, c, wide)
            for x, y in pts:
                self.disc(x, y, (wide - 1) / 2, c, None)

    def say(self, text, x, y, size=24, g=0., align=.5, name="Geneva", style="bold"):
        f = font(size, name, style)
        text = plain(str(text))
        self.d.text((round(x - f.getlength(text) * align), round(y)), text, self.g(g), f)
        return f.getlength(text)

    def loud(self, text, x, y, size=36, g=1., around=0., by=3, **more):
        """Words with a thick line around them, for on top of anything."""
        for a in range(-by, by + 1, max(by // 2, 1)):
            for b in range(-by, by + 1, max(by // 2, 1)):
                if a or b:
                    self.say(text, x + a, y + b, size, around, **more)
        self.say(text, x, y, size, g, **more)

    def bubble(self, text, x, y, tail=None, size=24, most=230, g=1.):
        """What somebody says. x, y: the middle of its top. It stays on the screen."""
        f = font(size, "Geneva", "bold")
        rows = wrapped(text, f, most)
        w, h = max(f.getlength(r) for r in rows) + 24, len(rows) * f.line + 14
        x0 = min(max(x - w / 2, 4), W - 5 - w)
        if tail:
            tx, ty = tail
            bx = min(max(tx, x0 + 22), x0 + w - 22)
            by = y + h - 3 if ty > y + h / 2 else y + 3
            self.poly([(bx - 9, by), (tx, ty), (bx + 9, by)], g)
        self.box(x0, y, x0 + w, y + h, g, r=12)
        if tail:
            self.poly([(bx - 7, by - (3 if ty > y else -3)), (bx + (tx - bx) * .2, by + (ty - by) * .2), (bx + 7, by - (3 if ty > y else -3))], g, None)
        for k, r in enumerate(rows):
            self.say(r, x0 + w / 2, y + 7 + k * f.line, size, 1. if g < .5 else 0.)
        return y + h

    def cairo(self, char, x, y, times=2, flip=False, turn=0):
        """One of Susan Kare's, with its middle there."""
        ink, mask = _cairo(char, times)
        if flip:
            ink, mask = ink[:, ::-1], mask[:, ::-1]
        if turn:
            ink, mask = np.rot90(ink, turn), np.rot90(mask, turn)
        self.paste(ink, mask, x - ink.shape[1] / 2, y - ink.shape[0] / 2)

    def paste(self, ink, mask, x, y):
        self.im.paste(Image.fromarray(np.where(ink, 255, 0).astype(np.uint8)), (round(x), round(y)), Image.fromarray(mask))

    def cryptid(self, who, x, foot, h, do="stand", t=0., way=1, outline=False):
        """Somebody who was never there, as tall as a person of h would be. do: stand, walk or dance."""
        ink, mask = _seen(who, do, int(t * (5 if do == "dance" else 6)) % cryptids.STEPS[do], max(round(h / 5) * 5, 20), way < 0)
        self.im.paste(ink, (round(x - ink.width / 2), round(foot - ink.height + h * 2 / 86)), mask)

    def dots(self):
        return bayer(np.asarray(self.im, np.float32) / 255)


@functools.lru_cache(200)
def _cairo(char, times):
    return art.cairo(char, times)


@functools.lru_cache(300)
def _seen(who, do, k, h, flip):
    ink, mask = cryptids.look(who, do, k)
    if flip:
        ink, mask = ink[:, ::-1], mask[:, ::-1]
    size = round(ink.shape[1] * h / 86), round(ink.shape[0] * h / 86)
    how = Image.NEAREST if h > 80 else Image.BOX
    ink, mask = (Image.fromarray(np.where(a, 255, 0).astype(np.uint8)).resize(size, how) for a in (ink, mask))
    return ink, mask.point(lambda v: 255 if v > 110 else 0)


def ease(k):
    k = min(max(k, 0.), 1.)
    return k * k * (3 - 2 * k)


# -- New Yorkers ---------------------------------------------------------------------------------

HAIR = "short", "afro", "long", "bun", "bald", "mohawk", "curls", "bob", "cap", "beanie", "fedora", "scarf", "turban", "side"


def folk(rng, **have):
    """Somebody. have: whatever's to be a certain way."""
    skin = rng.choice((1., .95, .88, .72, .6, .5, .4))
    return dict(dict(skin=skin, hair=rng.choice(HAIR), dye=rng.choice((0., 0., .1, .3, .6, .9)), glasses=rng.random() < .3, beard=rng.random() < .2, top=rng.choice((0., .2, .45, .7, 1., "stripes", "I")),
                     pants=rng.choice((0., .15, .35, .6)), skirt=rng.random() < .25, bag=rng.random() < .5, shades=rng.random() < .12), **have)


def head(p, x, y, r, who, mood="ok", look=0., tip=0.):
    """A face, to us. r: half as tall as it is. mood: ok, glad, shout, mad, shut, wow. look: to the side, -1 to 1. tip: how far the head leans to one side."""
    if who.get("cryptid"):                                  # from the chest up
        ink, mask = _seen(who["cryptid"], "stand", 0, round(r * 6.4 / 5) * 5, look < 0)
        low = round(ink.height * .52)
        p.im.paste(ink.crop((0, 0, ink.width, low)), (round(x + tip * r - ink.width / 2), round(y + r * 1.75 - low)), mask.crop((0, 0, ink.width, low)))
        return
    skin, hair, dye = who["skin"], who["hair"], who["dye"]
    w = 2 if r > 11 else 1
    line = 0. if skin > .45 else 0.
    x += tip * r
    a, b = r * .82, r
    if hair == "afro":
        p.disc(x, y - r * .35, r * 1.4, dye, 0., w)
    elif hair == "long":
        p.box(x - a * 1.25, y - r * .9, x + a * 1.25, y + r * 1.5, dye, 0., w, r=round(r * .6))
    elif hair == "bob":
        p.box(x - a * 1.3, y - r * 1.05, x + a * 1.3, y + r * .7, dye, 0., w, r=round(r * .7))
    elif hair == "bun":
        p.disc(x, y - r * 1.3, r * .48, dye, 0., w)
    elif hair == "mohawk":
        p.poly([(x + q * r * .2, y - r * (1.9 if k % 2 else 1.15)) for k, q in enumerate(range(-3, 4))] + [(x + r * .5, y - r * .6), (x - r * .5, y - r * .6)], dye, 0., w)
    elif hair == "curls":
        for k in range(9):
            t = math.pi * (1.05 + k / 8 * .9) if k < 9 else 0
            p.disc(x + a * 1.12 * math.cos(t), y + b * 1.02 * math.sin(t), r * .42, dye, 0., w)
        for s in (-1, 1):
            p.disc(x + s * a * 1.1, y + r * .15, r * .38, dye, 0., w); p.disc(x + s * a * 1.05, y + r * .6, r * .32, dye, 0., w)
    elif hair == "scarf":
        p.oval(x - a * 1.25, y - r * 1.2, x + a * 1.25, y + r * 1.35, dye, 0., w)
    for s in (-1, 1):
        if hair not in ("long", "bob", "scarf"):
            p.disc(x + s * a, y + r * .08, r * .2, skin, 0., w)
    p.oval(x - a, y - b, x + a, y + b, skin, 0., w)
    if who.get("beard"):
        p.cap(x - a, y - b, x + a, y + b, 12, 168, dye if dye < .8 else .7, 0., w)
    if hair in ("short", "afro", "bun", "long", "bob", "curls", "side"):
        p.cap(x - a - 1, y - b - 1, x + a + 1, y + b, *((197, 343) if hair != "side" else (180, 330)), dye, 0., w)
    elif hair == "cap":
        p.cap(x - a - 1, y - b * 1.12, x + a + 1, y + b, 192, 348, dye, 0., w); p.oval(x - a * 1.05 + look * r * .3, y - r * .52, x + a * 1.05 + look * r * .3, y - r * .22, dye, 0., w)
    elif hair == "beanie":
        p.cap(x - a - 1, y - b * 1.3, x + a + 1, y + b, 192, 348, dye, 0., w); p.box(x - a - 1, y - r * .58, x + a + 1, y - r * .28, min(dye + .3, 1), 0., w)
        p.disc(x, y - r * 1.35, r * .26, 1., 0., w)
    elif hair == "fedora":
        p.poly([(x - a * .85, y - r * .5), (x - a * .7, y - r * 1.4), (x, y - r * 1.25), (x + a * .7, y - r * 1.4), (x + a * .85, y - r * .5)], dye, 0., w)
        p.oval(x - a * 1.6, y - r * .68, x + a * 1.6, y - r * .34, dye, 0., w)
    elif hair == "hardhat":
        p.cap(x - a * 1.08, y - b * 1.35, x + a * 1.08, y + b * .45, 180, 360, 1., 0., w); p.box(x - r * .13, y - b * 1.42, x + r * .13, y - b * .5, 1., 0., w)
        p.oval(x - a * 1.35, y - r * .62, x + a * 1.35, y - r * .36, 1., 0., w)
    elif hair == "turban":
        p.oval(x - a * 1.2, y - r * 1.5, x + a * 1.2, y - r * .3, dye, 0., w); p.line([(x - a, y - r * .6), (x + a * .3, y - r * 1.4)], 1. - round(dye), w); p.line([(x + a, y - r * .6), (x - a * .3, y - r * 1.4)], 1. - round(dye), w)
    ex, ey, q = r * .36, y + r * .02, look * r * .17
    big = r > 15
    for s in (-1, 1):
        cx = x + s * ex + q * .8
        if who.get("shades"):
            p.box(cx - r * .28, ey - r * .17, cx + r * .28, ey + r * .17, 0., 0., 1, r=2 if big else 0)
        elif mood == "shut":
            p.line([(cx - r * .18, ey), (cx + r * .18, ey)], line, w)
        elif big:
            e = r * (.25 if mood == "wow" else .19)
            p.oval(cx - e, ey - e * 1.2, cx + e, ey + e * 1.2, 1., 0., max(w - 1, 1))
            p.disc(cx + q * .55, ey, max(r * .09, 1.6), 0., None)
        else:
            p.disc(cx, ey, max(r * .11, 1), line, None)
        if mood == "mad":
            p.line([(cx - s * r * .2, ey - r * .16), (cx + s * r * .24, ey - r * .38)], line, w + big)
        elif big and mood != "shut":
            up = r * (.5 if mood == "wow" else .36)
            p.line([(cx - r * .2, ey - up), (cx + r * .2, ey - up)], line if dye > .5 else dye, w)
    if who.get("glasses") and not who.get("shades"):
        for s in (-1, 1):
            p.disc(x + s * ex + q * .8, ey, r * .31, None, 0., w)
        p.line([(x - r * .08 + q, ey), (x + r * .08 + q, ey)], 0., w)
    elif who.get("shades"):
        p.line([(x - a, ey - r * .1), (x + a, ey - r * .1)], 0., w)
    if r > 9:
        p.line([(x + q, ey + r * .12), (x + q + r * .1, ey + r * .32), (x + q - r * .06, ey + r * .33)], line, max(w - 1, 1))
    my = y + r * .58
    lip = 0. if skin > .3 and not (who.get("beard") and dye < .3) else 1.
    if mood in ("shout", "wow"):
        p.oval(x + q - r * .24, my - r * .14, x + q + r * .24, my + r * (.26 if mood == "shout" else .2), 0., lip, 1)
    elif mood == "glad":
        p.cap(x + q - r * .36, my - r * .3, x + q + r * .36, my + r * .24, 10, 170, 1., 0., max(w - 1, 1))
    elif mood == "mad":
        p.arc(x + q, my + r * .22, r * .26, 200, 340, lip, w)
    else:
        p.line([(x + q - r * .2, my), (x + q + r * .2, my)], lip, w)


def nape(p, x, y, r, who):
    """The same head from behind."""
    skin, hair, dye = who["skin"], who["hair"], who["dye"]
    w, a, b = 2 if r > 11 else 1, r * .82, r
    head(p, x, y, r, dict(who, glasses=False, shades=False, beard=False), "shut")
    if hair in ("bald", "mohawk"):
        p.oval(x - a, y - b, x + a, y + b, skin, 0., w); p.arc(x, y + r * .3, r * .5, 40, 140, 0., 1)
        if hair == "mohawk":
            p.box(x - r * .22, y - r * 1.5, x + r * .22, y + r * .6, dye, 0., w)
    elif hair in ("cap", "beanie", "fedora", "turban"):     # what comes out under it
        p.cap(x - a, y - b, x + a, y + b, -14, 194, .15, 0., w)
    else:
        p.oval(x - a - 1, y - b - 1, x + a + 1, y + b * .86, dye, 0., w)


def _shirt(p, pts, top, w, u, x, y):
    p.poly(pts, 1. if isinstance(top, str) else top, 0., w)
    if top == "stripes":
        (x0, y0), (x1, _), (x2, y2), (x3, _) = pts[:4] if len(pts) == 4 else (pts[0], pts[1], pts[2], pts[-1])
        for k in range(1, 5):
            q = k / 5
            p.line([(x0 + (x3 - x0) * q + w, y0 + (y2 - y0) * q), (x1 + (x2 - x1) * q - w, y0 + (y2 - y0) * q)], 0., max(2.4 * u, 1))
    elif top == "I" and u > .9:                             # the T-shirt that everybody has
        p.say("I", x - 5 * u, y - 5, 10, 0., .5, "New York")
        p.disc(x + 1.5 * u, y, 2.6 * u, 0., None); p.disc(x + 5.5 * u, y, 2.6 * u, 0., None); p.poly([(x - .8 * u, y + 1), (x + 8 * u, y + 1), (x + 3.5 * u, y + 6 * u)], 0., None)


def front(p, x, foot, h, who, step=None, arms=None, mood="ok", look=0., sway=0., hold=None):
    """Somebody facing us, h tall. step: seconds of walking this way. arms: where their hands are, from the middle of the chest, in hundredths of h: ((left x, y), (right x, y)). sway: hips to one side."""
    u, w = h / 100, 2 if h > 80 else 1
    P = lambda a, b: (x + a * u, foot - b * u)
    if who.get("cryptid"):
        p.cryptid(who["cryptid"], x, foot, h, "stand" if step is None else "dance", step or 0.)
        return hold(P, -12) if hold and who["cryptid"] in ("bigfoot", "yeti") else None                                     # they can carry things, and wear a hat
    a = 0 if step is None else math.sin(step * 7)
    bob = 0 if step is None else abs(a) * 1.2
    lift = max(a, 0) * 6, max(-a, 0) * 6
    pants = who["pants"]
    s = sway * 6
    for k, side in enumerate((-1, 1)):
        up = lift[k]
        p.limb([P(side * 5 + s, 46 + bob), P(side * 6.5 + s * .5, 24 + up * .6), P(side * 7, 5 + up)], who["skin"] if who.get("skirt") else pants, 7.5 * u if not who.get("skirt") else 5 * u, 0., w)
        p.oval(*P(side * 7 - 5, 5 + up), *P(side * 7 + 5, 0 + up * .8), 0., 0., 1)
    if who.get("skirt"):
        p.poly([P(-9 + s, 48 + bob), P(9 + s, 48 + bob), P(14 + s, 26 + bob), P(-14 + s, 26 + bob)], pants, 0., w)
    top = who["top"]
    sleeve = 1. if isinstance(top, str) else top
    arms = arms or ((-17, 44 + 4 * a), (17, 44 - 4 * a))
    for side, (hx, hy) in zip((-1, 1), arms):
        ex, ey = (side * 13 + hx) / 2 + side * 3.5, (70 + hy) / 2 - 1
        p.limb([P(side * 11.5, 70 + bob), P(ex, ey + bob), P(hx, hy + bob)], sleeve, 5.4 * u, 0., w)
        p.disc(*P(hx, hy + bob), 3.8 * u, who["skin"], 0., w)
    q = P(0, 62 + bob)
    _shirt(p, [P(-13, 75 + bob), P(13, 75 + bob), P(10 + s, 44 + bob), P(-10 + s, 44 + bob)], top, w, u, *q)
    p.box(*P(-3.6, 78 + bob), *P(3.6, 73 + bob), who["skin"], None)
    head(p, *P(0, 87 + bob), 12 * u, who, mood, look, sway * .25)
    if hold:
        hold(P, bob)


def side(p, x, foot, h, who, way=1, step=0., speed=7., arms=None, mood="ok", lean=0., legs=None):
    """Somebody from the side, walking (step: seconds of it). legs: how far each is ahead, -1 to 1, instead. arms: like front()'s, one hand or two."""
    u, w = h / 100, 2 if h > 80 else 1
    P = lambda a, b: (x + way * (a + lean * (b / 10)) * u, foot - b * u)
    if who.get("cryptid"):
        p.cryptid(who["cryptid"], x, foot, h, "walk", step * speed / 7, way)
        return P
    a = math.sin(step * speed)
    legs = legs or (a, -a)
    ups = max(math.cos(step * speed), 0) * 7, max(-math.cos(step * speed), 0) * 7
    bob = 1.4 * abs(math.cos(step * speed))
    top = who["top"]
    sleeve = 1. if isinstance(top, str) else top
    order = (1, 0)

    def leg(k):
        f, up = legs[k] * 17, ups[k] if legs else 0
        knee = f * .5 + 3 + up * .7
        p.limb([P(0, 46 + bob), P(knee, 25 + up * .7), P(f - (2 if f < 0 else 0), 5 + up)], (who["skin"] if who.get("skirt") else who["pants"]) * (.75 if k else 1), 7 * u, 0., w)
        tx, ty = P(f, 0 + up)
        p.oval(tx - way * 3.5 * u, ty - 5 * u, tx + way * 9 * u, ty, 0., 0., 1)

    def arm(k):
        hx, hy = (arms[min(k, len(arms) - 1)] if arms else (-legs[k] * 15 + 2, 45 + 2 * abs(legs[k])))
        p.limb([P(0, 70 + bob), P(hx * .45 - (2.5 if not arms else -1), (70 + hy) / 2 - 3 + bob), P(hx, hy + bob)], sleeve * (.8 if k else 1), 5.2 * u, 0., w)
        p.disc(*P(hx, hy + bob), 3.6 * u, who["skin"], 0., w)
    arm(1); leg(1); leg(0)
    if who.get("skirt"):
        p.poly([P(-7, 48 + bob), P(8, 48 + bob), P(13, 27 + bob), P(-12, 27 + bob)], who["pants"], 0., w)
    _shirt(p, [P(-8, 75 + bob), P(8, 75 + bob), P(8, 44 + bob), P(-8, 44 + bob)][::1 if way > 0 else 1] if way > 0 else [P(8, 75 + bob), P(-8, 75 + bob), P(-8, 44 + bob), P(8, 44 + bob)], top if top != "I" else 1., w, u, *P(0, 60))
    p.box(*P(-3, 79 + bob), *P(3, 73 + bob), who["skin"], None)
    head(p, *P(2, 87 + bob), 12 * u, who, mood, way * 1.7)
    arm(0)
    return P


# -- signs ---------------------------------------------------------------------------------------


@functools.lru_cache(4)
def hand(flip=False):
    """The one from Cairo that points."""
    ink, mask = art.cairo("p", 2)
    return (ink[:, ::-1], mask[:, ::-1]) if flip else (ink, mask)


@functools.lru_cache(20)
def token(r, k=0):
    """A New York subway token of 1986, with the steel bull's-eye, turning around. k: 0 to 7. (ink, mask)"""
    p, m = Pen(0., 2 * r + 3, 2 * r + 3), Pen(0., 2 * r + 3, 2 * r + 3)
    c, wide = r + 1, max(r * abs(math.cos(k * math.pi / 8)), 2.5)
    m.oval(c - wide, 1, c + wide, 2 * r + 1, 1., None)
    p.oval(c - wide, 1, c + wide, 2 * r + 1, .62, 0., 2 if r > 9 else 1)
    if wide > r * .3:
        q = wide / r
        if r > 14:
            p.oval(c - wide + 3 * q, 4, c + wide - 3 * q, 2 * r - 2, None, 0., 1)
        s = .5 if r > 14 else .56
        p.oval(c - wide * s, c - r * s, c + wide * s, c + r * s, 1., 0., 2 if r > 14 else 1)
        if r >= 30:
            for n, letter in enumerate("NYC"):
                p.say(letter, c + (n - 1) * 9 * q + 1, c - 8, 12, 0., .5, "Geneva")
            for word, base in (("NEW YORK", -90), ("GOOD FOR ONE FARE", 90)):
                for n, letter in enumerate(word):
                    a = math.radians(base + (n - (len(word) - 1) / 2) * (13 if base < 0 else -9.5))
                    p.d.point([(round(c + wide * .76 * math.cos(a) + u), round(c + r * .76 * math.sin(a) + v)) for u in range(-1, 2) for v in range(-1, 2) if (n + u * v + u) % 3], 0)
        else:
            p.line([(c - wide * s * .5, c - r * s * .5), (c, c), (c + wide * s * .5, c - r * s * .5)], 0., 1); p.line([(c, c), (c, c + r * s * .55)], 0., 1)
    return p.dots(), np.asarray(m.im) > 0


def bullet(p, x, y, r, letter, g=1.):
    """A train's letter in its circle, white on black."""
    p.disc(x, y, r, g, None)
    p.say(letter, x + 1, y - {24: 14, 36: 21, 48: 29, 18: 11, 12: 8}.get(size := 48 if r > 26 else 36 if r > 19 else 24 if r > 13 else 18, 11), size, 1 - round(g), .5)


def knob(p, x, y, r, t, turns, presses, used=True):
    """One of the two, seen from the front."""
    push = 4 * max(math.sin(t * 6), 0) if presses and (not turns or t % 2.2 > 1.3) else 0
    a = 1.1 * math.sin(t * 3.6) - 1.57 if turns and not push else -1.57
    if not used:
        for k in range(0, 360, 20):
            p.arc(x, y, r, k, k + 9, .55, 2)
        return
    p.disc(x, y, r - push / 2, 1., None); p.disc(x, y, r - 5 - push / 2, .75 if push < 1 else .45, 0., 2)
    for k in range(24):
        q = a + k * math.pi / 12
        p.line([(x + (r - 4 - push / 2) * math.cos(q), y + (r - 4 - push / 2) * math.sin(q)), (x + (r - push / 2) * math.cos(q), y + (r - push / 2) * math.sin(q))], 0., 2)
    p.line([(x + r * .3 * math.cos(a), y + r * .3 * math.sin(a)), (x + r * .72 * math.cos(a), y + r * .72 * math.sin(a))], 0., 5)
    if turns and not push:
        for way in (-1, 1):
            q = r + 11
            p.arc(x, y, q, *((-150, -100) if way < 0 else (-80, -30)), 1., 4)
            e = math.radians(-155 if way < 0 else -25)
            tx, ty = x + q * math.cos(e), y + q * math.sin(e)
            p.poly([(tx - way * 9, ty - 4), (tx + way * 7, ty - 5), (tx + way * 1, ty + 10)], 1., None)
    if push > 1:
        for k in range(8):
            q = k * math.pi / 4 + .39
            p.line([(x + (r + 6) * math.cos(q), y + (r + 6) * math.sin(q)), (x + (r + 13) * math.cos(q), y + (r + 13) * math.sin(q))], 1., 3)


# -- a game --------------------------------------------------------------------------------------


class Mini:
    letter, title, goal = "A", "", ""
    left = right = ""                                       # what turning each does, in a word or two. Empty: nothing
    push = ""                                               # and what a press does. on: which knobs can be
    on = "R"
    usual = None                                            # how long it nearly always takes, if that's a lot less
    clock = True                                            # whether the time that's left shows
    months = tuple(range(1, 13))                            # when it's in season
    seconds, lead, after = 5., 0., 1.8                      # how long it's on. lead: a look at it first. after: what became of it
    closing = 4.4                                           # and how long the picture at the very end is (endings.py)

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.t, self.over, self.tokens, self.says = 0., None, 0, ""
        self.acted = 0.                                     # when the bot last did something
        self.setup()
        self.visitor = cryptids.deal() if not cryptids.hiding and self.rng.random() < GUESTS else None
        if self.visitor and self.guests():                  # one of these people isn't
            self.rng.choice(self.guests())["cryptid"] = self.visitor

    def setup(self):
        pass

    def guests(self):
        """Whoever in here might be a cryptid, if there's one in tonight's game. With nobody, draw() can put the visitor somewhere."""
        return []

    def turn(self, which, way):
        pass

    def press(self, which):
        pass

    def step(self, dt):
        pass

    def draw(self, p):
        pass

    def bot(self):
        """[("turn", "R", 1), ("press", "R")]: what it does now, if anything."""
        return []

    def time_up(self):
        self.finish(0, "Time\u2019s up!")

    def finish(self, tokens, says):
        """It's over. Fewer than none, and they're taken away from the others."""
        if self.over is None:
            self.over, self.tokens, self.says = self.t, min(max(round(tokens), LEAST), MOST), says

    # -- what the party calls

    @property
    def left_s(self):
        return max(self.seconds - self.t, 0)

    def tick(self, dt):
        self.t += dt
        if self.over is None and self.t >= self.seconds:
            self.time_up()
        self.step(dt)

    def does(self, what, which, way=0):
        if self.over is None:
            self.turn(which, way) if what == "turn" else self.press(which)

    def every(self, seconds):
        """For a bot: true, that often."""
        if self.t - self.acted >= seconds:
            self.acted = self.t
            return True
        return False


def toward(now, goal, step=1):
    """Which way to turn, or 0."""
    return 0 if abs(goal - now) < step / 2 else 1 if goal > now else -1
