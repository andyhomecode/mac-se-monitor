"""On the street: a bicycle on the sidewalk, a horn, a walk at a New Yorker's speed, somewhere to park, a map, and a camera."""
import functools
import math

from PIL import ImageFilter

from minigames import sights
from minigames.kit import Mini, Pen, ease, folk, front, head, nape, side, toward
from screen import H, W

HEYS = "HEY!", "I\u2019m walkin\u2019 here!", "Watch it!", "The STREET!", "My coffee!", "Moron!"


class CitiBike(Mini):
    letter, title, goal = "B", "Citi Bike", "Ride it on the sidewalk. Mind the people."
    right, seconds, after = "Steer", 6.5, 1.5
    SKY, NEAR, SPEED = 104, 2.7, 9.

    def setup(self):
        r = self.rng
        self.at = self.to = 0.
        self.z, self.hits, self.lean = 0., 0, 0.
        self.hit_at, self.word = -9, ""
        self.them, lane = [], r.uniform(-.7, .7)
        z = 15.
        while z < 58:
            self.them.append([z, lane, folk(r), r.random() * 6, r.random() < .5, False])
            if r.random() < .55:                            # they come in twos
                self.them.append([z + r.uniform(-.3, .8), lane + r.choice((-.42, .42)), folk(r), r.random() * 6, False, False])
            z += r.uniform(5.4, 7.4)
            lane = max(min(-lane * r.uniform(.2, 1.1) + r.uniform(-.4, .4), .75), -.75)

    def guests(self):
        return [h[2] for h in self.them]

    def turn(self, which, way):
        if which == "R":
            self.to = max(min(self.to + way * .15, .95), -.95)

    def step(self, dt):
        go = 1 if self.over is None else max(1 - (self.t - self.over) / .8, 0)
        self.z += self.SPEED * go * dt
        self.lean += ((self.to - self.at) - self.lean) * min(dt * 9, 1)
        self.at += (self.to - self.at) * min(dt * 9, 1)
        for h in self.them:
            if not h[5] and h[0] - self.z < self.NEAR:
                h[5] = True
                if abs(h[1] - self.at) < .27 and self.over is None:
                    self.hits += 1
                    self.hit_at, self.word = self.t, self.rng.choice(HEYS)

    def time_up(self):
        self.finish(max(10 - 3 * self.hits, 0), ("Nobody hurt!", "Just the one", "Two is a lot", "It\u2019s bowling!")[min(self.hits, 3)])

    def bot(self):
        if not self.every(.1):
            return []
        near = [h for h in self.them if 0 < h[0] - self.z - self.NEAR < 9]
        if not near or self.rng.random() < .55:
            return []
        first = min(h[0] for h in near)
        lanes = [h[1] for h in near if h[0] < first + 2.2]
        best = max((k / 10 for k in range(-9, 10)), key=lambda x: min(min(abs(x - v) for v in lanes), .42) - abs(x - self.to) * .06)
        return [("turn", "R", 1 if best > self.to else -1)] if abs(best - self.to) > .1 else []

    def _spot(self, z, lane):
        s = 3 / max(z, .4)
        return W / 2 + (lane - self.at) * 330 * s, self.SKY + 190 * s, s

    def draw(self, p):
        shake = 5 * math.sin(self.t * 60) if self.t - self.hit_at < .3 else 0
        p.box(0, 0, W, H, .97, None)
        far, near = 60, 1.2
        q = lambda z, lane: self._spot(z, lane)[:2]
        x0, x1 = q(far, -1.15)[0], q(far, 1.15)[0]
        for n, (x, y, w) in enumerate(((140, 60, 40), (190, 40, 34), (300, 50, 30), (344, 30, 44))):                     # the city
            p.box(x, y, x + w, self.SKY + 6, .8 if n % 2 else .9, .4, 1)
        p.poly([q(far, 1.15), q(near, 1.15), (W + 400, H + 60), (W + 400, self.SKY)], .55, None)                          # the street, and the walk
        p.poly([q(far, -1.15), q(far, 1.15), q(near, 1.15), q(near, -1.15)], .93, 0., 2)
        base = self.z % 3
        for k in range(1, 20):                              # the cracks
            z = k * 3 - base + .8
            p.line([q(z, -1.15), q(z, 1.15)], .6, 1)
        for lane in (-.38, .38):
            p.line([q(far, lane), q(near, lane)], .6, 1)
        side_ = lambda z, up: (q(z, -1.15)[0], self.SKY + 190 * 3 / z - up * 3 / z)
        p.poly([side_(far, 0), side_(near, 0), side_(near, 460), side_(far, 460)], .75, 0.)                              # stores
        for k in range(12, -1, -1):
            a, b = k * 5 - self.z % 5 + 1.2, k * 5 - self.z % 5 + 5.2
            n = (k + int(self.z // 5)) % 4
            if a > .9:
                p.poly([side_(a, 0), side_(b, 0), side_(b, 190), side_(a, 190)], (.25, .4, .1, .5)[n])
                p.poly([side_(a - .2, 190), side_(b + .2, 190), side_(b + .2, 250), side_(a - .2, 250)], (1., .2, .6, 1.)[n])
        for k in range(11, -1, -1):                         # parked cars
            z = k * 6 - self.z % 6 + 1.6
            x, y, s = self._spot(z, 1.32)
            if z > 1.4:
                g = (.2, .8, .5)[(k + int(self.z // 6)) % 3]
                p.box(x, y - 88 * s, x + 170 * s, y - 14 * s, g); p.poly([(x + 14 * s, y - 86 * s), (x + 28 * s, y - 130 * s), (x + 142 * s, y - 130 * s), (x + 156 * s, y - 86 * s)], .3)
                p.disc(x + 18 * s, y - 60 * s, 9 * s, 1.); p.disc(x + 152 * s, y - 60 * s, 9 * s, 1.); p.box(x + 6 * s, y - 16 * s, x + 40 * s, y, 0.)
        for z, lane, who, phase, dog, hit in sorted(self.them, key=lambda h: -h[0]):
            d = z - self.z
            if .9 < d < 34 and not (hit and d < 1.6):
                x, y, s = self._spot(d, lane)
                front(p, x, y, 205 * s, who, self.t + phase, ((-34, 92), (34, 96)) if hit or d < 5.5 and abs(lane - self.at) < .3 else None, "wow" if d < 7 and abs(lane - self.at) < .34 else "ok")
        y = H + 10 + abs(shake)                             # the bike
        c, l = W / 2 + shake, self.lean * 260
        P = lambda a, b: (c + a * math.cos(l / 300) - b * math.sin(l / 300) * .8, y - b - a * math.sin(l / 300) * .9)
        p.poly([P(-58, 74), P(58, 74), P(44, 8), P(-44, 8)], .25, 0., 3)
        for k in range(-3, 4):
            p.line([P(k * 15, 74), P(k * 12, 8)], .8, 2)
        p.poly([P(-50, 60), P(50, 60), P(46, 30), P(-46, 30)], 1., 0., 3); p.say("Citi Bike", *(lambda q: (q[0], q[1] - 14))(P(0, 45)), 18, 0.)
        p.limb([P(-40, 78), P(-96, 86), P(-150, 62)], .3, 11); p.limb([P(40, 78), P(96, 86), P(150, 62)], .3, 11)
        for s in (-1, 1):
            p.limb([P(s * 128, 72), P(s * 160, 57)], 0., 16); p.limb([P(s * 200, -20), P(s * 142, 66)], .85, 26, by=3); p.disc(*P(s * 140, 68), 19, .85, 0., 3)
            for k in range(3):
                p.line([P(s * (130 + k * 9), 84 - k * 4), P(s * (126 + k * 9), 68 - k * 4)], 0., 2)
        p.disc(*P(70, 92), 10, 1.)
        if self.t - self.hit_at < 1.1:
            p.bubble(self.word, 256, 20, (256, 118), 36, 420)


class Honk(Mini):
    letter, title, goal = "4", "Honk the Horn", "The light\u2019s about to change. Let him know."
    push, seconds, after = "HONK", 9., 3.4
    BACK = "WHAT?!", "I SEE IT!", "Yeah, yeah!", "Go around!", "You in a rush?", "I\u2019m WAITING here!", "Your mother!"

    def setup(self):
        self.green = self.rng.uniform(1.3, 4.2)
        self.ms = None
        self.early = False
        self.quick = min(max(self.rng.gauss(.27, .09), .16), .7)
        self.him = folk(self.rng, shades=False)
        self.word = self.rng.choice(self.BACK)
        self.plate = self.rng.choice(("GO KNICKS", "I BRAKE", "FUHGEDDA", "MY TURN", "4 KIDS"))

    def press(self, which):
        if self.t < self.green:
            self.early = True
            self.finish(0, "It\u2019s still red!")
        else:
            self.ms = round((self.t - self.green) * 1000)
            self.finish(max(12 - self.ms / 75, 1), f"{self.ms} milliseconds")

    def step(self, dt):
        if self.over is None and self.t - self.green > 2:
            self.finish(0, "They honked at you")

    def bot(self):
        return [("press", "R")] if self.t >= self.green + self.quick else []

    def draw(self, p):
        go = self.t >= self.green
        p.box(0, 0, W, H, .95, None)
        for n, (x, y, w, g) in enumerate(((0, 0, 84, .55), (70, 24, 62, .75), (120, 60, 50, .85), (424, 0, 100, .55), (380, 34, 56, .75), (344, 70, 44, .85))):
            p.box(x, y, x + w, 200, g)
            for a in range(int(x + 9), int(x + w - 10), 15):
                for b in range(max(y + 10, 16), 190, 19):
                    p.box(a, b, a + 6, b + 9, .15 if (a * 7 + b) % 3 else 1., None)
        p.poly([(214, 160), (298, 160), (W + 90, H), (-90, H)], .6)
        p.line([(256, 160), (256, H)], 1., 4)
        for k in range(5):
            p.box(120 + k * 58, 178, 150 + k * 58, 186, 1., None)
        if self.visitor:                                    # always at the crosswalk, always slowly
            p.cryptid(self.visitor, -40 + self.t * 70, 188, 84, "walk", self.t)
        # the light
        p.line([(W, 22), (300, 22)], 0., 7); p.line([(W, 22), (300, 22)], .5, 3); p.box(272, 14, 318, 122, .15, 0., 3, r=6)
        for k, lit in enumerate((not go, False, go)):
            p.disc(295, 32 + k * 34, 14, 1. if lit else .3, 0., 2)
            if lit:
                for a in range(8):
                    q = a * math.pi / 4 + self.t
                    p.line([(295 + 20 * math.cos(q), 32 + k * 34 + 20 * math.sin(q)), (295 + (30 + 3 * math.sin(self.t * 9)) * math.cos(q), 32 + k * 34 + 30 * math.sin(q))], 0., 3)
        # the one who's in the way
        off = 0 if self.ms is None else max(self.t - self.over - 1.7, 0) ** 2 * 60
        k = 1 / (1 + off / 34)
        x, y, r = 256, 168 + 102 * k, lambda v: v * k
        p.box(x - r(104), y - r(18), x - r(66), y + r(12), 0.); p.box(x + r(66), y - r(18), x + r(104), y + r(12), 0.)
        p.poly([(x - r(86), y - r(74)), (x - r(66), y - r(124)), (x + r(66), y - r(124)), (x + r(86), y - r(74))], .85, 0., 3)
        p.poly([(x - r(72), y - r(78)), (x - r(56), y - r(116)), (x + r(56), y - r(116)), (x + r(72), y - r(78))], .3)
        if k > .5:
            u = self.t - self.over if self.early or self.ms is not None else -1
            if u < .15:                                     # he's looking at something, and it isn't the light
                nape(p, x - r(28) + 2 * math.sin(self.t * 1.3), y - r(92), r(17), self.him)
            else:
                head(p, x - r(28), y - r(92), r(17), self.him, "shout" if u % .5 < .28 else "mad", -1.4 * (1 - ease((u - .15) / .25)))
        p.box(x - r(112), y - r(76), x + r(112), y - r(8), .35, 0., 3, r=9)
        lit = 1. if not go or self.over is None else .5
        for s in (-1, 1):
            p.box(x + s * r(104), y - r(64), x + s * r(74), y - r(44), lit)
        p.box(x - r(48), y - r(50), x + r(48), y - r(22), 1.)
        if k > .7:
            p.say(self.plate, x, y - r(46), 14, 0.)
        p.box(x - r(116), y - r(18), x + r(116), y - r(4), .8)
        if self.over is not None and (self.early or self.ms is not None) and k > .6 and self.t - self.over > .35:
            u = self.t - self.over - .35                    # and out of the window
            out, shake = ease(u / .2), 9 * math.sin(self.t * 26)
            fx, fy = x - r(84 + 44 * out) + shake * .4, y - r(84 + 44 * out) + shake
            top = 1. if isinstance(self.him["top"], str) else self.him["top"]
            p.limb([(x - r(76), y - r(82)), (x - r(76 + 40 * out), y - r(78)), (fx, fy + r(14))], top, r(13), by=3); p.disc(fx, fy, r(15), self.him["skin"], 0., 3)
            for a in range(3):
                p.line([(fx - r(8), fy - r(6 - a * 6)), (fx + r(5), fy - r(6 - a * 6))], 0., 2)
            p.bubble(self.word, 150, 28, (x - r(34), y - r(114)), 24, 250)
        # our taxi
        p.poly([(-4, H), (-4, 290), (120, 268), (392, 268), (W + 4, 290), (W + 4, H)], .2, 0., 3); p.poly([(0, 0), (22, 0), (-2, 200)], .1); p.poly([(W, 0), (W - 22, 0), (W + 2, 200)], .1)
        p.box(396, 250, 500, 300, .1, 0., 3, r=5); p.say(f"${3.15 + int(self.t / 1.6) * .25:.2f}", 448, 258, 24, 1.)
        push = self.over is not None and self.t - self.over < .5 and not self.says.startswith("They")
        p.arc(150, 356, 96, 180, 360, 0., 20); p.arc(150, 356, 93, 180, 360, .7, 13)
        p.disc(150, 352, 42, .9 if not push else .5, 0., 3); p.say("HONK", 150, 322, 18, 0.)
        hx, hy = (176, 330) if push else (212, 312 + 3 * math.sin(self.t * 4))
        p.limb([(300, 380), (hx + 8, hy + 8)], .3, 30, by=3); p.disc(hx, hy, 19, .85, 0., 3)
        for a in range(3):
            p.limb([(hx - 6, hy - 9 + a * 9), (hx - 22, hy - 6 + a * 8)], .85, 7)
        if self.over is not None and not self.says.startswith("They") and self.t - self.over < .75:
            j = 4 * math.sin(self.t * 70)
            p.loud("HOOOONK!", 256 + j, 206, 48, 1., 0., 5)
        elif self.says.startswith("They"):
            p.loud("HONK! HONK!", 256, 176, 48, 1., 0., 5)


class SpeedWalk(Mini):
    letter, title, goal = "D", "Speed Walk", "Left foot, right foot. You\u2019re late, and they\u2019re from Ohio."
    left, right, seconds, after = "Left foot", "Right foot", 6., 1.6
    CLICKS, STRIDE, TRIP = 3, 3.2, .35

    def setup(self):
        r = self.rng
        self.leg, self.p, self.shown, self.steps, self.trip = 0, 0., 0., 0, -9
        self.x = self.at = 0.
        self.who = folk(r, skirt=False, hair=r.choice(("short", "bun", "bob", "fedora", "afro")), top=.15, pants=.15, shades=True)
        self.slow = [(260 + n * 175 + r.randrange(60), folk(r, bag=True, top=r.choice(("I", "I", .8, "stripes"))), r.uniform(16, 38), n % 2) for n in range(16)]
        self.rate = r.uniform(.065, .11)

    def guests(self):
        return [s[1] for s in self.slow[:6]]

    def turn(self, which, way):
        if self.t - self.trip < self.TRIP:
            return
        if which == "LR"[self.leg]:
            self.p += 1 / self.CLICKS
            if self.p > .99:
                self.p, self.leg, self.steps = 0., 1 - self.leg, self.steps + 1
                self.x += 62
        elif self.p > 0 or self.steps:                      # that one's on the ground
            if self.p > .01:
                self.trip = self.t

    def step(self, dt):
        self.at += (self.x + self.p * 62 - self.at) * min(dt * 12, 1)

    def time_up(self):
        feet = round(self.steps * self.STRIDE)
        self.finish(self.steps * .42, f"{feet} feet!" if feet else "You stood there")

    def bot(self):
        if self.t < .3 or not self.every(self.rate):
            return []
        return [("turn", "LR"[self.leg if self.rng.random() > .012 else 1 - self.leg], 1)]

    def draw(self, p):
        a = self.at
        p.box(0, 0, W, H, .96, None)
        far = a * .5
        for n in range(-1, 5):                              # stores
            k = n + int(far // 220)
            x = n * 220 - far % 220
            p.box(x, 14, x + 214, 236, (.85, .55, .7, .45)[k % 4]); p.box(x + 12, 96, x + 142, 206, .95 if k % 2 else .25); p.box(x + 156, 96, x + 202, 236, .3); p.disc(x + 194, 172, 3, 1.)
            for s in range(8):
                p.poly([(x + 4 + s * 26, 60), (x + 30 + s * 26, 60), (x + 32 + s * 26, 92), (x + 2 + s * 26, 92)], s % 2)
            p.say(("PIZZA", "BAGELS", "KEYS MADE", "CHEAP TVs", "NAILS", "99\u00a2")[k % 6], x + 107, 26, 24, 0.)
            p.say(("OPEN", "SALE", "LOTTO", "LAST DAYS")[k % 4], x + 77, 132, 24, 0. if k % 2 else 1.)
        p.box(0, 236, W, H, .8, None); p.line([(0, 236), (W, 236)], 0., 3)
        for n in range(-1, 8):
            x = n * 90 - a * 1. % 90
            p.line([(x + 40, 238), (x - 10, H)], .5, 2)
        for x0, who, v, lane in sorted(self.slow, key=lambda s: s[3]):
            x = x0 + v * self.t - a
            if lane == 0 and -60 < x < W + 60:
                side(p, x, 284, 168, who, 1, self.t, 4)
        f = 1 - 2 * ease(self.p)
        legs = (-f, f) if self.leg == 0 else (f, -f)
        down = self.t - self.trip < self.TRIP
        side(p, 170 + (5 * math.sin(self.t * 50) if down else 0), 322, 216, self.who, 1, math.asin(max(min(legs[0], 1), -1)) / 7, 7, [(30, 86), (-24, 84)] if down else [(24 * legs[1] + 4, 62), (24 * legs[0] + 4, 62)], "wow" if down else "mad", .5, legs)
        for x0, who, v, lane in self.slow:
            x = x0 + v * self.t - a
            if lane == 1 and -90 < x < W + 90:
                side(p, x, 350, 208, who, 1, self.t, 4)
                if 60 < x < 420 and who["top"] == "I":
                    p.bubble("Is that the Empire State?", x, 60, (x, 140), 18, 170)
        p.box(8, 16, 128, 50, 0.); p.say(f"{round(self.steps * self.STRIDE)} FT", 68, 20, 24, 1.)


class Parking(Mini):
    letter, title, goal = "G", "Alternate Side", "The sweeper\u2019s coming. Find a legal spot."
    right, push, seconds, after = "Drive", "Park", 6., 1.9
    CAR, STEP, BAD = 92, 13, ("hydrant", "drive", "bus", "small", "dumpster")

    def setup(self):
        r = self.rng
        kinds = ["car", "car", "good", *r.sample(self.BAD, 2)]
        r.shuffle(kinds)
        wide = [dict(car=94, good=120, small=60, hydrant=100, drive=104, bus=112, dumpster=92)[k] for k in kinds]
        room = (W - 8 - sum(wide)) / 4 if sum(wide) < W - 8 else 0
        scale = min((W - 8) / sum(wide), 1)
        self.slots, x = [], 4.
        for k, w in zip(kinds, wide):
            self.slots.append((k, x, x + w * scale, r.choice((.2, .5, .85)))); x += w * scale + max(room, 0)
        self.good = next(s for s in self.slots if s[0] == "good")
        mid = sum(self.good[1:3]) / 2
        self.x = self.to = 60. if mid > W / 2 else W - 60.
        self.in_ = None
        self.aim = mid + r.gauss(0, 7)
        self.face = 1 if mid > W / 2 else -1

    def turn(self, which, way):
        if which == "R":
            self.to = max(min(self.to + way * self.STEP, W - 50), 50)
            self.face = way

    def press(self, which):
        a, b = self.to - self.CAR / 2, self.to + self.CAR / 2
        slot = max(self.slots, key=lambda s: min(b, s[2]) - max(a, s[1]))
        _, lo, hi, _ = self.good
        self.in_ = slot[0]
        if slot[0] == "good" and a > lo - 9 and b < hi + 9:
            self.finish(max(11 - max(self.t - 1.5, 0) * 1.3 - abs((a + b) / 2 - (lo + hi) / 2) / 8, 1), "Until Thursday!")
        else:
            self.finish(0, dict(hydrant="Hydrant! $65", drive="That\u2019s a driveway", bus="Bus stop! $65", dumpster="It\u2019s a dumpster", small="Not even close").get(slot[0], "Crunch!"))

    def time_up(self):
        self.finish(0, "$45 ticket")

    def step(self, dt):
        self.x += (self.to - self.x) * min(dt * 14, 1)

    def bot(self):
        if self.t < .7 or not self.every(.08):
            return []
        if abs(self.aim - self.to) < self.STEP / 2 + 1:
            return [("press", "R")]
        return [("turn", "R", 1 if self.aim > self.to else -1)]

    @staticmethod
    def car(p, x, y, g, face=1, w=92, h=42):
        """From above."""
        for a in (-.32, .3):
            p.box(x + a * w - 9, y - h / 2 - 3, x + a * w + 9, y + h / 2 + 3, 0.)
        p.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2, g, 0., 3, r=11)
        p.box(x - w * .26, y - h * .36, x + w * .2, y + h * .36, min(g + .15, 1), 0., 2, r=6)
        f = x + face * w * .3
        p.poly([(f - face * 14, y - h * .33), (f, y - h * .4), (f, y + h * .4), (f - face * 14, y + h * .33)], .1); p.box(x - face * w * .36, y - h * .33, x - face * w * .26, y + h * .33, .1)
        for s in (-1, 1):
            p.oval(x + face * w * .47 - 4, y + s * h * .33 - 4, x + face * w * .47 + 4, y + s * h * .33 + 4, 1.)

    def draw(self, p):
        p.box(0, 0, W, 128, .9, None)                       # the sidewalk
        for x in range(0, W, 64):
            p.line([(x, 14), (x, 126)], .6, 1)
        p.line([(0, 72), (W, 72)], .6, 1); p.box(0, 126, W, 134, 1.); p.box(0, 134, W, 300, .5, None); p.box(0, 300, W, 308, 1.); p.box(0, 308, W, H, .9, None)
        for x in range(-30, W, 70):
            p.box(x, 206, x + 36, 211, 1., None)
        if self.visitor:
            p.cryptid(self.visitor, W + 40 - self.t * 90, 134, 96, "walk", self.t, -1)
        y = 164
        for kind, a, b, g in self.slots:
            m = (a + b) / 2
            if kind == "car":
                self.car(p, m, y, g, 1, b - a - 4)
            elif kind == "good":
                p.limb([(m, 124), (m, 84)], .7, 4); p.box(m - 40, 22, m + 40, 90, 1., 0., 3, r=6)
                p.disc(m, 48, 19, 0., None); p.say("P", m + 1, 34, 24, 1.); p.say("LEGAL", m, 68, 14, 0.)
            elif kind == "hydrant":
                p.box(m - 11, 84, m + 11, 124, .3, 0., 3); p.cap(m - 14, 68, m + 14, 100, 180, 360, .3, 0., 3); p.box(m - 20, 94, m + 20, 106, .3, 0., 3); p.box(m - 16, 120, m + 16, 127, .3, 0., 3); p.disc(m, 100, 5, 1.)
            elif kind == "drive":
                p.poly([(a + 6, 134), (b - 6, 134), (b - 16, 100), (a + 16, 100)], .5); p.box(a + 14, 20, b - 14, 100, .75, 0., 3)
                for k in range(1, 6):
                    p.line([(a + 16, 20 + k * 13), (b - 16, 20 + k * 13)], 0., 1)
                p.box(a + 20, 44, b - 20, 82, 1.); p.say("NO", m, 43, 14, 0.); p.say("PARKING", m, 60, 12, 0.)
            elif kind == "bus":
                p.box(a + 4, 140, b - 4, 190, None, 1., 3); p.say("BUS", m, 152, 24, 1.); p.limb([(m, 124), (m, 84)], .7, 4); p.disc(m, 60, 27, 0.); p.say("M15", m, 48, 18, 1.)
            elif kind == "dumpster":
                p.box(a + 4, 142, b - 4, 188, .3, 0., 3); p.box(a + 10, 147, b - 10, 183, .6)
                for k in range(5):
                    p.disc(a + 20 + k * (b - a - 40) / 4, 160 + 9 * (k % 2), 9, (0., 1., .4)[k % 3])
            else:                                           # it's too small: two motorcycles have the rest
                for q in (a + 5, b - 5):
                    p.oval(q - 6, 146, q + 6, 188, 0.); p.oval(q - 5, 158, q + 5, 176, .8)
        k = ease((self.t - self.over) / .5) if self.over is not None and self.in_ else 0
        legal = self.in_ == "good" and self.tokens > 0
        yy = 252 - (252 - y) * (k if legal else min(k, .45))
        if not legal and self.over is not None and self.in_:
            yy += 3 * math.sin(self.t * 40) * (self.t - self.over < .7)
        self.car(p, self.x, yy, 1., self.face, self.CAR)
        p.box(self.x - 24, yy - 6, self.x + 14, yy + 7, 0.); p.say("ME", self.x - 5, yy - 9, 14, 1.)
        # and here it comes
        s = -120 + (W + 110) * min(self.t / self.seconds, 1.2) ** 1.4
        flip = self.good[1] + 40 < W / 2
        X = lambda v: W - v if flip else v
        p.box(X(s - 74), 226, X(s + 34), 280, .75, 0., 3, r=8); p.box(X(s - 6), 232, X(s + 26), 274, .15); p.say("NYC", X(s - 40), 240, 24, 0.)
        for q in (222, 284):
            for n in range(8):
                a = n * math.pi / 4 + self.t * 9
                p.line([(X(s + 20), q), (X(s + 20) + 17 * math.cos(a), q + 17 * math.sin(a))], 0., 3)
        for n in range(5):
            q = (self.t * 2 + n / 5) % 1
            p.disc(X(s - 84 - q * 40), 250 + 26 * math.sin(n * 2.4), 5 + 9 * q, .85, .4, 1)
        if self.over is not None and self.tokens == 0 and self.t - self.over > .4:
            p.poly([(self.x - 4, yy - 34), (self.x + 34, yy - 40), (self.x + 38, yy - 12), (self.x, yy - 6)], 1., 0., 3); p.line([(self.x + 6, yy - 26), (self.x + 28, yy - 30)], 0., 2); p.line([(self.x + 8, yy - 18), (self.x + 30, yy - 22)], 0., 2)


# -- the map -------------------------------------------------------------------------------------


def _grid(xs, ys, gone=(), more=(), moved={}):
    nodes = {(c, r): (x, y) for c, x in enumerate(xs) for r, y in enumerate(ys)}
    nodes.update(moved)
    edges = {frozenset(((c, r), n)) for c, r in nodes for n in ((c + 1, r), (c, r + 1)) if n in nodes and c < 50}
    return nodes, (edges - {frozenset(g) for g in gone}) | {frozenset(m) for m in more}


def _maps():
    """(name, corners, blocks to walk, what's written, parks)"""
    e = _grid((50, 170, 330, 462), (322, 262, 202, 142, 82, 34), gone=[((1, 2), (2, 2)), ((1, 3), (2, 3))])
    w = {(0, 0): (56, 322), (1, 0): (206, 322), (2, 0): (330, 322), (3, 0): (468, 322), (0, 1): (62, 250), (1, 1): (190, 262), (2, 1): (322, 250), (3, 1): (462, 262),
         (0, 2): (70, 176), (1, 2): (166, 196), (2, 2): (296, 180), (3, 2): (456, 196), (0, 3): (80, 104), (1, 3): (196, 124), (2, 3): (330, 110), (3, 3): (450, 124), (0, 4): (90, 36), (1, 4): (222, 50), (2, 4): (352, 40), (3, 4): (446, 52)}
    we = [((c, r), (c + 1, r)) for c in range(3) for r in range(5)] + [((c, r), (c, r + 1)) for c in range(4) for r in range(4)] + [((1, 1), (2, 2)), ((2, 2), (3, 3))]
    m = _grid((52, 176, 300, 430), (322, 268, 214, 160, 106), more=[((0, 4), (1, 2)), ((1, 2), (2, 0))])
    return (("East Village", *e, (("1 AV", 50, 292, 1), ("AV A", 170, 292, 1), ("AV B", 330, 292, 1), ("AV C", 462, 292, 1), ("E 7 ST", 250, 262, 0), ("ST MARKS", 110, 202, 0), ("E 10 ST", 250, 82, 0)), ((183, 96, 317, 248, "TOMPKINS SQ"),)),
            ("West Village", w, {frozenset(x) for x in we}, (("BLEECKER", 132, 256, 0), ("GROVE", 392, 188, 0), ("PERRY", 262, 116, 0), ("HUDSON", 64, 212, 1), ("7 AV S", 456, 226, 1), ("W 4", 340, 75, 1)), ()),
            ("Central Park", *m, (("8 AV", 52, 294, 1), ("B\u2019WAY", 238, 268, 0), ("6 AV", 300, 294, 1), ("5 AV", 430, 294, 1), ("W 57 ST", 364, 160, 0), ("W 59 ST", 364, 106, 0)), ((52, 16, 430, 92, "CENTRAL PARK"),)))


MAPS = _maps()
TROUBLE = dict(closed="Street closed", car="Abandoned car", crazy="REPENT!", steam="Steam!", rat="That\u2019s a rat", pigeon="It won\u2019t move", truck="Garbage truck")


class Route(Mini):
    letter, title, goal = "C", "Pick a Route", "Walk to the star. Not every block\u2019s open."
    right, push, seconds, after = "Turn", "Walk a block", 11., 1.7
    WALK, OOPS = .4, .8

    def setup(self):
        r = self.rng
        self.name, self.nodes, self.edges, self.words, self.parks = r.choice(MAPS)
        rows = sorted({n[1] for n in self.nodes})
        self.here = r.choice([n for n in self.nodes if n[1] == 0])
        self.star = r.choice([n for n in self.nodes if n[1] == rows[-1] and n[0] != self.here[0]])
        self.bad = {}
        for e in r.sample(sorted(self.edges, key=lambda e: sorted(e)), len(self.edges)):
            if len(self.bad) < 4 and self.here not in e and self.star not in e:
                self.bad[e] = r.choice(list(TROUBLE))
                if len(self._way(self.here, True)) < 2:
                    del self.bad[e]
        self.way = -math.pi / 2                             # the way they face
        self.move = None                                    # (from, to, when, is it blocked?)
        self.word, self.rate = None, r.uniform(.24, .42)
        self._face()

    def _exits(self, n):
        """[(angle, where it goes)] clockwise."""
        x, y = self.nodes[n]
        return sorted((math.atan2(self.nodes[o][1] - y, self.nodes[o][0] - x), o) for e in self.edges if n in e for o in e if o != n)

    def _face(self):
        """Whatever's nearest to the way they were going."""
        off = lambda a: abs((a - self.way + math.pi) % (2 * math.pi) - math.pi)
        self.way, self.next = min(self._exits(self.here), key=lambda x: off(x[0]))

    def _way(self, start, knows):
        """The shortest one from there: corners in a row. knows: which blocks are closed."""
        todo, came = [start], {start: None}
        for n in todo:
            if n == self.star:
                out = [n]
                while came[out[-1]] is not None:
                    out.append(came[out[-1]])
                return out[::-1]
            for _, o in self._exits(n):
                if o not in came and not (knows and frozenset((n, o)) in self.bad):
                    came[o] = n; todo.append(o)
        return [start]

    def turn(self, which, way):
        if which == "R" and not self.move:
            some = self._exits(self.here)
            k = next(k for k, x in enumerate(some) if x[1] == self.next)
            self.way, self.next = some[(k + way) % len(some)]

    def press(self, which):
        if not self.move:
            shut = self.bad.get(frozenset((self.here, self.next)))
            self.move = self.here, self.next, self.t, shut
            if shut:
                self.word = TROUBLE[shut], self.t

    def step(self, dt):
        if self.move:
            a, b, when, shut = self.move
            if self.t - when >= (self.OOPS if shut else self.WALK):
                self.move = None
                if not shut:
                    self.here = b
                    self._face()
                    if b == self.star:
                        self.finish(max(14 - self.t * 1.15, 1), "You\u2019re here!")

    def time_up(self):
        self.finish(0, "They left without you")

    def bot(self):
        if self.move or self.t < .5 or not self.every(self.rate):
            return []
        to = self._way(self.here, True)[1:2]
        if not to:
            return []
        if to[0] == self.next:
            return [("press", "R")]
        some = [o for _, o in self._exits(self.here)]
        far = (some.index(to[0]) - some.index(self.next)) % len(some)
        return [("turn", "R", 1 if far <= len(some) / 2 else -1)]

    def draw(self, p):
        p.box(0, 0, W, H, .62, None)
        for x0, y0, x1, y1, word in self.parks:
            p.box(x0, y0, x1, y1, .8)
            for k in range(int((x1 - x0) * (y1 - y0) / 2600)):
                x, y = x0 + 20 + (k * 67) % (x1 - x0 - 40), y0 + 18 + (k * 41) % (y1 - y0 - 34)
                p.cairo("^", x, y, 1)
            p.loud(word, (x0 + x1) / 2, (y0 + y1) / 2 - 10, 18, 0., 1.)
        for w, g in ((30, 0.), (25, 1.)):                   # the streets
            for e in self.edges:
                a, b = e
                p.line([self.nodes[a], self.nodes[b]], g, w)
            for x, y in self.nodes.values():
                p.disc(x, y, w / 2, g, None)
        for word, x, y, down in self.words:
            if down:
                for k, c in enumerate(word.replace(" ", "")):
                    p.say(c, x, y - 24 + k * 13, 12, .0)
            else:
                p.say(word, x, y - 9, 14, .0)
        if self.visitor:                                    # in the park, or as near as they get
            x, y = (self.parks[0][0] + 34, self.parks[0][3] - 8) if self.parks else (262, 176)
            p.cryptid(self.visitor, x, y, 60, "dance", self.t)
        for e, kind in self.bad.items():
            a, b = (self.nodes[n] for n in e)
            self._trouble(p, kind, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        sx, sy = self.nodes[self.star]
        s = 1 + .12 * math.sin(self.t * 8)
        pts = [(sx + (24 if k % 2 == 0 else 10) * s * math.sin(k * math.pi / 5), sy - (24 if k % 2 == 0 else 10) * s * math.cos(k * math.pi / 5)) for k in range(10)]
        p.poly(pts, 1., 0., 4)
        x, y = self.nodes[self.here]
        if self.move:
            a, b, when, shut = self.move
            q = (self.t - when) / (self.OOPS if shut else self.WALK)
            q = min(q, 1) if not shut else .42 * math.sin(min(q, 1) * math.pi)
            (ax, ay), (bx, by) = self.nodes[a], self.nodes[b]
            x, y = ax + (bx - ax) * q, ay + (by - ay) * q
        c, z = math.cos(self.way), math.sin(self.way)
        R = lambda f, l: (x + f * c - l * z, y + f * z + l * c)
        if self.over is None:
            far = 44 + 3 * math.sin(self.t * 9)
            p.poly([R(far, 0), R(far - 16, -14), R(far - 16, -5), R(17, -5), R(17, 5), R(far - 16, 5), R(far - 16, 14)], 0., 1., 2)
        step = 6 * math.sin(self.t * 22) if self.move else 0
        p.oval(*(v - 6 for v in R(step + 5, -8)), *(v + 6 for v in R(step + 5, -8)), 0., 1., 1); p.oval(*(v - 6 for v in R(5 - step, 8)), *(v + 6 for v in R(5 - step, 8)), 0., 1., 1)
        p.poly([R(-7, -16), R(7, -16), R(7, 16), R(-7, 16)], .4, 0., 3); p.disc(x, y, 10, 0., 1., 2)
        if self.word and self.t - self.word[1] < 1:
            p.bubble(self.word[0], x, y + 20 if y < 170 else y - 66, (x, y), 24, 300)

    def _trouble(self, p, kind, x, y):
        t = self.t
        if kind == "closed":
            for s in (-1, 1):
                p.line([(x + s * 18, y - 14), (x + s * 18, y + 14)], 0., 4)
            p.box(x - 26, y - 10, x + 26, y + 4, 1., 0., 3)
            for k in range(4):
                p.poly([(x - 20 + k * 13, y - 8), (x - 14 + k * 13, y - 8), (x - 20 + k * 13, y + 2), (x - 26 + k * 13 + (4 if k == 0 else 0), y + 2)], 0., None)
        elif kind == "car":
            p.box(x - 24, y - 6, x + 24, y + 8, .4, 0., 2, r=3); p.poly([(x - 14, y - 6), (x - 8, y - 16), (x + 9, y - 16), (x + 15, y - 6)], .9); p.disc(x + 14, y + 9, 5, 0.); p.box(x - 20, y + 8, x - 8, y + 13, .7); p.line([(x - 6, y - 14), (x + 2, y - 8)], 0., 2)
        elif kind == "crazy":
            j = 3 * math.sin(t * 13)
            p.limb([(x - 14, y - 16 + j), (x, y - 1), (x + 14, y - 16 - j)], 1., 5); p.poly([(x - 9, y - 2), (x + 9, y - 2), (x + 12, y + 18), (x - 12, y + 18)], .3); p.disc(x, y - 11, 10, .9)
            p.disc(x - 4, y - 13, 3, 1., 0., 1); p.disc(x + 4, y - 12, 2, 1., 0., 1); p.oval(x - 3, y - 8, x + 4, y - 3, 0.)
        elif kind == "steam":
            for k in range(5):
                q = (t * .8 + k / 5) % 1
                p.disc(x + 9 * math.sin(k * 2 + t * 2) * q, y + 8 - 34 * q, 5 + 10 * q, 1., .3, 2)
            p.oval(x - 12, y + 6, x + 12, y + 14, .2)
        elif kind == "rat":
            p.line([(x - 18, y + 4), (x - 30, y + 2 + 4 * math.sin(t * 7)), (x - 36, y - 6)], 0., 3); p.oval(x - 20, y - 11, x + 14, y + 13, .35, 0., 2); p.poly([(x + 6, y - 7), (x + 28, y + 5), (x + 8, y + 11)], .35); p.disc(x + 7, y - 8, 6, .6); p.disc(x + 16, y, 2, 1., None)
        elif kind == "pigeon":
            b = 3 * max(math.sin(t * 8), 0)
            p.oval(x - 20, y - 8, x + 12, y + 12, .55, 0., 2); p.limb([(x + 8, y), (x + 13 + b, y - 12)], .3, 7); p.disc(x + 15 + b, y - 15, 7, .3); p.poly([(x + 21 + b, y - 17), (x + 29 + b, y - 13), (x + 21 + b, y - 12)], 1.); p.disc(x + 16 + b, y - 16, 2, 1., None)
            p.line([(x - 6, y + 12), (x - 6, y + 18)], 0., 2); p.line([(x + 2, y + 12), (x + 2, y + 18)], 0., 2)
        else:
            p.box(x - 28, y - 16, x + 8, y + 9, .8, 0., 2, r=5); p.box(x + 8, y - 9, x + 26, y + 9, .3); p.box(x + 14, y - 6, x + 24, y + 1, 1.); p.disc(x - 16, y + 11, 5, 0.); p.disc(x + 16, y + 11, 5, 0.); p.say("NYC", x - 10, y - 12, 12, 0.)


# -- the sights ----------------------------------------------------------------------------------


@functools.lru_cache(16)
def _sight(name, n):
    """One of them, on a piece of the street, with its people dancing in four pictures."""
    p = Pen(1., Tourist.EACH, 262)
    sights.scene(p, name, n)
    return p.im


class Tourist(Mini):
    letter, title, goal = "N", "The Tourist", "Get them all: in the middle, and sharp."
    left, right, push, seconds, after = "Look around", "Focus", "Click!", 11., 1.9
    EACH, STEP, SHARP = 330, 30, .07

    def setup(self):
        r = self.rng
        self.row = r.sample(list(sights.SIGHTS), 6)
        self.need = [round(r.uniform(.12, .95) / self.SHARP) * self.SHARP for _ in self.row]
        for k in range(1, 6):                               # each is somewhere else than the last
            if abs(self.need[k] - self.need[k - 1]) < .2:
                self.need[k] = (self.need[k] + .45) % 1
        self.at = self.to = self.EACH * r.choice((1, 2))
        self.f = .5
        self.shots, self.flash, self.word, self.film = {}, -9, "", 4
        self.off, self.sloppy = r.gauss(0, 14), r.choice((0, 0, 0, 1, -1)) * self.SHARP
        self.plan = [round(self.at / self.EACH) + k for k in (0, 1, 2, 3)]

    def _near(self):
        return min(max(round(self.to / self.EACH), 0), len(self.row) - 1)

    def turn(self, which, way):
        if which == "L":
            self.to = max(min(self.to + way * self.STEP, self.EACH * (len(self.row) - 1)), 0)
        else:
            self.f = max(min(self.f + way * self.SHARP, 1), 0)

    def press(self, which):
        n = self._near()
        off, blur = abs(self.to - n * self.EACH), abs(self.f - self.need[n])
        good = max(1 - off / 130, 0) * max(1 - blur / .32, 0)
        self.flash = self.t
        self.word = "Again?" if n in self.shots else "Beautiful!" if good > .8 else "It\u2019s fine" if good > .4 else "Blurry" if blur > .15 else "Whose thumb?"
        self.shots[n] = max(self.shots.get(n, 0), good)
        self.film -= 1
        if not self.film:
            self.time_up()

    def time_up(self):
        got = sum(self.shots.values())
        self.finish(got * 2.6, f"{len(self.shots)} pictures" if len(self.shots) != 1 else "One picture")

    def step(self, dt):
        self.at += (self.to - self.at) * min(dt * 13, 1)

    def bot(self):
        if self.t < .5 or not self.every(.085):
            return []
        todo = [n for n in self.plan if n not in self.shots and n < len(self.row)]
        if not todo:
            return []
        goal, sharp = todo[0] * self.EACH + self.off, self.need[todo[0]] + self.sloppy
        way = toward(self.to, min(goal, self.EACH * 5), self.STEP * 1.02), toward(self.f, min(max(sharp, 0), 1), self.SHARP * 1.02)
        out = [("turn", "L", way[0])] if way[0] else []
        if way[1] and abs(self.to - goal) < 200:
            out.append(("turn", "R", way[1]))
        return out or [("press", "R")]

    def draw(self, p):
        im = p.im
        for k, name in enumerate(self.row):
            x = round(W / 2 + k * self.EACH - self.at - self.EACH / 2)
            if -self.EACH < x < W:
                im.paste(_sight(name, int(self.t * 5) % 4), (x, 14))
                if self.visitor and k == 2:                 # in somebody else's picture
                    p.cryptid(self.visitor, x + 272, 276, 130, "dance", self.t)
        n = self._near()
        blur = abs(self.f - self.need[n]) * 26
        if blur > .5:
            view = im.crop((0, 14, W, 276)).resize((W // 2, 131)).filter(ImageFilter.GaussianBlur(blur / 2)).resize((W, 262))
            im.paste(view, (0, 14))
        p.box(0, 0, W, 14, 0., None); p.box(0, 274, W, H, 0., None)
        p.d.polygon([(0, 14), (60, 14), (0, 60)], 0); p.d.polygon([(W, 14), (W - 60, 14), (W, 60)], 0)
        x0, x1, y0, y1 = 106, 406, 26, 262
        for x, y, a, b in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            for w, g in ((9, 0.), (4, 1.)):
                p.line([(x, y + b * 34), (x, y), (x + a * 34, y)], g, w)
        p.say(sights.SIGHTS[self.row[n]][0], 256, 276, 24, 1.)
        p.box(40, 312, 330, 318, .5, None)                  # the lens, and how many are left
        p.box(40 + 280 * self.f - 5, 304, 40 + 280 * self.f + 9, 326, 1., None)
        for k in range(4):
            p.box(360 + k * 34, 304, 386 + k * 34, 326, 0. if k < self.film else 1., 1., 2)
        if self.t - self.flash < .13:
            p.box(0, 14, W, 274, 1., None)
        elif self.t - self.flash < .9:
            p.loud(self.word, 256, 214, 36, 1.)
