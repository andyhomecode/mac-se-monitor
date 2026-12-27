"""Food: a slice, and a sandwich."""
import math

import kitty
from minigames.kit import Mini, Pen, ease, folk, front, head
from screen import H, W


class Pizza(Mini):
    letter, title, goal = "A", "Eat a Slice", "Point it at your mouth, and fold it. Not all the way."
    left, right, push, on, seconds, after = "Fold it", "Turn it", "Bite", "LR", 8., 2.
    BEST = .6

    def setup(self):
        r = self.rng
        self.a = self.sa = float(r.choice((-1, 1)) * r.randrange(48, 170, 12))                                           # from straight at us, in degrees
        self.f = self.sf = 0.
        self.tops = [(r.uniform(-.6, .6), r.uniform(.3, .84)) for _ in range(9)]
        self.kind = r.choice(("pepperoni", "pepperoni", "plain", "mushroom"))
        self.aim = r.gauss(0, 9), min(max(r.gauss(self.BEST, .1), .2), 1)
        self.rate = r.uniform(.08, .13)

    def turn(self, which, way):
        if which == "R":
            self.a = (self.a + way * 12 + 180) % 360 - 180
        else:
            self.f = min(max(self.f + way * .1, 0), 1)

    def press(self, which):
        off, fold = abs(self.a), abs(self.f - self.BEST)
        score = 10.4 - off / 8 - max(fold - .08, 0) * 13
        self.finish(max(score, 0), "Perfect fold!" if score > 9 else "Sideways?" if off > 45 else "That\u2019s a calzone" if self.f > .9 else "Flat? From Chicago?" if self.f < .25 else "Pretty good!")

    def time_up(self):
        self.finish(0, "It got cold")

    def step(self, dt):
        d = (self.a - self.sa + 180) % 360 - 180
        self.sa += d * min(dt * 14, 1)
        self.sf += (self.f - self.sf) * min(dt * 14, 1)

    def bot(self):
        if self.t < .4 or not self.every(self.rate):
            return []
        out = []
        if abs(self.a - self.aim[0]) > 7:
            out.append(("turn", "R", 1 if self.a < self.aim[0] else -1))
        if abs(self.f - self.aim[1]) > .06:
            out.append(("turn", "L", 1 if self.f < self.aim[1] else -1))
        return out or [("press", "R")]

    def draw(self, p):
        k = ease((self.t - self.over) / .45) if self.over is not None and self.tokens + len(self.says) and self.says != "It got cold" else 0
        chew = self.over is not None and self.t - self.over > .75 and k
        shut = ease((self.t - self.over - .45) / .25) if k else 0
        p.box(0, 0, W, H, .96, None)
        for x in range(0, W, 40):                           # the counter
            for y in range(0, H, 40):
                if (x + y) // 40 % 2:
                    p.box(x, y, x + 39, y + 39, .8, None)
        cx, cy = 256, 176 + 60 * k
        p.oval(256 - 172, 176 - 140, 256 + 172, 176 + 140, 1., 0., 3); p.oval(256 - 140, 176 - 112, 256 + 140, 176 + 112, 1., .5, 1)
        c, s = math.cos(math.radians(self.sa)), math.sin(math.radians(self.sa))
        half = 84 * (1 - .8 * self.sf)
        P = lambda u, v: (cx + u * c - (v - 95) * s, cy + 0 + u * s + (v - 95) * c)                                       # v: from the crust to the tip
        if shut < .9:
            p.poly([P(-half - 4, 0), P(half + 4, 0), P(6, 196), P(-6, 196)], .35, 0., 3)
            p.poly([P(-half, 14), P(half, 14), P(0, 190)], .8, 0., 2)                                                     # cheese
            wide = half * .9
            for u, v in self.tops[:9 if self.kind != "plain" else 3]:
                x, y = P(u * wide * (1 - v), 14 + v * 170)
                if self.kind == "pepperoni":
                    r = 11
                    p.poly([(x + r * (1 - .75 * self.sf) * math.cos(q) * c - r * math.sin(q) * s, y + r * (1 - .75 * self.sf) * math.cos(q) * s + r * math.sin(q) * c) for q in [n * math.pi / 6 for n in range(12)]], .25, 0., 2)
                elif self.kind == "mushroom":
                    p.cap(x - 11, y - 9, x + 11, y + 11, 180, 360, .95, 0., 2); p.box(x - 3, y + 1, x + 3, y + 9, .95, 0., 1)
                else:
                    p.disc(x, y, 6, 1., .4, 1)
            if self.sf > .05:                               # the sides come up, and it's dark in the middle
                q = self.sf
                p.poly([P(-half * .3 * q, 14), P(half * .3 * q, 14), P(0, 186)], .15, None)
                for side in (-1, 1):
                    p.poly([P(side * half, 14), P(side * half * (1 - .5 * q), 14), P(0, 190)], .5, 0., 2)
            p.limb([P(-half - 2, 4), P(-half * .5, -7 + 12 * self.sf), P(0, -9 + 22 * self.sf), P(half * .5, -7 + 12 * self.sf), P(half + 2, 4)], .65, 19, by=3)
        # our mouth, from the inside. It turns on its side to bite
        turn = math.radians(90 * k)
        A, B = 262 + 30 * k, (166 + 40 * k) * (1 - shut) + 7 * shut
        if chew:
            B = 7 + 5 * abs(math.sin(self.t * 11))
        mc, ms = math.cos(turn), math.sin(turn)
        M = lambda a, b: (256 + a * mc - b * ms, 184 + a * ms + b * mc)
        ring = lambda more: [M((A + more) * math.cos(q), (B + more) * math.sin(q)) for q in [n * math.pi / 40 for n in range(80)]]
        hole = Pen(0.)
        hole.d.polygon([(round(x), round(y)) for x, y in ring(0)], 255)
        dark = Pen(.1)
        dark.poly(ring(16), .45, None)
        for n in range(-7, 8):                              # teeth
            for side in (-1, 1):
                x = n * 35
                if abs(x) < A - 12:
                    y = B * math.sqrt(max(1 - (x / A) ** 2, 0))
                    long = (40 if side < 0 else 30) * (1 - abs(n) * .05)
                    q = [M(x - 16, side * (y + 18)), M(x + 16, side * (y + 18)), M(x + 14, side * (y - long)), M(x + 6, side * (y - long - 5)), M(x - 6, side * (y - long - 5)), M(x - 14, side * (y - long))]
                    dark.d.polygon([(round(a), round(b)) for a, b in q], 255, 0, 3)
                    hole.d.polygon([(round(a), round(b)) for a, b in q], 0)
        p.im.paste(dark.im, (0, 0), hole.im.point(lambda v: 255 - v))
        if chew:
            p.loud(("NOM", "nom", "NOM NOM")[int(self.t * 5) % 3], 256 + 6 * math.sin(self.t * 20), 60, 48, 1., 0.)


# -- the bodega ----------------------------------------------------------------------------------


def _bacon(p, x, y):
    for k in (-9, 7):
        pts = [(x - 32 + a * 6.4, y + k + 4 * math.sin(a * 1.3)) for a in range(11)]
        p.limb(pts, .4, 10); p.line(pts, 1., 3)


def _egg(p, x, y):
    p.oval(x - 32, y - 14, x + 30, y + 15, 1.); p.oval(x - 12, y - 9, x + 12, y + 7, .55)


def _cheese(p, x, y):
    p.poly([(x - 34, y), (x, y - 15), (x + 34, y), (x, y + 15)], .85); p.disc(x - 8, y - 2, 3, .3); p.disc(x + 9, y + 3, 4, .3)


def _shaker(letter, g):
    def draw(p, x, y):
        p.poly([(x - 13, y - 14), (x + 13, y - 14), (x + 17, y + 26), (x - 17, y + 26)], g, 0., 3); p.cap(x - 14, y - 30, x + 14, y, 180, 360, .7, 0., 3); p.say(letter, x, y - 8, 24, 1. if g < .5 else 0.)
    return draw


def _ketchup(p, x, y):
    p.box(x - 12, y - 8, x + 12, y + 28, .25, 0., 3, r=5); p.poly([(x - 8, y - 8), (x + 8, y - 8), (x + 2, y - 32), (x - 2, y - 32)], 1., 0., 2); p.say("K", x, y - 5, 24, 1.)


def _roll(p, x, y):
    p.oval(x - 34, y - 18, x + 34, y + 18, .75, 0., 3)
    for k in (-14, 0, 14):
        p.arc(x + k, y - 4, 8, 200, 320, .2, 2)


def _beef(p, x, y):
    p.oval(x - 32, y - 10, x + 32, y + 12, .3, 0., 3)
    for k in range(6):
        p.disc(x - 22 + k * 9, y - 1 + 4 * (k % 2), 3, .7, None)


def _onion(p, x, y):
    for r in (20, 13, 6):
        p.disc(x, y, r, 1., 0., 2)


def _lettuce(p, x, y):
    p.poly([(x + (31 + 4 * (k % 2)) * math.cos(k * math.pi / 9), y + (14 + 4 * (k % 2)) * math.sin(k * math.pi / 9)) for k in range(18)], .7); p.line([(x - 22, y), (x + 22, y)], 1., 3)


def _tomato(p, x, y):
    p.disc(x, y, 21, .5, 0., 3)
    for k in range(5):
        q = k * 1.257
        p.disc(x + 11 * math.cos(q), y + 11 * math.sin(q), 4, .95, None)


def _turkey(p, x, y):
    for k in (-10, 0, 10):
        p.oval(x - 27 + k, y - 13 + k / 3, x + 27 + k, y + 11 + k / 3, .92)


def _butter(p, x, y):
    p.box(x - 26, y - 6, x + 26, y + 14, .95, 0., 3); p.poly([(x - 26, y - 6), (x - 16, y - 16), (x + 36, y - 16), (x + 26, y - 6)], 1.); p.line([(x + 10, y - 6), (x + 10, y + 14)], 0., 2)


STUFF = dict(Roll=_roll, Bacon=_bacon, Egg=_egg, Cheese=_cheese, Salt=_shaker("S", 1.), Pepper=_shaker("P", .15), Ketchup=_ketchup, Beef=_beef, Onion=_onion, Lettuce=_lettuce, Tomato=_tomato, Turkey=_turkey, Butter=_butter)
FLAT = {"Bacon", "Egg", "Cheese", "Beef", "Onion", "Lettuce", "Tomato", "Turkey", "Butter"}
ORDERS = (("uh can I get a baconeggandcheese", "Roll Bacon Egg Cheese"), ("Baconeggandcheese, salt, pepper, ketchup", "Roll Bacon Egg Cheese Salt Pepper Ketchup"), ("Lemme get a chopped cheese, bossman", "Roll Beef Onion Cheese Ketchup"), ("Egg on a roll, deadass", "Roll Egg Salt"),
          ("Turkey and cheese, papi", "Roll Turkey Cheese Lettuce"), ("Roll with butter", "Roll Butter"), ("BLT, no rush, but hurry", "Roll Bacon Lettuce Tomato"), ("Egg and cheese, pepper, you\u2019re the best", "Roll Egg Cheese Pepper"), ("The usual", "Roll Turkey Tomato Onion"),
          ("Two eggs. Whatever\u2019s on it", "Roll Egg Egg Ketchup"))
CHAT = "Hey, beautiful", "Bossman!", "Deadass?", "Y\u2019all take cards?", "Is that cat for sale?", "You good, boss?", "No doubt", "I got you", "Where the Snapple at", "Yerrr"


class Bodega(Mini):
    letter, title, goal = "Z", "Bodega", "Make it in the order that it\u2019s written."
    right, push, seconds, after = "Find it", "Add it", 32., 1.7
    usual = SHIFT = 15.                                     # and as long as the first one takes, if that's longer
    CHOICE = 6                                              # how many things there are to look through

    def setup(self):
        r = self.rng
        self.orders = r.sample(ORDERS, 6)
        first = r.randrange(6)
        if self.orders[0][1].count(" ") > 4:                # not the longest one first
            self.orders[0], self.orders[first or 1] = self.orders[first or 1], self.orders[0]
        self.them = [folk(r, shades=r.random() < .3) for _ in range(6)]
        self.at = self.shown = 0.
        self.n, self.made, self.done, self.wrong, self.right_n = 0, [], 0, 0, 0
        self.oops, self.ding, self.word = -9, -9, ""
        self.coat, self.pest, self.when = r.choice(kitty.COATS), r.choice(("rat", "roach")), r.uniform(2, 9)
        self.rate = r.uniform(.2, .32)
        self._stock()

    def guests(self):
        return self.them[:3]

    def _stock(self):
        """What goes on it, and a few things that don't."""
        need = list(dict.fromkeys(self.wants))
        rest = [s for s in STUFF if s not in need]
        self.shelf = need + self.rng.sample(rest, max(self.CHOICE - len(need), 0))
        self.rng.shuffle(self.shelf)

    @property
    def left_s(self):
        return 2 * (self.SHIFT - self.t) if self.t < self.SHIFT else max(1.8 * (self.seconds - self.t), 0)

    @property
    def wants(self):
        return self.orders[self.n % 6][1].split()

    def turn(self, which, way):
        self.at += way

    def press(self, which):
        what = self.shelf[int(self.at) % len(self.shelf)]
        if what == self.wants[len(self.made)]:
            self.made.append(what)
            self.right_n += 1
            if len(self.made) == len(self.wants):
                self.n, self.made, self.done, self.ding, self.word = self.n + 1, [], self.done + 1, self.t, self.rng.choice(CHAT)
                self._stock()
        else:
            self.wrong, self.oops = self.wrong + 1, self.t

    def step(self, dt):
        self.shown += (self.at - self.shown) * min(dt * 16, 1)
        if self.over is None and self.t >= self.SHIFT and self.done:
            self.time_up()

    def time_up(self):
        self.finish((self.done and 3.5 + self.done * 1.5) + len(self.made) * .4 - self.wrong * .4, f"{self.done} sandwich{'es' * (self.done != 1)}!" if self.done else "They went to Subway")

    def bot(self):
        if self.t < .6 or not self.every(self.rate):
            return []
        n = len(self.shelf)
        off = (self.shelf.index(self.wants[len(self.made)]) - int(self.at)) % n
        if off == 0 or off == 1 and self.rng.random() < .04:
            return [("press", "R")]
        return [("turn", "R", 1 if off <= n / 2 else -1)]

    def draw(self, p):
        p.box(0, 0, W, H, .9, None)
        for y in (56, 116):                                 # what's behind them
            p.box(150, y, W, y + 6, .3)
            for k in range(17):
                x = 156 + k * 22
                h = 20 + (k * 7 + y) % 19
                p.box(x, y - h, x + 15, y, (1., .3, .7, .1, .85)[(k * 3 + y) % 5], 0., 1)
        w = self.them[self.n % 6]
        head(p, 76, 118, 42, w, "shout" if self.t % .8 < .4 and self.t - self.ding > .8 else "ok" if self.t - self.oops > .7 else "mad", .5)
        top = 1. if isinstance(w["top"], str) else w["top"]
        p.poly([(6, 222), (22, 172), (130, 172), (146, 222)], top, 0., 3)
        pleased = self.t - self.ding < 1.1
        p.bubble(self.word if pleased else self.orders[self.n % 6][0], 262, 18, (122, 110), 24, 232)
        ink, mask = kitty.look("sleep" if int(self.t / 3) % 2 else "loaf", int(self.t * 8) % 24, self.coat, kitty.blink(self.t))
        p.paste(ink[:, ::-1], mask[:, ::-1], 455 - kitty.MID, 212 - kitty.FLOOR)
        p.box(0, 212, W, H, .55, 0., 3)
        # the sandwich
        p.poly([(166, 262), (188, 214), (362, 214), (384, 262)], 1., 0., 2)
        y = 238
        if self.made:
            p.oval(226, y - 12, 326, y + 16, .75, 0., 3)
        for k, what in enumerate(self.made[1:]):
            y -= 9 if what in FLAT else 0
            if what in FLAT:
                STUFF[what](p, 276, y)
            else:
                for d in range(12):
                    p.disc(240 + d * 7 + 3 * (d % 2), y - 2 + 5 * (d % 3), 2 if what != "Ketchup" else 4, 0. if what == "Pepper" else .2 if what == "Ketchup" else 1., 0., 1)
        if pleased:                                         # in paper, and gone
            k = (self.t - self.ding) / .7
            if k < 1:
                p.box(230, 206 - 190 * k * k, 322, 246 - 190 * k * k, 1., 0., 3, r=6); p.line([(230, 226 - 190 * k * k), (322, 226 - 190 * k * k)], 0., 2)
        # what it is, in order
        n = len(self.shelf)
        p.box(0, 262, W, H, .2, 0., 3)
        for k in range(-4, 5):                              # the supplies, going around
            i = math.floor(self.shown + .5) + k
            x = 256 + (i - self.shown) * 92
            p.box(x - 42, 268, x + 42, 336, .97 if i != int(self.at) else 1., 0., 2, r=6)
            STUFF[self.shelf[i % n]](p, x, 304)
        shake = 5 * math.sin(self.t * 60) if self.t - self.oops < .3 else 0
        p.box(210 + shake, 265, 302 + shake, 339, None, 0., 8, r=8); p.box(213 + shake, 268, 299 + shake, 336, None, 1., 3, r=6)
        wants = self.wants
        p.box(376, 78, 506, 100 + 20 * len(wants), 1., 0., 3)                                                             # the ticket
        y = 82
        for k, what in enumerate(wants):
            now = k == len(self.made)
            p.say(what, 394, y, 24 if now else 18, .55 if k < len(self.made) else 0., 0)
            if k < len(self.made):
                p.line([(390, y + 12), (482, y + 12)], 0., 2)
            elif now:
                p.poly([(380, y + 7), (391, y + 15), (380, y + 23)], 0.)
            y += 30 if now else 20
        here = self.shelf[int(self.at) % n]                 # what's in the frame, in words
        yes = here == wants[len(self.made)]
        p.box(8, 226, 158, 258, 0. if yes else 1., 0., 3, r=6); p.say(here, 83, 227, 24, float(yes))
        off = (self.shelf.index(wants[len(self.made)]) - int(self.at)) % n
        off -= n if off > n / 2 else 0
        if abs(off) > 2 and self.t % .5 < .32:              # it's around the corner
            s = 1 if off > 0 else -1
            p.poly([(256 + s * 250, 302), (256 + s * 228, 282), (256 + s * 228, 322)], 1., 0., 4)
        q = (self.t - self.when) / 1.5
        if 0 < q < 1:                                       # nobody saw that
            x, y = -40 + 600 * q, 206
            if self.pest == "rat":
                p.oval(x - 24, y - 18, x + 14, y + 4, .3); p.poly([(x + 6, y - 14), (x + 30, y - 2), (x + 8, y + 3)], .3); p.disc(x + 6, y - 14, 6, .6); p.line([(x - 22, y - 4), (x - 40, y - 8 + 5 * math.sin(self.t * 20)), (x - 54, y - 2)], 0., 3)
            else:
                p.oval(x - 13, y - 9, x + 11, y + 2, .1)
                for s in (-7, 0, 7):
                    p.line([(x + s, y), (x + s + 4 * math.sin(self.t * 50 + s), y + 7)], 0., 2)
                p.line([(x + 10, y - 6), (x + 24, y - 16)], 0., 2)
