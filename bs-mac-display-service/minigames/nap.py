"""A nap on the subway. The trick is waking up."""
import math

from minigames import galleries
from minigames.kit import Mini, Pen, ease, folk, front
from minigames.underground import seated, tiles
from screen import H, W, font

LINES = {
    "L": ("6 Av", "Union Sq", "3 Av", "1 Av", "Bedford", "Lorimer", "Graham", "Grand", "Montrose", "Morgan", "Jefferson", "DeKalb", "Myrtle", "Halsey", "Wilson", "Bushwick", "Atlantic", "Sutter", "Livonia", "New Lots", "Canarsie"),
    "F": ("Bergen", "Carroll", "Smith", "4 Av", "7 Av", "15 St", "Church", "Ditmas", "18 Av", "Avenue I", "Avenue N", "Avenue P", "Avenue U", "Avenue X", "Neptune", "Coney Island"),
    "7": ("Vernon", "Hunters Pt", "Queensboro", "33 St", "40 St", "46 St", "52 St", "Woodside", "69 St", "74 St", "82 St", "Elmhurst", "Junction", "103 St", "111 St", "Shea", "Flushing"),
    "6": ("Canal", "Spring", "Bleecker", "Astor Pl", "Union Sq", "23 St", "28 St", "33 St", "42 St", "51 St", "59 St", "68 St", "77 St", "86 St", "96 St", "103 St", "110 St", "116 St", "125 St"),
    "M": ("Delancey", "Marcy", "Hewes", "Lorimer", "Flushing", "Myrtle", "Central", "Wyckoff", "Seneca", "Forest", "Fresh Pond", "Metropolitan"),
}
DREAMS = "sheep", "art", "rat"


def sheep(p, x, y, t):
    """One of the ones you count. Here they have to pay."""
    for k in (-14, -6, 8, 16):
        p.line([(x + k, y + 10), (x + k + 7 * math.sin(t * 12 + k), y + 28)], 0., 5)
    for a in range(9):
        p.disc(x + 24 * math.cos(a * .7), y + 13 * math.sin(a * .7), 11, 1., 0., 2)
    p.oval(x - 26, y - 14, x + 26, y + 14, 1., None)
    p.oval(x + 22, y - 20, x + 44, y + 4, .2, 0., 2); p.disc(x + 35, y - 10, 2.5, 1., None); p.oval(x + 18, y - 18, x + 27, y - 10, .2, 0., 1)


class Nap(Mini):
    letter, title, goal = "L", "Subway Sleep", "Shut your eyes. Open them at your stop, and get off."
    push, seconds, after = "Eyes shut, eyes open", 24., 4.2
    usual = 14.
    clock = False                                           # no looking at the time
    STAND, NEAR = 1.2, .7                                   # before it leaves, and how near is near enough, in stops
    DOZE = 4.4, 5.8                                         # how long one's asleep, if one does it right: about 5 seconds (Andy, December 27, 2026)

    def setup(self):
        r = self.rng
        self.letter = r.choice(sorted(LINES))
        line = LINES[self.letter] if r.random() < .5 else LINES[self.letter][::-1]
        self.n = r.randint(6, 9)                            # stops to go
        first = r.randint(0, len(line) - 1 - self.n - 1)
        self.stops = line[first:]
        self.pace = r.uniform(1.45, 1.8)                    # seconds from one to the next
        self.nod = self.n - r.uniform(*self.DOZE) / self.pace                                                                  # how many stops one lasts
        self.them = [folk(r, shades=False) for _ in range(3)]
        self.me = folk(r, bag=False)
        self.dream, self.odd = r.choice(DREAMS), r.uniform(0, 6)
        self.bits = r.sample(galleries.ART, 3)
        self.shut = self.woke = None
        self.off = 0                                        # where one gets off
        self.when, self.err = self.STAND + max(self.nod - r.uniform(0, .8), .2) * self.pace, min(max(r.gauss(0, .3), -1.1), 1.1)

    def guests(self):
        return self.them

    @property
    def home(self):
        return self.stops[self.n]

    @property
    def at(self):
        """How many stops we've come."""
        return max((self.woke or self.t) - self.STAND, 0) / self.pace

    def press(self, which):
        if self.shut is None:
            self.shut = self.t
        elif self.t - self.shut > .4:
            self._up()

    def _up(self):
        self.woke = self.t
        miss = self.at - self.n
        self.off = self.n if abs(miss) <= self.NEAR else min(max(round(self.at), 0), len(self.stops) - 1)
        if self.off == self.n and abs(miss) > self.NEAR:    # half a stop more than near
            self.off += 1 if miss > 0 else -1
        far = abs(self.off - self.n)
        if not far:
            self.finish(10 - 6 * max(abs(miss) - .08, 0) / (self.NEAR - .08), f"{self.home}! Like a baby" if abs(miss) < .25 else f"{self.home}! That\u2019s you")
        elif miss < 0:
            self.finish(-1 if far == 1 else -2, f"{self.stops[self.off]}. {far} stop{'s' * (far > 1)} too early")
        else:
            self.finish(0, f"{self.stops[self.off]}. You slept through")

    def step(self, dt):
        if self.over is None:
            if self.shut is None and self.at > self.nod:    # it's warm in here
                self.shut = self.t
            if self.at >= self.n + 2.2:
                self._up()

    def time_up(self):
        self._up()

    def bot(self):
        if self.shut is None:
            return [("press", "R")] if self.t > self.when else []
        return [("press", "R")] if self.at >= self.n + self.err and self.t - self.shut > .5 else []

    # -- what's seen

    def _eyes(self):
        """How far open they are."""
        if self.woke is not None:
            t = self.t - self.woke
            return ease(t / .35) if t < .45 else 1 - .9 * max(1 - abs(t - .6) / .1, 0)
        if self.shut is not None:
            return 1 - ease((self.t - self.shut) / .35)
        heavy = min(self.at / self.nod, 1)
        return ease(self.t / .3) * (1 - .3 * heavy * (.5 + .5 * math.sin(self.t * 5)))

    def _car(self, p):
        """Across the aisle: the sign, the window, and who's under it."""
        t, at = self.t, self.at
        if self.woke is not None:                           # into the station
            at = self.off + (at - self.off) * max(1 - (t - self.woke) / .7, 0) ** 2 if abs(at - self.off) < 1.5 else self.off
        p.box(0, 0, W, H, .85, None)
        p.box(20, 134, W - 20, 236, .05, None)
        k = round(at)
        u = 2 * (at - k)                                    # it slows down, and then it doesn't
        for x in range(3):                                  # lights in the tunnel
            q = (x * 330 - at * 900) % 990 - 60
            p.box(q, 156, q + 46, 164, .9, None)
        for near in (k - 1, k, k + 1):
            if not 0 <= near < len(self.stops):
                continue
            d = 2 * (at - near)
            x = 256 - math.copysign(abs(d) ** 1.7, d) * 560
            if -400 < x < W + 400:
                p.im.paste(self._wall(self.stops[near]), (round(x) - 230, 134))
        p.box(-4, 124, 20, 246, .85, None); p.box(W - 20, 124, W + 4, 246, .85, None); p.box(20, 134, W - 20, 236, None, 0., 5)
        p.box(253, 134, 259, 236, .7, 0., 1)
        p.box(0, 236, W, H, .55, 0., 3)
        for k, who in enumerate(self.them):
            if who.get("cryptid"):
                p.cryptid(who["cryptid"], 118 + k * 138, 352, 160, "stand", t)
                continue
            seated(p, 118 + k * 138, 296, who, "ok", .8 * math.sin(t * (.7 + k * .2) + k * 2), h=150)
        to = max(self.n - int(at + .4), 0)                  # it's right about this one thing
        p.box(92, 30, 420, 124, 0., .5, 4, r=6)
        p.say(f"{to} stop{'s' * (to != 1)} to" if to else "This is" if at < self.n + self.NEAR else "You missed", 256, 32, 36, 1.); p.say(self.home, 256, 74, 36, 1.)

    def _wall(self, name):
        self.walls = getattr(self, "walls", {})
        if name not in self.walls:
            p = Pen(1., 460, 102)
            tiles(p, 0, 102)
            p.box(-3, -3, 463, 6, .4)
            wide = font(24, "Geneva", "bold").getlength(name) + 28
            for x in (128, 332):
                p.box(x - wide / 2, 10, x + wide / 2, 46, 0., 1., 2); p.say(name, x, 11, 24, 1.)
            for x in (6, 230, 454):
                p.box(x - 7, 0, x + 7, 102, .3, 0., 2)
            self.walls[name] = p.im
        return self.walls[name]

    def _asleep(self, p):
        """What one dreams isn't any help with the time."""
        t = self.t - self.shut
        s = t * 1.1 + .7 * math.sin(t * 1.9 + self.odd) + self.odd
        p.box(0, 0, W, H, 0., None)
        for k in range(8):                                  # lashes
            for m in (150, 362):
                a = math.radians(35 + k * 15.7)
                p.line([(m + 118 * math.cos(a), 238 + 44 * math.sin(a)), (m + 142 * math.cos(a), 238 + 72 * math.sin(a))], .6, 3)
        for m in (150, 362):
            p.arc(m, 164, 120, 28, 152, .8, 4)
        grow = ease((t - .5) / .5)
        if grow <= 0:
            return
        for k in range(9):                                  # the cloud
            a = k * math.tau / 9
            p.disc(256 + 158 * grow * math.cos(a), 118 + 62 * grow * math.sin(a), 46 * grow + 3 * math.sin(s * 2 + k), 1., None)
        p.oval(256 - 175 * grow, 118 - 78 * grow, 256 + 175 * grow, 118 + 78 * grow, 1., None)
        if grow < 1:
            return
        if self.dream == "sheep":
            p.line([(96, 186), (416, 186)], 0., 3)
            for k in range(2):
                q = (s * .42 + k * .5) % 1
                x, up = 110 + 270 * q, max(1 - abs(q - .52) / .2, 0)
                sheep(p, x, 157 - 66 * math.sin(up * math.pi / 2), s if not up else 0)
            p.box(244, 142, 276, 186, .5, 0., 3); p.box(238, 132, 282, 144, .8, 0., 3); p.limb([(260, 150), (236, 160)], .8, 4)
        elif self.dream == "art":
            for k, a in enumerate(self.bits):
                galleries.piece(p, a, 156 + k * 100, 124 + 16 * math.sin(s * 1.6 + k * 2), .85, s)
        else:                                               # he's made it
            x, y = 256 + 60 * math.sin(s * .8), 116 + 14 * math.sin(s * 2)
            for k in (-1, 1):
                flap = 26 * math.sin(s * 7)
                p.poly([(x + k * 10, y - 6), (x + k * 58, y - 32 - flap), (x + k * 66, y - 6 - flap * .6), (x + k * 40, y + 8)], .85)
            p.poly([(x - 34, y - 16), (x + 34, y - 16), (x, y + 52)], .8); p.limb([(x - 36, y - 18), (x + 36, y - 18)], .5, 10)
            for a, b in ((-12, 0), (12, -2), (0, 18)):
                p.disc(x + a, y + b, 6, .3)
            p.oval(x - 26, y - 46, x + 22, y - 18, .4); p.disc(x + 26, y - 40, 12, .4); p.disc(x + 20, y - 52, 7, .6); p.disc(x + 30, y - 42, 2.5, 0., None); p.disc(x + 38, y - 38, 3, 0., None)
            p.line([(x - 24, y - 30), (x - 48, y - 40), (x - 62, y - 26 + 5 * math.sin(s * 5))], 0., 4)
        for k in range(3):
            q = (s * .35 + k / 3) % 1
            p.say("Z", 414 + 34 * q + 5 * math.sin(s * 3 + k), 74 - 62 * q, (18, 24, 36)[int(q * 3)], 1.)

    def _platform(self, p, t):
        """And there one is."""
        good = self.off == self.n
        tiles(p, 0, 262, .94 if good else .6)
        name = self.stops[self.off]
        size = 48 if font(48, "Geneva", "bold").getlength(name) < 380 else 36
        wide = font(size, "Geneva", "bold").getlength(name) / 2 + 26
        p.box(256 - wide - 8, 16, 256 + wide + 8, 88, .5, 0., 3); p.box(256 - wide, 24, 256 + wide, 80, 0., 1., 2); p.say(name, 256, 52 - (30 if size == 48 else 22), size, 1.)
        for x in (40, 472):
            p.box(x - 14, 0, x + 14, 262, .3, 0., 3)
        q = 130 + 560 * max(t - .3, 0) ** 1.6               # and there it goes
        if not good and q < 900:
            for k in range(4):
                x = -q + k * 190
                p.box(x, 120, x + 186, 262, .75, 0., 3); p.box(x, 214, x + 186, 226, .3, 0., 1)
                for b in range(3):
                    p.box(x + 14 + b * 58, 140, x + 54 + b * 58, 184, .15, 0., 2)
        a = t * 8
        arms = ((-26, 96 + 6 * math.sin(a)), (26, 96 - 6 * math.sin(a))) if good else ((-15, 90), (15, 90)) if t < 1.6 else None
        front(p, 256, 256 - (6 * abs(math.sin(a)) if good else 0), 158, self.me, None, arms, "glad" if good else "wow", 0. if good else math.sin(t * 5), math.sin(a) if good else 0)
        if not good:
            p.say("?", 330, 96 + 5 * math.sin(t * 6), 48, 0.)
        p.box(0, 258, W, H, .8, None)

    def draw(self, p):
        gone = self.t - self.woke if self.woke is not None else 0
        if gone > 1.7:
            return self._platform(p, gone - 1.7)
        o = self._eyes()
        if o <= .02 and self.shut is not None:
            return self._asleep(p)
        self._car(p)
        hole = Pen(0.)                                      # two round eyes, as in binoculars
        for x in (158, 354):
            hole.oval(x - 178, 172 - 176 * o, x + 178, 172 + 176 * o, 1., None)
        p.im.paste(0, (0, 0, W, H), hole.im.point(lambda v: 255 - v))
