"""Tetris, from Moscow, in 1984. The left knob moves, the right one turns, and a press drops (Andy, December 27, 2026).

It's in front of St. Basil's, as it was when it came to the Macintosh. Two dancers come out when a line goes."""
import functools
import math

from minigames.kit import Pen
from oldgames.game import Game
from screen import H, W

WIDE, HIGH, CELL = 10, 20, 16
X0, Y0 = 176, 11
SHAPES = {"I": (4, ((0, 1), (1, 1), (2, 1), (3, 1))), "O": (2, ((0, 0), (1, 0), (0, 1), (1, 1))), "T": (3, ((1, 0), (0, 1), (1, 1), (2, 1))), "S": (3, ((1, 0), (2, 0), (0, 1), (1, 1))),
          "Z": (3, ((0, 0), (1, 0), (1, 1), (2, 1))), "J": (3, ((0, 0), (0, 1), (1, 1), (2, 1))), "L": (3, ((2, 0), (0, 1), (1, 1), (2, 1)))}
POINTS = 0, 40, 100, 300, 1200                              # for so many lines at once, times the level
FLASH, SETTLE = .36, .4                                     # seconds that full rows blink, and that a piece can still slide
CALM, THINKS = .3, .35                                      # by itself: seconds to fall a row, whatever the level says, and between one move and the next. It's to be watched from a couch, so nobody's in a hurry


@functools.lru_cache(None)
def cells(kind, turns):
    n, some = SHAPES[kind]
    for _ in range(turns % 4):
        some = tuple((n - 1 - y, x) for x, y in some)
    return some


@functools.lru_cache(None)
def tile(kind, size=CELL):
    """One block, each kind with a pattern of its own."""
    p = Pen(0., size, size)
    e, m = size - 2, size // 2
    p.box(0, 0, e, e, {"I": 1., "O": 1., "T": .55, "S": .8, "Z": .3, "J": 1., "L": .55, "#": .45}[kind], 1. if kind in "ZTL" else 0., 1)
    if kind == "O":
        p.box(m - 4, m - 4, m + 2, m + 2, 0., None)
    elif kind == "I":
        p.box(2, 2, e - 2, e - 2, None, 0., 1)
    elif kind == "J":
        p.box(3, 3, e - 3, e - 3, .3, None)
    elif kind == "L":
        p.box(m - 3, m - 3, m + 1, m + 1, 1., None)
    elif kind == "S":
        p.line([(3, e - 3), (e - 3, 3)], 0., 2)
    return p.im


@functools.lru_cache(None)
def moscow():
    """St. Basil's at night, and the sign."""
    p = Pen(.12)
    for k in range(46):
        x, y = (k * 97) % W, (k * 53) % 150
        p.box(x, y, x + 1, y + 1, 1., None)
    p.box(0, 300, W, H, .35, None); p.line([(0, 300), (W, 300)], 1., 2)

    def dome(x, y, r, g, body, floor=300, stripes=0):
        p.box(x - r * .62, y + r * .7, x + r * .62, floor, body, 1., 2)
        for k in range(3):
            p.box(x - r * .3, y + r * 1.3 + k * r * 1.1, x + r * .3, y + r * 1.8 + k * r * 1.1, 0., 1., 1) if y + r * 1.8 + k * r * 1.1 < floor - 4 else None
        shape = [(x, y - r * 1.75), (x + r * .16, y - r * 1.15), (x + r * .62, y - r * .72), (x + r, y - r * .1), (x + r * .92, y + r * .42), (x + r * .6, y + r * .8)]
        p.poly(shape + [(2 * x - a, b) for a, b in shape[::-1]], g, 1., 2)
        for k in range(-stripes, stripes + 1):
            p.line([(x, y - r * 1.2), (x + k * r * .55, y - r * .1), (x + k * r * .3, y + r * .7)], 1. if g < .5 else 0., 2)
        p.line([(x, y - r * 1.75), (x, y - r * 2.4)], 1., 2); p.line([(x - 4, y - r * 2.15), (x + 4, y - r * 2.15)], 1., 2)
    p.poly([(82, 46), (104, 150), (60, 150)], .6, 1., 2); p.box(58, 148, 106, 300, .4, 1., 2)
    dome(82, 48, 11, 1., .6, 74)
    dome(30, 150, 20, .7, .3, stripes=1); dome(134, 156, 20, .3, .55, stripes=1); dome(58, 206, 17, 1., .5, stripes=1); dome(108, 212, 17, .5, .25, stripes=1)
    p.box(6, 262, 160, 300, .5, 1., 2)
    for k in range(6):
        p.cap(14 + k * 24, 270, 32 + k * 24, 316, 180, 360, 0., 1., 2)
    p.box(0, 300, W, H, .35, None); p.line([(0, 300), (W, 300)], 1., 2)
    p.box(X0 - 7, -4, X0 + WIDE * CELL + 5, H + 4, 0., 1., 4)
    return p.im


def dancer(p, x, foot, t, going):
    """With a fur hat and folded arms. Going: a squat, and one leg out, and then the other."""
    k = math.sin(t * 9 + x)
    down = 15 if going else 0
    out = 1 if k > 0 else -1
    hip = foot - 25 + down - (4 * abs(k) if going else 0)
    for s in (-1, 1):
        if going:
            far = s == out
            p.limb([(x + s * 4, hip), (x + s * (13 if far else 11), hip + 3), (x + s * (28 if far else 7), foot - (9 if far else 2))], .15, 6, 1., 2)
        else:
            p.limb([(x + s * 4, hip), (x + s * 5, foot - 3 - (3 * max(k * s, 0)))], .15, 6, 1., 2)
    p.poly([(x - 10, hip - 26), (x + 10, hip - 26), (x + 13, hip + 5), (x - 13, hip + 5)], 1., 0., 2)
    p.box(x - 12, hip - 5, x + 12, hip - 1, 0., None)
    p.limb([(x - 13, hip - 20), (x + 9, hip - 13)], .8, 5, 0., 2); p.limb([(x + 13, hip - 20), (x - 9, hip - 14)], .8, 5, 0., 2)
    y = hip - 36
    p.disc(x, y, 9, .85, 0., 2); p.box(x - 4, y - 2, x - 2, y, 0., None); p.box(x + 2, y - 2, x + 4, y, 0., None); p.box(x - 5, y + 3, x + 5, y + 5, 0., None)
    p.box(x - 12, y - 15, x + 12, y - 4, .3, 1., 2, r=5)


class Tetris(Game):
    title, goal = "Tetris", "Fill a whole row, and it goes away."
    left, right, push = "Move it", "Rotate it", "Drop it"

    def setup(self):
        self.grid = [[None] * WIDE for _ in range(HIGH)]
        self.bag, self.lines, self.level = [], 0, 1
        self.gone, self.gone_at = [], -9                    # the rows that are full, and since when
        self.dance, self.fell, self.streak = -9, 0., None
        self.next = self._deal()
        self.plan = None
        if not self.live:                                   # come in on a game that's been going
            self.level = 5
            for _ in range(13):
                self._new()
                self.turns, self.x = self._best()
                self.y = self._floor()
                self._fix()
                self._sweep()
            self.score, self.dance, self.lines = self.rng.randrange(20, 90) * 100, -9, 38 + self.rng.randrange(8)
        self._new()

    def _deal(self):
        if not self.bag:
            self.bag = self.rng.sample(list(SHAPES), 7)
        return self.bag.pop()

    def _new(self):
        self.kind, self.next = self.next, self._deal()
        self.turns, self.x, self.y = 0, 3 if self.kind != "O" else 4, -1 if self.kind == "I" else 0
        self.fell, self.rest, self.plan, self.waited = 0., 0., None, 0.
        if not self._fits(self.x, self.y, self.turns):
            self.din.play("Game Over")
            self.end()

    def _fits(self, x, y, turns, kind=None):
        return all(0 <= x + a < WIDE and y + b < HIGH and (y + b < 0 or not self.grid[y + b][x + a]) for a, b in cells(kind or self.kind, turns))

    def _floor(self, x=None, turns=None, y=None):
        x, turns, y = self.x if x is None else x, self.turns if turns is None else turns, self.y if y is None else y
        while self._fits(x, y + 1, turns):
            y += 1
        return y

    @property
    def busy(self):
        return self.over is not None or bool(self.gone)

    def turn(self, which, way):
        if self.busy:
            return
        if which == "L":
            if self._fits(self.x + way, self.y, self.turns):
                self.x, self.rest = self.x + way, 0.
            return
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0)):                     # against a wall, it moves over
            if self._fits(self.x + dx, self.y + dy, self.turns + way):
                self.x, self.y, self.turns, self.rest = self.x + dx, self.y + dy, (self.turns + way) % 4, 0.
                self.din.play("Blip")
                return

    def press(self):
        if self.busy:
            return
        y = self._floor()
        self.streak = self.t, [(self.x + a, self.y + b, y - self.y) for a, b in cells(self.kind, self.turns)]
        self.score += 2 * (y - self.y)
        self.y = y
        self.din.play("Drop")
        self._land()

    def _fix(self):
        for a, b in cells(self.kind, self.turns):
            if 0 <= self.y + b:
                self.grid[self.y + b][self.x + a] = self.kind

    def _land(self):
        self._fix()
        self.gone = [y for y, row in enumerate(self.grid) if all(row)]
        if self.gone:
            n = len(self.gone)
            self.din.play("Four Rows" if n > 3 else "Row")
            self.gone_at, self.dance, self.score = self.t, self.t + n, self.score + POINTS[n] * self.level
        else:
            self._new()

    def _sweep(self):
        left = [row for row in self.grid if not all(row)]
        self.lines += HIGH - len(left)
        self.grid = [[None] * WIDE for _ in range(HIGH - len(left))] + left

    def step(self, dt):
        if self.over is not None:
            return
        if self.gone:
            if self.t - self.gone_at > FLASH:
                self._sweep()
                self.gone, self.level = [], max(self.level, self.lines // 10 + 1)
                self._new()
            return
        if self._fits(self.x, self.y + 1, self.turns):
            self.fell += dt
            if self.fell > (max(.8 * .84 ** (self.level - 1), .06) if self.live else CALM):
                self.fell, self.y = 0., self.y + 1
        else:
            self.rest += dt
            if self.rest > SETTLE:
                self._land()

    # -- somebody pretty good

    def _best(self):
        """(turns, x): where this one leaves things flattest, with the fewest holes."""
        best = None
        for turns in range({"O": 1, "I": 2, "S": 2, "Z": 2}.get(self.kind, 4)):
            for x in range(-2, WIDE):
                if not self._fits(x, self.y, turns):
                    continue
                y = self._floor(x, turns)
                new = {(x + a, y + b) for a, b in cells(self.kind, turns)}
                full = [r for r in range(HIGH) if all(self.grid[r][c] or (c, r) in new for c in range(WIDE))]
                tall, holes = [], 0
                for c in range(WIDE):
                    seen, high = False, 0
                    for r in range(HIGH):
                        if r in full:
                            continue
                        if self.grid[r][c] or (c, r) in new:
                            if not seen:
                                seen, high = True, HIGH - r - sum(q > r for q in full)
                        elif seen:
                            holes += 1
                    tall.append(high)
                worth = .76 * len(full) - .51 * sum(tall) - .45 * holes - .18 * sum(abs(a - b) for a, b in zip(tall, tall[1:]))
                if best is None or worth > best[0]:
                    best = worth, turns, x
        return best[1:] if best else (self.turns, self.x)

    def bot(self, dt):
        """It turns the piece, moves it over, and lets it float down. It never drops one."""
        if self.busy:
            return
        self.plan = self.plan or self._best()
        self.waited += dt
        if self.waited < THINKS:
            return
        self.waited = 0.
        turns, x = self.plan
        if self.turns != turns:
            self.turn("R", 1)
        elif self.x != x:
            self.turn("L", 1 if x > self.x else -1)

    # -- the picture

    def draw(self, p):
        p.im.paste(moscow())
        put = lambda kind, x, y: p.im.paste(tile(kind), (X0 + x * CELL, Y0 + y * CELL)) if y >= 0 else None
        blink = self.gone and int((self.t - self.gone_at) / .09) % 2 == 0
        up = HIGH if self.over is None else HIGH - int((self.t - self.over) * 30)                                         # the end: it fills up
        for y, row in enumerate(self.grid):
            for x, kind in enumerate(row):
                if y >= up:
                    put("#", x, y)
                elif y in self.gone:
                    p.box(X0 + x * CELL, Y0 + y * CELL, X0 + x * CELL + CELL - 1, Y0 + y * CELL + CELL - 1, 1. if blink else 0., None)
                elif kind:
                    put(kind, x, y)
        if self.streak and self.t - self.streak[0] < .12:
            for x, y, far in self.streak[1]:
                p.box(X0 + x * CELL + 5, Y0 + y * CELL, X0 + x * CELL + 9, Y0 + (y + far) * CELL, .4, None)
        if not self.busy:
            low = self._floor()
            for a, b in cells(self.kind, self.turns):
                if low + b >= 0:                            # where it would land
                    x, y = X0 + (self.x + a) * CELL, Y0 + (low + b) * CELL
                    p.box(x + 1, y + 1, x + CELL - 3, y + CELL - 3, None, .55, 1)
            for a, b in cells(self.kind, self.turns):
                put(self.kind, self.x + a, self.y + b)
        going = self.t < self.dance + 1.6
        for x in (44, 124):
            dancer(p, x, 334, self.t, going)
        p.box(352, 8, 504, 116, 0., 1., 3); p.say("NEXT", 428, 12, 24, 1.)
        n, some = SHAPES[self.next]
        xs, ys = [a for a, _ in some], [b for _, b in some]
        for a, b in some:
            p.im.paste(tile(self.next, 24), (round(428 + (a - (min(xs) + max(xs) + 1) / 2) * 24), round(76 + (b - (min(ys) + max(ys) + 1) / 2) * 24)))
        for k, (name, n) in enumerate((("SCORE", self.score), ("LINES", self.lines), ("LEVEL", self.level))):
            y = 126 + k * 71
            p.box(352, y, 504, y + 65, 0., 1., 3); p.say(name, 428, y - 1, 24, 1.); p.say(n, 428, y + 20, 36, 1.)
        if self.over is not None:
            self.game_over(p)
