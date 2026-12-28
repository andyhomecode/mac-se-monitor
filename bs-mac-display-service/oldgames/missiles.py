"""Missile Command, from 1980. Both knobs aim, and a press fires from the nearest silo that has one (Andy, December 27, 2026). Six cities, and it ends as it always did."""
import math

from oldgames.game import Game
from screen import H, W

GROUND = 316
SILOS, CITIES = (30, 256, 482), (88, 142, 196, 316, 370, 424)
AMMO, FAST = 10, (400, 640, 400)                            # what each silo starts with, and dots a second
BIG, GROW, SHRINK = 36, .45, .55                            # an explosion: how big, and seconds
SKYLINE = (0, 12, 22, 9, 17, 27, 14, 20, 8)


class Missiles(Game):
    title, goal = "Missile Command", "Blow up in front of them. Save the cities."
    left, right, push = "Left, right", "Up, down", "Fire"
    after = 7.

    def setup(self):
        self.x, self.y = 256., 150.
        self.quick = {"L": (0, 1.), "R": (0, 1.)}
        self.cities = [True] * 6
        self.wave, self.spare, self.extra = 0 if self.live else self.rng.choice((4, 5, 6, 7, 8)), 0, 10000
        self.score = 0 if self.live else self.wave * 1500 + self.rng.randrange(20) * 25
        self.chased, self.waits = {}, self.rng.uniform(80, 165)                            # how far down it lets them come
        self._start()

    def _start(self):
        self.wave += 1
        self.phase, self.since = "ready", 0.
        self.ammo, self.shots, self.booms, self.foes, self.plane = [AMMO] * 3, [], [], [], None
        self.coming, self.wait = 9 + 2 * min(self.wave, 9), .3
        self.speed = 24 + 6 * min(self.wave, 12)
        self.flown = False
        self.counted = [0, 0]

    @property
    def times(self):
        return min((self.wave + 1) // 2, 6)

    # -- the knobs

    def turn(self, which, way):
        """The faster it's turned, the farther each click goes."""
        then, k = self.quick[which]
        k = min(k + .35, 3.4) if self.t - then < .09 else 1.
        self.quick[which] = self.t, k
        far = 7 * k * way
        if which == "L":
            self.x = min(max(self.x + far, 8), W - 8)
        else:
            self.y = min(max(self.y - far, 34), GROUND - 34)

    def press(self):
        if self.phase != "play":
            return
        have = [k for k in range(3) if self.ammo[k]]
        if have:
            k = min(have, key=lambda k: abs(SILOS[k] - self.x) / FAST[k])
            self.ammo[k] -= 1
            self.shots.append(dict(x0=SILOS[k], y0=GROUND - 16, tx=self.x, ty=self.y, at=0., speed=FAST[k]))
            self.din.play("Launch")
            return True
        self.din.play("Empty")

    # -- what happens

    def _aims(self):
        alive = [x for x, ok in zip(CITIES, self.cities) if ok]
        return self.rng.choice(alive if alive and self.rng.random() < .75 else SILOS)

    def _foe(self, x, y, speed=None):
        tx = self._aims()
        far = math.hypot(tx - x, GROUND - y)
        v = (speed or self.speed) * self.rng.uniform(.8, 1.2)
        self.foes.append(dict(x0=x, y0=y, x=x, y=y, vx=(tx - x) / far * v, vy=(GROUND - y) / far * v, tx=tx, splits=self.wave > 1 and self.rng.random() < .22 and self.rng.uniform(90, 170), n=self.rng.random()))

    def _boom(self, x, y, big=BIG, name="Burst"):
        self.din.play(name)
        self.booms.append([x, y, 0., big])

    @staticmethod
    def _radius(b):
        t, big = b[2], b[3]
        return big * (t / GROW if t < GROW else max(1 - (t - GROW - .12) / SHRINK, 0) if t > GROW + .12 else 1)

    def step(self, dt):
        self.since += dt
        for b in self.booms:
            b[2] += dt
        self.booms = [b for b in self.booms if b[2] < GROW + .12 + SHRINK]
        self.din.follow(self.phase, self.since, [(.1, "Red Alert")] * (self.phase == "ready"))
        if self.phase == "ready" and self.since > 1.8:
            self.phase, self.since = "play", 0.
        elif self.phase == "play":
            self._play(dt)
        elif self.phase == "bonus":
            self._count()

    def _play(self, dt):
        self.wait -= dt
        if self.coming and self.wait < 0 and len(self.foes) < 8:
            for _ in range(min(self.rng.choice((1, 2, 2, 3)), self.coming)):
                self.coming -= 1
                self._foe(self.rng.uniform(10, W - 10), 26)
            self.wait = self.rng.uniform(.8, 2.4) / (1 + self.wave * .08)
        if self.wave > 1 and not self.flown and self.since > 4 and self.coming:
            self.flown = True
            way = self.rng.choice((-1, 1))
            self.plane = dict(x=-30 if way > 0 else W + 30, y=self.rng.uniform(80, 130), way=way, drops=self.rng.uniform(150, 360))
        for s in self.shots:
            s["at"] += s["speed"] * dt
        for s in [s for s in self.shots if s["at"] >= math.hypot(s["tx"] - s["x0"], s["ty"] - s["y0"])]:
            self.shots.remove(s)
            self._boom(s["tx"], s["ty"])
        hot = [(b[0], b[1], self._radius(b)) for b in self.booms]
        if self.plane:
            q = self.plane
            q["x"] += q["way"] * 62 * dt
            if q["drops"] and (q["x"] - q["drops"]) * q["way"] > 0:
                q["drops"] = 0
                for _ in range(2):
                    self._foe(q["x"], q["y"] + 6)
            if any(math.hypot(q["x"] - x, q["y"] - y) < r + 8 for x, y, r in hot):
                self.score += 100 * self.times
                self._boom(q["x"], q["y"]); self.plane = None
            elif not -40 < q["x"] < W + 40:
                self.plane = None
        left = []
        for f in self.foes:
            f["x"] += f["vx"] * dt; f["y"] += f["vy"] * dt
            if any((f["x"] - x) ** 2 + (f["y"] - y) ** 2 < r * r for x, y, r in hot):
                self.score += 25 * self.times
                self._boom(f["x"], f["y"], 22)
                continue
            if f["y"] >= GROUND - 6:
                self._boom(f["x"], GROUND - 8, 28, "City")
                for k, x in enumerate(CITIES):
                    if abs(x - f["tx"]) < 5:
                        self.cities[k] = False
                for k, x in enumerate(SILOS):
                    if abs(x - f["tx"]) < 5:
                        self.ammo[k] = 0
                continue
            left.append(f)
        self.foes = left
        for f in list(self.foes):
            if f["splits"] and f["y"] > f["splits"]:
                f["splits"] = False
                for _ in range(2):
                    self._foe(f["x"], f["y"], self.speed)
        if not self.coming and not self.foes and not self.booms and not self.plane and not self.shots:
            self.phase, self.since = "bonus", 0.
            self.owed = sum(self.ammo), sum(self.cities)

    def _count(self):
        """The missiles and the cities that are left, one at a time."""
        a, c = self.owed
        want = min(int(max(self.since - .7, 0) / .05), a), min(int(max(self.since - 1. - a * .05, 0) / .28), c)
        self.score += ((want[0] - self.counted[0]) * 5 + (want[1] - self.counted[1]) * 100) * self.times
        self.din.step("missiles", want[0], "Count"); self.din.step("cities", want[1], "Beep")
        self.counted = list(want)
        if self.since > 2.6 + a * .05 + c * .28:
            while self.score >= self.extra:
                self.extra += 10000
                self.spare += 1
            while self.spare and not all(self.cities):
                self.cities[self.cities.index(False)] = True
                self.spare -= 1
            if any(self.cities):
                self._start()
            else:
                self.phase = "end"
                self.din.play("City"); self.din.play("Game Over")
                self.end()

    # -- somebody pretty good

    def bot(self, dt):
        if self.phase != "play":
            return
        self.chased = {k: t for k, t in self.chased.items() if t > self.t}
        danger = [f for f in self.foes if f["n"] not in self.chased and f["y"] > self.waits]
        aim = None
        if danger:
            f = max(danger, key=lambda f: f["y"] + (20 if f["tx"] in CITIES else 0))
            t = .5
            for _ in range(3):                              # where it'll be when ours gets there
                x, y = f["x"] + f["vx"] * t, f["y"] + f["vy"] * t
                t = min(math.hypot(x - s, y - GROUND) / v for s, v, n in zip(SILOS, FAST, self.ammo) if n) + .3 if any(self.ammo) else .5
            aim = x, min(y, GROUND - 36), f
        elif self.plane and "plane" not in self.chased and 40 < self.plane["x"] < W - 40:
            aim = self.plane["x"] + self.plane["way"] * 40, self.plane["y"], None
        if not aim:
            return
        far = math.hypot(aim[0] - self.x, aim[1] - self.y)
        go = min(far, 430 * dt)
        if far > 1:
            self.x += (aim[0] - self.x) / far * go; self.y += (aim[1] - self.y) / far * go
            self.y = min(max(self.y, 34), GROUND - 34)
        if far < 9 and self.press():
            self.chased[aim[2]["n"] if aim[2] else "plane"] = self.t + 1.7

    # -- the picture

    def draw(self, p):
        p.box(0, 0, W, H, 0., None)
        for k in range(34):
            x, y = (k * 151) % W, 30 + (k * 67) % 250
            p.box(x, y, x + k % 2, y + k % 2, .8, None)
        for f in self.foes:
            p.line([(f["x0"], f["y0"]), (f["x"], f["y"])], .62, 2); p.box(f["x"] - 2, f["y"] - 2, f["x"] + 2, f["y"] + 2, 1., None)
        for s in self.shots:
            far = math.hypot(s["tx"] - s["x0"], s["ty"] - s["y0"])
            k = min(s["at"] / max(far, 1), 1)
            x, y = s["x0"] + (s["tx"] - s["x0"]) * k, s["y0"] + (s["ty"] - s["y0"]) * k
            p.line([(s["x0"], s["y0"]), (x, y)], 1., 2); p.box(x - 2, y - 2, x + 2, y + 2, 1., None)
            if int(self.t * 12) % 2:
                for a in (-1, 1):
                    p.line([(s["tx"] - 5, s["ty"] - 5 * a), (s["tx"] + 5, s["ty"] + 5 * a)], 1., 2)
        if self.plane:
            q, w = self.plane, self.plane["way"]
            P = lambda a, b: (q["x"] + a * w, q["y"] + b)
            p.poly([P(24, 0), P(12, -5), P(-14, -5), P(-22, -14), P(-26, -14), P(-24, 4), P(12, 5)], 1., None); p.poly([P(6, 1), P(-10, 13), P(-3, 1)], .6, 1., 1)
        p.poly([(0, H), (0, GROUND - 4), (12, GROUND - 14), (48, GROUND - 14), (62, GROUND), (222, GROUND), (238, GROUND - 14), (274, GROUND - 14), (290, GROUND), (450, GROUND), (464, GROUND - 14), (500, GROUND - 14), (W, GROUND - 4), (W, H)], .5, 1., 2)
        for x, ok in zip(CITIES, self.cities):
            if ok:
                for k, high in enumerate(SKYLINE):
                    p.box(x - 22 + k * 5, GROUND - high, x - 18 + k * 5, GROUND + 4, 1., None)
                for k in range(8):
                    p.box(x - 16 + k * 37 % 34, GROUND - 3 - k * 5 % 16, x - 15 + k * 37 % 34, GROUND - 2 - k * 5 % 16, 0., None)
            else:
                p.poly([(x - 22, GROUND + 3), (x - 12, GROUND - 4), (x - 3, GROUND + 1), (x + 7, GROUND - 6), (x + 20, GROUND + 3)], .25, 1., 1)
        for x, n in zip(SILOS, self.ammo):
            for k in range(n):                              # stacked four, three, two, one
                row = 0 if k < 4 else 1 if k < 7 else 2 if k < 9 else 3
                at = k - (0, 4, 7, 9)[row]
                a, b = x + (at - (3 - row) / 2) * 9, GROUND + 17 - row * 8
                p.poly([(a, b - 8), (a + 3, b), (a - 3, b)], 0., None)
            if not n and self.phase == "play":
                p.say("OUT", x, GROUND, 18, 0.)
        for b in self.booms:
            r = self._radius(b)
            if r > 1:
                p.disc(b[0], b[1], r, 1. if int(b[2] * 16) % 2 else .75, 1., 3)
                p.disc(b[0], b[1], r * .55, .3 if int(b[2] * 16) % 2 else 1., None)
        if self.phase in ("ready", "play"):
            for a, b in ((14, 0), (0, 14)):
                p.line([(self.x - a, self.y - b), (self.x + a, self.y + b)], 0., 7)
            for a, b in ((13, 0), (0, 13)):
                p.line([(self.x - a, self.y - b), (self.x + a, self.y + b)], 1., 3)
        p.say(f"{self.score:,}", 256, 0, 24, 1.)
        p.say(f"Wave {self.wave}", 8, 0, 24, 1., 0); p.say(f"{self.times} x", W - 8, 0, 24, 1., 1)
        if self.phase == "ready":
            p.loud("DEFEND", 256, 76, 48, 1.); p.loud("CITIES", 256, 200, 48, 1.)
        elif self.phase == "bonus" and self.since > .4:
            p.loud("BONUS POINTS", 256, 56, 36, 1.)
            for k in range(self.counted[0]):
                x, y = 60 + k * 13, 146
                p.poly([(x, y - 14), (x + 5, y), (x - 5, y)], 1., None)
            for k in range(self.counted[1]):
                for m, high in enumerate(SKYLINE):
                    p.box(66 + k * 66 + m * 6, 212 - high * 1.3, 71 + k * 66 + m * 6, 212, 1., None)
        elif self.phase == "end":
            t = self.t - self.over
            r = 330 * min(t / 1.6, 1)
            ring = lambda r: [(256 + r * math.cos(a * math.pi / 4 + .39), 165 + r * math.sin(a * math.pi / 4 + .39)) for a in range(8)]
            p.poly(ring(r), 1. if int(t * 10) % 2 and t < 2 else .8, None)
            if t > .7:
                p.poly(ring(min((t - .7) * 200, 190)), 0., None)
                p.say("THE END", 256, 96, 72, 1.) if t > 1.3 else None
            if t > 2.2:
                p.say(f"{self.score:,}", 256, 184, 36, 1.)
                p.say("Press to play" + " again" * self.live if t % 4 > 2 or not self.best else f"Best: {self.best:,}", 256, 228, 24, 1.)
