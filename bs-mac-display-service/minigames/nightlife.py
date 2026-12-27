"""After dark: two turntables, a dance floor, a wall, and a fight."""
import math

import numpy as np
from PIL import Image, ImageChops

from minigames.fighters import FIGHTS, TEAMS, called
from minigames.kit import Mini, Pen, ease, folk, front, head
from screen import H, W, font


def beams(p, x, y, t, n=5, g=1., reach=520, wide=.09):
    for k in range(n):
        a = math.pi / 2 + .95 * math.sin(t * 1.3 + k * 1.9)
        p.poly([(x, y), (x + reach * math.cos(a - wide), y + reach * math.sin(a - wide)), (x + reach * math.cos(a + wide), y + reach * math.sin(a + wide))], g, None)


class DJ(Mini):
    letter, title, goal = "7", "DJ", "Keep them spinning, and switch direction on the flash."
    left, right, seconds, after = "Scratch", "Scratch", 9., 1.8
    BEAT = 1.1

    def setup(self):
        r = self.rng
        self.a = [0., 0.]
        self.sa = [0., 0.]
        self.last, self.when = [0, 0], [-9., -9.]
        self.hits, self.danced, self.nice = {}, 0., ("", -9)
        self.crowd = [folk(r) for _ in range(9)]
        self.off, self.rate, self.way = r.uniform(.04, .2), r.uniform(.06, .085), [1, -1]
        self.flip = 0

    def guests(self):
        return self.crowd

    def _flash(self):
        """(which one's nearest, how long since it, or until it)"""
        n = max(round(self.t / self.BEAT), 1)
        return n, self.t - n * self.BEAT

    @property
    def dancing(self):
        return self.t - max(self.when) < .45

    def turn(self, which, way):
        k = "LR".index(which)
        self.a[k] += way * .32
        if self.last[k] and way != self.last[k]:
            n, off = self._flash()
            good = max(1 - abs(off) / .3, 0)
            if good > .1 and good > self.hits.get(n, 0):
                self.hits[n] = good
                self.nice = ("ON IT!" if good > .7 else "Close!", self.t)
        self.last[k], self.when[k] = way, self.t

    def step(self, dt):
        if self.over is None:
            self.danced += dt * self.dancing
        for k in (0, 1):
            self.sa[k] += (self.a[k] - self.sa[k]) * min(dt * 16, 1)

    def time_up(self):
        beats = int(self.seconds / self.BEAT)
        score = 4 * self.danced / self.seconds + 6.6 * sum(self.hits.values()) / (beats - 1)
        self.finish(score, "They\u2019re going wild!" if score > 7.5 else "They\u2019re dancing!" if score > 4 else "Play Whitney!")

    def bot(self):
        n = int((self.t - self.off * (1 if n_odd(int(self.t / self.BEAT)) else -1)) / self.BEAT)
        if n > self.flip:
            self.flip, self.way = n, [-w for w in self.way]
        return [("turn", "LR"[k], self.way[k]) for k in (0, 1)] if self.every(self.rate) else []

    def draw(self, p):
        flash = self.t > .5 and (self.t % self.BEAT < .11)
        p.box(0, 0, W, H, .95 if flash else .12, None)
        if not flash:
            beams(p, 120, -10, self.t, 3, .4); beams(p, 392, -10, self.t + 2, 3, .4)
        p.disc(256, 34, 25, .7, 0., 3)
        for k in range(-2, 3):
            p.line([(256 + k * 10, 14 + abs(k) * 3), (256 + k * 10, 56 - abs(k) * 3)], 0., 1); p.line([(236 + abs(k) * 2, 34 + k * 9), (276 - abs(k) * 2, 34 + k * 9)], 0., 1)
        for k in range(4):                                  # the lights that count to the flash
            on = (self.t % self.BEAT) / self.BEAT * 4 > k
            p.disc(150 + k * 26, 24, 9, 1. if on else .2, 0., 2); p.disc(362 - k * 26, 24, 9, 1. if on else .2, 0., 2)
        for row in (0, 1):
            for k in range(5 - row):
                w = self.crowd[row * 5 + k]
                x = 52 + k * 102 + row * 51
                a = self.t * 9 + k * 1.7
                if self.dancing:
                    front(p, x + 5 * math.sin(a / 2), 206 + row * 22 - 9 * abs(math.sin(a)), 150, w, self.t * 1.6 + k, ((-26 - 5 * math.sin(a), 86 + 14 * math.sin(a)), (26 + 5 * math.cos(a), 86 + 14 * math.cos(a))), "glad" if k % 2 else "shout", math.sin(a), math.sin(a))
                else:
                    front(p, x, 206 + row * 22, 150, w, None, ((-5, 62), (5, 62)), "ok", 0)
        p.box(0, 214, W, H, .25, 0., 3)
        for k, x in ((0, 118), (1, 394)):                   # the wheels of steel
            p.box(x - 106, 222, x + 106, 340, .8, 0., 3, r=6)
            p.oval(x - 88, 226, x + 72, 338, .05, 0., 3)
            for r in (72, 60, 48):
                p.oval(x - 8 - r, 282 - r * .7, x - 8 + r, 282 + r * .7, None, .45, 1)
            a = self.sa[k]
            for q in (a, a + math.pi):
                p.poly([(x - 8 + 78 * math.cos(q + d), 282 + 54 * math.sin(q + d)) for d in (-.13, .13)] + [(x - 8 + 30 * math.cos(q + .13), 282 + 21 * math.sin(q + .13)), (x - 8 + 30 * math.cos(q - .13), 282 + 21 * math.sin(q - .13))], .7, None)
            p.oval(x - 36, 262, x + 20, 302, 1., 0., 2); p.disc(x - 8, 282, 3, 0.); p.disc(x - 8 + 17 * math.cos(a), 282 + 12 * math.sin(a), 4, 0.)
            p.limb([(x + 90, 236), (x + 86, 276), (x + 50, 298)], .95, 5)
            touch = self.t - self.when[k] < .3
            hx, hy = x - 8 + 50 * math.cos(-1.2 + (a % 1) * .5), 282 + 34 * math.sin(-1.2 + (a % 1) * .5) if touch else 214
            p.limb([(x + (-60 if k == 0 else 60), H + 20), (hx, hy + 20)], .5, 22, by=3); p.disc(hx, hy + 8, 15, .9, 0., 3)
        p.box(232, 222, 280, 340, .6, 0., 3)
        for k in range(3):
            p.line([(243 + k * 13, 232), (243 + k * 13, 326)], 0., 2); p.box(238 + k * 13, 270 + 28 * math.sin(self.t * 3 + k), 249 + k * 13, 282 + 28 * math.sin(self.t * 3 + k), 1.)
        if self.t - self.nice[1] < .6:
            p.loud(self.nice[0], 256, 70, 48, 1., 0.)


def n_odd(n):
    return n % 2 == 1


CLUBS = "Beard Science", "The Lint Trap", "Gentrify", "Pour Decisions", "Raise the Rent", "Bar None", "Kale Yeah", "Pickle Rickshaw", "The Kombucha Mother", "Ironic", "Sublet", "Flannel Surfing", "Tote Bag", "Oat of Order", "The L Is Down"


class Club(Mini):
    letter, title, goal = "L", "In da Club", "When the light hits, turn each knob its arrow\u2019s way."
    left, right, seconds, after = "Your left", "Your right", 9.4, 1.8
    BEAT, FIRST = 1.15, 1.5

    def setup(self):
        r = self.rng
        self.club = r.choice(CLUBS)
        self.me = folk(r, shades=True, hair=r.choice(("beanie", "bun", "side", "mohawk")), beard=r.random() < .6, skirt=False, top="stripes")
        self.crowd = [folk(r) for _ in range(8)]
        self.moves = [(r.choice((-1, 1)), r.choice((-1, 1))) for _ in range(9)]
        self.got = {}                                       # (which beat, which side): how good
        self.pose = [0., 0.]
        self.to = [0., 0.]
        self.nice = ("", -9)
        self.off = [(r.gauss(.02, .15), r.gauss(.02, .15), r.random() < .15) for _ in range(9)]

    def guests(self):
        return self.crowd

    def _beat(self):
        n = min(max(round((self.t - self.FIRST) / self.BEAT), 0), 6)
        return n, self.t - self.FIRST - n * self.BEAT

    def turn(self, which, way):
        k = "LR".index(which)
        self.to[k] = min(max(self.to[k] + way * .5, -1), 1)
        n, off = self._beat()
        if abs(off) < .4 and (n, k) not in self.got:
            good = 1 - max(abs(off) - .08, 0) / .4 if way == self.moves[n][k] else 0
            self.got[n, k] = good
            if (n, 1 - k) in self.got or not good:
                all_ = (good + self.got.get((n, 1 - k), 0)) / 2
                self.nice = ("PERFECT" if all_ > .85 else "Nice!" if all_ > .55 else "Ouch", self.t)

    def step(self, dt):
        for k in (0, 1):
            self.pose[k] += (self.to[k] - self.pose[k]) * min(dt * 15, 1)
            self.to[k] *= 1 - dt * 1.1

    def time_up(self):
        score = sum(self.got.values()) / 14 * 11
        self.finish(score, "You\u2019re on the list!" if score > 8 else "Not bad, for Bushwick" if score > 4.5 else "They\u2019ve all left")

    def bot(self):
        n, off = self._beat()
        out = []
        for k in (0, 1):
            if (n, k) not in self.got and off >= self.off[n][k]:
                out.append(("turn", "LR"[k], self.moves[n][k] * (-1 if self.off[n][2] and k else 1)))
        return out

    def draw(self, p):
        n, off = self._beat()
        lit = abs(off) < .1 and self.t > 1
        p.box(0, 0, W, H, .1, None)
        beams(p, 256, -20, self.t * 1.4, 6, .35, 560, .07)
        for y in range(3):                                  # the floor lights up
            for x in range(8):
                p.poly([(x * 80 - 64 + (4 - x) * (2 - y) * 9, 250 + y * 30), (x * 80 + 16 + (3 - x) * (2 - y) * 9, 250 + y * 30), (x * 80 + 16 + (3 - x) * (1 - y) * 9, 280 + y * 30), (x * 80 - 64 + (4 - x) * (1 - y) * 9, 280 + y * 30)], .95 if (x + y + int(self.t / self.BEAT * 2)) % 2 else .4, 0., 2)
        size = next(s for s in (48, 36, 24) if font(s, "Geneva", "bold").getlength(self.club) < 480)
        p.loud(self.club, 256, 16 if size > 24 else 22, size, 1. if self.t % 1.9 > .08 else .4, 0.)
        for k, w in enumerate(self.crowd):
            x = 26 + k * 66
            if abs(x - 256) > 50:
                a = self.t * 2 * math.pi / self.BEAT + k
                front(p, x, 262 - 6 * abs(math.sin(a / 1)), 118, w, self.t + k, ((-24, 84 + 12 * math.sin(a)), (24, 84 - 12 * math.sin(a))), "ok", math.sin(a), math.sin(a) * .7)
        if lit:
            p.poly([(236, 60), (276, 60), (372, 332), (140, 332)], 1., None)
        a, b = self.pose
        arms = (-32 - 8 * abs(a), 72 + 34 * a), (32 + 8 * abs(b), 72 - 34 * b)
        front(p, 256 + 10 * (a + b), 328, 226, self.me, None, arms, "glad" if self.t - self.nice[1] < .5 and self.nice[0] != "Ouch" else "ok", b, (a + b) * .9)
        if self.over is None:
            for k, x in ((0, 74), (1, 438)):                # which way, and when: the ring closes in
                got = self.got.get((n, k))
                way = self.moves[n][k]
                wait = -off
                if got is None and wait < self.BEAT * .55:
                    r = 40 + 60 * max(wait, 0)
                    p.disc(x, 196, 44, 1., 0., 4); p.arc(x, 196, 27, *((-140, 90) if way > 0 else (90, 320)), 0., 8)
                    e = math.radians(95 if way > 0 else 85)
                    tx, ty = x + 27 * math.cos(e), 196 + 27 * math.sin(e)
                    p.poly([(tx + way * 5, ty - 15), (tx + way * 5, ty + 15), (tx - way * 17, ty)], 0., None)
                    for w, g in ((7, 0.), (3, 1.)):
                        p.arc(x, 196, r + 8, 0, 360, g, w)
                elif got is not None:
                    p.disc(x, 196, 40, 1. if got > .5 else .3, 0., 4)
                    p.say("OK" if got > .5 else "NO", x, 178, 36, 0. if got > .5 else 1.)
        if self.t - self.nice[1] < .6:
            p.loud(self.nice[0], 256, 72, 48, 1., 0.)


# -- the wall ------------------------------------------------------------------------------------

TAGS = {"star": [(0, -40), (24, 34), (-38, -12), (38, -12), (-24, 34), (0, -40)], "heart": [(0, 34), (-36, -4), (-34, -28), (-16, -36), (0, -18), (16, -36), (34, -28), (36, -4), (0, 34)],
        "crown": [(-40, 30), (-44, -26), (-20, 4), (0, -36), (20, 4), (44, -26), (40, 30), (-40, 30)], "fish": [(44, -20), (16, 4), (-16, 24), (-44, 0), (-16, -24), (16, -2), (44, 22), (44, -20)],
        "cat": [(-34, 34), (-36, -34), (-16, -12), (16, -12), (36, -34), (34, 34), (-34, 34)], "NY": [(-60, 34), (-60, -34), (-14, 34), (-14, -34), (14, -34), (34, 0), (56, -34), (34, 0), (34, 36)],
        "house": [(-36, 36), (-36, -4), (0, -38), (36, -4), (36, 36), (-36, 36), (36, -4)], "bolt": [(14, -42), (-24, 6), (4, 2), (-14, 42), (26, -10), (-2, -6), (14, -42)], "SE": [(-14, -30), (-46, -30), (-46, 0), (-14, 0), (-14, 32), (-46, 32), (14, 32), (46, 32), (14, 32), (14, 0), (42, 0), (14, 0), (14, -30), (46, -30)]}


class Tag(Mini):
    letter, title, goal = "J", "Throw a Tag", "It\u2019s your wall. Draw anything."
    left, right, seconds, after = "Left and right", "Up and down", 9., 2.2
    STEP = 14

    def setup(self):
        r = self.rng
        self.paint = Pen(0.)
        self.far, self.drips = 0., []
        shape = r.choice(list(TAGS))
        big = 3.1 if shape not in ("NY", "SE") else 2.8
        self.plan = [(286 + a * big, 186 + b * big) for a, b in TAGS[shape]]
        self.x, self.y = self.plan[0]
        self.to = [self.x, self.y]
        self.rate, self.fat = r.uniform(.035, .05), r.choice((13, 15, 18))
        self.worth = r.randrange(4, 11)
        self.toward = 0

    def turn(self, which, way):
        k = "LR".index(which)
        lo, hi = ((84, 492), (56, 318))[k]
        self.to[k] = min(max(self.to[k] + way * self.STEP, lo), hi)

    def step(self, dt):
        if self.over is None:
            for _ in range(4):
                a, b = self.x, self.y
                self.x += (self.to[0] - a) * min(dt * 5, .3); self.y += (self.to[1] - b) * min(dt * 5, .3)
                moved = math.hypot(self.x - a, self.y - b)
                self.far += moved
                for _ in range(int(min(moved * 5, 60))):
                    q, r = self.rng.random() * 6.28, abs(self.rng.gauss(0, self.fat * .55))
                    u, v = self.x + r * math.cos(q), self.y + r * math.sin(q)
                    self.paint.box(u, v, u + 2, v + 2, 1., None)
                if moved > 2:
                    self.paint.disc(self.x, self.y, self.fat * .42, 1., None)
                    if self.rng.random() < .02:
                        self.drips.append([self.x, self.y, self.rng.uniform(16, 60), self.t])
        for d in self.drips:
            long = min((self.t - d[3]) * 40, d[2])
            self.paint.box(d[0] - 1, d[1], d[0] + 2, d[1] + long, 1., None)

    def time_up(self):
        if self.far < 60:
            self.finish(0, "It\u2019s minimalism")
        else:
            self.finish(self.worth, self.rng.choice(("It\u2019s a mural now", "MoMA called", "The landlord cried", "Sold! $400,000", "It\u2019s about the city", "They\u2019ll paint over it", "All-city!", "Your mother loves it")))

    def bot(self):
        if not self.every(self.rate) or self.toward >= len(self.plan):
            return []
        x, y = self.plan[self.toward]
        out = [("turn", "LR"[k], 1 if g > self.to[k] else -1) for k, g in ((0, x), (1, y)) if abs(g - self.to[k]) > self.STEP * .6]
        if len(out) == 2:                                   # so that it's straight
            dx, dy = abs(x - self.to[0]), abs(y - self.to[1])
            if self.rng.random() > min(dx, dy) / max(dx, dy):
                out = [out[0 if dx > dy else 1]]
        if not out:
            self.toward += 1
        return out

    def draw(self, p):
        p.box(0, 0, W, H, .5, None); p.box(0, 0, W, 32, 1., None); p.line([(0, 32), (W, 32)], 0., 1)
        for n, m in enumerate(("File", "Edit", "Goodies", "Run")):
            p.say(m, 40 + n * 66, 14, 12, 0., 0, "Chicago", "")
        x0, y0 = 66, 36                                     # the wall's in a window, with tools
        p.box(x0, y0, W - 8, H - 6, .82, 0., 3)
        for k, y in enumerate(range(y0 + 3, H - 8, 18)):
            p.line([(x0 + 2, y), (W - 10, y)], .3, 2)
            for x in range(x0 + 22 + 22 * (k % 2), W - 12, 44):
                p.line([(x, y), (x, min(y + 18, H - 8))], .3, 2)
        for k, c in enumerate("jaiPv/"):
            p.box(6, 36 + k * 50, 58, 84 + k * 50, 0. if k == 0 else 1., 0., 2)
            if k:
                p.cairo(c, 32, 60 + k * 50, 1)
            else:
                p.cairo(c, 32, 60, 2)
        g = np.array(p.im)
        g[np.asarray(self.paint.im) > 0] = 0
        g[H - 5:] = 127; g[:, W - 7:] = 127
        p.im.paste(Image.fromarray(g))
        if self.visitor:                                    # just walking by a wall
            p.cryptid(self.visitor, 110 + (self.t * 55) % 340, H - 8, 84, "walk", self.t)
        if self.over is None:
            x, y = self.x + 30, self.y + 34
            on = math.hypot(self.to[0] - self.x, self.to[1] - self.y) > 3
            if on:
                for k in (-1, 0, 1):
                    p.line([(x - 12, y - 24), (self.x + k * 9, self.y - k * 7)], 0., 1)
            p.box(x - 14, y - 12, x + 14, y + 50, 1., 0., 3, r=5); p.box(x - 14, y + 6, x + 14, y + 30, .3); p.box(x - 7, y - 26, x + 7, y - 12, .7, 0., 2); p.disc(x + 14, y + 26, 12, .9, 0., 3); p.limb([(x + 20, y + 34), (x + 80, y + 130)], .3, 24, by=3)


# -- the fight -----------------------------------------------------------------------------------


MOVES = {"kick": ("CROSSTOWN KICK!", "SHOWTIME!", "FLYING KNISH!", "MIND THE GAP!"), "spin": ("UPPER EAST CUT!", "THE CYCLONE!", "ALTERNATE SIDE!", "BRONX CHEER!"), "combo": ("4 HIT COMBO!", "THE LUNCH SPECIAL!", "RUSH HOUR!", "BUY 3 GET 1!")}


class Fighter(Mini):
    letter, title, goal = "V", "Street Fight", "Turn toward them to hit. Turn away to block."
    left, right, seconds, after = "Player 1", "Player 2", 14., 2.4
    NEAR, REACH, HIT, WAIT = 104, 138, 7, .17
    COOL, LONG = .13, .62                                   # how often a punch is something else, and how long that takes
    two = True                                              # one of them can be somebody, and the other not
    deck = []                                               # the fights that are still to come

    def setup(self):
        r = self.rng
        if not Fighter.deck:                                # everybody gets a turn
            Fighter.deck = r.sample(range(len(FIGHTS)), len(FIGHTS))
        self.who = FIGHTS[Fighter.deck.pop()]
        self.x, self.sx = [120., 392.], [120., 392.]
        self.hp = [100., 100.]
        self.punch, self.block, self.hurt, self.hand = [-9., -9.], [-9., -9.], [-9., -9.], [0, 0]
        self.touched = [False, False]
        self.moods = [r.uniform(.4, 1.), r.uniform(.4, 1.)]
        self.next = [.6, .8]
        self.where = r.choice(("CORNER", "ROOFTOP", "PLATFORM"))
        self.down = None
        self.move, self.later = [("", "", -9.)] * 2, []        # (which, what it's called, since when), and the hits that are on their way

    def turn(self, which, way):
        k = "LR".index(which)
        ahead = way if k == 0 else -way                     # toward the other one
        if ahead > 0:
            gap = self.x[1] - self.x[0]
            if gap > self.REACH:
                self.x[k] += (13 if k == 0 else -13)
            elif self.t - self.punch[k] > self.WAIT and not self._busy(k):
                self.punch[k], self.hand[k] = self.t, 1 - self.hand[k]
                if self.t > 1.2 and self.t - max(m[2] for m in self.move) > 1.8 and self.rng.random() < self.COOL:
                    kind = self.rng.choice(sorted(MOVES))
                    self.move[k] = kind, self.rng.choice(MOVES[kind]), self.t
                    self.later += [(self.t + a, k, 3.5, 8) for a in (.08, .2, .32, .44)] if kind == "combo" else [(self.t + .3, k, 12, 34)]
                else:
                    self._hit(k, self.HIT, 15)
        elif not self._busy(k):
            self.block[k] = self.t
            self.x[k] += -9 if k == 0 else 9
        self._apart(k)

    def _busy(self, k):
        return self.t - self.move[k][2] < self.LONG

    def _apart(self, k):
        self.x[0], self.x[1] = min(max(self.x[0], 56), W - 56 - self.NEAR), max(min(self.x[1], W - 56), 56 + self.NEAR)
        if self.x[1] - self.x[0] < self.NEAR:
            self.x[1 - k] = self.x[k] + (self.NEAR if k == 0 else -self.NEAR)

    def _hit(self, k, much, far):
        o = 1 - k
        kept = self.t - self.block[o] < .35
        self.hp[o] = max(self.hp[o] - much * (.2 if kept else 1), 0)
        if not kept:
            self.hurt[o] = self.t
        self.x[o] += (far if o else -far) * (.5 if kept else 1)
        self._apart(k)
        if not self.hp[o]:
            self.down = o
            self._won(k)

    def _won(self, k):
        self.finish(4 + self.hp[k] * .09, f"{called(self.who[k][0])} win{'s' * (self.who[k][0] not in TEAMS)}!")

    def time_up(self):
        if abs(self.hp[0] - self.hp[1]) < 1:
            self.finish(5, "It\u2019s a tie")
        else:
            self._won(0 if self.hp[0] > self.hp[1] else 1)

    def step(self, dt):
        while self.over is None and self.later and self.later[0][0] <= self.t:
            self._hit(*self.later.pop(0)[1:])
        for k in (0, 1):
            self.sx[k] += (self.x[k] - self.sx[k]) * min(dt * 15, 1)

    def bot(self, sides=(0, 1)):
        out = []
        for k in sides:
            if self.t < self.next[k]:
                continue
            m, r = self.moods[k], self.rng.random()
            near = self.x[1] - self.x[0] < self.REACH + 8
            if near and r < .3 - .15 * m or near and self.t - self.hurt[k] < .2 and r < .5:
                out.append(("turn", "LR"[k], -1 if k == 0 else 1)); self.next[k] = self.t + .22
            else:
                out.append(("turn", "LR"[k], 1 if k == 0 else -1)); self.next[k] = self.t + (.09 if not near else self.rng.uniform(.17, .42 - .16 * m))
        return out

    def draw(self, p):
        self._place(p)
        if self.visitor:                                    # ringside
            p.cryptid(self.visitor, 256, 268, 104, "dance", self.t)
        for k in (0, 1):                                    # how they're doing
            name = self.who[k][0]
            x0, x1 = (14, 230) if k == 0 else (282, 498)
            p.box(x0, 18, x1, 38, 0., 0., 3)
            w = (x1 - x0 - 6) * self.hp[k] / 100
            p.box(*((x1 - 3 - w, 21, x1 - 3, 35) if k == 0 else (x0 + 3, 21, x0 + 3 + w, 35)), 1. if self.t - self.hurt[k] > .15 or self.t % .1 < .05 else .4, None)
            size = 24 if font(24, "Geneva", "bold").getlength(name) < 206 else 18
            p.loud(name, x0 if k == 0 else x1, 40, size, 1., 0., 2, align=0 if k == 0 else 1)
        p.loud("VS", 256, 16, 24, 1., 0.); p.loud(int(self.left_s + .9) if self.over is None else 0, 256, 42, 24, 1., 0.)
        for k in sorted((0, 1), key=lambda k: self.punch[k]):
            self._one(p, k)
        if self.t < .7:
            p.loud("FIGHT!", 256, 120, 72, 1., 0., 6)
        elif self.down is not None:
            p.loud("K.O.!", 256, 96, 72, 1., 0., 6)
        else:
            for kind, word, at in self.move:                # everybody at the arcade says it
                if self.t - at < 1.:
                    p.loud(word, 256 + 3 * math.sin(self.t * 40), 78 - 10 * ease((self.t - at) / .2), 36, 1., 0., 5)
        for k in (0, 1):
            if self.t - self.hurt[k] < .22:
                x, y = self.sx[k] - (30 if k else -30), 168
                pts = [(x + (44 if n % 2 else 20) * math.cos(n * math.pi / 8 + k), y + (44 if n % 2 else 20) * math.sin(n * math.pi / 8 + k)) for n in range(16)]
                p.poly(pts, 1., 0., 4); p.say(("POW", "BIF", "OY!", "BAM")[int(self.hurt[k] * 10) % 4], x, y - 15, 24, 0.)

    def _place(self, p):
        p.box(0, 0, W, H, .92, None)
        if self.where == "CORNER":
            for k in range(4):
                p.box(k * 130 - 6, 70 - k % 2 * 26, k * 130 + 120, 262, (.75, .6, .8, .55)[k])
                for a in range(5):
                    for b in range(6):
                        p.box(k * 130 + 8 + a * 22, 84 - k % 2 * 26 + b * 26, k * 130 + 18 + a * 22, 100 - k % 2 * 26 + b * 26, .2 if (a + b * k) % 3 else 1., None)
            p.box(236, 96, 330, 122, 0., 1., 2); p.say("DELANCEY", 283, 99, 14, 1.); p.line([(283, 122), (283, 262)], .1, 5)
        elif self.where == "ROOFTOP":
            for k in range(12):
                h = (60, 110, 80, 140, 70, 100)[k % 6]
                p.box(k * 46 - 8, 262 - h, k * 46 + 34, 262, .75)
            p.poly([(60, 118), (150, 118), (105, 82)], .4); p.box(66, 118, 144, 190, .6); p.line([(74, 190), (66, 262)], 0., 5); p.line([(136, 190), (144, 262)], 0., 5)
            for k in range(1, 4):
                p.line([(68, 118 + k * 18), (142, 118 + k * 18)], 0., 1)
            p.cairo("7", 420, 110, 2); p.box(0, 240, W, 262, .5)
        else:
            from minigames.underground import tiles
            tiles(p, 60, 262); p.box(150, 100, 362, 146, .1); p.say("BOWERY", 256, 102, 36, 1.)
            for x in (30, 460):
                p.box(x, 60, x + 24, 262, .5)
        p.box(0, 262, W, H, .7, 0., 3)
        for k in range(8):
            p.line([(k * 78 - 20, H), (k * 62 + 40, 264)], .45, 2)

    def _tipped(self, p, k, x, y, deg):
        """One of them, turned around his middle."""
        f = 1 if k == 0 else -1
        q, m = Pen(1., 260, 260), Pen(0., 260, 260)
        for pen in (q, m):
            self.who[k][1](pen, 130, 130, f)
        mask = ImageChops.lighter(m.im, ImageChops.invert(q.im)).point(lambda v: 255 if v else 0)
        p.im.paste(q.im.rotate(deg), (round(x - 130), round(y - 130)), mask.rotate(deg))

    def _air(self, p, k, x, y, f, q, kind):
        """Nobody does this on Delancey Street. Not on purpose."""
        up = math.sin(math.pi * min(q * 1.1, 1))
        p.oval(x - 34, 296, x + 34, 310, .35, None)         # his shadow stays
        x += f * 34 * up
        y -= (84 if kind == "kick" else 74) * up
        if kind == "kick":
            for n in range(4):
                p.line([(x - f * (52 + n % 2 * 14), y - 34 + n * 22), (x - f * (92 + n % 2 * 26), y - 26 + n * 26)], 0., 3)
            p.limb([(x - f * 12, y + 44), (x - f * 34, y + 62), (x - f * 14, y + 78)], .95, 9, by=3); p.oval(x - f * 14 - 9, y + 72, x - f * 14 + 9, y + 88, .1, 0., 2)
            p.limb([(x + f * 14, y + 40), (x + f * 54, y + 46), (x + f * 92, y + 44)], .95, 10, by=3); p.oval(x + f * 98 - 10, y + 28, x + f * 98 + 10, y + 58, .1, 0., 2)
            self._tipped(p, k, x, y, f * 14)
            for s, b in ((-1, -44), (1, -18)):
                p.disc(x + s * 48, y + b, 15, .45, 0., 3)
        else:
            for r in (62, 76, 90):                          # it's a wind that he makes
                a = q * 900 * f + r * 7
                p.arc(x, y, r, a, a + 80, 0., 3); p.arc(x, y, r, a + 180, a + 260, 0., 3)
            a = -f * q * 4 * math.pi
            for s in (-1, 1):
                p.disc(x + s * 58 * math.cos(a), y - s * 58 * math.sin(a), 16, .45, 0., 3)
                p.limb([(x - s * 20 * math.sin(a), y - s * 20 * math.cos(a) + 30), (x - s * 30 * math.sin(a), y + 74)], .95, 9, by=3); p.oval(x - s * 30 * math.sin(a) - 12, y + 70, x - s * 30 * math.sin(a) + 12, y + 86, .1, 0., 2)
            self._tipped(p, k, x, y, -f * q * 720)
            p.disc(x + f * 30, y - 78, 17, .45, 0., 3)
        for n in range(3 if q < .5 else 0):                 # dust
            p.oval(self.sx[k] - 40 + n * 30 - 12 * q, 298 - 14 * q, self.sx[k] - 14 + n * 30 + 12 * q, 312, 1., .4, 1)

    def _one(self, p, k):
        f = 1 if k == 0 else -1
        x = self.sx[k]
        bob = 3 * math.sin(self.t * 9 + k * 2)
        since, hurt, block = self.t - self.punch[k], self.t - self.hurt[k] < .22, self.t - self.block[k] < .35
        y = 206 + bob
        fell = ease((self.t - self.over) / .5) if self.down == k and self.over is not None else 0
        won = self.over is not None and self.down == 1 - k
        if fell:
            self._tipped(p, k, x, y + 72 * fell, 90 * fell * f)
            for n in range(4):
                a = self.t * 4 + n * 1.57
                p.cairo("8", x - f * 60 + 44 * math.cos(a), 214 + 10 * math.sin(a), 2)
            return
        kind, _, at = self.move[k]
        q = (self.t - at) / self.LONG
        if 0 <= q < 1 and kind != "combo" and self.over is None:
            return self._air(p, k, x, y, f, q, kind)
        if 0 <= q < 1 and self.over is None:                # too fast to see
            since, self.hand[k] = 0, int(q * 9) % 2
            for n in range(4):
                a, b = x + f * (76 + 13 * n % 30), y - 54 + (n * 29 + int(q * 9) * 17) % 74
                p.line([(a - f * 34, b), (a, b)], 0., 4); p.disc(a, b, 13, .7, 0., 3)
        lean = -f * 9 if hurt or block else f * 9 if since < .14 else 0
        x += lean
        step = math.sin(self.sx[k] / 14)
        for s in (-1, 1):
            p.limb([(x + s * 16, y + 46), (x + s * 22 + s * 5 * step, 276), (x + s * 20 + 9 * step * s, 302)], .95, 9, by=3); p.oval(x + s * 20 + 9 * step * s - 8 + f * 6, 296, x + s * 20 + 9 * step * s + 14 + f * 6, 312, .1, 0., 2)
        guard = [(x + f * 46, y - 26), (x + f * 40, y + 4)]
        if block:
            guard = [(x + f * 34, y - 50), (x + f * 38, y - 22)]
        if won:
            guard = [(x - 48, y - 96 + 8 * math.sin(self.t * 12)), (x + 48, y - 96 - 8 * math.sin(self.t * 12))]
        if since < .14:
            guard[self.hand[k]] = x + f * (104 if self.x[1] - self.x[0] > 110 else 84), y - 22
        back, near = guard
        p.limb([(x - f * 18, y - 14), ((x + back[0]) / 2, (y - 6 + back[1]) / 2 + 12), back], .95, 9, by=3); p.disc(*back, 15, .45, 0., 3)
        self.who[k][1](p, x, y, f)
        p.limb([(x + f * 10, y + 4), ((x + near[0]) / 2 + f * 8, (y + near[1]) / 2 + 18), near], .95, 9, by=3); p.disc(*near, 16, .45, 0., 3); p.line([(near[0] - f * 14, near[1] - 8), (near[0] - f * 14, near[1] + 8)], 1., 4)
