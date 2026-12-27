"""In the subway: closing the doors on somebody, jumping the turnstile, and taking up three seats."""
import math

from minigames.kit import Mini, ease, folk, front, head, side, toward
from screen import H, W


def tiles(p, y0, y1, g=.94, wide=26, high=13, dx=0):
    """A station's wall."""
    p.box(-2, y0, W + 2, y1, g, None)
    for k, y in enumerate(range(int(y0), int(y1) + 1, high)):
        p.line([(0, y), (W, y)], .62, 1)
        for x in range(-int(dx) % wide - wide + (k % 2) * wide // 2, W + wide, wide):
            p.line([(x, y), (x, min(y + high, y1))], .62, 1)


class Conductor(Mini):
    letter, title, goal = "F", "Closing Doors", "He\u2019s running for the train. Shut the doors in his face."
    right, seconds, after = "Close doors", 7.5, 2.2
    PULL = (0, 0), (.35, .2), (.6, .02), (1., .4), (1.3, .16), (1.75, .62), (1.95, .45), (2.4, 1), (2.8, 1)                 # when, and how far he gets them open
    DOOR, HALF, RUNS = 196, 64, 250

    def setup(self):
        self.grip = None                                    # when he got his hands in, and how far they were closed
        self.c, self.shut = 0., None                        # how far they're closed, and how far off he was
        self.x, self.speed = 640., self.rng.uniform(125, 215)
        self.who = folk(self.rng, skirt=False, hair=self.rng.choice(("short", "cap", "fedora", "afro", "side")))
        self.boss = folk(self.rng, hair="cap", dye=.15, beard=self.rng.random() < .5, shades=True)
        self.riders = [folk(self.rng) for _ in range(2)]
        self.aim = self.rng.gauss(52, 30)                   # how close the bot lets him get

    def guests(self):
        return [self.who, *self.riders]

    def turn(self, which, way):
        if which == "R" and self.grip:                      # it's no use, but one can lean on it
            self.lean = self.t
        elif which == "R":
            self.c = min(max(self.c + way * .125, 0), 1)
            if self.c == 1:
                far = self.x - self.DOOR
                self.shut = far
                self.finish(max(11 - far / 24, 1), "In his face!" if far < 75 else "So close!" if far < 150 else "He\u2019ll live" if far < 260 else "Too easy")

    def step(self, dt):
        if self.over is None and self.grip:
            t, c = self.t - self.grip[0], self.grip[1]
            for (a, u), (b, v) in zip(self.PULL, self.PULL[1:]):
                if a <= t < b:
                    self.c = c * (1 - (u + (v - u) * ease((t - a) / (b - a))))
            if self.t - self.lean < .15 and t < 2.2:
                self.c = min(self.c + .08, .95)
            if t >= self.PULL[-1][0]:
                self.c, self.held = 0., True
                self.finish(-2, "He pulled it open!")
        elif self.over is None:
            rush = 1.25 if self.x - self.DOOR < 170 else 1
            self.x -= self.speed * rush * dt
            if self.x <= self.DOOR + 34:
                if self.c > .4:
                    self.grip, self.lean, self.x = (self.t, self.c), -9., self.DOOR
                else:
                    self.held = False
                    self.finish(-2, "He got on!")
        elif self.shut is None:                             # he's on
            self.c = max(self.c - dt * 5, 0) if self.held else self.c
            self.x = max(self.x - dt * 70, self.DOOR + 4)
        else:
            self.x = max(self.x - self.speed * dt, self.DOOR + 58)

    def bot(self):
        eta = (self.x - self.DOOR - 34 - max(self.aim, -4)) / self.speed / (1.25 if self.x < self.DOOR + 230 else 1)
        if self.grip:
            return [("turn", "R", 1)] if self.every(.3) else []
        return [("turn", "R", 1)] if eta < (1 - self.c) * 8 / 14 and self.every(1 / 14) else []

    def _wrestle(self, p, t):
        """Him against two tons of door. He's going to Coney Island."""
        hard = 1 if t < 2.2 else 0
        x = self.DOOR + hard * 3 * math.sin(t * 47)
        foot, h = 316 - 44 * ease((t - 2.2) / .6), 200
        wide = self.HALF * (1 - self.c) / h * 100
        y = 80 + 4 * math.sin(t * 9)
        sway = math.sin(t * 5) * hard
        front(p, x, foot + 2 * hard * math.sin(t * 31), h, self.who, None, ((-max(wide, 9) - 2, y), (max(wide, 9) + 2, y - 5)), ("mad", "shut", "shout")[int(t * 3) % 3] if hard else "glad", .5 * math.sin(t * 7), sway)
        if hard:
            for k in range(5):                              # sweat
                q = (t * 1.7 + k * .37) % 1
                s = -1 if k % 2 else 1
                a, b = x + s * (28 + 46 * q), foot - h * .93 - 34 * q + 74 * q * q + k * 5
                p.poly([(a, b - 8), (a + 5, b + 1), (a, b + 6), (a - 5, b + 1)], 1., 0., 2)
            for s in (-1, 1):                               # and the doors don't like it
                u = x + s * (self.HALF * (1 - self.c) + 20)
                for k in range(3):
                    p.line([(u + s * 6, 176 + k * 12), (u + s * (16 + 7 * abs(math.sin(t * 20 + k))), 172 + k * 14)], 0., 3)
            word = ("NNGH!", "HRRRK!", "GNNNN!")[min(int(t / .75), 2)]
            p.loud(word, 380 + 3 * math.sin(t * 40), 190, 48, 1., 0., 5)

    def draw(self, p):
        p.box(0, 0, W, H, .35, None)
        p.box(-4, 34, W + 4, 262, .84); p.box(-4, 34, W + 4, 48, .1)
        for y in range(196, 258, 7):
            p.line([(0, y), (W, y)], .55, 1)
        pull = self.t - self.grip[0] if self.grip and self.over is None else None
        a, b, top = self.DOOR - self.HALF, self.DOOR + self.HALF, 58
        p.box(a - 6, top - 6, b + 6, 270, .7); p.box(a, top, b, 268, 1., None)
        for n, w in enumerate(self.riders):
            front(p, self.DOOR - 34 + n * 68, 262, 176, w, None, None, "wow" if self.over and self.shut and self.shut < 80 or pull is not None else "ok", .8 if pull is None else (.8, -.8)[n])
        p.line([(self.DOOR, top), (self.DOOR, 100)], .3, 3)
        on = self.over is not None and self.shut is None and self.x < self.DOOR + 30
        him = "shout" if self.shut is None else "mad"
        if on:
            front(p, self.x, 268, 190, self.who, None, ((-26, 88), (26, 88)), "glad")
        for s in (-1, 1):                                   # the doors
            x0 = self.DOOR + s * self.HALF * (2 - self.c)
            x1 = self.DOOR + s * self.HALF * (1 - self.c)
            p.box(x0, top, x1, 268, .9); lo, hi = min(x0, x1), max(x0, x1)
            p.box(lo + 14, top + 18, hi - 14, top + 104, .3, 0., 2, r=6)
            p.line([(lo + 20, top + 60), (lo + 34, top + 30)], .8, 2)
            p.box(x1 - 3, top, x1 + 3, 268, .1, None)
        p.box(-4, 34, a - 6, 262, .84); p.box(b + 6, 34, 372, 262, .84)              # what they slide behind
        for y in range(206, 258, 7):
            p.line([(0, y), (a - 8, y)], .55, 1); p.line([(b + 8, y), (W, y)], .55, 1)
        p.box(280, 76, 352, 166, .25, 0., 3, r=8); p.line([(290, 140), (318, 90)], .7, 3)
        p.box(372, 34, W + 4, 262, .84); p.box(384, 76, 500, 166, .25, 0., 3, r=8); p.line([(396, 140), (424, 90)], .7, 3)
        p.box(18, 66, 104, 160, .97, 0., 3, r=8)            # and somebody who's enjoying it
        head(p, 62, 118, 34, self.boss, "glad" if self.shut is not None else "wow" if self.over else "mad" if self.grip else "ok", 1)
        p.box(388, 40, 496, 66, 0.); p.say("F CONEY I", 442, 43, 18, 1.); p.box(34, 152, 92, 160, .1); p.box(18, 160, 104, 168, .7)
        p.box(0, 262, W, H, .62, None); p.line([(0, 262), (W, 262)], 0., 3); p.box(0, 268, W, 282, 1.); p.line([(0, 275), (W, 275)], .5, 1)
        if pull is not None:
            self._wrestle(p, pull)
        elif not on:
            near = self.shut is not None and self.x <= self.DOOR + 60
            side(p, self.x, 330, 208, self.who, -1, self.t, 13 if not near else 0, [(20, 92), (22, 88)] if near and int(self.t * 8) % 2 else [(24, 96), (20, 78)] if near else None, him, .35 if not near else 0)
        if pull is not None:
            if pull > .5:
                p.bubble("Sir! Let go of the doors!", 196, 14, (92, 96), 18, 250)
        elif self.over is None or self.shut is not None:
            if self.t < 2.2 or self.over:
                p.bubble("Stand clear of the closing doors, please" if self.over is None else "Another train is right behind us", 196, 14, (92, 96), 18, 250)


class Turnstile(Mini):
    letter, title, goal = "J", "Turnstile Hop", "The train\u2019s here, and you\u2019re out of tokens."
    push, seconds, after = "Jump!", 7., 2.6
    ME, SPEED, JUMP = 150, 250, .62

    def setup(self):
        self.far = self.rng.uniform(430, 800)               # to the turnstile
        self.up = None                                      # when they jumped
        self.fell = None
        self.who = folk(self.rng, skirt=False, bag=True)
        self.clerk = folk(self.rng, glasses=True)
        self.aim = self.rng.gauss(88, 17)
        self.gone = 0.

    def guests(self):
        return [self.clerk]

    def press(self, which):
        if self.up is None:
            self.up, self.at = self.t, self.far

    def _high(self):
        if self.up is None or self.t - self.up > self.JUMP:
            return 0
        return 74 * math.sin((self.t - self.up) / self.JUMP * math.pi)

    def step(self, dt):
        if self.fell is None:
            self.far -= self.SPEED * dt * (1 if self.far > -330 else 0)
        if self.over is None and self.fell is None and abs(self.far) < 24 and self._high() < 44:
            self.fell = self.t
            self.finish(0, "Ow." if self.up is None else "Too soon!" if self.at > 90 else "Too late!")
        elif self.over is None and self.far < -26:
            miss = abs(self.at - 80)
            self.finish(max(10 - miss / 6, 1), "Made it!")
        if self.over is not None:
            self.gone += dt

    def bot(self):
        return [("press", "R")] if self.far <= self.aim and self.up is None else []

    def draw(self, p):
        away = 480 - self.far                               # how far it's scrolled
        tiles(p, 0, 250, dx=away)
        p.box(0, 34, W, 60, .2, None); p.line([(0, 34), (W, 34)], 0., 2); p.line([(0, 60), (W, 60)], 0., 2)
        for n in range(-1, 5):                              # the station's name, in the tiles
            x = n * 300 - away * 1. % 300
            p.box(x + 20, 76, x + 190, 112, .15, 0., 2); p.box(x + 25, 81, x + 185, 107, None, 1., 2); p.say("ESSEX ST", x + 105, 80, 24, 1.)
        for n in range(-1, 6):
            x = n * 210 - (away * 1.) % 210 + 40
            p.box(x, 16, x + 22, 252, .55); p.line([(x + 6, 18), (x + 6, 250)], .9, 2)
        p.box(0, 250, W, H, .75, None); p.line([(0, 250), (W, 250)], 0., 3)
        for n in range(-2, 9):
            x = n * 90 - away * 1.15 % 90
            p.line([(x + 60, 252), (x, H)], .5, 1)
        # the booth, and the train past the turnstiles
        bx = self.ME + self.far - 250
        p.box(bx, 110, bx + 130, 262, .4); p.box(bx + 12, 124, bx + 118, 200, .95); head(p, bx + 64, 168, 26, self.clerk, "ok" if self.up is None and self.over is None else "wow", .6)
        p.box(bx + 12, 200, bx + 118, 206, .1); p.box(bx + 26, 212, bx + 104, 234, 1.); p.say("TOKENS", bx + 65, 212, 14, 0.)
        made = self.over is not None and self.fell is None
        leaves = max(self.gone - (1.3 if made else .7), 0)
        tx = self.ME + self.far + 190 + 420 * leaves * leaves
        p.box(tx, 70, tx + 900, 258, .85)
        for n in range(4):
            x = tx + 24 + n * 220
            shut = 1 if n else ease((self.gone - (.9 if made else .3)) / .35)
            p.box(x, 92, x + 86, 256, 1.); front(p, x + 58, 254, 140, self.clerk | dict(hair="bob", glasses=False), None) if n == 0 and not shut else None
            for s in (0, 1):
                w = 43 * (shut if n == 0 else 1)
                p.box(*(x, 92, x + w, 256) if s == 0 else (x + 86 - w, 92, x + 86, 256), .7)
                if w > 30:
                    p.box(*(x + 8, 104, x + w - 8, 170) if s == 0 else (x + 94 - w, 104, x + 78, 170), .25, 0., 2, r=5)
            p.box(x + 104, 104, x + 202, 168, .25, 0., 2, r=6)
        p.box(tx, 70, tx + 900, 84, .1, None)
        # the turnstiles: the far one, us, the near one
        self._stile(p, self.ME + self.far + 14, 296, .8)
        y = 318 - self._high()
        if made and self.gone > .75:
            pass                                            # on the train
        elif self.fell is not None:
            k = ease((self.t - self.fell) / .45)
            a = self.ME + 40 * k
            if k < .5:
                side(p, a, 318, 196, self.who, 1, 0, 0, [(26, 80), (28, 70)], "wow", 1.4 * k, (-.9, -.3))
            else:
                self._flat(p, a + 50, 322)
        else:
            run = made and self.gone > .1
            side(p, self.ME + ((tx + 40 - self.ME) * min(self.gone, .75) / .75 if made else 0), y, 196, self.who, 1, self.t, 14, [(30, 92), (-24, 92)] if self._high() else None, "shout" if self._high() else "ok", .4, (.9, .7) if self._high() else None)
        self._stile(p, self.ME + self.far - 14, 334, 1.)

    @staticmethod
    def _stile(p, x, foot, g):
        p.box(x - 26, foot - 96, x + 26, foot, g, 0., 3, r=5); p.box(x - 26, foot - 96, x + 26, foot - 84, .3, 0., 2)
        p.box(x - 8, foot - 74, x + 8, foot - 62, .1); p.disc(x, foot - 44, 9, .5)
        p.limb([(x, foot - 44), (x - 34, foot - 52)], .95, 6)
        p.limb([(x, foot - 44), (x + 16, foot - 18)], .95, 6)

    def _flat(self, p, x, foot):
        w = self.who
        top = 1. if isinstance(w["top"], str) else w["top"]
        p.limb([(x - 100, foot - 12), (x - 60, foot - 14), (x - 20, foot - 14)], w["pants"], 15); p.limb([(x - 96, foot - 26), (x - 60, foot - 16), (x - 20, foot - 14)], w["pants"], 15)
        p.oval(x - 114, foot - 34, x - 98, foot - 16, 0.); p.oval(x - 116, foot - 18, x - 100, foot, 0.)
        p.box(x - 24, foot - 30, x + 42, foot - 2, top, 0., 2, r=8)
        p.limb([(x + 36, foot - 8), (x + 74, foot - 4), (x + 96, foot - 6)], top, 10); p.disc(x + 98, foot - 6, 7, w["skin"])
        head(p, x + 62, foot - 24, 23, w, "shut")
        for k in range(4):
            a = self.t * 4 + k * 1.57
            p.cairo("8", x + 62 + 40 * math.cos(a), foot - 62 + 9 * math.sin(a), 1)


BETWEEN = "lady", "bags", "snake", "box", "dog", "child", "cello", "pizza", "plant"
SAYS = dict(lady="Young man!", bags="My eggs!", snake="Hisssss", box="Yo! My tape!", dog="Grrrr", child="MOMMY!", cello="That\u2019s a 1740!", pizza="My pie!", plant="Watch the fern!")


def seated(p, x, seat, who, mood="ok", look=0., knees=(-20, 20), h=190, hands=None):
    """Somebody on a bench, from the front. knees: where they are, to the left and right. Each foot's under its knee."""
    if who.get("cryptid"):
        return p.cryptid(who["cryptid"], x, seat + 92, h)
    u = h / 100
    top = who["top"]
    sleeve = 1. if isinstance(top, str) else top
    body = seat - 6
    p.poly([(x - 13 * u, body - 34 * u), (x + 13 * u, body - 34 * u), (x + 11 * u, body + 4), (x - 11 * u, body + 4)], sleeve)
    if top == "stripes":
        for k in range(1, 6):
            p.line([(x - 12 * u, body - 34 * u + k * 6 * u), (x + 12 * u, body - 34 * u + k * 6 * u)], 0., 4)
    p.box(x - 4 * u, body - 38 * u, x + 4 * u, body - 32 * u, who["skin"], None)
    for s, k in zip((-1, 1), knees):
        p.limb([(x + s * 6 * u, seat - 2), (x + k, seat + 20)], who["pants"], 9 * u)
        p.limb([(x + k, seat + 20), (x + k + s * 2, seat + 88)], who["pants"], 8 * u)
        p.oval(x + k + s * 2 - 11, seat + 82, x + k + s * 2 + 11, seat + 98, 0.)
        p.disc(x + k, seat + 18, 5.2 * u, who["pants"])
    hands = hands or ((knees[0] * .8, 12), (knees[1] * .8, 12))
    for s, (hx, hy) in zip((-1, 1), hands):
        p.limb([(x + s * 12 * u, body - 30 * u), (x + s * 17 * u, body - 12 * u), (x + hx, seat + hy)], sleeve, 5.4 * u)
        p.disc(x + hx, seat + hy, 4 * u, who["skin"])
    head(p, x, body - 47 * u, 12.5 * u, who, mood, look)


class Manspread(Mini):
    letter, title, goal = "6", "Manspread", "Take up all the room there is. Touch nobody."
    left, right, push, seconds, after = "His knees", "His knees", "Done", 6., 2.
    A, B, MID, STEP = 96, 416, 256, 9

    def setup(self):
        r = self.rng
        self.what = r.choice(BETWEEN)
        base = dict(lady=(46, 46), bags=(74, 74), snake=(52, 52), box=(62, 62), dog=(44, 60), child=(40, 68), cello=(58, 44), pizza=(70, 70), plant=(56, 48))[self.what]
        self.room = [b + r.randrange(-3, 7) for b in base]
        self.open = [0, 0]                                  # clicks
        self.guys = [folk(r, skirt=False, beard=r.random() < .6, hair=r.choice(("cap", "short", "bald", "beanie", "side")), top=r.choice((0., .3, .8, "stripes"))) for _ in range(2)]
        self.mid = folk(r, hair="bun", dye=.95, glasses=True, skirt=True, shades=False, beard=False) if self.what == "lady" else folk(r, beard=False, shades=self.what == "box")
        self.hit = None
        self.aim = [int(self._room(k) // self.STEP) - (r.random() < .3) for k in (0, 1)]
        if r.random() < .12:
            self.aim[r.randrange(2)] += 2

    def guests(self):
        return [self.mid]

    def _room(self, k):
        """From where his knee is when it's shut, to whoever's there."""
        return self.MID - self.room[0] - (self.A + 34) if k == 0 else (self.B - 34) - (self.MID + self.room[1])

    def _gap(self, k):
        return self._room(k) - self.open[k] * self.STEP

    def turn(self, which, way):
        k = 0 if which == "L" else 1
        self.open[k] = max(self.open[k] + way, 0)
        if self._gap(k) < 0:
            self.hit = k
            self.finish(0, SAYS[self.what])

    def press(self, which):
        gap = (self._gap(0) + self._gap(1)) / 2
        self.finish(max(11 - gap / 6 - max(self.t - 2, 0) * .8, 0), "Three seats!" if gap < 12 else "Comfy" if gap < 30 else "Polite")

    def time_up(self):
        self.press("R")

    def bot(self):
        if not self.every(1 / 7):
            return []
        todo = [("turn", "LR"[k], toward(self.open[k], self.aim[k])) for k in (0, 1) if self.open[k] != self.aim[k]]
        return todo or [("press", "R")]

    def draw(self, p):
        p.box(0, 0, W, H, .9, None)
        for x in (10, 262):                                 # windows, and the tunnel going by
            p.box(x, 22, x + 240, 118, 0., 0., 4, r=12)
            for k in range(2):
                q = (self.t * 420 + k * 150 + x) % 300 - 30
                if 6 < q < 220:
                    p.box(x + q, 56, x + min(q + 22, 232), 66, .9, None)
        p.box(0, 8, W, 20, .4); p.box(0, 128, W, 232, .55, 0., 3)
        for x in (0, 170, 341, W):
            p.line([(x, 130), (x, 232)], 0., 3)
        p.box(0, 218, W, 240, .35, 0., 3); p.box(0, 300, W, H, .7, None); p.line([(0, 300), (W, 300)], 0., 2); p.box(0, 240, W, 300, .2, None)
        seat, mad = 222, self.hit is not None
        shake = 3 * math.sin(self.t * 50) if mad and self.t - self.over < .4 else 0
        m = self.MID + shake
        mood = "mad" if mad else "ok"
        w = self.what
        look = (-.8 if self.hit == 0 else .8) if mad else .7 * math.sin(self.t * 2)
        if w == "cello":
            seated(p, m, seat, self.mid, mood, look, (-16, 16), 180, ((-22, -40), (26, -14)))
            p.oval(m - self.room[0] + 6, 190, m + 26, 252, .45, 0., 3); p.oval(m - self.room[0] - 0, 234, m + 34, 318, .45, 0., 3); p.box(m - 18, 90, m - 6, 262, .1); p.oval(m - 18, 76, m - 4, 98, .1)
        elif w == "dog":
            seated(p, m - 6, seat, self.mid, mood, look, (-15, 14), 180)
            p.box(m + 4, 262, m + self.room[1] - 2, 324, .6, 0., 3, r=6); p.arc(m + 32, 262, 18, 180, 360, 0., 4); p.cairo("z", m + 34, 246, 2)
            p.box(m + 4, 270, m + self.room[1] - 2, 324, .6, 0., 3, r=6); p.say("NYC", m + 33, 284, 18, 0.)
        elif w == "child":
            seated(p, m - 10, seat, self.mid, mood, look, (-14, 12), 180)
            seated(p, m + 40, seat + 14, self.mid | dict(hair="curls", glasses=False, top="stripes"), "shout" if mad else "glad", look, (-8, 9), 104)
        else:
            seated(p, m, seat, self.mid, mood, look, (-15, 15), 180, ((-6, -8), (8, -8)) if w in ("lady", "pizza", "plant") else ((-26, -14), (26, -14)) if w == "box" else None)
        if w == "lady":
            p.limb([(m + 34, 316), (m + 26, 210)], .3, 5); p.arc(m + 18, 210, 9, 180, 360, 0., 6); p.box(m - 22, 206, m + 18, 236, .15, 0., 2, r=5); p.arc(m - 2, 206, 12, 180, 360, 0., 3)
        elif w == "bags":
            for x, y, hi, word in ((-50, 250, 72, "THANK YOU"), (50, 250, 72, "BIG BAG"), (-28, 200, 52, "HAVE A NICE DAY"), (30, 204, 48, "DAFFY\u2019S")):
                p.poly([(m + x - 22, y), (m + x + 22, y), (m + x + 25, y + hi), (m + x - 25, y + hi)], 1. if x < 0 else .8, 0., 3); p.arc(m + x, y, 10, 180, 360, 0., 3)
                for k, q in enumerate(word.split()[:3]):
                    p.say(q[:5], m + x, y + 6 + k * 14, 12, 0.)
        elif w == "snake":
            pts = [(m + 38 * math.cos(a) * (1 - a / 60), 262 - a * 7.2) for a in [k * .35 for k in range(46)]]
            p.limb(pts, .55, 13); p.limb([(m + 26, 148), (m + 48, 140 + 3 * math.sin(self.t * 4))], .55, 15)
            q = 140 + 3 * math.sin(self.t * 4)
            p.disc(m + 50, q - 3, 2, 0., None); p.line([(m + 56, q), (m + 68, q - 2)], 0., 2); p.line([(m + 68, q - 2), (m + 74, q - 6)], 0., 2); p.line([(m + 68, q - 2), (m + 74, q + 3)], 0., 2)
        elif w == "box":
            beat = 2 * abs(math.sin(self.t * 9))
            p.box(m - 58, 176, m + 58, 236, .3, 0., 3, r=5)
            for s in (-1, 1):
                p.disc(m + s * 36, 208, 17 + beat, .9, 0., 3); p.disc(m + s * 36, 208, 7 + beat, .1)
            p.box(m - 14, 196, m + 14, 214, 1.); p.box(m - 46, 180, m + 46, 187, 1.); p.arc(m, 178, 34, 180, 360, 0., 4)
            for k in range(2):
                q = (self.t * .9 + k * .5) % 1
                p.cairo("A", m - 74 + 150 * k + 6 * math.sin(self.t * 5), 160 - 70 * q, 2)
        elif w == "pizza":
            p.poly([(m - 66, 200), (m + 66, 200), (m + 70, 226), (m - 70, 226)], 1., 0., 3); p.say("PIZZA", m, 200, 24, 0.)
        elif w == "plant":
            p.poly([(m - 24, 212), (m + 24, 212), (m + 18, 246), (m - 18, 246)], .6, 0., 3)
            for k in range(-4, 5):
                a = k * .32 + .05 * math.sin(self.t * 3 + k)
                p.limb([(m, 212), (m + 34 * math.sin(a), 212 - 34 * math.cos(a)), (m + 60 * math.sin(a * 1.25), 206 - 52 * math.cos(a * 1.4))], .45, 5)
        for k, (x, g) in enumerate(((self.A, self.guys[0]), (self.B, self.guys[1]))):
            inner = 34 - 14 + self.open[k] * self.STEP
            seated(p, x, seat, g, "shut" if not mad and self.over else "wow" if self.hit == k else "ok", .3 * (1 - 2 * k), (-40, inner) if k == 0 else (-inner, 40), 200)
