"""December, the weekend and 47th Street: people in costume, a poster about the trains, and a man with a calculator."""
import math

from minigames.kit import Mini, Pen, bullet, ease, folk, front, head, toward
from screen import H, W, font

# -- SantaCon ------------------------------------------------------------------------------------

RUDE = "It\u2019s 11 AM!", "Go home, Kringle!", "You\u2019re on MY list!", "Hoboken\u2019s that way!", "Your mother\u2019s an elf!", "Santa pays rent!", "Nice beard, Kevin!", "Put him down!", "This is a church!", "You\u2019re 34!"
SLUR = "Ho ho... whoa", "WOOO!", "Where\u2019s Brad?", "I love you, man", "Is this Brooklyn?", "Jingle... uh", "Shots!", "Pizza!", "Which one\u2019s Prancer?"


def _far(z):
    return 1 / (1 + 4 * max(z, -.2))


def _street():
    """St. Marks Place, or near it. Fire escapes, all the way down."""
    p = Pen(.92)
    at = lambda side, z, up: (256 + side * 292 * _far(z), 132 + 200 * _far(z) - up * _far(z))                              # a point on the buildings
    p.poly([(256 - 292 * 5, 332 + 800), (256, 132), (256 + 292 * 5, 332 + 800)], .8, None)
    for side in (-1, 1):
        z = -.19
        for n in range(9):
            wide = (.13, .17, .15)[n % 3] * (1 + n * .42)
            a, b, tall = z, z + wide, (430, 380, 470, 400)[(n + side) % 4]
            p.poly([at(side, a, 0), at(side, a, tall), at(side, b, tall), at(side, b, 0)], (.55, .75, .45, .65)[(n * 2 + side) % 4], 0., 2)
            q = lambda u, up: at(side, 1 / _far(a) / 4 + (1 / _far(b) / 4 - 1 / _far(a) / 4) * u - .25, up)
            for f in range(5):
                y = 118 + f * 74
                if y > tall - 50:
                    continue
                for u in (.12, .42, .72):
                    p.poly([q(u, y), q(u, y + 44), q(u + .17, y + 44), q(u + .17, y)], .15 if (n + f + int(u * 10)) % 3 else 1., 0., 1)
                if n < 6:                                   # the fire escape
                    p.line([q(.05, y - 6), q(.68, y - 6)], 0., 4 if n < 3 else 2); p.line([q(.05, y + 14), q(.68, y + 14)], 0., 2)
                    for k in range(9 if n < 3 else 4):
                        u = .05 + k * .63 / (8 if n < 3 else 3)
                        p.line([q(u, y - 6), q(u, y + 14)], 0., 1)
                    p.line([q(.1, y - 6), q(.6, y - 74)] if f % 2 else [q(.6, y - 6), q(.1, y - 74)], 0., 3 if n < 3 else 1) if f else None
            p.poly([q(.08, 0), q(.08, 72), q(.92, 72), q(.92, 0)], .1, 0., 1); p.poly([q(.02, 72), q(.02, 96), q(.98, 96), q(.98, 72)], 1., 0., 1)                         # a bar
            z = b
    return p.im


class SantaCon(Mini):
    letter, title, goal = "L", "SantaCon", "Get down St. Marks without touching one."
    right, push, seconds, after = "Dodge", "Be rude", 13.5, 2.
    months = 10, 11, 12
    MANY = 17
    still = None

    def setup(self):
        r = self.rng
        if SantaCon.still is None:
            SantaCon.still = _street()
        self.x = self.to = 0.
        self.who = folk(r, hair="beanie", bag=True)
        self.them, t = [], .2
        for n in range(self.MANY):
            kind = r.choice(("santa", "santa", "elf", "deer"))
            top = dict(santa=.35, elf="stripes", deer=.5)[kind]
            who = folk(r, hair="short" if kind != "santa" else "side", dye=1. if kind == "santa" else .3, beard=kind == "santa", top=top, pants=dict(santa=.35, elf=.2, deer=.5)[kind], skirt=False, bag=False, shades=r.random() < .2)
            self.them.append(dict(kind=kind, who=who, at=t, x=r.uniform(-.95, .95), w=r.uniform(1.6, 3.), a=r.uniform(.12, .3), f=r.uniform(0, 6), z=1., hit=False, past=False, away=0., says=r.choice(SLUR) if r.random() < .5 else ""))
            t += r.uniform(.35, .85) if n % 5 else 0        # some come arm in arm
        self.passed = self.bumps = 0
        self.oof, self.yelled, self.rude = -9., -9., r.sample(RUDE, len(RUDE))
        self.said = 0
        self.rate, self.nerve = r.uniform(.07, .12), r.uniform(.2, .34)

    def guests(self):
        return [m["who"] for m in self.them]

    @staticmethod
    def lane(m, t):
        return min(max(m["x"] + m["a"] * math.sin(t * m["w"] + m["f"]) + .06 * math.sin(t * 7 + m["f"]), -1.05), 1.05)

    def turn(self, which, way):
        self.to = min(max(self.to + way * .17, -1), 1)

    def press(self, which):
        if self.t - self.yelled > 1.1:
            self.yelled, self.said = self.t, self.said + 1
            near = min((m for m in self.them if 0 < m["z"] < .6 and m["at"] < self.t), key=lambda m: m["z"], default=None)
            if near:                                        # it hurts their feelings
                near["away"], near["says"] = (1 if self.lane(near, self.t) >= self.x else -1) * .9, "Rude!"

    def step(self, dt):
        self.x += (self.to - self.x) * min(dt * 12, 1)
        for m in self.them:
            if self.t < m["at"] or m["z"] < -.19:
                continue
            m["z"] -= dt * (.27 + .25 * (1 - m["z"]) + (.35 if m["z"] < 0 else 0))
            if not m["past"]:                               # they only want a hug
                want = self.x - self.lane(m, self.t)
                m["x"] += (m["away"] or min(max(want, -.5), .5) * .85) * dt
                m["x"] = min(max(m["x"], -1.), 1.)
            if m["z"] <= 0 and not m["past"]:
                m["past"] = True
                if self.over is None and abs(self.lane(m, self.t) - self.x) < .27:
                    m["hit"], self.bumps, self.oof = True, self.bumps + 1, self.t
                else:
                    self.passed += 1
        if self.over is None and all(m["past"] for m in self.them):
            self.time_up()

    def time_up(self):
        n = self.passed
        self.finish(10 * n / self.MANY, "Not a drop on you!" if not self.bumps else f"{n} dodged. You smell like eggnog" if n > self.MANY * .6 else "You\u2019re one of them now")

    def bot(self):
        if not self.every(self.rate):
            return []
        near = sorted((m for m in self.them if m["at"] < self.t and 0 < m["z"] < .62), key=lambda m: m["z"])[:3]
        if near and near[0]["z"] < .18 and abs(self.lane(near[0], self.t) - self.x) < self.nerve and self.t - self.yelled > 1.2:
            return [("press", "R")]
        cost = lambda x: sum(math.exp(-((self.lane(m, self.t + m["z"]) - x) / .33) ** 2) / (m["z"] + .12) for m in near) + abs(x - self.x) * .5 + abs(x) * .2
        way = toward(self.to, min((k * .17 for k in range(-6, 7)), key=cost), .17) if near else 0
        return [("turn", "R", way)] if way else []

    def _reveler(self, p, m, s):
        x, foot, h = 256 + self.lane(m, self.t) * 205 * s, 132 + 200 * s, 176 * s
        q, u = self.t * m["w"] + m["f"], h / 100
        sway = math.cos(q) * .9
        w = 2 if h > 80 else 1
        kind = m["kind"]

        def dressed(P, bob):
            hx, hy = P(sway * 3, 98 + bob)
            r = 12 * u
            if kind == "santa":
                p.box(*P(-11, 52), *P(11, 48), 0., None); p.box(*P(-2.5, 53), *P(2.5, 47), 1., 0., 1); p.box(*P(-12, 45), *P(12, 41), 1., 0., w)
                p.poly([(hx - r, hy), (hx + r, hy), (hx + r * 1.5 * (1 if sway > 0 else -1), hy - r * .6), (hx, hy - r * 1.6)], .35, 0., w)
                p.disc(hx + r * 1.5 * (1 if sway > 0 else -1), hy - r * .4, r * .34, 1., 0., w); p.box(hx - r * 1.15, hy - r * .15, hx + r * 1.15, hy + r * .35, 1., 0., w, r=round(r * .2))
            elif kind == "elf":
                for side in (-1, 1):
                    p.poly([(hx + side * r * .7, hy + r * .9), (hx + side * r * 1.6, hy + r * .5), (hx + side * r * .75, hy + r * 1.3)], m["who"]["skin"], 0., w)
                p.poly([(hx - r, hy + r * .2), (hx + r, hy + r * .2), (hx + r * .5 * sway, hy - r * 2.1)], .2, 0., w); p.disc(hx + r * .5 * sway, hy - r * 2.1, r * .25, 1., 0., w)
                p.poly([(hx + k * r * .4, hy + r * (.55 if k % 2 else .1)) for k in range(-3, 4)] + [(hx + r, hy - r * .1), (hx - r, hy - r * .1)], 1., 0., 1)
            else:
                for side in (-1, 1):
                    pts = [(hx + side * r * .4, hy + r * .1), (hx + side * r * .9, hy - r * .9), (hx + side * r * .7, hy - r * 1.8)]
                    p.line(pts, 0., max(3 * u, 2)); p.line([pts[1], (hx + side * r * 1.7, hy - r * 1.4)], 0., max(3 * u, 2))
                p.disc(hx, hy + r * 1.25, r * .28, .3, 0., w)
            a, b = P(-24, 78 + 6 * math.sin(q * 1.7))        # a red cup
            p.poly([(a - 5 * u, b - 9 * u), (a + 5 * u, b - 9 * u), (a + 3.6 * u, b + 3 * u), (a - 3.6 * u, b + 3 * u)], .3, 0., w)
        if m["hit"] and self.t - self.oof < .8:
            foot += 6 * math.sin(self.t * 50)
        front(p, x, foot, h, m["who"], self.t * m["w"] / 2 + m["f"], ((-24, 74 + 6 * math.sin(q * 1.7)), (22 + 5 * math.sin(q), 60 + 16 * math.sin(q * 1.3))), ("shout", "glad", "shut")[int(q) % 3], math.sin(q), sway, dressed)
        if m["says"] and .02 < m["z"] < .3:
            p.loud(m["says"], min(max(x, 90), W - 90), max(foot - h * 1.42 - 22, 14), 18, 0., 1., 3)

    def draw(self, p):
        p.im.paste(self.still)
        for k in range(30):
            x, y = (k * 71 + self.t * 22 + 8 * math.sin(self.t + k)) % W, (k * 47 + self.t * 46) % 330
            p.disc(x, y, 2, 1., .3, 1)
        me = False
        for m in sorted((m for m in self.them if m["at"] < self.t and m["z"] > -.19), key=lambda m: -m["z"]):
            if m["z"] <= 0 and not me:
                self._me(p); me = True
            self._reveler(p, m, _far(m["z"]))
        if not me:
            self._me(p)
        if self.t - self.oof < .7:
            p.loud("OOF", 256 + self.x * 205, 90 + 8 * math.sin(self.t * 40), 48, 1., 0., 4)
        elif self.t - self.yelled < 1.1:
            p.bubble(self.rude[(self.said - 1) % len(self.rude)], min(max(256 + self.x * 205, 130), W - 130), 118, (256 + self.x * 205, 178), 24, 240)
        p.box(436, 18, 504, 58, 0., 1., 2, r=6); p.say(self.passed, 470, 18, 36, 1.)

    def _me(self, p):
        """From behind."""
        x, foot, u = 256 + self.x * 205, 338, 1.6
        w, step = self.who, math.sin(self.t * 8)
        for side in (-1, 1):
            p.limb([(x + side * 8, foot - 70), (x + side * 10, foot - 6 - 5 * max(step * side, 0))], w["pants"], 13)
        for side in (-1, 1):
            p.limb([(x + side * 19, foot - 116), (x + side * 27, foot - 92), (x + side * 24, foot - 70 + 5 * step * side)], .3, 10)
        p.box(x - 21, foot - 124, x + 21, foot - 62, .3, 0., 2, r=8); p.box(x - 14, foot - 116, x + 14, foot - 76, .7, 0., 2, r=6); p.line([(x - 9, foot - 92), (x + 9, foot - 92)], 0., 2)
        p.box(x - 6, foot - 130, x + 6, foot - 120, w["skin"], None); p.disc(x, foot - 143, 17, w["dye"], 0., 2); p.cap(x - 18, foot - 164, x + 18, foot - 128, 180, 360, .2, 0., 2); p.box(x - 19, foot - 150, x + 19, foot - 143, .6, 0., 2); p.disc(x, foot - 165, 5, 1.)


# -- the weekend ---------------------------------------------------------------------------------

LINES = "1234567ACEFGLMNQR"
CHANGES = ("Skips W 4 St", "Skips 14 St", "Skips Canal St", "Runs on the Q line", "Runs on the F line", "Runs on the A line", "No service", "Every 20 minutes", "Runs local", "Runs express. Sorry", "Ends at Essex St", "Ends at Queens Plaza", "Is now a bus", "Only goes to Queens",
           "Only goes uptown", "Is the G now", "Goes to 1987", "Skips your stop", "Back in spring")
STICKERS = "HELLO", "LOST CAT", "YERRR", "I WAS HERE", "4 SALE", "DJ LARRY", "RATS 4EVER", "NO PANTS", "BAND PRACTICE", "ZORP"


class Confusion(Mini):
    letter, title, goal = "S", "Mass Confusion", "Read the poster, while there is a poster."
    right, push, seconds, after = "Find it", "That one", 14., 2.2
    READ, COVER = 4.2, 1.7

    def setup(self):
        r = self.rng
        trains = r.sample(LINES, 5)
        what = r.sample(CHANGES, 8)
        self.poster = list(zip(trains, what))
        while any(c.startswith(f"Runs on the {a} ") or c.startswith(f"Is the {a} ") for a, c in self.poster):
            r.shuffle(what)
            self.poster = list(zip(trains, what))
        right = r.choice(self.poster)
        wrong = {(right[0], r.choice(what[5:]))}            # that train, but not that
        while len(wrong) < 3:
            a, c = r.choice(trains), r.choice(what[:5] if len(wrong) == 1 else what)
            if (a, c) not in self.poster and not c.startswith((f"Runs on the {a} ", f"Is the {a} ")):
                wrong.add((a, c))
        self.list = [right, *sorted(wrong)]
        r.shuffle(self.list)
        self.right_ = self.list.index(right)
        self.at, self.given = 0, None
        self.mess = [(r.choice(("tag", "tag", "sticker", "sticker", "face")), r.uniform(70, 440), 98 + (k % 6) * 43 + r.uniform(-10, 10), r.choice(STICKERS), r.random()) for k in range(24)]
        self.sure = self.right_ if r.random() < .85 else r.randrange(4)
        self.think = r.uniform(.5, 1.4)

    def turn(self, which, way):
        if self.t > self.READ + self.COVER:
            self.at = (self.at + way) % 4

    def press(self, which):
        t = self.t - self.READ - self.COVER
        if t < .2:
            return
        self.given = self.at
        if self.at == self.right_:
            self.finish(10 - max(t - 3, 0) * .7, "You could work for the MTA!")
        else:
            self.finish(0, "You\u2019re in Canarsie now")

    def time_up(self):
        self.finish(0, "Take a cab")

    def bot(self):
        if self.t < self.READ + self.COVER + self.think or not self.every(.35):
            return []
        return [("turn", "R", 1)] if self.at != self.sure else [("press", "R")]

    @staticmethod
    def _row(p, x, y, train, what, size=24, g=0.):
        p.disc(x, y + 16, 17, g, None); p.say(train, x + 1, y + 1, 24, 1. - g); p.say(what, x + 28, y + 1, size, g, 0)

    def _splat(self, p, k, t):
        kind, x, y, word, q = self.mess[k]
        if kind == "tag":                                   # with a marker that's running out
            pts = [(x - 90 + 180 * a / 13, y + 16 + (24 - 8 * q) * math.sin(a * (1.7 + q) + q * 9) * (1 if a % 2 else -.6)) for a in range(max(int(14 * min(t / .15, 1)), 2))]
            p.line(pts, 0., 11); [p.disc(*a, 5, 0., None) for a in pts]
        elif kind == "sticker":
            r = 1 + 1.2 * max(1 - t / .1, 0)
            f = font(24, "Geneva", "bold").getlength(word) / 2 + 12
            q_ = Pen(1., round(f * 2), 44)
            q_.box(0, 0, f * 2 - 1, 43, 1. if q > .4 else 0., 0., 3); q_.say(word, f, 5, 24, 0. if q > .4 else 1.)
            mask = Pen(1., *q_.im.size)
            size = round(q_.im.width * r), round(44 * r)
            turn = (q - .5) * 30
            a, b = q_.im.resize(size).rotate(turn, expand=True), mask.im.resize(size).rotate(turn, expand=True)
            p.im.paste(a, (int(x - a.width / 2), int(y + 16 - a.height / 2)), b)
        else:
            p.disc(x, y + 14, 27, 1., 0., 4); p.disc(x - 9, y + 7, 4, 0.); p.disc(x + 9, y + 7, 4, 0.); p.arc(x, y + 14, 15, 20, 160, 0., 4)

    def draw(self, p):
        p.box(0, 0, W, H, .8, None)
        for y in range(0, H, 28):                           # tile
            for x in range(-(y // 28 % 2) * 28, W, 56):
                p.box(x, y, x + 56, y + 28, .97, .6, 1)
        p.box(26, 18, W - 26, H - 6, 1., 0., 5); p.box(26, 18, W - 26, 66, 0., None); p.say("This Weekend", 42, 21, 36, 1., 0)
        for k, (a, c) in enumerate(self.poster):
            self._row(p, 62, 76 + k * 49, a, c)
        gone = self.t - self.READ
        for k in range(len(self.mess)):
            if gone > k * self.COVER / len(self.mess):
                self._splat(p, k, gone - k * self.COVER / len(self.mess))
        if self.visitor and gone > .5:                      # somebody's drawn what they saw
            p.cryptid(self.visitor, 430, 334, 128)
        t = gone - self.COVER
        if t > 0:
            y0 = 58 + 300 * (1 - ease(t / .2))
            p.box(8, y0, W - 8, y0 + 280, 1., 0., 5, r=10); p.say("Which one was it?", 256, y0 + 6, 24, 0.)
            for k, (a, c) in enumerate(self.list):
                y = y0 + 44 + k * 45
                on = k == self.at
                if on:
                    p.box(18, y - 5, W - 18, y + 38, 0., None, r=8)
                self._row(p, 46, y, a, c, 24, float(on))
                if self.over is not None and k == self.right_:
                    for s in (-1, 1):
                        p.box(18 - s, y - 5 - s, W - 18 + s, y + 38 + s, None, 0. if not on else 1., 3, r=8)
                    p.line([(446, y + 14), (456, y + 26), (478, y + 2)], float(on), 6)


# -- 47th Street ---------------------------------------------------------------------------------

DODGES = "Make a fair offer, and we have a deal.", "What price works for you?", "Well, this piece is very unique.", "For you? You tell me.", "You have a good eye. Say a number.", "My cousin would kill me.", "Forget price. Look at it!", "What did you want to spend?"
COUNTERS = "You\u2019re killing me. {}.", "For that I\u2019d keep it. {}.", "I have four kids. {}.", "I paid more! {}.", "Cash? Then {}.", "Don\u2019t insult it. {}.", "Because it\u2019s you, {}.", "Today only: {}."
PIECES = ("lion", "The lion"), ("ring", "The ring"), ("watch", "The Rolex"), ("earrings", "The earrings")
CLOSE = 1.2                                                 # what's still a good price: this many times what he'd have taken


def money(x):
    """A round number, as people say them."""
    unit = 10 ** (math.floor(math.log10(x)) - 1)
    return int(max(round(x / unit / 5) * 5 * unit if x / unit >= 30 else round(x / unit) * unit, 50))


def said(x):
    return f"${x:,}"


class Haggle(Mini):
    letter, title, goal = "B", "Haggle", "47th Street. Don\u2019t pay what he says."
    right, push, seconds, after = "Your price", "Say it", 32., 3.
    ROUNDS, BETWEEN = 3, (.2, .4, .6, .8)
    EXTRA, HURT = (1.1, 1.4), (.6, 1.4)                        # with these, three sensible ways to haggle get a good price half of the time, in 1,000 tries of each

    def setup(self):
        r = self.rng
        self.piece, self.name = r.choice(PIECES)
        self.secret = money(math.exp(r.uniform(math.log(130), math.log(4800))))
        self.dealer = folk(r, hair=r.choice(("side", "short", "fedora")), dye=r.choice((0., .3, .8)), beard=r.random() < .6, glasses=True, shades=False, top=.15)
        low = r.randrange(min(int(math.log(self.secret * .45 / 50, 2.6)), 4) + 1) if self.secret > 112 else 0               # which of the five it's just above says nothing
        first = self.secret * r.uniform(.45, .98) / 2.6 ** low
        first *= min(10000 / (first * 2.6 ** 4), 1)
        self.offers = self._apart([max(first * 2.6 ** k, 50) for k in range(5)])
        self.at, self.round, self.mine, self.his = 2, 0, 0, None
        self.words = r.sample(DODGES, 3)
        self.back = r.sample(COUNTERS, 3)
        self.since, self.paid, self.last = 0., None, False
        self.pause = r.uniform(1., 1.7)
        self.mood = r.gauss(0, .16)

    @staticmethod
    def _apart(some):
        out = []
        for x in some:
            x = money(x)
            while out and x <= out[-1]:
                x = money(out[-1] * 1.13 + 5)
            out.append(x)
        return out

    def turn(self, which, way):
        self.at = min(max(self.at + way, 0), 1 if self.last else 4)

    def press(self, which):
        if self.t - self.since < .3:
            return
        self.since = self.t
        if self.last:
            return self._buy(self.his) if self.at == 0 else self._walk()
        x = self.offers[self.at]
        if x >= self.secret or self.his and x >= self.his:
            return self._buy(x)
        self.mine, self.round = x, self.round + 1
        ask = min(self._wants(x), 10000)
        self.his = min(ask, money(self.his * .97)) if self.his and money(self.his * .97) > self.secret else ask
        if self.round == self.ROUNDS:
            self.last, self.at = True, 0
        else:
            unit = 10 ** math.floor(math.log10(max(min(x, self.his - x) / 6, 1)))
            self.offers = [round(x * (self.his / x) ** q / unit) * unit for q in self.BETWEEN] + [self.his]
            self.at = 2

    def _wants(self, x):
        """What he says to that. The more of an insult it was, the more he wants, and nobody can work it out from that alone."""
        return money(self.secret * (self.rng.uniform(*self.EXTRA) + self.rng.uniform(*self.HURT) * (1 - x / self.secret)))

    def _buy(self, x):
        self.paid = x
        over = x / self.secret
        if over <= CLOSE:
            self.finish(10 - (over - 1) * 14, "What a deal!")
        else:
            self.finish(max(5 - (over - CLOSE) * 4.5, -1 if over > 3 else 0), "You overpaid" if over < 2 else "He\u2019s calling his cousin")

    def _walk(self):
        good = self.his > self.secret * CLOSE
        self.finish(5 if good else 1, "\u201cWait! My friend!\u201d" if good else "That was a good price")

    def time_up(self):
        self.finish(0, "He closed for lunch")

    def bot(self):
        """Low at first, then in the middle of what's been said, and the last price if it's near."""
        if self.t - self.since < self.pause:
            return []
        if self.last:
            want = 0 if self.his / self.mine < 1.42 + self.mood else 1
        elif not self.round:
            want = 1 if self.mood < .05 else 2
        else:
            want = 1 if self.mood < -.02 else 2
        way = toward(self.at, want)
        return ([("turn", "R", way)] if way else [("press", "R")]) if self.every(.18) else []

    def _jewel(self, p, x, y):
        t = self.t
        if self.piece == "lion":
            for side in (-1, 1):
                for k in range(9):
                    p.disc(x + side * (24 + k * 6.5), y - 36 - k * 3 + (8 - k) * .2 * k, 6, .9, 0., 2)
            for k in range(16):
                q = k * math.pi / 8
                p.poly([(x + 40 * math.cos(q), y + 37 * math.sin(q)), (x + 27 * math.cos(q - .25), y + 25 * math.sin(q - .25)), (x + 27 * math.cos(q + .25), y + 25 * math.sin(q + .25))], .6, 0., 2)
            p.disc(x, y, 27, .9, 0., 3)
            for side in (-1, 1):
                p.disc(x + side * 10, y - 7, 5, 1., 0., 2); p.disc(x + side * 10, y - 7, 2, 0.); p.line([(x + side * 5, y + 9), (x + side * 21, y + 6)], 0., 1)
            p.poly([(x - 6, y + 1), (x + 6, y + 1), (x, y + 8)], 0.); p.cap(x - 11, y + 4, x + 11, y + 22, 0, 180, 0., 0., 1); p.box(x - 7, y + 13, x - 4, y + 17, 1., None); p.box(x + 4, y + 13, x + 7, y + 17, 1., None)
        elif self.piece == "ring":
            p.arc(x, y + 18, 31, 0, 360, 0., 13); p.arc(x, y + 18, 28, 0, 360, .9, 7)
            p.poly([(x - 34, y - 26), (x - 20, y - 42), (x + 20, y - 42), (x + 34, y - 26), (x, y + 8)], 1., 0., 3); p.line([(x - 34, y - 26), (x + 34, y - 26)], 0., 2)
            for a in (-12, 12):
                p.line([(x + a, y - 26), (x, y + 6)], 0., 1); p.line([(x + a, y - 26), (x + a * 1.6, y - 41)], 0., 1); p.line([(x + a, y - 26), (x, y - 41)], 0., 1)
        elif self.piece == "watch":
            p.box(x - 17, y - 54, x + 17, y + 54, .8, 0., 3, r=5)
            for k in range(-50, 54, 9):
                p.line([(x - 16, y + k), (x + 16, y + k)], 0., 1)
            p.disc(x, y, 33, .8, 0., 3); p.disc(x, y, 26, 1., 0., 2); p.box(x + 32, y - 5, x + 40, y + 5, .8, 0., 2)
            for k in range(12):
                p.disc(x + 21 * math.cos(k * math.pi / 6), y + 21 * math.sin(k * math.pi / 6), 1.5, 0., None)
            p.line([(x, y), (x - 10, y - 8)], 0., 3); p.line([(x, y), (x + 9, y - 13)], 0., 2); q = int(t * 2) * .105 * 3; p.line([(x, y), (x + 19 * math.cos(q), y + 19 * math.sin(q))], 0., 1)
        else:
            for side in (-1, 1):
                a = x + side * 28 + 2 * math.sin(t * 2.5 + side)
                p.arc(a, y - 40, 7, 150, 400, 0., 3); p.disc(a, y - 24, 9, 1., 0., 2); p.poly([(a - 14, y - 14), (a + 14, y - 14), (a + 18, y + 8), (a, y + 36), (a - 18, y + 8)], 1., 0., 3); p.line([(a - 18, y + 8), (a + 18, y + 8)], 0., 1); p.line([(a - 6, y + 8), (a, y + 34), (a + 6, y + 8), (a, y - 14), (a - 6, y + 8)], 0., 1)
        for k in range(3):                                  # it sparkles, whatever it is
            q = (t * 1.1 + k / 3) % 1
            r = 11 * math.sin(q * math.pi)
            sx, sy = x + (-30, 26, 4)[(k + int(t * 1.1 + k / 3)) % 3], y + (-34, -8, 24)[k]
            p.poly([(sx, sy - r), (sx + r * .2, sy - r * .2), (sx + r, sy), (sx + r * .2, sy + r * .2), (sx, sy + r), (sx - r * .2, sy + r * .2), (sx - r, sy), (sx - r * .2, sy - r * .2)], 1., 0., 1)

    def draw(self, p):
        p.box(0, 0, W, H, .3, None)
        for k in range(5):                                  # the other hundred dealers
            p.box(k * 112 - 20, 14, k * 112 + 78, 44, 1. if k % 2 else 0., 1., 2); p.say(("GOLD", "WE BUY", "CASH", "GOLD", "WE SELL")[k], k * 112 + 29, 18, 18, 0. if k % 2 else 1.)
        if self.visitor:                                    # shopping
            p.cryptid(self.visitor, 560 - self.t * 46 % 700, 230, 150, "walk", self.t, -1)
        t = self.t - self.since
        done = self.over is not None
        mood = ("glad" if self.paid and self.paid > self.secret * CLOSE else "wow" if self.paid else "shout") if done else "shout" if t < 1.6 and int(self.t * 7) % 2 else "ok" if not self.round or t > 1.6 else "mad"
        d = self.dealer
        p.poly([(2, 236), (22, 176), (134, 176), (154, 236)], .15, 0., 3); p.poly([(56, 176), (100, 176), (78, 226)], 1., 0., 2); head(p, 78, 122, 45, d, mood, .5)
        p.arc(78, 166, 34, 20, 160, 0., 9); p.arc(78, 166, 34, 22, 158, 1., 4)                                            # his own stock
        p.box(0, 230, W, H, .7, 0., 3); p.box(8, 238, W - 8, 262, .95, None)
        p.box(362, 130, 500, 254, .1, 0., 3, r=14); self._jewel(p, 431, 192)
        words = self.words[0] if self.his is None else self.back[(self.round - 1) % 3].format(said(self.his))
        if done:
            words = f"I\u2019d have taken {said(self.secret)}!" if self.paid else f"OK, OK! {said(self.secret)}!"
        p.bubble(words, 322, 52, (128, 118), 24, 300)
        if self.his and not done:                           # he shows it on a calculator. They all do
            y = 178 + 80 * (1 - ease(t / .25))
            p.box(176, y, 342, 262, .25, 0., 3, r=8); p.box(184, y + 8, 334, y + 44, .95, 0., 2); p.say(f"{self.his:,}", 328, y + 6, 36, 0., 1)
            for k in range(8):
                p.box(188 + k % 4 * 37, y + 51 + k // 4 * 18, 216 + k % 4 * 37, y + 63 + k // 4 * 18, 1., 0., 1)
        p.box(0, 262, W, H, 0., None)
        if self.last:
            for k, (word, x, wide) in enumerate(((f"Buy: {said(self.his)}", 150, 140), ("Walk away", 392, 108))):
                on = k == self.at
                p.box(x - wide, 284, x + wide, 332, 1. if on else .0, 1., 3, r=10); p.say(word, x, 292, 24, 0. if on else 1.)
            p.say("Last chance", 256, 262, 18, 1.)
        else:
            p.say(f"Your offer: {self.round + 1} of 3", 256, 262, 18, 1.)
            for k, x in enumerate(self.offers):
                on, cx = k == self.at, 52 + k * 102
                p.box(cx - 48, 286, cx + 48, 334, 1. if on else 0., 1., 3, r=10); p.say(said(x), cx, 293, 24 if font(24, "Geneva", "bold").getlength(said(x)) < 90 else 18, 0. if on else 1.)
