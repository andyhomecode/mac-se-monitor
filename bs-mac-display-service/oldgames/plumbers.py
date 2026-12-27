"""Mario Bros., from 1983: the one in the sewer, before they were Super. Hit the floor under something and it's on its back; then run up and kick it out.
Either knob runs, a press of the right one jumps. Two clicks turn around: the first stops. Luigi helps, by himself."""
import functools
import math

from PIL import ImageChops, ImageOps

from minigames.kit import Pen
from oldgames.game import Game
from screen import H, W

FLOORS = 318, 244, 170, 96                                  # the tops, from the bottom up
SPANS = ((0, W),), ((0, 180), (332, W)), ((0, 52), (120, 392), (460, W)), ((0, 216), (296, W))
THICK, TALL = 10, 42
RUN, JUMP, FALL = 138, 446, 1000
POW = 236, 236, 276, 264                                    # the block that turns everything over, three times
BACK = 8.                                                   # seconds that something stays on its back
CLIMBS = ((204, -1), (308, 1)), ((86, 1), (426, -1)), ((256, 1), (256, -1))                                               # where to jump up from, and which way then


# -- how they look ------------------------------------------------------------------------------

def _keyed(p, key=128):
    """(picture, mask): whatever isn't exactly this gray."""
    return p.im, ImageChops.invert(p.im.point(lambda v: 255 if v == key else 0))


KEY = 128 / 255


@functools.lru_cache(None)
def plumber(who, pose, way):
    """who: 0 or 1. pose: 0 to 3 run, "stand", "jump", "stop" or "dead"."""
    p = Pen(KEY, 60, 60)
    hat, shirt, pants = ((.55, .55, 1.), (0., 0., .7))[who]
    x, foot = 30, 57
    a = {0: 1., 1: 0., 2: -1., 3: 0., "stand": .25, "jump": .9, "stop": .7, "dead": .8}[pose]
    lift = {1: 5, 3: 5}.get(pose, 0)
    tall = 3 * who
    hip = foot - 16
    if pose == "dead":
        for s in (-1, 1):
            p.limb([(x + s * 4, hip), (x + s * 13, foot - 6)], pants, 6, 0., 2); p.oval(x + s * 13 - 6, foot - 9, x + s * 13 + 6, foot - 1, 1., 0., 2)
            p.limb([(x + s * 8, hip - 14), (x + s * 19, hip - 24)], .8, 5, 0., 2); p.disc(x + s * 20, hip - 26, 4, 1., 0., 2)
    else:
        for s, up in ((-1, lift), (1, 0)):
            fx, fy = x + s * 9 * a, foot - up - (9 if pose == "jump" and s > 0 else 0)
            p.limb([(x + s * 2, hip), (fx, fy - 5)], pants, 6, 0., 2); p.oval(fx - 5, fy - 8, fx + 8, fy, 1., 0., 2)
        p.limb([(x - 4, hip - 14), (x - 4 - 11 * a, hip - 5)], .8, 5, 0., 2); p.disc(x - 5 - 12 * a, hip - 4, 4, 1., 0., 2)
    p.poly([(x - 9, hip - 17 - tall), (x + 9, hip - 17 - tall), (x + 11, hip + 3), (x - 11, hip + 3)], .8, 0., 2)
    p.poly([(x - 9, hip - 9), (x + 9, hip - 9), (x + 11, hip + 3), (x - 11, hip + 3)], pants, 0., 2); p.box(x - 5, hip - 16 - tall, x - 2, hip - 8, pants, 0., 1); p.box(x + 3, hip - 16 - tall, x + 6, hip - 8, pants, 0., 1)
    if pose == "jump":
        p.limb([(x + 5, hip - 13 - tall), (x + 14, hip - 31)], .8, 5, 0., 2); p.disc(x + 14, hip - 33, 5, 1., 0., 2)
    elif pose != "dead":
        p.limb([(x + 4, hip - 13), (x + 3 + 11 * a, hip - 5)], .8, 5, 0., 2); p.disc(x + 4 + 12 * a, hip - 4, 4, 1., 0., 2)
    y = hip - 25 - tall
    p.disc(x, y, 10, 1., 0., 2)
    p.box(x - 10, y - 3, x - 4, y + 5, 0., None)            # sideburns
    if pose == "dead":
        for q in (x - 3, x + 5):
            p.line([(q - 2, y - 3), (q + 2, y + 1)], 0., 1); p.line([(q - 2, y + 1), (q + 2, y - 3)], 0., 1)
    else:
        p.box(x + 2, y - 4, x + 4, y, 0., None)
    p.oval(x, y + 2, x + 15, y + 8, 0., 1., 1)              # the mustache
    p.oval(x + 6, y - 3, x + 15, y + 5, 1., 0., 2)          # and the nose
    p.cap(x - 11, y - 13, x + 11, y + 5, 180, 360, hat, 1. if hat < .3 else 0., 2); p.box(x + 1, y - 6, x + 15, y - 3, hat, 1. if hat < .3 else 0., 1)
    p.disc(x + 4, y - 9, 3, 1., 0., 1)
    im, mask = _keyed(p)
    return (im, mask) if way > 0 else (ImageOps.mirror(im), ImageOps.mirror(mask))


@functools.lru_cache(None)
def pest(kind, pose, way, mad=False):
    """kind: turtle, crab or fly. pose: 0 or 1 walks, 2 or 3 kicks on its back."""
    p = Pen(KEY, 50, 40)
    x, foot, k = 25, 37, pose % 2
    if kind == "turtle":
        for s in (-1, 1):
            p.oval(x + s * 9 - 6 + 3 * k * s, foot - 7, x + s * 9 + 6 + 3 * k * s, foot, 1., 0., 2)
        p.limb([(x + 11, foot - 11), (x + 17, foot - 17 - k)], 1., 7, 0., 2); p.disc(x + 18, foot - 19 - k, 6, 1., 0., 2); p.box(x + 19, foot - 22 - k, x + 21, foot - 19 - k, 0., None)
        p.cap(x - 17, foot - 27, x + 15, foot + 15, 180, 360, .5, 0., 2); p.cap(x - 14, foot - 24, x + 12, foot + 12, 180, 360, .35, 1., 1)
        for a, b in ((-8, -13), (0, -19), (6, -11)):
            p.disc(x + a, foot + b, 3, 1., 0., 1)
        p.box(x - 17, foot - 7, x + 15, foot - 4, 1., 0., 1)
    elif kind == "crab":
        for s in (-1, 1):
            for n in range(2):
                p.line([(x + s * 9, foot - 8), (x + s * (15 + 3 * n), foot - (5 if (n + k) % 2 else 0))], 1., 3)
            y = foot - 24 - 4 * ((k + (s > 0)) % 2)
            p.line([(x + s * 11, foot - 12), (x + s * 17, y + 5)], 1., 3); p.disc(x + s * 18, y, 6, 1., 0., 2); p.poly([(x + s * 18, y), (x + s * 14, y - 8), (x + s * 21, y - 8)], 0., None)
            p.line([(x + s * 5, foot - 18), (x + s * 5, foot - 25)], 1., 3); p.disc(x + s * 5, foot - 27, 4, 1., 0., 1); p.box(x + s * 5 - 1, foot - 28, x + s * 5 + 1, foot - 26, 0., None)
        p.oval(x - 15, foot - 21, x + 15, foot - 3, .6 if mad else .85, 0., 2); p.line([(x - 6, foot - 9), (x, foot - 12), (x + 6, foot - 9)] if mad else [(x - 6, foot - 10), (x + 6, foot - 10)], 0., 2)
        if mad:
            for s in (-1, 1):
                p.line([(x + s * 9, foot - 32), (x + s * 2, foot - 29)], 1., 2)
    else:
        for s in (-1, 1):
            p.oval(x + s * 10 - 9, foot - 32 + (12 if k else 0), x + s * 10 + 9, foot - 20 + (8 if k else 0), .75, 0., 2)
        p.oval(x - 11, foot - 22, x + 11, foot - 2, .4, 1., 2); p.line([(x - 9, foot - 10), (x + 9, foot - 10)], 1., 2)
        for s in (-1, 1):
            p.disc(x + s * 5 + 3, foot - 19, 5, 1., 0., 2); p.box(x + s * 5 + 3, foot - 20, x + s * 5 + 5, foot - 18, 0., None); p.line([(x + s * 6, foot - 3), (x + s * 8, foot)], 1., 2)
    im, mask = _keyed(p)
    if pose > 1:
        im, mask = ImageOps.flip(im), ImageOps.flip(mask)
    return (im, mask) if way > 0 else (ImageOps.mirror(im), ImageOps.mirror(mask))


@functools.lru_cache(None)
def sewer():
    p = Pen(0.)
    for y in range(40, 318, 26):                            # the far wall
        for k in range(12):
            x = k * 48 + (y // 26 % 2) * 24
            if (k * 7 + y * 3) % 11 < 2:
                p.box(x, y, x + 46, y + 24, .07, .16, 1)
    p.box(0, FLOORS[0], W, H, .6, 1., 2)
    for y in (330,):
        p.line([(0, y), (W, y)], 0., 2)
    for x in range(0, W, 32):
        p.line([(x, 319), (x, 330)], 0., 2); p.line([(x + 16, 330), (x + 16, H)], 0., 2)
    return p.im


def _pipe(p, way, y, low):
    """The pipes at the ends, over everything that comes out of them."""
    X = lambda a: a if way > 0 else W - a
    p.box(X(-4), y, X(34), y + 38, .6, 1., 2); p.box(X(34), y - 4, X(48), y + 42, .75, 1., 2)
    for a in (8, 14):
        p.line([(X(0), y + a), (X(33), y + a)], 1., 2)
    p.line([(X(38), y), (X(38), y + 38)], 1., 2)


def _near(a, b):
    """How far from a to b, the short way around."""
    return (b - a + W / 2) % W - W / 2


class Bro:
    def __init__(self, who, x):
        self.who, self.x, self.y, self.vx, self.vy = who, x, FLOORS[0], 0., 0.
        self.go, self.way, self.on = 0, 1 if who == 0 else -1, 0
        self.lives, self.dead, self.safe, self.ran, self.steer = 3, None, 0., 0., None


class Plumbers(Game):
    title, goal = "Mario Bros.", "Hit the floor under them. Then go up and kick them."
    left, right, push = "Run", "Run", "Jump"

    def setup(self):
        self.bros = [Bro(0, 180), Bro(1, 332)]
        self.phase = 0 if self.live else self.rng.choice((0, 1, 2, 4))
        self.score = self.phase * 3200
        self.pow, self.bumps, self.said = 3, [], []
        self._start()

    def _start(self):
        self.phase += 1
        kinds = {1: "ttt", 2: "ttttt", 3: "cct", 4: "cccc", 5: "fftt"}.get(self.phase) or "".join(self.rng.choice("tcf") for _ in range(min(self.phase, 8)))
        self.waiting = [dict(kind=dict(t="turtle", c="crab", f="fly")[k], hits=2 if k == "c" else 1, fast=self.rng.uniform(.85, 1.15)) for k in kinds]
        self.pests, self.coins, self.gone = [], [], []
        self.side, self.next, self.began, self.won = 1, 2.4, self.t, None
        self.shake = -9

    # -- the knobs

    def turn(self, which, way):
        me = self.bros[0]
        me.go = min(max(me.go + way, -1), 1)

    def press(self):
        self._jump(self.bros[0])

    def _jump(self, b):
        if b.on is not None and b.dead is None:
            b.vy, b.on = -JUMP, None

    # -- what happens

    @staticmethod
    def _over(x, floor, room=5):
        """Is that spot over that floor?"""
        return any(a - (0 if a == 0 else room) <= x <= b + (0 if b == W else room) for a, b in SPANS[floor])

    def _fall(self, it, dt, room=5):
        """Down, and onto whatever's there. True if it's just landed."""
        was = it.y if isinstance(it, Bro) else it["y"]
        get = (lambda k: getattr(it, k)) if isinstance(it, Bro) else it.get
        put = (lambda k, v: setattr(it, k, v)) if isinstance(it, Bro) else it.__setitem__
        put("vy", min(get("vy") + FALL * dt, 460)); y = was + get("vy") * dt
        if get("vy") > 0:
            for n, top in enumerate(FLOORS):
                if was <= top + .01 and y >= top and self._over(get("x"), n, room):
                    put("y", top); put("vy", 0.); put("on", n)
                    return True
        put("y", y); put("on", None)
        return False

    def _hit(self, e):
        if e["on"] is None:
            return
        e["vy"], e["on"] = -210, None
        if e["back"]:
            e["back"] = 0
        else:
            e["hits"] -= 1
            if e["hits"] <= 0:
                e["back"] = BACK
            else:
                e["fast"] *= 1.5

    def _bump(self, floor, x):
        self.bumps.append((floor, x, self.t))
        for e in self.pests:
            if e["on"] == floor and abs(_near(x, e["x"])) < 32:
                self._hit(e)
        for c in self.coins:
            if c["on"] == floor and abs(_near(x, c["x"])) < 28:
                self._coin(c)
        for b in self.bros:
            if b.on == floor and abs(_near(x, b.x)) < 24:
                b.vy, b.on = -260, None

    def _coin(self, c):
        if not c.get("got"):
            c["got"] = True
            self._points(800, c["x"], c["y"] - 26)

    def _points(self, n, x, y):
        self.score += n
        self.said.append((str(n), x, y, self.t))

    def step(self, dt):
        self.bumps = [b for b in self.bumps if self.t - b[2] < .25]
        self.said = [s for s in self.said if self.t - s[3] < .9]
        for b in self.bros:
            self._bro(b, dt)
        if self.over is not None:
            return
        self.next -= dt
        if self.waiting and self.next < 0:
            e = self.waiting.pop(0)
            way = e.pop("side", None) or self.side
            self.side, self.next = -self.side, 2.6
            e.update(x=30. if way > 0 else W - 30., y=float(FLOORS[3]), vy=0., way=way, on=3, back=0., hop=0.)
            self.pests.append(e)
        for e in list(self.pests):
            self._pest(e, dt)
        for n, e in enumerate(self.pests):                  # two that meet turn around
            for f in self.pests[n + 1:]:
                d = _near(e["x"], f["x"])
                if abs(d) < 28 and e["on"] is not None and e["on"] == f["on"] and not e["back"] and not f["back"] and (e["way"] * d > 0 or f["way"] * d < 0):
                    e["way"], f["way"] = (-1, 1) if d > 0 else (1, -1)
        for g in self.gone:
            g["x"] += g["vx"] * dt; g["vy"] += FALL * dt; g["y"] += g["vy"] * dt
        self.gone = [g for g in self.gone if g["y"] < H + 60]
        for c in list(self.coins):
            self._fall(c, dt)
            c["x"] = (c["x"] + c["way"] * 78 * dt) % W
            if c.get("got") or c["on"] == 0 and not 34 < c["x"] < W - 34:
                self.coins.remove(c)
        if not self.pests and not self.waiting and self.won is None:
            self.won = self.t
        if self.won is not None and self.t - self.won > 3.2:
            self._start()

    def _pest(self, e, dt):
        landed = self._fall(e, dt, 0)
        if e["back"]:
            if e["on"] is not None:
                e["back"] = max(e["back"] - dt, 0)
                if not e["back"]:                           # it got up, and it's in a hurry
                    e["hits"], e["fast"], e["vy"], e["on"] = 2 if e["kind"] == "crab" else 1, e["fast"] * 1.3, -160, None
            return
        if e["kind"] == "fly":                              # it only goes anywhere in the air
            if e["on"] is not None:
                e["hop"] += dt
                if e["hop"] > .35:
                    e["hop"], e["vy"], e["on"] = 0., -250, None
                return
        last = len(self.pests) == 1 and not self.waiting
        v = dict(turtle=46, crab=54, fly=70)[e["kind"]] * min(e["fast"], 2.2) * (1.5 if last else 1)
        e["x"] = (e["x"] + e["way"] * v * dt) % W
        if e["on"] == 0 and (e["x"] < 32 and e["way"] < 0 or e["x"] > W - 32 and e["way"] > 0):                         # down one pipe, and out of another
            self.pests.remove(e)
            self.waiting.append(dict(kind=e["kind"], hits=e["hits"], fast=e["fast"], side=-e["way"]))
            self.next = min(self.next, 1.2) if len(self.waiting) == 1 else self.next

    def _bro(self, b, dt):
        if b.dead is not None:
            b.vy += FALL * dt * .8 if self.t - b.dead > .5 else 0
            b.y += b.vy * dt if self.t - b.dead > .5 else 0
            if b.y > H + 80 and self.t - b.dead > 1.6:
                if b.who == 0:
                    b.lives -= 1
                    if not b.lives:
                        self.end()
                        b.y = H + 70
                        return
                b.x, b.y, b.vx, b.vy, b.go, b.on, b.dead, b.safe, b.steer = 256. + 14 * (b.who * 2 - 1), 40., 0., 0., 0, None, None, 3., None
            return
        b.safe = max(b.safe - dt, 0)
        if b.go:
            b.way = b.go
        goal = b.go * RUN
        b.vx += min(max(goal - b.vx, -760 * dt), 760 * dt)
        b.x = (b.x + b.vx * dt) % W
        b.ran += abs(b.vx) * dt
        head, rising = b.y - TALL, b.vy < 0
        self._fall(b, dt)
        if rising and b.on is None:
            now = b.y - TALL
            for n in (1, 2, 3):
                under = FLOORS[n] + THICK
                if now <= under <= head + .01 and self._over(b.x, n, 3):
                    b.y, b.vy = under + TALL, 40.
                    self._bump(n, b.x)
                    break
            if self.pow and now <= POW[3] <= head + .01 and POW[0] - 12 < b.x < POW[2] + 12:
                b.y, b.vy = POW[3] + TALL, 40.
                self.pow, self.shake = self.pow - 1, self.t
                for e in self.pests:
                    self._hit(e)
        for e in list(self.pests):
            if abs(_near(b.x, e["x"])) < 23 and b.y > e["y"] - 20 and b.y - TALL < e["y"] - 6:
                if e["back"]:
                    self.pests.remove(e)
                    self.gone.append(dict(e, vx=150 * (b.way if abs(b.vx) > 20 else 1), vy=-260))
                    self._points(800, e["x"], e["y"] - 36)
                    self.coins.append(dict(x=40. if self.rng.random() < .5 else W - 40., y=float(FLOORS[3]), vy=0., on=3, way=1))
                    self.coins[-1]["way"] = 1 if self.coins[-1]["x"] < 256 else -1
                elif not b.safe:
                    b.dead, b.vy, b.go, b.on = self.t, -300., 0, None
                    return
        for c in self.coins:
            if abs(_near(b.x, c["x"])) < 22 and abs(b.y - c["y"]) < 30:
                self._coin(c)

    # -- somebody pretty good

    def tick(self, dt):
        if self.over is None:                               # Luigi always looks after himself
            self._mind(self.bros[1])
        super().tick(dt)

    def bot(self, dt):
        self._mind(self.bros[0])

    def _mind(self, b):
        if b.dead is not None:
            return
        if b.on is None:
            if b.steer:
                b.go = b.steer[0] if b.y < FLOORS[b.steer[1]] - 1 else 0
            return
        b.steer = None
        near = [(abs(_near(b.x, e["x"])), _near(b.x, e["x"]), e) for e in self.pests if e["y"] > b.y - (70 if e["on"] is None else 40) and e["y"] < b.y + 12 and not e["back"]]
        if near and not b.safe:
            far, d, e = min(near, key=lambda q: q[0])
            toward = e["way"] * d < 0
            if far < (62 + 45 * e["fast"] if toward else 62) + (30 if b.vx * d > 0 else 0):
                b.go = -1 if d > 0 else 1
                if b.on == 0 and far < 60 and toward and not self.waiting and 190 < b.x < 230:
                    self._jump(b)
                return
        other = next(q for q in self.bros if q is not b)
        best = None
        for e in self.pests:
            floor = e["on"] if e["on"] is not None else max((n for n in range(4) if FLOORS[n] >= e["y"] - 4), key=lambda n: -FLOORS[n])
            need = floor if e["back"] else floor - 1
            if need < 0 or need == 3:
                continue
            cost = abs(_near(b.x, e["x"])) + 170 * abs(need - b.on) - (260 if e["back"] else 0)
            cost += 120 if not e["back"] and abs(_near(other.x, e["x"])) < abs(_near(b.x, e["x"])) else 0
            if e["back"] and abs(need - b.on) * 1.6 + abs(_near(b.x, e["x"])) / RUN > e["back"]:
                continue
            if best is None or cost < best[0]:
                best = cost, need, e
        if not best:                                        # wait in the middle of the floor
            spot = 214 if b.who == 0 else 298
            b.go = 0 if abs(b.x - spot) < 9 or b.on else 1 if spot > b.x else -1
            if b.on:
                self._down(b)
            return
        _, need, e = best
        if b.on < need:
            spot, way = min(CLIMBS[b.on], key=lambda q: abs(b.x - q[0]))
            if b.on == 2 and not 120 <= b.x <= 392:
                return self._down(b)
            if abs(b.x - spot) < 7:
                b.go = 0
                if abs(b.vx) < 30 and not self._watch(b.on + 1, spot + way * 40):
                    b.steer = way, b.on + 1
                    self._jump(b)
            else:
                b.go = 1 if spot > b.x else -1
        elif b.on > need:
            self._down(b)
        elif e["back"]:
            b.go = 1 if _near(b.x, e["x"]) > 0 else -1
        else:
            d = _near(b.x, e["x"] + e["way"] * 14)
            if abs(d) < 12:
                b.go = 0
                if e["on"] is not None and self._over(b.x, b.on + 1, 3) and abs(b.vx) < 90:
                    self._jump(b)
            else:
                b.go = 1 if d > 0 else -1

    def _watch(self, floor, x):
        """Is anything on its feet up there, near where we'd land?"""
        return any(not e["back"] and abs(e["y"] - FLOORS[floor]) < 40 and abs(_near(x, e["x"])) < 84 for e in self.pests)

    @staticmethod
    def _down(b):
        """Off the nearest edge."""
        edges = [(abs(q - b.x), 1 if q > b.x else -1) for span in SPANS[b.on] for q in span if 0 < q < W and span[0] - 6 <= b.x <= span[1] + 6]
        b.go = min(edges)[1] if edges else 1

    # -- the picture

    def draw(self, p):
        p.im.paste(sewer())
        jolt = 5 * math.sin((self.t - self.shake) * 60) * max(1 - (self.t - self.shake) / .5, 0) if self.t - self.shake < .5 else 0
        put = lambda pic, x, foot, low: [p.im.paste(pic[0], (round(x + q - pic[0].width / 2), round(foot - pic[0].height + low + jolt)), pic[1]) for q in (-W, 0, W) if -40 < x + q < W + 40]
        for n in (1, 2, 3):
            for a, b in SPANS[n]:
                for x in range(int(a), int(b), 16):
                    up = sum(max(13 - abs(_near(q, x + 8)) * .4, 0) * math.sin((self.t - t) / .25 * math.pi) for f, q, t in self.bumps if f == n)
                    y, e = FLOORS[n] - up + jolt, min(x + 16, b) - 1
                    p.box(x, y, e, y + THICK, 1., None); p.box(x, y + 4, e, y + 5, 0., None); p.box(x + 7, y, x + 8, y + 4, 0., None); p.box(e, y + 5, e, y + THICK, 0., None)
        if self.pow:
            x0, y0, x1, y1 = POW
            y0 += (3 - self.pow) * 6
            p.box(x0, y0 + jolt, x1, y1 + jolt, 0., 1., 3, r=4)
            p.say("POW", 256, (y0 + y1) / 2 - 8 + jolt, 14, 1.)
        for c in self.coins:
            w = max(9 * abs(math.cos(self.t * 7)), 2)
            p.oval(c["x"] - w, c["y"] - 22, c["x"] + w, c["y"] - 1, 1., 0., 1); p.oval(c["x"] - w * .5, c["y"] - 17, c["x"] + w * .5, c["y"] - 6, .4, None)
        for e in self.pests:
            k = int(self.t * (7 if not e["back"] else 9 if e["back"] < 2 else 4)) % 2
            x = e["x"] + (2 * math.sin(self.t * 50) if 0 < e["back"] < 2 else 0)
            put(pest(e["kind"], k + 2 * bool(e["back"]), e["way"], e["kind"] == "crab" and e["hits"] == 1 and not e["back"]), x, e["y"], 3 if not e["back"] else 2)
        for way in (1, -1):
            _pipe(p, way, 54, False); _pipe(p, way, 280, True)
        for g in self.gone:
            put(pest(g["kind"], 2, g["way"]), g["x"], g["y"], 3)
        for b in self.bros[::-1]:
            if b.safe and int(self.t * 12) % 2 and b.safe < 2.5:
                continue
            pose = "dead" if b.dead is not None else "jump" if b.on is None else "stand" if abs(b.vx) < 12 else "stop" if b.go * b.vx < 0 else int(b.ran / 13) % 4
            put(plumber(b.who, pose, b.way), b.x, b.y, 2)
            if b.safe > .2 and b.y < 60 and b.dead is None:
                p.box(b.x - 16, b.y, b.x + 16, b.y + 5, 1., None)
        for words, x, y, t in self.said:
            p.loud(words, min(max(x, 40), W - 40), y - 24 * (self.t - t), 24, 1., 0.)
        p.box(0, 0, W, 27, 0., None)
        p.say("MARIO", 8, 0, 24, 1., 0); p.say(f"{self.score:,}", 256, 0, 24, 1.)
        for k in range(max(self.bros[0].lives - 1, 0)):
            pic = plumber(0, "stand", 1)
            im, mask = (q.crop((14, 3, 50, 28)) for q in pic)
            p.im.paste(im, (112 + k * 34, 2), mask)
        p.say(f"Phase {self.phase}", W - 8, 0, 24, 1., 1)
        if self.t - self.began < 2.2:
            p.loud(f"PHASE {self.phase}", 256, 190, 48, 1., 0.)
        elif self.won is not None and self.t - self.won > .6:
            p.loud("ALL CLEAR!", 256, 190, 48, 1., 0.)
        if self.over is not None:
            self.game_over(p, y=96)
