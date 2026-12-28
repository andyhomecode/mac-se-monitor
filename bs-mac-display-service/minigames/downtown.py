"""Below 14th Street: a circle in Washington Square, a man with a door, and somebody with a checkbook."""
import math

from PIL import Image

from minigames import galleries
from minigames.kit import Mini, Pen, ease, folk, front, toward
from screen import H, W, font

# -- Washington Square ---------------------------------------------------------------------------

MELLOW = "Nice.", "Whoa.", "Is it 1968?", "My hands!", "Hear that?", "Pigeons, man", "I\u2019m a tree", "Who\u2019s Dylan?", "I\u2019m so hungry", "Deep.", "NYU. You?", "Chess?"
SQUARE = "Hello, youths", "Scoot over", "Groovy, right?", "What\u2019s in that?", "I\u2019m Dave. Not a cop", "Far out, sir"


def _park():
    """The arch, with Fifth Avenue in it, and the fountain."""
    p = Pen(.97)
    for k, (x, w, y) in enumerate(((-10, 70, 60), (58, 50, 30), (100, 44, 76), (366, 46, 70), (410, 52, 24), (458, 70, 56))):                   # NYU, mostly
        p.box(x, y, x + w, 190, (.75, .6, .82, .8, .62, .74)[k], .3, 1)
        for a in range(int(x) + 8, int(x + w) - 8, 13):
            for b in range(y + 10, 176, 18):
                p.box(a, b, a + 6, b + 9, .25 if (a + b) % 5 else 1., None)
    p.poly([(212, 180), (300, 180), (264, 96), (248, 96)], .7, None); p.box(236, 92, 246, 180, .55, None); p.box(266, 84, 280, 180, .6, None); p.box(254, 58, 258, 120, .4, None)          # up the avenue
    for side in (-1, 1):                                    # Mr. White's arch
        x = 256 + side * 74
        p.box(x - 32, 60, x + 32, 188, .97, 0., 2); p.box(x - 37, 176, x + 37, 190, .9, 0., 2); p.box(x - 37, 74, x + 37, 82, .9, 0., 2)
        p.box(x - 15, 100, x + 15, 172, .82, 0., 1); p.disc(x, 114, 7, .97, 0., 1); p.poly([(x - 8, 122), (x + 8, 122), (x + 11, 168), (x - 11, 168)], .97, 0., 1)                       # George, twice
    p.box(146, 12, 366, 62, .97, None)
    for k in range(0, 181, 6):                              # its top is round
        a = math.radians(180 + k)
        p.line([(256 + 42 * math.cos(a), 90 + 42 * math.sin(a)), (256 + 42 * math.cos(a), 44)], .97, 8)
    p.arc(256, 90, 43, 180, 360, 0., 3); p.line([(213, 90), (213, 188)], 0., 2); p.line([(299, 90), (299, 188)], 0., 2)
    p.box(140, 4, 372, 14, .97, 0., 2); p.box(146, 14, 366, 46, None, 0., 2); p.box(142, 46, 370, 53, .97, 0., 2)
    for k in range(30):
        p.box(150 + k * 7.1, 16, 153 + k * 7.1, 20, .3, None)
    for k in range(3):
        p.line([(168, 26 + k * 6), (344, 26 + k * 6)], .55, 1)
    for x, y, r in ((22, 128, 40), (70, 150, 26), (490, 126, 42), (440, 152, 26)):
        p.box(x - 4, y, x + 4, 192, .2)
        for k in range(7):
            p.disc(x + r * .6 * math.cos(k * .9), y + r * .5 * math.sin(k * .9), r * .5, .35 + .1 * (k % 3), None)
    p.box(0, 186, W, H, .86, None); p.line([(0, 186), (W, 186)], 0., 2)
    for r in range(3):
        p.oval(256 - 250 - r * 70, 256 - 66 - r * 20, 256 + 250 + r * 70, 256 + 66 + r * 26, None, .68, 2)
    p.oval(140, 172, 372, 212, .7, 0., 2); p.oval(150, 174, 362, 206, .45, 0., 1)
    return p.im


BUSTS = (("You\u2019re all under arrest.", "Man."), ("Freeze! Far out!", "But freeze."), ("Hi. I\u2019m not Dave.", "I\u2019m OFFICER Dave."), ("Groovy.", "Hands up."), ("You have the right to remain mellow.", "Use it."), ("I practiced \u201cfar out\u201d for WEEKS!", "In a mirror!"),
         ("This is evidence.", "I\u2019ll need the snacks, too."), ("Surprise, hippies!", "The flowers are glued on!"), ("Peace.", "And quiet. In a cell."), ("Do I smell a felony?", "I do. It\u2019s lovely."), ("I\u2019m telling your mothers.", "I have their numbers."), ("Nobody move!", "Wait. What was I saying?"),
         ("Puff, puff\u2026", "PRECINCT!"), ("You passed it to a COP.", "It\u2019s on my HAT."), ("Anything you say can and will be\u2026", "Um\u2026 whoa."), ("Everybody in the van!", "Shotgun\u2019s mine."), ("My cover name was Moonbeam.", "I\u2019ll miss her."))


class WashRotation(Mini):
    letter, title, goal = "C", "Wash Rotation", "Pass it around, and be fair. Not to the cop."
    right, seconds, after = "Pass it on", 14., 3.8
    FAIR = .5                                               # less than this much of what the others got isn't a fair share
    SLOW, AGAIN = .17, 1.5                                  # seconds it takes to pass, and until somebody's ready for another
    still = None

    def setup(self):
        r = self.rng
        if WashRotation.still is None:
            WashRotation.still = _park()
        self.n = r.randint(5, 8)
        self.cop = r.randrange(self.n)
        self.who = [folk(r, bag=False) if k != self.cop else folk(r, hair="cap", dye=.1, shades=True, beard=False, top=.3, pants=.15, skirt=False, skin=r.choice((1., .9, .7, .5))) for k in range(self.n)]
        self.order = list(range(self.n))                    # who's in each place, clockwise
        self.has = (self.cop + self.n // 2) % self.n
        self.had, self.from_ = [-9.] * self.n, self.has
        self.many = [int(k == self.has) for k in range(self.n)]                                                                # puffs each
        self.coughs = [-9.] * self.n
        self.turned = r.uniform(0, 6.3)
        self.at = [self.turned + k * math.tau / self.n for k in range(self.n)]
        self.puffs, self.queue, self.moved, self.next, self.last = 0, 0, 0., r.uniform(2., 3.2), 0.
        self.smoke, self.words, self.said = [], ("", 0, -9.), r.sample(MELLOW, len(MELLOW))
        self.lines = r.sample(SQUARE, len(SQUARE))
        self.bust = r.choice(BUSTS)
        self.rate, self.way = r.uniform(.24, .4), r.choice((-1, 1))

    def guests(self):
        return [w for k, w in enumerate(self.who) if k != self.cop]

    def turn(self, which, way):
        self.queue = min(max(self.queue + way, -2), 2)

    def left_out(self):
        """(who got none, who got less than their share)"""
        them = [k for k in range(self.n) if k != self.cop]
        share = sum(self.many[k] for k in them) / len(them) * self.FAIR
        return [k for k in them if not self.many[k]], [k for k in them if 0 < self.many[k] < share]

    def _end(self, says):
        none, less = self.left_out()
        self.finish(self.puffs / 3 - 2 * len(none) - len(less), says + (f" {len(none)} got none" if none else f" {len(less)} got less" if less else " All fair!" if self.has != self.cop else ""))

    def next_to(self, way):
        return self.order[(self.order.index(self.has) + way) % self.n]

    def step(self, dt):
        for k, i in enumerate(self.order):
            goal = self.turned + k * math.tau / self.n
            self.at[i] += ((goal - self.at[i] + math.pi) % math.tau - math.pi) * min(dt * 7, 1)
        if self.over is not None:
            return
        if self.queue and self.t - self.moved > self.SLOW:
            way = 1 if self.queue > 0 else -1
            self.queue -= way
            self.from_, self.has, self.moved = self.has, self.next_to(way), self.t
            x, y, h = self.spot(self.has)
            if self.has == self.cop:
                return self._end(f"{self.puffs} puffs. Then him.")
            if self.t - self.had[self.has] > self.AGAIN:
                self.puffs, self.had[self.has] = self.puffs + 1, self.t
                self.many[self.has] += 1
                self.smoke.append((x, y - h * .84, self.t))
                if self.puffs % 4 == 0:
                    self.words = self.said[self.puffs // 4 % len(self.said)], self.has, self.t
            else:
                self.coughs[self.has] = self.t
        if self.t > self.next and self.t < self.seconds - 1:                                    # he'd like to sit by somebody else
            here = self.order.index(self.cop)
            ways = [w for w in (-1, 1) if self.order[(here + w) % self.n] != self.has]
            there = (here + self.rng.choice(ways)) % self.n
            self.order[here], self.order[there] = self.order[there], self.order[here]
            self.next = self.t + self.rng.uniform(2.2, 3.8)
            self.words = self.lines[int(self.t) % len(self.lines)], self.cop, self.t

    def time_up(self):
        self._end(f"{self.puffs} puffs!") if self.puffs > 1 else self.finish(0, "What a waste")

    def bot(self):
        if self.t < .7 or self.queue or not self.every(self.rate):
            return []
        if self.next_to(self.way) == self.cop and self.rng.random() > .035:
            self.way = -self.way
        who = self.next_to(self.way)
        if who == self.cop and self.rng.random() > .035 or self.t - self.had[who] < self.AGAIN and self.rng.random() < .8:
            return []
        return [("turn", "R", self.way)]

    def spot(self, i):
        """Where they are, and how tall."""
        y = 253 + 62 * math.sin(self.at[i])
        return 256 + 192 * math.cos(self.at[i]), y, 118 + (y - 191) * .42

    def _hand(self, i):
        x, y, h = self.spot(i)
        return x + h * .1, y - h * .8

    def draw(self, p):
        t = self.t
        p.im.paste(self.still)
        for k in range(-3, 4):                              # the fountain
            p.line([(256 + k * 13 * q, 196 - (74 - 9 * abs(k)) * 4 * q * (1 - q) * .8 - 4 * math.sin(t * 9 + k)) for q in [n / 8 for n in range(9)]], 1., 5)
            p.line([(256 + k * 13 * q, 196 - (74 - 9 * abs(k)) * 4 * q * (1 - q) * .8 - 4 * math.sin(t * 9 + k)) for q in [n / 8 for n in range(9)]], .5, 1)
        for n in range(4):
            q = (t * .6 + n / 4) % 1
            p.oval(256 - 100 * q, 190 - 14 * q, 256 + 100 * q, 190 + 14 * q, None, .85, 1)
        busted = self.over is not None and self.has == self.cop
        k = ease((t - self.moved) / self.SLOW)
        cross = set(sum(self.left_out(), [])) if t > 4.5 or self.over is not None else set()
        for i in sorted(range(self.n), key=lambda i: self.spot(i)[1]):
            x, y, h = self.spot(i)
            w, mine, cough = self.who[i], i == self.has and k > .6, t - self.coughs[i] < .5
            mood = "shout" if cough or i == self.cop and busted else "wow" if busted else "shut" if t - self.had[i] < .8 else "glad" if mine else "mad" if i in cross else "ok"
            hx, hy = self._hand(self.has)
            look = min(max((hx - x) / 120, -1), 1)
            arms = ((-15, 46), (9, 80)) if mine else ((-15, 46), (15, 46))
            if i in cross and not mine and not busted:      # over here!
                arms = (-15, 46), (22 + 5 * math.sin(t * 13 + i), 104)
            if busted and i == self.cop:
                arms = ((-15, 46), (28, 92))

            def badge(P, bob):
                a, b = P(0, 95 + bob)
                p.poly([(a - 5, b - 4), (a, b - 8), (a + 5, b - 4), (a + 3, b + 4), (a - 3, b + 4)], 1., 0., 1)
                p.line([P(-5, 81.5 + bob), P(5, 81.5 + bob)], 0., 4)                                                    # it's glued on
                for n in range(3):
                    p.disc(*P(-6 + n * 6, 66 - n % 2 * 9 + bob), 4, 1., 0., 1)                                             # and so are the flowers
            front(p, x + (3 * math.sin(t * 45) if cough else 0), y, h, w, None, arms, mood, look, .5 * math.sin(t * 1.4 + i * 2), badge if i == self.cop else None)
        (x0, y0), (x1, y1) = self._hand(self.from_), self._hand(self.has)
        x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - 30 * math.sin(math.pi * k)
        p.line([(x - 2, y), (x + 13, y - 4)], 0., 10); p.line([(x - 1, y), (x + 13, y - 4)], 1., 6); p.disc(x + 17, y - 5, 5, 1. if t % .4 < .2 else .6, 0., 1)
        for a, b, when in self.smoke[-9:] + [(x + 14, y - 4, t - q) for q in (t * 1.3 % .7, (t * 1.3 + .35) % .7 + .3)]:
            d = t - when
            if 0 < d < 2.2:
                for n in range(3):
                    p.disc(a + 12 * math.sin(d * 3 + n * 2) + (n - 1) * 9 * d, b - 34 * d - n * 6, max((7 + 8 * d) * (1 - d / 2.2), 1), 1., .45, 1)
        if self.over is not None:                           # how it was shared
            for i in range(self.n):
                if i != self.cop:
                    a, b, h = self.spot(i)
                    p.loud(self.many[i], a, b - h * 1.12 - 34, 36, 1. if i not in cross or t % .4 < .25 else .5, 0., 4)
        else:                                               # who's got it
            a, b, h = self.spot(self.has)
            b -= h * 1.3 + 4 + 5 * abs(math.sin(t * 6))
            p.poly([(a - 15, b - 18), (a + 15, b - 18), (a, b)], 0., 1., 3)
        said, i, when = self.words
        if busted:
            a, b, h = self.spot(self.cop)
            p.bubble(self.bust[t - self.over > 1.7], 256, 3, (a, b - h * 1.1), 24, 480)
        elif t - when < 1.3 and self.over is None:
            a, b, h = self.spot(i)
            p.bubble(said, min(max(a, 90), W - 90), max(b - h * 1.12 - 50, 4), (a, b - h * 1.02), 24, 260)
        p.box(436, 282, 504, 334, 0., 1., 2, r=6); p.say(self.puffs, 470, 286, 36, 1.)


# -- the door ------------------------------------------------------------------------------------

THANKS = "Thanks, pal", "Bless you", "You\u2019re a gentleman", "Keep it", "Oh! Thank you", "Here you go"
RUDE = "Outta my way!", "Get a job!", "The DOOR, pal!", "Hello?!", "Unbelievable!"


class Pardon(Mini):
    letter, title, goal = "6", "Beg Your Pardon", "Get the door for the ones who are coming in."
    push, seconds, after = "Get the door", 17., 2.2
    DOOR, HOLD, NEAR, FAR = 312, 1.9, 326, 276
    SWING = -60, 14                                         # who's hit by it
    still = None

    def setup(self):
        r = self.rng
        if Pardon.still is None:
            Pardon.still = self._shop()
        self.me = folk(r, hair="beanie", dye=.35, beard=True, glasses=False, shades=False, top=.45, pants=.3, skirt=False, bag=False)
        while True:
            self.them, t = [], .1
            while t < self.seconds - 4.2:
                way = r.choice((-1, 1))
                m = dict(who=folk(r), way=way, x=-70. if way > 0 else W + 70., at=t, v=r.uniform(105, 140), wants=not self.them or r.random() < .65, turn=r.uniform(1.5, 1.9), k=0., when=None, state="", since=-9.)
                if not any(m["wants"] != o["wants"] and self._clash(*((m, o) if m["wants"] else (o, m))) for o in self.them):
                    self.them.append(m)
                    t += r.uniform(1.3, 1.9)
                else:
                    t += .15
            if 4 <= sum(m["wants"] for m in self.them) < len(self.them) - 1:                                                      # enough of both
                break
        self.coins, self.opened, self.held = 2, -9., -9.
        self.fly, self.word = [], ("", -9., 0)
        self.quick, self.miss = r.uniform(.25, .5), r.uniform(.04, .16)
        self.will = {}

    def guests(self):
        return [m["who"] for m in self.them]

    def _clash(self, m, by):
        """Whether somebody walks by just when the door's to be opened for m. That isn't fair."""
        turns = m["at"] + abs(m["x"] - self.DOOR) / m["v"] - m["turn"]
        near = [by["at"] + (self.DOOR + d - by["x"]) * by["way"] / by["v"] for d in self.SWING]
        return min(near) < turns + 1.1 and max(near) > turns - .1

    @property
    def open(self):
        return self.t - self.opened < self.HOLD or self.t - self.held < .5

    def press(self, which):
        if self.t - self.opened < self.HOLD + .2:
            return
        self.opened = self.t
        for m in self.them:                                 # somebody was only walking by
            if self.t > m["at"] and not m["wants"] and not m["state"] and self.SWING[0] < m["x"] - self.DOOR < self.SWING[1]:
                m["state"], m["since"] = "ow", self.t
                self.coins = max(self.coins - 1, 0)
                self.word = "OW!", self.t, m["x"]

    def step(self, dt):
        for m in self.them:
            if self.t < m["at"] or m["state"] == "in" or m["state"] == "ow" and self.t - m["since"] < .7:
                continue
            far = abs(m["x"] - self.DOOR)
            if m["wants"] and m["when"] is None and far < m["v"] * m["turn"]:
                m["when"], m["far"] = self.t, far
            m["x"] += m["way"] * m["v"] * dt
            if m["when"] is not None:
                m["k"] = min((self.t - m["when"]) / m["turn"], 1)
                if m["k"] >= 1:
                    self._arrive(m)
                elif m["k"] > .3 and self.open:             # one doesn't shut it on somebody
                    self.held = self.t

    def _arrive(self, m):
        m["x"], m["state"], m["since"] = self.DOOR, "in", self.t
        if self.over is not None:
            return
        if self.open:
            n = 2 if self.opened - m["when"] < .9 else 1    # quick
            self.coins += n
            self.fly += [(self.t + k * .13, self.DOOR, 150, 0) for k in range(n)]
            self.word = self.rng.choice(THANKS), self.t, self.DOOR + 40
        else:
            lost = self.coins - self.coins // 2
            self.coins -= lost
            self.fly += [(self.t, 176, 214, (k - lost / 2 + .5) * 60 + 20) for k in range(min(lost, 8))]
            self.word = self.rng.choice(RUDE), self.t, self.DOOR + 40
        self.held = self.t

    def time_up(self):
        n = self.coins
        self.finish(n * .9, f"{n} quarters. Dinner!" if n > 9 else f"{n} quarters. Coffee" if n > 3 else "Tomorrow\u2019s another day")

    def bot(self):
        for k, m in enumerate(self.them):
            if m["when"] is not None and not m["state"] and k not in self.will:
                self.will[k] = self.t + self.quick + self.rng.random() * .35 if self.rng.random() > self.miss else 99
        if any(at < self.t and not self.them[k]["state"] for k, at in self.will.items()) and not self.open and self.every(.2):
            return [("press", "R")]
        return []

    def _shop(self):
        p = Pen(.8)
        for y in range(0, 280, 12):                         # brick
            p.line([(0, y), (W, y)], .6, 1)
            for x in range(-(y // 12 % 2) * 14, W, 28):
                p.line([(x, y), (x, y + 12)], .6, 1)
        p.box(8, 24, W - 8, 66, .1, 0., 3); p.say("DELI & GROCERY", 256, 24, 36, 1.)
        for k in range(17):                                 # the awning
            p.poly([(8 + k * 29.2, 66), (37 + k * 29.2, 66), (37 + k * 29.2, 84), (8 + k * 29.2, 84)], 1. if k % 2 else .3, 0., 1)
        for x0, x1 in ((14, 140), (376, 500)):
            p.box(x0, 96, x1, 236, .2, 0., 4)
            for row in range(3):
                p.box(x0 + 4, 136 + row * 42, x1 - 4, 141 + row * 42, .8)
                for k in range((x1 - x0 - 16) // 18):
                    h, g = 17 + (k * 7 + row * 5) % 13, (1., .5, .8, .35, .9)[(k * 3 + row) % 5]
                    p.box(x0 + 10 + k * 18, 135 + row * 42 - h, x0 + 23 + k * 18, 135 + row * 42, g, 0., 1)
        p.box(20, 196, 84, 232, 1., 0., 2); p.say("LOTTO", 52, 202, 18, 0.); p.box(410, 100, 494, 126, 0., 1., 2); p.say("COFFEE", 452, 102, 18, 1.)
        x = self.DOOR
        p.box(x - 56, 90, x + 56, 278, .5, 0., 3)
        p.box(0, 276, W, H, .9, None); p.line([(0, 276), (W, 276)], 0., 3)
        for k in range(-3, 9):
            p.line([(k * 90 + 30, 276), (k * 104 - 20, H)], .6, 2)
        return p.im

    def _cup(self, p, x, y):
        """The blue one, with the Greek key."""
        p.poly([(x - 14, y - 18), (x + 14, y - 18), (x + 10, y + 18), (x - 10, y + 18)], .3, 0., 2); p.box(x - 16, y - 21, x + 16, y - 16, 1., 0., 2)
        p.line([(x - 11, y - 9), (x + 11, y - 9)], 1., 2); p.line([(x - 9, y + 12), (x + 9, y + 12)], 1., 2); p.disc(x, y + 2, 5, 1., None)

    def _one(self, p, m):
        t, k = self.t, m["k"]
        if m["state"] == "in":
            front(p, self.DOOR, self.FAR - 2, 158, m["who"] | dict(shades=False), t, None, "ok", 0)
            return
        ow = m["state"] == "ow" and t - m["since"] < .7
        foot, h = self.NEAR + (self.FAR - self.NEAR) * k, 196 - 36 * k
        x = m["x"] if m["when"] is None else self.DOOR - m["way"] * m["far"] * (1 - k)
        if k > .55:
            front(p, x, foot, h, m["who"], t, None, "ok", 0)
        else:
            from minigames.kit import side
            side(p, x + (4 * math.sin(t * 50) if ow else 0), foot, h, m["who"], m["way"], t * m["v"] / 130, 7, [(20, 90), (22, 84)] if ow else None, "wow" if ow else "ok", -.6 if ow else 0)
        if m["when"] is not None and m["k"] < .8:           # what they have in mind
            y = foot - h - 44
            p.disc(x + 30, y + 40, 5, 1.); p.disc(x + 38, y, 31, 1., 0., 3); self._cup(p, x + 38, y + 1)

    def draw(self, p):
        t, x = self.t, self.DOOR
        p.im.paste(self.still)
        wide = ease((t - self.opened) / .13) if self.open else 1 - ease((t - max(self.opened + self.HOLD, self.held + .5)) / .18)
        p.box(x - 46, 100, x + 46, 276, .15 if wide > .05 else .4, 0., 2)
        if wide > .05:
            p.poly([(x - 46, 276), (x + 46, 276), (x + 30, 250), (x - 30, 250)], .7, 0., 1); p.box(x - 30, 130, x + 30, 250, .5, 0., 1)                    # the back, with the cat
            p.box(x - 30, 176, x + 30, 182, .9, 0., 1); p.box(x - 30, 214, x + 30, 220, .9, 0., 1)
        for m in self.them:                                 # going in
            if m["state"] == "in" and t - m["since"] < .45:
                self._one(p, m)
        a = x + 46 - 92 * wide - 40 * math.sin(math.pi * wide) * .3
        edge = 14 * wide
        if wide < .98:                                      # the door, on its hinge at the left
            q = x - 46 + 92 * (1 - wide)
            p.poly([(x - 46, 100), (q, 100 - edge), (q, 276 + edge), (x - 46, 276)], .8, 0., 3)
            if wide < .4:
                p.poly([(x - 34, 114), (q - 12, 114 - edge), (q - 12, 210), (x - 34, 206)], .3, 0., 2); p.say("PULL", (x - 46 + q) / 2, 222, 18, 0.); p.disc(q - 9, 226, 4, 0.)
        else:
            p.poly([(x - 46, 100), (x - 88, 86), (x - 88, 292), (x - 46, 276)], .8, 0., 3); p.poly([(x - 54, 114), (x - 80, 105), (x - 80, 222), (x - 54, 214)], .3, 0., 2)
        reach = (30, 70) if wide > .05 else (17, 46)
        shake = 4 * math.sin(t * 50) if self.word[0] in RUDE and t - self.word[1] < .5 else 0
        front(p, 192 + shake, 292, 172, self.me, None, ((-19, 58), reach), "wow" if shake else "glad" if self.word[0] in THANKS and t - self.word[1] < 1 else "ok", .6 if wide > .05 else math.sin(t))
        self._cup(p, 158 + shake, 186 + (abs(shake) * 2))
        for when, x0, y0, out in self.fly:
            q = (t - when) / .5
            if 0 < q < (1 if not out else 2.4):
                if out:
                    a, b = x0 + out * q * 1.6, y0 - 110 * q + 130 * q * q
                else:
                    a, b = x0 + (160 - x0) * q, y0 + 26 * q - 70 * math.sin(math.pi * q)
                p.disc(a, b, 9, 1., 0., 3); p.line([(a, b - 3), (a, b + 3)], 0., 1)
        for m in sorted((m for m in self.them if m["at"] < t and m["state"] != "in"), key=lambda m: -m["k"]):
            self._one(p, m)
        word, when, where = self.word
        if t - when < 1.1:
            if word == "OW!":
                p.loud("OW!", where, 92, 48, 1., 0., 5)
            else:
                p.bubble(word, 330, 12, (self.DOOR + 6, 128), 24, 330, 1. if word in THANKS else 0.)
        p.box(8, 290, 104, 336, 0., 1., 2, r=6); p.disc(32, 313, 14, 1., None); p.say("25", 33, 304, 14, 0.); p.say(self.coins, 74, 291, 36, 1.)


# -- the Lower East Side ----------------------------------------------------------------------------

SHOPS = ("SAL\u2019S BARBER", "pole"), ("KNISHES", "tray"), ("PICKLES", "barrel"), ("SHOE REPAIR", "boot"), ("DUMPLINGS", "steam"), ("RECORDS", "record"), ("TAILOR", "dummy"), ("HARDWARE", "tools"), ("BIALYS", "tray"), ("CUCHIFRITOS", "steam")
PROUD = "42 years here", "My father\u2019s shop", "Try one!", "You want in? Wait", "Nice coat", "We\u2019re not moving"
VOID = "void", "UNTITLED", "gallery 9", "(space)", "NOTHING", "beige", "no.", "Klaus"


def _old(name, kind, k):
    """One of the buildings: a shop, and two floors of somebody's grandmother over it."""
    g = (.55, .75, .45, .65, .8)[k % 5]
    p = Pen(g, 300, 300)
    for y in range(0, 300, 10):
        p.line([(0, y), (300, y)], g - .12, 1)
    for f in range(2):
        y = 6 + f * 66
        for n in range(4):
            x = 22 + n * 68
            p.box(x - 4, y - 4, x + 44, y + 1, .95, 0., 1); p.box(x, y, x + 40, y + 46, .15 if (n + f + k) % 3 else 1., 0., 2); p.line([(x, y + 22), (x + 40, y + 22)], .9, 3); p.box(x - 5, y + 46, x + 45, y + 51, .95, 0., 1)
            if (n * 3 + f + k) % 4 == 1:
                p.box(x + 6, y + 34, x + 34, y + 46, .5, 0., 1)                                                             # somebody's geraniums
                for q in range(4):
                    p.disc(x + 9 + q * 7, y + 32 - q % 2 * 3, 4, 1., 0., 1)
        p.box(76, y + 50, 224, y + 56, 0., None); p.box(76, y + 28, 224, y + 31, 0., None)                                    # the fire escape
        for q in range(13):
            p.line([(77 + q * 12.2, y + 28), (77 + q * 12.2, y + 52)], 0., 2)
        p.line([(90, y + 50), (142, y - 14)], 0., 5); p.line([(98, y + 50), (150, y - 14)], 0., 2)
    p.box(6, 138, 294, 172, (.1, 1., .2, .95, .1)[k % 5], 0., 3); p.say(name, 150, 138, 24, float((.1, 1., .2, .95, .1)[k % 5] < .5))
    p.box(14, 178, 104, 262, .95, 0., 3); p.box(196, 178, 286, 262, .95, 0., 3); p.box(116, 178, 184, 290, .25, 0., 3)
    for x in (59, 241):
        if kind == "pole":
            p.box(x - 9, 186, x + 9, 254, 1., 0., 2, r=5)
            for q in range(4):
                p.poly([(x - 8, 206 + q * 14), (x + 8, 194 + q * 14), (x + 8, 200 + q * 14), (x - 8, 212 + q * 14)], .1, None)
        elif kind == "barrel":
            for q in (-22, 22):
                p.oval(x + q - 19, 210, x + q + 19, 260, .5, 0., 2); p.oval(x + q - 16, 204, x + q + 16, 220, .3, 0., 2); p.oval(x + q - 10, 200, x + q - 2, 214, .7, 0., 1); p.oval(x + q + 1, 198, x + q + 9, 214, .7, 0., 1)
        elif kind == "boot":
            p.poly([(x - 16, 192), (x + 6, 192), (x + 8, 226), (x + 30, 238), (x + 30, 250), (x - 18, 250)], .2, 0., 2); p.box(x - 18, 248, x + 30, 254, .7)
        elif kind == "steam":
            for q in range(3):
                p.box(x - 28, 214 + q * 14, x + 28, 227 + q * 14, .8, 0., 2, r=3)
            for q in (-14, 0, 14):
                p.arc(x + q, 200, 7, 60, 260, .5, 2)
        elif kind == "record":
            for a, b in ((-18, 208), (20, 230)):
                p.disc(x + a, b, 20, .1, 0., 2); p.disc(x + a, b, 7, 1.); p.disc(x + a, b, 2, 0.)
        elif kind == "dummy":
            p.poly([(x - 18, 196), (x + 18, 196), (x + 10, 222), (x + 18, 244), (x - 18, 244), (x - 10, 222)], .7, 0., 2); p.box(x - 4, 186, x + 4, 196, .7, 0., 1); p.line([(x, 244), (x, 260)], 0., 4); p.line([(x, 198), (x, 242)], 0., 1)
        elif kind == "tools":
            p.line([(x - 18, 196), (x - 18, 250)], .5, 6); p.box(x - 30, 190, x - 6, 202, .1); p.line([(x + 16, 200), (x + 16, 250)], .1, 7); p.arc(x + 16, 196, 10, 130, 410, 0., 5)
        else:
            for q in range(3):
                p.line([(x - 34, 212 + q * 20), (x + 34, 212 + q * 20)], 0., 3)
                for n in range(4):
                    p.oval(x - 32 + n * 17, 201 + q * 20, x - 18 + n * 17, 212 + q * 20, .7, 0., 1)
    p.box(0, 290, 300, 300, .9, None)
    p.line([(0, 0), (0, 300)], 0., 3); p.line([(299, 0), (299, 300)], 0., 3)
    return p.im


def _new(name, art):
    """And after."""
    p = Pen(1., 300, 300)
    for f in range(2):
        p.box(18, 4 + f * 66, 282, 54 + f * 66, .3, 0., 1)
        for n in range(1, 4):
            p.line([(18 + n * 66, 4 + f * 66), (18 + n * 66, 54 + f * 66)], 1., 2)
    p.say(name, 284, 136, 24, 0., 1, "Geneva", "")
    p.box(14, 172, 286, 288, .97, 0., 2)
    for x in (62, 238):
        p.poly([(x - 9, 172), (x + 9, 172), (x + 30, 262), (x - 30, 262)], 1., .85, 1)
    x, y = 62, 226
    galleries.piece(p, art, x, y - 6, .8)
    p.box(x - 20, y + 42, x + 20, y + 54, 1., 0., 1); p.line([(x - 14, y + 48), (x + 14, y + 48)], 0., 2)
    p.disc(x + 30, y + 48, 4, 0.)
    p.box(200, 200, 276, 264, .97, 0., 2); p.say("$90K", 238, 218, 24, 0., .5, "Geneva", "bold")
    p.box(0, 290, 300, 300, .9, None); p.line([(0, 0), (0, 300)], 0., 2); p.line([(299, 0), (299, 300)], 0., 2)
    return p.im


class Gallerist(Mini):
    letter, title, goal = "F", "The Gallerist", "Ten $100,000 checks. Everyone has a price, but don\u2019t spend too much."
    right, push, seconds, after = "Walk the block", "Write a check", 15., 7.
    closing = 0                                             # it has its own
    EACH, STEP = 300, 100
    LAST = 1.3                                              # and then how it ended

    def setup(self):
        r = self.rng
        some = r.sample(SHOPS, 5)
        names, arts = r.sample(VOID, 5), r.sample(galleries.ART, 5)
        self.kinds, self.arts = [kind for _, kind in some], arts
        self.old = [_old(name, kind, k + r.randrange(5)) for k, (name, kind) in enumerate(some)]
        self.new = [_new(a, b) for a, b in zip(names, arts)]
        while True:                                         # half a million, more or less
            self.price = [min(max(round(r.gauss(500, 250) / 10) * 10, 80), 980) for _ in range(5)]
            if 440 <= sum(self.price) / 5 <= 560 and sum(sorted(self.price)[:2]) <= 700:
                break
        self.owner = [folk(r, shades=False, top=r.choice((1., .9, "stripes", .7)), pants=.2) for _ in range(5)]
        self.paid, self.sold, self.checks = [0] * 5, [None] * 5, 10
        self.at = self.to = float(self.EACH * 2)
        self.crowd = [folk(r, hair=h, beard=k < 2 or r.random() < .4, glasses=r.random() < .7, shades=False, dye=r.choice((0., .15, .4)), top=r.choice((0., .2, "stripes", .45))) for k, h in enumerate(r.sample(("beanie", "bun", "bald", "side", "fedora", "beanie", "bob"), 4))]
        self.hm = None
        self.far, self.nearer, self.close = ([*r.sample(w, len(w))] for w in (galleries.FAR_OFF, galleries.NEARER, galleries.CLOSE))
        for n, c in enumerate(r.sample(galleries.CURSES, 3)):                                                                   # one of them's early on
            self.far.insert((r.randint(0, 2), 6, 11)[n], c)
        self.how, self.cold = [r.choice(galleries.AIRS) for _ in range(5)], [False] * 5
        self.small = None
        self.words = [(w, -9.) for w in r.sample(PROUD, 5)]
        self.wrote = -9.
        self.rate, self.nerve, self.tired = r.uniform(.24, .34), r.randint(2, 3), set()

    def guests(self):
        return self.owner

    @property
    def near(self):
        """Whose shop we're at, or None if we're between two."""
        k = round(self.to / self.EACH)
        return k if abs(self.to - k * self.EACH) < 70 else None

    def turn(self, which, way):
        self.to = min(max(self.to + way * self.STEP, 0), self.EACH * 4)

    def press(self, which):
        k = self.near
        if k is None or self.sold[k] is not None or not self.checks or self.t - self.wrote < .12:
            return
        self.checks, self.wrote = self.checks - 1, self.t
        self.paid[k] += 1
        more = self.price[k] - self.paid[k] * 100
        if more <= 0:
            self.sold[k] = self.t
            self.words[k] = "SOLD! Florida!", self.t
        else:
            self.words[k] = self._no(k, more), self.t
        if not self.checks or all(s is not None for s in self.sold):
            self.time_up()

    def _no(self, k, more):
        """What the owner says when it isn't enough. Never the same thing twice."""
        self.cold[k] = more > 400
        self.how[k] = self.rng.choice([a for a in galleries.AIRS if a != self.how[k]])
        if self.cold[k] and self.paid[k] == 1 and self.rng.random() < .3:
            return galleries.TRADE[self.kinds[k]]
        deck = self.far if more > 400 else self.nearer if more > 150 else self.close
        deck.append(deck.pop(0))
        if "|" in deck[-1]:
            self.how[k] = "curse"
        return deck[-1]

    def step(self, dt):
        self.at += (self.to - self.at) * min(dt * 11, 1)

    def time_up(self):
        n = sum(s is not None for s in self.sold)
        self.finish(n * 3 + self.checks * .4 if n else 0, ("Still a neighborhood", "1 gallery. It\u2019s a start", "2 galleries!", "3 galleries! No barber", "4 galleries! No lunch", "The whole block!")[n])

    def bot(self):
        if self.t < .5 or not self.every(self.rate):
            return []
        todo = [k for k in range(5) if self.sold[k] is None and k not in self.tired] or [k for k in range(5) if self.sold[k] is None]
        if not todo:
            return []
        k = min(todo, key=lambda k: abs(k * self.EACH - self.to))
        if self.near == k and abs(self.to - k * self.EACH) < 5:
            if self.paid[k] >= self.nerve and self.cold[k]:
                self.tired.add(k)
                return []
            return [("press", "R")]
        way = toward(self.to, k * self.EACH, self.STEP)
        return [("turn", "R", way)] if way else []

    def _end(self, p, t):
        got = [k for k in range(5) if self.sold[k] is not None]
        if got:
            if self.hm is None:                             # what's said about it
                about = [galleries.SEEN[self.arts[k]] for k in got]
                self.hm = [self.rng.choice(about), self.rng.choice(galleries.HM)]
            return galleries.opening(p, [self.arts[k] for k in got], self.crowd, self.hm, t)
        self.small = self.small or [im.resize((103, 103), Image.BOX) for im in self.old]
        galleries.party(p, self.small, self.kinds, self.owner, t)

    def draw(self, p):
        t = self.t
        if self.over is not None and t - self.over > self.LAST:
            return self._end(p, t - self.over - self.LAST)
        p.box(0, 0, W, H, .9, None)
        for k in range(5):
            x = round(256 + k * self.EACH - self.at - 150)
            if not -300 < x < W:
                continue
            done = ease((t - self.sold[k]) / .6) if self.sold[k] is not None else 0
            if done < 1:
                p.im.paste(self.old[k], (x, 0))
            if done:                                        # there goes the neighborhood
                cut = round(300 * done)
                p.im.paste(self.new[k].crop((0, 0, 300, cut)), (x, 0))
                if done < 1:
                    p.box(x, cut - 4, x + 300, cut + 4, 1., 0., 2)
        for x in range(-round(self.at) % 100 - 100, W, 100):
            p.line([(x, 291), (x - 14, 304)], .5, 2)
        p.box(-3, 304, W + 3, H + 3, 0., None)
        for k in range(5):
            x, sold = 256 + k * self.EACH - self.at, self.sold[k]
            if not -90 < x < W + 90:
                continue
            said, when = self.words[k]
            gone = t - sold if sold is not None else 0
            if sold is None or gone < 1.7:
                go = max(gone - .7, 0) * 260
                happy = sold is not None
                arms, look, mood = None, math.sin(t + k * 2), "ok"
                if happy:
                    arms, mood = ((-26, 88 + 6 * math.sin(t * 14)), (26, 88 - 6 * math.sin(t * 14))), "glad"
                elif t - when < 1.3:
                    arms, look, mood = galleries.airs(self.how[k], t - when)
                front(p, x + go, 298, 130, self.owner[k], t if go else None, arms, mood, look)
                if t - when < 1.5 and abs(x - 256) < 200 or abs(x - 256) < 60 and self.over is None:
                    galleries.reply(p, said, x + min(go, 60), 92, (x + go, 160))
            if self.paid[k] and sold is None:               # what they've got so far
                p.box(x + 66, 264, x + 148, 292, 1., 0., 2); p.say(f"${self.paid[k]}00K", x + 107, 267, 18, 0.)
        q = (t - self.wrote) / .25
        if 0 < q < 1:
            y = 320 - 110 * q
            p.box(226, y - 14, 286, y + 14, 1., 0., 2); p.say("100K", 256, y - 11, 18, 0.)
        k = self.near
        g = 1. if k is not None and self.sold[k] is None else .6
        for r, w, c in ((76, 9, 0.), (76, 5, g)):           # the target
            p.arc(256, 226, r, 20, 70, c, w); p.arc(256, 226, r, 110, 160, c, w); p.arc(256, 226, r, 200, 250, c, w); p.arc(256, 226, r, 290, 340, c, w)
            for a, b in ((-1, 0), (1, 0)) if g == 1 else ():
                p.line([(256 + a * (r - 14), 226 + b * (r - 14)), (256 + a * (r + 16), 226 + b * (r + 16))], c, w - 1)
        for n in range(10):                                 # the checkbook
            p.box(12 + n * 33, 312, 40 + n * 33, 332, 1. if n < self.checks else 0., 1., 2)
            if n < self.checks:
                p.say("$", 26 + n * 33, 311, 18, 0.)
        n = sum(s is not None for s in self.sold)
        p.say(f"Galleries: {n}", 502, 308, 24, 1., 1)
