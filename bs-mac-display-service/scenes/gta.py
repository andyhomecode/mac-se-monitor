"""Grand Theft Auto VI, as if it had been made for the Macintosh SE in 1987 and mailed on floppy disks: Leisure Suit Larry's manners, two people
from Leonida, and one car. A parody. It has nothing to do with Rockstar Games or Sierra, who would both have done it better.

Five sets to walk through, and Miami from above to drive in (miami.py). All of it's the right knob. On foot, turning walks, and a press asks what
to do. In the car, turning steers, a press is the gas, on and off, and two are for backing up.

By itself, it plays itself: Autopilot turns the same knob. It does that too when whoever was playing has gone for a snack. Their game's kept, and
goes on when the app's opened again."""
import collections
import math
import random
import time

import numpy as np

import art
import miami as m
import prefs
from paint import black, pen
from screen import H, W

FPS = 30
HANDS, AWAY = 90, 25                                        # seconds after the last touch that it stays, and until it plays by itself
CLICK, WALK, BEHIND = 13, 62, 21                            # how far a click of the knob walks, how fast, in fat dots a second, and how far behind the other one is
TWICE = .45                                                 # seconds: two presses closer than that are one, twice
STEER, GAS, BACK = math.radians(15), 92, -46                # for each click, and dots a second
NEAR = 34                                                   # that close, and they've arrived
MOST = 1987                                                 # points
SAY, BIG = 3, 4                                             # how many of the screen's dots each of a letter's is

# (what the menu says, where they stand, [what happens], points, dollars, what it leads to). {me} is who's played, {you} is the other one.
THINGS = {
    "beach": [
        ("Talk to the alligator", 92, ["He's in real estate. He has a lovely swamp to show you.", "He says the water's fine. He would."], 5, 0, None),
        ("Take a flamingo", 70, ["It's plastic. You take it anyway. You're a criminal now.", "You take another one. This is how it starts."], 10, 0, None),
        ("Get a tan", 128, ["You get a sunburn. In black and white, nobody can tell."], 5, 0, None),
        ("Call the lifeguard", 196, ["Nobody's there. He's gone to be in a television series."], 5, 0, None)],
    "hotel": [
        ("Steal the car", 176, ["The top's down and the keys are in it. It's a theft. It's an auto. It's pretty grand.", "Another one, in the same place. Who keeps leaving them here?",
                                 "This one has a bumper sticker: \"My other car is also stolen.\"", "The radio only gets one song. It's the one about the night."], 25, 0, "drive"),
        ("Look at the hotel", 112, ["The Flamingo. It's pink, with turquoise trim. You'll have to take our word for it."], 5, 0, None),
        ("Talk to {you}", 0, ["\"Trust?\" says {you}. \"Trust,\" says {me}. \"With the map?\" \"No.\"", "{you} says to stick together. It's easy. There's only one knob."], 5, 0, None),
        ("Feed the meter", 224, ["You put in a quarter. It's the one crime you won't commit."], 10, -.25, None)],
    "lounge": [
        ("Order a drink", 96, ["One pi\u00f1a colada. It's mostly umbrella.", "This one's only umbrella."], 5, -4, None),
        ("Talk to the white suit", 152, ["\"Hi. I'm Barry,\" he says. \"Is this seat taken?\" It's his own seat.", "He's 38, and still looking for love. He lost the manual."], 10, 0, None),
        ("Play the jukebox", 214, ["It's Phil Collins. It's always Phil Collins. You wait for the drums."], 5, -.25, None),
        ("Dance", 128, ["You moonwalk into a table. The table gets more applause."], 10, 0, None)],
    "mart": [
        ("Talk to the alligator", 74, ["He's here for the chicken. There's a line behind him. It's not a close line."], 10, 0, None),
        ("Buy a hot dog", 176, ["It's been going around since 1983. You feel stronger. Then you don't."], 5, -.5, None),
        ("Rob the register", 184, ["She hands you a coupon for fifty cents off. \"Don't hurt anybody,\" she says."], 25, .5, None),
        ("Read a magazine", 128, ["A hard disk will hold 20 megabytes, it says. What would anyone put on it?"], 5, 0, None)],
    "bank": [
        ("Rob the bank", 128, ["Somebody got here first. It was the president of the bank."], 50, 0, None),
        ("Open an account", 146, ["Eight percent interest, and a free toaster. You keep the toaster."], 10, 0, None),
        ("Use the money machine", 60, ["It wants your secret number. You try 1-2-3-4. It's everybody's."], 10, 20, None),
        ("Talk to the guard", 180, ["He's asleep. He's dreaming that he's in a game with colors."], 5, 0, None)]}
ROOMS = "beach", "hotel", "lounge", "mart", "bank"
EDGE = {-1: "The rest of Miami is on Disk 5. Disk 5 is on a boat.", 1: "The rest of Florida is on Disk 6. It's been delayed. Twice."}

QUIZ = [("What do you do with a pencil and a cassette?", ["Wind the tape", "Take notes", "Call for help"]),
        ("Who has the number 867-5309?", ["Jenny", "The police", "A zip code"]),
        ("What comes after \"Be kind\"?", ["Rewind", "Reply", "Rewrite"]),
        ("What does a busy signal mean?", ["They're talking", "They're in jail", "You won"]),
        ("Who shot J.R.?", ["Kristin", "The alligator", "Jason"]),
        ("What's a collar for?", ["Turning up", "Dogs", "Soup"])]

# (what for, where it says to go, the block it's on: its street's south of that, what happens there, points, dollars, where they walk next)
JOBS = [("Take 40 plastic flamingos to the swamp. Don't ask.", "The Swamp", (0, 2), "The flamingos are home. One of them was real.", 100, 200, "beach"),
        ("{me}'s fax has to be at the airport by tonight. It's the whole machine.", "The Airport", (1, 0), "The fax makes its flight. It has a window seat.", 100, 150, "bank"),
        ("Return a video. It isn't rewound, so drive fast.", "The Video Store", (2, 1), "It's a day late. The fine is three dollars. This is why people turn to crime.", 100, -3, "mart"),
        ("Pick up Disk 6. They swear it's ready this time.", "The Disk Shop", (3, 4), "It isn't ready. They gave you a poster.", 100, 0, "lounge"),
        ("Deliver one Cuban sandwich while it's hot.", "The Cafe", (3, 2), "It's still hot. It was on the engine. You get a tip: \"Slow down.\"", 100, 12, "hotel"),
        ("Drive the alligator home. He wants the window seat.", "The Alligator's", (0, 4), "He asks you in for dinner. You've already eaten. He hasn't.", 100, 50, "mart"),
        ("Find a parking place. Nobody ever has.", "Parking", (1, 2), "You found one! They'll put up a statue.", 250, 0, "hotel")]
YELPS = "Hey!", "Watch it!", "My mangoes!", "I'm walking!", "Not again!", "My hat!", "Ay, Dios!", "Yikes!"
CLONKS = "Clonk!", "Crunch!", "Boing!", "Sorry!", "Oops!", "Bonk!"


def dollars(n):
    return f"-${-n:,.2f}" if n < 0 else f"${n:,.2f}"


class Deck(list):
    """Shuffled, and dealt until it's empty. Then it's shuffled again."""

    def __init__(self, cards):
        super().__init__()
        self.cards = list(cards)

    def deal(self):
        if not self:
            self.extend(random.sample(self.cards, len(self.cards)))
        return self.pop()


# -- driving ------------------------------------------------------------------------------

EAST, SOUTH, WEST, NORTH = (1, 0), (0, 1), (-1, 0), (0, -1)


def lane(way, at):
    """The middle of the right lane, for somebody going that way through this corner."""
    return at[0] - way[1] * m.LANE, at[1] + way[0] * m.LANE


def corner(way, then, at):
    """Where to turn there."""
    if way == then:
        return lane(way, at)
    return at[0] - (way[1] + then[1]) * m.LANE, at[1] + (way[0] + then[0]) * m.LANE


def off(a, b):
    """How far to turn from b to a, the shorter way."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


class Traffic:
    """A car that stays in its lane, and turns where it likes."""

    def __init__(self, k, j, way, rng):
        self.rng, self.k, self.j = rng, k, j
        self.way = way
        self.x, self.y = lane(way, (m.XS[k], m.YS[j]))
        self.a, self.fast, self.v = math.atan2(way[1], way[0]), rng.uniform(34, 52), 0
        self.g, self.kind = rng.choice([(.5, ""), (.85, ""), (1., ""), (.6, ""), (.75, "taxi")])
        self.hurt = 0
        self._next()

    def _next(self):
        self.k, self.j = self.k + self.way[0], self.j + self.way[1]                      # the corner that's coming
        can = [d for d in (EAST, SOUTH, WEST, NORTH) if d != (-self.way[0], -self.way[1]) and 0 <= self.k + d[0] < len(m.XS) and 0 <= self.j + d[1] < len(m.YS)]
        self.then = self.rng.choice(can + [d for d in can if d == self.way] * 2)
        self.goal = corner(self.way, self.then, (m.XS[self.k], m.YS[self.j]))

    def step(self, dt, others):
        ahead = lambda c: 0 < (c.x - self.x) * self.way[0] + (c.y - self.y) * self.way[1] < 44 and abs((c.x - self.x) * self.way[1]) + abs((c.y - self.y) * self.way[0]) < 12
        wait = self.hurt > 0 or any(c is not self and ahead(c) and (self.way[0] or not isinstance(c, Traffic) or c.way == self.way) for c in others)
        self.hurt -= dt
        self.v += ((0 if wait else self.fast) - self.v) * min(5 * dt, 1)
        left = (self.goal[0] - self.x) * self.way[0] + (self.goal[1] - self.y) * self.way[1]
        go = self.v * dt
        if left <= go:
            self.x, self.y = self.goal
            self.way = self.then
            self._next()
        else:
            self.x, self.y = self.x + self.way[0] * go, self.y + self.way[1] * go
        self.a += off(math.atan2(self.way[1], self.way[0]), self.a) * min(9 * dt, 1)


class Walker:
    """Somebody on the sidewalk. They can always jump out of the way, and they always do."""

    def __init__(self, x, y, reach, rng):
        self.x, self.y, self.home, self.reach, self.d = x, y, x, reach, rng.choice((-1, 1)) * rng.uniform(7, 12)
        self.hop, self.said, self.look = (0, 0), "", rng.random()

    def step(self, dt, c, moving, t):
        away = math.hypot(self.x - c.x, self.y - c.y)
        if away < 22 and moving > 14 and not any(self.hop):
            side = 1 if (self.x - c.x) * -math.sin(c.a) + (self.y - c.y) * math.cos(c.a) > 0 else -1
            self.hop, self.said, self.until = (-math.sin(c.a) * side * 95, math.cos(c.a) * side * 95), random.choice(YELPS), t + 1.6
        if any(self.hop):
            self.x, self.y = self.x + self.hop[0] * dt, self.y + self.hop[1] * dt
            self.hop = tuple(v * (1 - min(5 * dt, 1)) if abs(v) > 6 else 0 for v in self.hop)
            return
        self.x += self.d * dt
        if abs(self.x - self.home) > self.reach:
            self.d = -math.copysign(self.d, self.x - self.home)


class Drive:
    """Behind the wheel, with something to do."""

    def __init__(self, job, seed=None):
        self.rng, self.job = random.Random(seed), job
        col, row = job[2]
        self.goal = (m.XS[col] + m.XS[col + 1]) / 2, m.YS[row + 1]
        far = [j for j in range(len(m.YS)) if 1 <= abs(j - row - 1) <= 3]
        self.route(self.rng.choice(far), row + 1)
        self.x, self.y = self.way[0]
        self.a = -math.pi / 2 if self.way[1][1] < self.y else math.pi / 2
        self.gear, self.vx, self.vy, self.stars, self.clean = 0, 0., 0., 0, 0.
        self.t, self.pop, self.over, self.held, self.seen = 0., None, None, 0., collections.deque(maxlen=900)
        self.cars, near = [], (m.XS[-1], self.y)
        spots = [(k, j, d) for k in range(len(m.XS)) for j in range(len(m.YS)) for d in (EAST, SOUTH, WEST, NORTH) if 0 <= k + d[0] < len(m.XS) and 0 <= j + d[1] < len(m.YS)]
        for k, j, d in self.rng.sample(spots, 34):
            if math.dist((m.XS[k], m.YS[j]), near) > 90:
                self.cars.append(Traffic(k, j, d, self.rng))
        self.walkers = [Walker((m.XS[c] + m.XS[c + 1]) / 2 + self.rng.uniform(-30, 30), y, 38, self.rng) for c in range(6) for r in range(5) for y in (m.YS[r] + m.HALF + 4, m.YS[r + 1] - m.HALF - 4) if self.rng.random() < .6]
        self.things = []                                    # what's in the way: [x, y, what, how it's flying]
        for c in range(6):
            for r in range(5):
                x0, y0, x1, y1 = m.block(c, r)
                for x, y in ((x0 + 22, y0 + 3), (x1 - 22, y1 - 3), (x0 + 3, y1 - 22), (x1 - 3, y0 + 22)):
                    if self.rng.random() < .7:
                        self.things.append([x, y, self.rng.choice(("cone", "flamingo", "hydrant", "cone", "fruit")), None])
        self.cop = None

    def route(self, start, end):
        """The way there, for whoever drives when nobody does: down the beach road, and then west. Or west a while first."""
        col = self.job[2][0] + 1
        via = self.rng.choice([k for k in range(col, len(m.XS))])
        at, legs = [(len(m.XS) - 1, start)], []
        for k, j in ((via, start), (via, end), (col, end)):
            if (k, j) != at[-1]:
                at.append((k, j))
        for (a, b), (c, d) in zip(at, at[1:]):
            legs.append(((c > a) - (c < a), (d > b) - (d < b)))
        spot = lambda n: (m.XS[at[n][0]], m.YS[at[n][1]])
        first = legs[0] if legs[0][1] else ((-1 if start > 2 else 1) * 0, -1 if start > 2 else 1)
        self.way = [lane(first, (spot(0)[0], spot(0)[1] - first[1] * 62))]
        way = first
        for n, then in enumerate(legs):
            self.way.append(corner(way, then, spot(n)))
            way = then
        self.way.append(corner(way, WEST, spot(len(at) - 1)))
        self.way.append((self.goal[0], self.goal[1] - m.LANE))

    def shout(self, words, x, y):
        self.pop = words, x, y, self.t

    def wanted(self):
        if self.t - self.clean > 1.2:
            self.stars, self.clean = min(self.stars + 1, 6), self.t
        else:
            self.clean = self.t

    def speed(self):
        return math.hypot(self.vx, self.vy)

    def step(self, dt):
        """What's happened, if it's over: "there", "wet" or "caught"."""
        self.t += dt
        want = (0, GAS, BACK)[self.gear]
        c, s = math.cos(self.a), math.sin(self.a)
        along, across = self.vx * c + self.vy * s, self.vy * c - self.vx * s
        along += (want - along) * min((1.6 if self.gear else 2.8) * dt, 1)
        across *= 1 - min(7 * dt, 1)                        # it slides a little in a turn
        self.vx, self.vy = along * c - across * s, along * s + across * c
        self.x, self.y = self.x + self.vx * dt, self.y + self.vy * dt
        self._bump()
        fast = self.speed()
        for c in self.cars:
            c.step(dt, [self, *self.cars] if abs(c.x - self.x) < 260 and abs(c.y - self.y) < 220 else [self])
            d = math.hypot(c.x - self.x, c.y - self.y)
            if d < 19 and c.hurt < 1:
                ux, uy = (self.x - c.x) / (d or 1), (self.y - c.y) / (d or 1)
                self.x, self.y = c.x + ux * 20, c.y + uy * 20
                if fast > 20:
                    self.vx, self.vy, c.hurt = ux * fast * .45, uy * fast * .45, 1.6
                    self.shout(random.choice(CLONKS), c.x, c.y)
                    self.wanted()
        for q in self.walkers:
            q.step(dt, self, fast, self.t)
        for q in self.things:
            if q[3]:
                q[0] += q[3][0] * dt; q[1] += q[3][1] * dt
            elif fast > 15 and math.hypot(q[0] - self.x, q[1] - self.y) < 13:
                q[3] = self.vx * 1.4 + self.rng.uniform(-30, 30), self.vy * 1.4 + self.rng.uniform(-30, 30), self.t
                self.shout({"flamingo": "Squawk!", "fruit": "My mangoes!", "hydrant": "Psssh!"}.get(q[2], "Clonk!"), q[0], q[1])
                self.wanted()
        self.things = [q for q in self.things if not q[3] or self.t - q[3][2] < 1.1]
        if self.stars and self.t - self.clean > 11:
            self.stars, self.clean = self.stars - 1, self.t
        self._police(dt, fast)
        if math.hypot(self.x - self.goal[0], self.y - self.goal[1]) < NEAR:
            return "there"
        if self.x > m.SEA + 10:
            return "wet"
        return "caught" if self.held > 1.6 else None

    def _bump(self):
        """Buildings don't move. Neither does the edge of the map."""
        hit = False
        for (x0, y0, x1, y1), _, _ in m.buildings():
            x0, y0, x1, y1 = x0 - 9, y0 - 9, x1 + 9, y1 + 9
            if x0 < self.x < x1 and y0 < self.y < y1:
                out = min((self.x - x0, 0), (x1 - self.x, 1), (self.y - y0, 2), (y1 - self.y, 3))[1]
                hit = True
                if out < 2:
                    self.x, self.vx = (x0, x1)[out], -self.vx * .5
                else:
                    self.y, self.vy = (y0, y1)[out - 2], -self.vy * .5
        x, y = min(max(self.x, 14), m.CITY_W - 14), min(max(self.y, 14), m.CITY_H - 14)
        if (x, y) != (self.x, self.y):
            self.vx, self.vy = -self.vx * .5 if x != self.x else self.vx, -self.vy * .5 if y != self.y else self.vy
            self.x, self.y = x, y
        if hit and self.speed() > 14:
            self.shout(random.choice(CLONKS), self.x, self.y)

    def _police(self, dt, fast):
        """They come the way the car came, so they never drive through a building. If it's stopped, that's that."""
        if not self.seen or math.dist(self.seen[-1][:2], (self.x, self.y)) > 3:
            self.seen.append((self.x, self.y, self.a))
        if not self.stars:
            self.cop, self.held = None, 0
            return
        if self.cop is None:
            self.cop = max(len(self.seen) - 75, 0) - .001
        self.cop = min(self.cop + 27 * dt, len(self.seen) - 9)
        if len(self.seen) == self.seen.maxlen:              # the oldest goes when there's a new one
            self.cop -= fast * dt / 3.4
        self.cop = max(self.cop, 0)
        close = len(self.seen) - self.cop < 13 and self.t > 4
        self.held = self.held + dt if close and fast < 12 else 0

    def draw(self):
        v = m.View(self.x + self.vx * .35, self.y + self.vy * .3)
        p, t = v.p, self.t
        x, y = v.at(*self.goal)
        r = 13 + 4 * math.sin(t * 6)
        p.disc(x, y, r + 3, None, 1.); p.disc(x, y, r + 2, None, 1.); p.disc(x, y, r - 4, None, 1.)
        for a, b, what, fly in self.things:
            q = v.at(a, b)
            if -12 < q[0] < m.w + 12 and -12 < q[1] < m.h + 12:
                self._thing(p, *q, what, (t - fly[2]) if fly else 0)
        for q in self.walkers:
            a, b = v.at(q.x, q.y)
            if -9 < a < m.w + 9 and -9 < b < m.h + 9:
                swing = 2 * math.sin(t * 8 + q.look * 9)
                p.line([(a - 2 - swing, b - 2), (a + 2 + swing, b + 2)], 0, 4)
                p.oval(a - 3, b - 6, a + 3, b + 6, 1. if q.look < .5 else .3, 0); p.disc(a, b, 3, 0 if q.look < .5 else 1., 0)
        for c in self.cars:
            q = v.at(c.x, c.y)
            if -20 < q[0] < m.w + 20 and -20 < q[1] < m.h + 20:
                m.car(p, *q, c.a, c.g, c.kind)
        if self.cop is not None and self.seen:
            a, b, way = self.seen[min(int(self.cop), len(self.seen) - 1)]
            m.car(p, *v.at(a, b), way, 1., "police", t=t)
        m.car(p, *v.at(self.x, self.y), self.a, 1., "ours")
        v.tops()
        f = v.dots()
        f[2 * m.STRIP:] = False
        self._arrow(f, v)
        if self.pop and t - self.pop[3] < 1.1:
            a, b = v.at(self.pop[1], self.pop[2])
            words = m.text(self.pop[0], SAY, True)
            half = words.shape[1] / 2 + 6
            m.loud(f, words, min(max(a * 2, half), W - half), min(max(b * 2 - 44 - 26 * (t - self.pop[3]), 4), 270))
        return f

    @staticmethod
    def _thing(p, x, y, what, t):
        up = 26 * t * max(1 - t, 0)
        y -= up
        if what == "cone":
            p.disc(x, y, 4, 1., 0); p.disc(x, y, 2, 0)
        elif what == "hydrant":
            p.box(x - 3, y - 2, x + 3, y + 2, 1.); p.disc(x, y, 2, .4)
        elif what == "fruit":
            p.box(x - 7, y - 5, x + 7, y + 5, 1.)
            for a in (-4, 0, 4):
                p.line([(x + a, y - 5), (x + a, y + 5)], 0)
        else:
            m.flamingo(p, x, y + 5, 1, .42)

    def _arrow(self, f, v):
        """Which way to go, around the car. It goes away when they can see the place."""
        dx, dy = self.goal[0] - self.x, self.goal[1] - self.y
        if math.hypot(dx, dy) < 80:
            return
        a = math.atan2(dy, dx)
        x, y = v.at(self.x, self.y)
        r = 76 + 5 * math.sin(self.t * 6)
        P = lambda u, s: (x * 2 + (r + u) * math.cos(a) - s * math.sin(a), y * 2 + (r + u) * math.sin(a) + s * math.cos(a))
        with pen(f) as d:
            for wide, ink in ((4, 0), (0, 1)):
                pts = [P(24 + wide * 1.6, 0), P(-2 - wide * .3, 19 + wide * 1.6), P(-2 - wide * .3, 7 + wide), P(-20 - wide, 7 + wide), P(-20 - wide, -7 - wide), P(-2 - wide * .3, -7 - wide), P(-2 - wide * .3, -19 - wide * 1.6)]
                d.polygon(pts, ink)


# -- the game ----------------------------------------------------------------------------------

class Game:
    """What's going on. turn() and press() are the knob, step() goes on a little, and draw() is the picture."""
    jobs, quiz = Deck(JOBS), Deck(QUIZ)

    def __init__(self, room="hotel", quiz=True):
        self.t, self.mode, self.since, self.asks = 0., "title", 0., quiz
        self.room, self.x, self.target, self.way, self.stride = room, 60., 60., 1, 0.
        self.mate, self.mateway, self.matestride = 38., 1, 0.
        self.score, self.cash, self.count, self.tried = 0, 40., 0, collections.Counter()
        self.menu = self.says = self.going = self.drive = self.job = self.big = None
        self.then, self.pressed, self.touched = None, -9., False

    @property
    def names(self):
        me = prefs.get("gta", "who", "Jason")
        return dict(me=me, you="Lucia" if me == "Jason" else "Jason")

    def _to(self, mode):
        self.mode, self.since = mode, self.t

    def say(self, words, then=None):
        self.says, self.then = dict(words=words.format(**self.names), since=self.t), then

    # -- the knob ----------------------------------------------------------------------

    def turn(self, way):
        if self.menu:
            self.menu["at"] = (self.menu["at"] + way) % len(self.menu["rows"])
        elif self.says:
            if self.mode == "walk" and not self.then and self.t - self.says["since"] > .8:
                self.says = None                            # they're walking off
        elif self.mode == "walk" and not self.going:
            if way != self.way:
                self.target = self.x                        # turning around doesn't wait for the last place
            self.target += way * CLICK
        elif self.mode == "drive" and not self.big:
            self.drive.a += way * STEER

    def press(self):
        if self.menu:
            menu, self.menu = self.menu, None
            menu["do"](menu["at"])
        elif self.says:
            self._read()
        elif self.mode == "title":
            self._start()
        elif self.mode == "walk" and not self.going:
            self._ask()
        elif self.mode == "drive" and not self.big:
            d = self.drive
            twice = self.t - self.pressed < TWICE
            d.gear = 2 if twice else 0 if d.gear else 1
            self.pressed = -9. if twice else self.t

    def _start(self):
        """The game wants to know that they're old enough. The one it's a parody of did, too."""
        if not self.asks:
            return self._to("walk")
        self._to("quiz")
        ask, answers = Game.quiz.deal()
        some = random.sample(answers, len(answers))

        def do(n):
            if some[n] == answers[0]:
                self.score += 5
            self.say("Correct. You're old enough to play this. We're sorry." if some[n] == answers[0] else "Wrong. You're too young for this. It's 1987, so go right in.", lambda: self._to("walk"))
        self.menu = dict(head="You must be over 18 to play. Prove it. " + ask, rows=some, at=0, do=do)

    def _ask(self):
        things = THINGS[self.room]
        rows = [t[0].format(**self.names) for t in things] + ["Never mind"]

        def do(n):
            if n < len(things):
                self.going = self.room, n
                self.target = float(things[n][1] or self.x)
        near = min(range(len(things)), key=lambda n: (abs((things[n][1] or self.x + 60) - self.x), n))
        self.menu = dict(head="", rows=rows, at=near, do=do)

    def _do(self):
        room, n = self.going
        self.going = None
        _, spot, said, points, money, leads = THINGS[room][n]
        many = self.tried[room, n]
        self.tried[room, n] += 1
        self.say(said[many % len(said)], self._job if leads == "drive" else None)
        self.score += points if many < len(said) else 0
        self.cash += money

    def _job(self):
        self.job = Game.jobs.deal()
        self.say("The job: " + self.job[0], self._go)

    def _go(self):
        self.drive, self.pressed = Drive(self.job), -9.
        self._to("drive")

    def _read(self):
        """They've read it."""
        self.says, then, self.then = None, self.then, None
        if then:
            then()

    def _walk(self, room, x=70.):
        self.room, self.x, self.target, self.way, self.mate, self.mateway, self.drive = room, x, x, 1, x - BEHIND, 1, None
        self._to("walk")

    # -- a little later -------------------------------------------------------------------

    def step(self, dt):
        self.t += dt
        if self.mode == "walk" and not self.menu:
            self._stroll(dt)
        elif self.mode == "drive" and not self.says:
            if self.big:
                if self.t - self.big[1] > 2.4:
                    word, self.big = self.big[0], None
                    if word == "SOGGY":
                        self.cash -= 20
                        self.say("It's a convertible, not a submarine. Drying off costs $20.", lambda: self._walk("beach"))
                    else:
                        self.cash = max(self.cash - 50, 0)
                        self.say("The officer wants $50 and your autograph. You're in his cousin's favorite game.", lambda: self._walk("bank"))
                return
            what = self.drive.step(dt)
            if what == "there":
                self.score, self.cash, room = self.score + self.job[4], self.cash + self.job[5], self.job[6]
                self.say(self.job[3], lambda: self._walk(room))
            elif what:
                self.big = "SOGGY" if what == "wet" else "BUSTED", self.t
        self.score = min(self.score, MOST)

    def _stroll(self, dt):
        gap = self.target - self.x
        if abs(gap) > .5:
            fast = WALK * (1.7 if abs(gap) > 60 else 1)
            self.way = 1 if gap > 0 else -1
            self.x += self.way * min(fast * dt, abs(gap))
            self.stride += fast * dt * .145
        elif self.going and not self.says:
            self._do()
        want = self.x - self.way * BEHIND
        if self.x < 34 and self.way > 0 or self.x > m.w - 34 and self.way < 0:
            want = self.x + self.way * BEHIND               # there's no room behind
        gap = want - self.mate
        if abs(gap) > 1.5:
            self.mateway = 1 if gap > 0 else -1
            self.mate += self.mateway * min(WALK * 1.25 * dt, abs(gap))
            self.matestride += WALK * 1.25 * dt * .145
        else:
            self.mateway = 1 if self.x > self.mate else -1
        side = 1 if self.x > m.w + 4 else -1 if self.x < -4 else 0
        if side:
            at = ROOMS.index(self.room) + side
            if 0 <= at < len(ROOMS):
                left = min(abs(self.target - self.x), 90)
                self.room, self.x = ROOMS[at], 0. if side > 0 else float(m.w)
                self.target, self.mate = self.x + side * max(left, 32), self.x - side * BEHIND
            else:
                self.x, self.target = (m.w - 2., m.w - 34.) if side > 0 else (2., 34.)
                self.say(EDGE[side])

    # -- the picture -------------------------------------------------------------------------

    def draw(self, help=False):
        if self.mode == "drive" and self.drive:
            f = self.drive.draw()
            if self.big:
                up = min((self.t - self.big[1]) * 5, 1)
                m.loud(f, m.text(self.big[0], max(round(13 * up), 1), True), W / 2, 100, .5, 6)
        elif self.mode == "walk":
            f = self._scene()
        else:
            f = self._poster(self.mode == "title")
        if self.mode in ("walk", "drive"):
            self._strip(f)
        if self.menu:
            self._menu(f)
        elif self.says:
            self._say(f)
        elif help and self.mode in ("walk", "drive") and not self.big:
            for k, words in enumerate(("Turn to walk.", "Press to do something.") if self.mode == "walk" else ("Turn to steer. Press for gas.", "Press twice to back up.")):
                m.loud(f, m.text(words, SAY, True), W / 2, 12 + k * 32)
        return f

    def _scene(self):
        im, p = m.on_set(self.room, self.t)
        me = self.names["me"].lower()
        mine = self.stride if abs(self.target - self.x) > .5 else None
        theirs = self.matestride if abs(self.x - self.mate) > BEHIND + 2 or mine is not None else None
        m.person(p, self.mate, m.FLOOR, self.mateway, theirs, "lucia" if me == "jason" else "jason")
        m.person(p, self.x, m.FLOOR + 1, self.way, mine, me)
        if self.room == "hotel":
            m.car_out_front(p, 0)
        return m.dots(im)

    def _poster(self, title):
        f = m.dots(m.poster(self.t))
        face, edge = m.chrome("Grand Theft Auto", 5)
        y = 6
        m.put(f, edge, W / 2, y, False, .5); m.put(f, face, W / 2, y, True, .5)
        if not title:
            return f
        six, line = m.six()
        m.put(f, line, W / 2 + 6, 52, False, .5); m.put(f, six, W / 2 + 6, 52, True, .5)
        for k, words in enumerate(("in the Land of the", "Lounge Flamingos")):
            m.loud(f, m.text(words, 3 + k, True), W / 2, 188 + k * 32)
        t = self.t - self.since
        disk = min(1 + int(t * 1.3), 9)
        with pen(f) as d:
            d.rectangle((110, 288, 401, 334), 0); d.rectangle((112, 290, 399, 332), 1); d.rectangle((115, 293, 396, 329), 0)
            d.rectangle((120, 319, 120 + int(271 * (disk / 9) ** 2 * .93), 325), 1)
        m.put(f, m.text(f"Disk {disk} of 638", 2, True), W / 2, 298, True, .5)
        return f

    def _strip(self, f):
        """The score along the top is where the other one had it. This one's along the bottom, with the money."""
        top = 2 * m.STRIP
        f[top - 2:] = True
        f[top - 2:top] = False
        if self.mode == "drive":
            d = self.drive
            left = ("OFF", "GAS", "BACK")[d.gear]
            tag = m.text(left, 2, True)
            f[top + 3:H - 3, 8:78] = False
            m.put(f, tag, 43, top + 7, True, .5)
            m.put(f, m.text("To: " + self.job[1], 2, True), 90, top + 7, False)
            for k in range(6):                              # how much they're wanted
                x, y, on = W - 18 - k * 23, top + 14, k < d.stars and (d.t - d.clean > 1 or int(d.t * 8) % 2)
                pts = [(x + (10 if j % 2 == 0 else 4) * math.sin(j * math.pi / 5), y - (10 if j % 2 == 0 else 4) * math.cos(j * math.pi / 5)) for j in range(10)]
                with pen(f) as q:
                    q.polygon(pts, 0 if on else 1, 0)
        else:
            m.put(f, m.text(f"Score: {self.score} of {MOST}", 2, True), 12, top + 7, False)
            m.put(f, m.text(dollars(self.cash), 2, True), W - 12, top + 7, False, 1)

    @staticmethod
    def _box(f, x, y, wide, high):
        """A white box with a line inside its edge."""
        with pen(f) as d:
            d.rectangle((x - 2, y - 2, x + wide + 1, y + high + 1), 0); d.rectangle((x, y, x + wide - 1, y + high - 1), 1)
            d.rectangle((x + 4, y + 4, x + wide - 5, y + high - 5), None, 0, 3)

    def _say(self, f):
        rows = m.rows(self.says["words"], SAY, 440)
        wide, high = max(m.text(r, SAY).shape[1] for r in rows) + 40, len(rows) * 31 + 25
        x, y = (W - wide) // 2, 14
        self._box(f, x, y, wide, high)
        for k, r in enumerate(rows):
            m.put(f, m.text(r, SAY), x + 20, y + 16 + k * 31, False)

    def _menu(self, f):
        rows = [m.text(r, SAY) for r in self.menu["rows"]]
        head = m.rows(self.menu["head"], SAY, 430) if self.menu["head"] else []
        wide = max([r.shape[1] for r in rows] + [m.text(r, SAY).shape[1] for r in head]) + 56
        high = len(rows) * 30 + len(head) * 29 + (10 if head else 0) + 22
        x, y = (W - wide) // 2, 8 if not head else max((H - high) // 2, 6)
        self._box(f, x, y, wide, high)
        for k, r in enumerate(head):
            m.put(f, m.text(r, SAY), x + 28, y + 15 + k * 29, False)
        y += 11 + len(head) * 29 + (10 if head else 0)
        for k, r in enumerate(rows):
            on = k == self.menu["at"]
            if on:
                f[y + k * 30:y + k * 30 + 30, x + 10:x + wide - 10] = False
            m.put(f, r, x + 28, y + 4 + k * 30, on)


# -- nobody's there --------------------------------------------------------------------------------

def autopilot(g):
    """Plays the game, a frame at a time, with the same knob as anybody."""
    def wait(long):
        until = g.t + long
        while g.t < until:
            yield

    def read():
        if g.says:
            yield from wait(1.6 + len(g.says["words"]) * .052)
            if g.says:
                g.press()

    def choose(n):
        yield from wait(1.1)
        while g.menu and g.menu["at"] != n:
            g.turn(1 if n > g.menu["at"] else -1)
            yield from wait(.42)
        yield from wait(.7)
        if g.menu:
            g.press()

    rng, been = random.Random(), set()
    while True:
        if g.mode == "title":
            yield from wait(max(6.5 - (g.t - g.since), .2))
            if g.mode == "title":
                g.press()
        elif g.menu and g.mode == "quiz":
            yield from wait(1.6 + len(g.menu["head"]) * .035)
            yield from choose(rng.randrange(3))
        elif g.says:
            yield from read()
        elif g.menu:
            yield from choose(len(g.menu["rows"]) - 1)
        elif g.mode == "drive":
            yield from _chauffeur(g)
        elif g.mode == "walk":
            things = THINGS[g.room]
            steal, busy = g.room == "hotel" and ("hotel" in been or not g.tried["hotel", 0] or rng.random() < .5), g.room not in been and len(been) != 1
            been.add(g.room)
            fresh = [n for n in range(len(things)) if not things[n][5] and g.tried[g.room, n] == min(g.tried[g.room, k] for k in range(len(things)) if not things[k][5])]
            n = 0 if steal else rng.choice(fresh)
            if not steal and not busy:                      # just passing through
                yield from _onward(g, wait)
                continue
            if not steal:                                   # they come in, and look around
                spot = 60 + rng.random() * 90
                while abs(g.target - spot) > CLICK and g.mode == "walk" and not g.says:
                    g.turn(1 if spot > g.target else -1)
                    yield from wait(.12)
            while abs(g.target - g.x) > 1:
                yield
            yield from wait(.5)
            if g.mode != "walk" or g.says or g.menu or g.going:
                yield
                continue
            g.press()
            yield from choose(n)
            while g.going:
                yield
            yield from read()
            if g.mode == "walk" and not g.says and not steal:                          # and on toward the car
                yield from _onward(g, wait)
        yield


def _onward(g, wait):
    room, way = g.room, 1 if ROOMS.index(g.room) < ROOMS.index("hotel") else -1
    while g.room == room and g.mode == "walk" and not g.says and not g.menu:
        if abs(g.target - g.x) < 40:
            g.turn(way)
        yield from wait(.1)
    yield


def _chauffeur(g):
    """Follows the way there. If something's in it, it waits a moment, and then it doesn't."""
    d, leg, last, stuck, waited = g.drive, 0, (g.drive.x, g.drive.y), 0., 0.
    until = g.t + .8
    while g.t < until:
        yield
    # whoever had the wheel before may have left it anywhere, so it begins at the nearest part of the way
    leg = min(range(len(d.way) - 1), key=lambda k: math.dist(_nearest(d.way[k], d.way[k + 1], (d.x, d.y))[0], (d.x, d.y)))
    ticked = g.t
    while g.mode == "drive" and g.drive is d and not g.says and not g.big:
        here = d.x, d.y
        spot, along = _nearest(d.way[leg], d.way[leg + 1], here)
        long = math.dist(d.way[leg], d.way[leg + 1]) or 1
        if along * long > long - 15 and leg < len(d.way) - 2:
            leg += 1
            continue
        q = min(along + 26 / long, 1)
        a, b = d.way[leg], d.way[leg + 1]
        aim = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
        turn = off(math.atan2(aim[1] - d.y, aim[0] - d.x), d.a)
        if abs(turn) > STEER * .55 and g.t - ticked > .055:
            g.turn(1 if turn > 0 else -1)
            ticked = g.t
        ahead = any(0 < (c.x - d.x) * math.cos(d.a) + (c.y - d.y) * math.sin(d.a) < 58 and abs(-(c.x - d.x) * math.sin(d.a) + (c.y - d.y) * math.cos(d.a)) < 11 for c in d.cars)
        waited = waited + 1 / FPS if ahead else 0 if waited < 1.2 else waited - 1 / FPS
        go = 0 if ahead and waited < 1.2 else 1
        if d.gear != go and g.t - g.pressed > TWICE + .02:
            g.press()
        if d.t > 40:                                        # a real traffic jam: everybody else goes home
            d.cars.clear()
        stuck = stuck + 1 / FPS if math.dist(here, last) < 4 else 0
        if math.dist(here, last) >= 4:
            last = here
        if stuck > 2.4:                                     # back up, and try again
            g.press(); yield; g.press()
            until, stuck = g.t + .9, 0
            while g.t < until and g.mode == "drive" and not g.big:
                yield
        yield


def _nearest(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]
    q = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1), 0), 1)
    return (a[0] + dx * q, a[1] + dy * q), q


class Gta:
    name, fps = "gta", FPS
    uses = needs = ()
    box, enter, title = None, "iris", "GTA VI"
    loading = "Please insert Disk 1 of 638\u2026", art.cairo("1", 3)
    seconds, frames = 80, 80 * FPS
    hands, long_for = HANDS, 170
    theirs, touched = None, 0                               # somebody's game, and when they last did something in it
    start = Deck(["beach", "lounge"])

    def __init__(self, sample=False, when=None):
        self.live, self.last, self.ticked, self.helped = False, 0, 0, -99
        self._fresh()

    def _fresh(self):
        quiz = random.random() < .4                         # there isn't time for that and for somewhere else first
        self.game = Game("hotel" if quiz else Gta.start.deal(), quiz)
        self.pilot, self.last = autopilot(self.game), 0

    def begin(self):
        self.live = False
        self._fresh()

    def hands_on(self, by_hand):
        """Somebody opened it: it's their game, from where they left it, or a new one."""
        if by_hand and not self.live:
            self._mine(Gta.theirs or Game("hotel"))
        elif not by_hand and self.live and time.time() - Gta.touched > HANDS:
            self.begin()

    def _mine(self, game):
        self.game = Gta.theirs = game
        self.live, self.pilot, self.ticked = True, None, time.time()
        Gta.touched = self.helped = time.time()

    def _touch(self):
        if not self.live:                                   # what they see is what they get
            self._mine(self.game)
        elif self.pilot:
            self.helped = time.time()
        self.pilot, Gta.touched = None, time.time()
        self._catch_up()

    def turned(self, way):
        self._touch()
        self.game.turn(way)

    def pressed(self):
        self._touch()
        self.game.press()

    def _catch_up(self):
        """Their game goes by the clock."""
        now = time.time()
        for _ in range(min(int((now - self.ticked) * FPS), 6)):
            self._step()
        self.ticked = max(self.ticked + int((now - self.ticked) * FPS) / FPS, now - 1 / FPS)

    def _step(self):
        if self.pilot:
            next(self.pilot)
        self.game.step(1 / FPS)

    def frame(self, i):
        if self.live:
            if not self.pilot and time.time() - Gta.touched > AWAY:
                self.pilot = autopilot(self.game)
            self._catch_up()
        else:                                               # it goes by the show's frames, so it waits when that does
            for _ in range(min(i - self.last, 4) if i >= self.last else 1):
                self._step()
            self.last = i
        mode = self.game.mode
        if mode != getattr(self, "was", mode):              # it says how again when it's something else
            self.helped = time.time()
        self.was = mode
        return self.game.draw(self.live and not self.pilot and time.time() - self.helped < 7)

    def settings(self):
        return [prefs.Menu("who", "Play as", ("Jason", "Lucia"), "Jason")]

    def chosen(self):
        pass
