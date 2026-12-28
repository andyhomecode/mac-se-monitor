"""Somebody's lottery ticket has won (feeds/tickets.py), so everything else stops: the biggest fuss a small Macintosh can make, whether it's four dollars or four hundred million.

An act at a time: the word, a slot machine, what it comes to with money falling, the ticket and a pencil, and fireworks with whoever wants to dance. The acts have a few ways to go each,
and the slot machine and the dancers are dealt, so it's never quite the same. A click ends it."""
import itertools
import random

import numpy as np
from PIL import Image, ImageDraw

import art
import clip
import cryptids
import slip
import transitions
from engraved import turned
from paint import black, halo, large, paragraph, pen, words
from screen import H, W, bayer, font

FPS = transitions.FPS
DARK, STOPS = .3, (1.6, 2.6, 4.)                             # seconds the lights go out, and when each reel stops
TAU = 2 * np.pi
_Y, _X = np.mgrid[:H, :W]
SMALL = ("Don\u2019t spend it all in one place.", "Lunch is on you.", "It\u2019s a start.", "Drinks! Well, a drink.", "Quit nothing.", "You\u2019re ahead. Stop now.")
FAIR = "Now that\u2019s dinner.", "Tell nobody.", "It does happen!", "Somebody\u2019s buying."
HUGE = "Sit down. Breathe.", "Tell nobody. Call a lawyer.", "Goodbye, office.", "Is this really happening?"
SIGN = "Sign the back. Then have it checked at a store.", "Don\u2019t lose the ticket! Have it checked at a store."
ROLLS = "strawberry", "lemon", "grapes", "shamrock", "bell", "duck", "moof", "cake", "pineapple", "star", "pear", "crab"            # between the sevens, all by Kare
_turns = itertools.count(random.randrange(100))


def rays(t, x=W / 2, y=H / 2, many=14, gray=.35):
    """The sun behind something good."""
    lit = (np.arctan2(_Y - y, _X - x) / TAU * many + t * .5) % 1 < .5
    return lit & bayer(np.full((H, W), gray))


def _word(text, size, name="New York"):
    """A word cut out, with a black edge and a white one, to be stamped: (ink, mask)."""
    face = font(size, name, "bold")
    f = np.zeros((face.line + 24, int(face.getlength(text)) + 28), bool)
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    words(d, 14, 12, text, face, 1)
    ink = np.asarray(im, bool)
    fat = ink
    for _ in range(5):
        p = np.pad(fat, 1)
        fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return ink, fat


def _coin(r):
    """One, turning over: eight pictures of it."""
    out = []
    for k in range(8):
        wide = max(abs(np.cos(k * TAU / 16)), .14)
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        far = np.hypot(x / wide, y)
        mask, ink = far <= r, far <= r - 1.5
        ink = ink & ~((far > r - 4.5) & (far < r - 3)) if wide > .5 else ink
        if wide > .5:                                       # a dollar sign
            s = font(24 if r > 13 else 18, "New York", "bold").picture("$")
            s = s[np.ix_(s.any(1), s.any(0))]
            cols = np.linspace(0, s.shape[1] - 1, max(int(s.shape[1] * wide), 3)).astype(int)
            s = s[:, cols]
            top, left = r - s.shape[0] // 2, r - s.shape[1] // 2
            if top >= 0 and left >= 0:
                ink[top:top + s.shape[0], left:left + s.shape[1]] &= ~s
        out.append((ink, mask))
    return out


class Shells:
    """Fireworks, as many as there's room for."""

    def __init__(self, rng, many=7, long=8.):
        self.all = [(rng.uniform(0, long * .85), rng.uniform(40, W - 40), rng.uniform(30, 170), rng.choice((40, 64, 90)), rng.choice(("round", "willow", "ring")), rng.random()) for _ in range(many)]

    def draw(self, f, t):
        for begin, x, y, many, kind, seed in self.all:
            age = t - begin
            if -.6 < age < 0:                               # on its way
                up = int(y + (H - y) * (-age / .6) ** 1.4)
                f[max(up, 0):up + 14, int(x) - 1:int(x) + 2] = True
            elif 0 <= age < 1.7:
                if age < .07:
                    f[(_X - x) ** 2 + (_Y - y) ** 2 < 900] = True
                q = np.arange(many) * 2.39996 + seed * 7
                far = np.ones(many) if kind == "ring" else .35 + .65 * np.sqrt((np.arange(many) + .5) / many)
                r = 120 * far * (1 - np.exp(-age * 2.6))
                for back in range(5 if kind == "willow" else 3):         # and a tail
                    then = max(age - back * .05, 0)
                    r = 120 * far * (1 - np.exp(-then * 2.6))
                    px, py = (x + r * np.cos(q)).astype(int), (y + r * np.sin(q) + (90 if kind == "willow" else 46) * then ** 2).astype(int)
                    keep = (px > 1) & (px < W - 2) & (py > 1) & (py < H - 2)
                    if age > 1.1:
                        keep &= (np.arange(many) + int(t * 14)) % 3 > 0
                    big = 2 if back == 0 else 1
                    for a in range(big + 1):
                        for b in range(big + 1):
                            f[py[keep] + a, px[keep] + b] = True


class Winner:
    """bulletin: as in alarms.py, with the ticket and the drawing in its last part."""

    def __init__(self, bulletin, seed=None):
        more = bulletin[-1]
        self.t, self.result = more["ticket"], more["result"]
        self.amount, self.say = slip.total(self.result)
        self.big = max(p["prize"]["level"] for _, p in slip.best(self.result))
        self.rng = rng = random.Random(next(_turns) if seed is None else seed)
        self.words = rng.choice((SMALL, FAIR, HUGE)[self.big - 1])
        self.sign = rng.choice(SIGN)
        self.coins = [_coin(12), _coin(17)]
        self.rain = [(rng.uniform(0, W), rng.uniform(0, 1), rng.uniform(.75, 1.4), rng.randrange(2), rng.randrange(8)) for _ in range((26, 38, 56)[self.big - 1])]
        self.hello = _word("WINNER!", 96)
        self.dancers = rng.sample(sorted(cryptids.WHO), 3)
        self.spin = [rng.uniform(5, 8) for _ in range(3)]
        self.fruit = [art.cairo(clip.CAIRO[name], 4) for name in rng.sample(ROLLS, 4)]
        self.shells = Shells(rng, 9 + 4 * self.big, 9.)
        self.plays = slip.pages(self.t, self.result)[0]
        check = slip.ready(self.result, self.plays) + 2.6
        self.acts = [(self._hello, 4.2), (self._slots, 6.2), (self._sum, 6.), (self._check, check), (self._dance, 6.5 if self.big < 3 else 10.)]
        self.long = sum(s for _, s in self.acts)
        self.noises = [(DARK + self.acts[0][1] + s, name) for s, name in zip(STOPS, ("Reel Stop", "Reel Stop", "Jackpot"))]             # (seconds after it began, which of effects.py)

    # -- the acts: each draws all of the screen, t seconds after it began ---------------------

    def _hello(self, t):
        f = rays(t * 2, many=14, gray=.5 if int(t * 6) % 2 else .3)
        size = 1 + 7 * max(1 - t / .45, 0) ** 2
        hit = max(1 - (t - .45) / .5, 0) if t > .45 else 0
        pic, a, b = turned(self.hello, 9 * np.sin(t * 5) * min(max(t - 1, 0), 1), min(size, 3) if size > 1 else 1 + .07 * np.sin(t * 9))
        shake = int(10 * hit * np.sin(t * 70))
        art.stamp(f, pic, int(W / 2 - a) + shake, int(H / 2 - b) - shake)
        if t > .45:
            with pen(f) as d:                               # bulbs, chasing each other round the edge
                for k in range(56):
                    x, y = _edge(k / 56)
                    r = 7 if (k + int(t * 10)) % 3 == 0 else 4
                    d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), 0)
                    d.ellipse((x - r, y - r, x + r, y + r), 1)
        if .45 < t < .6:
            f = ~f
        return f

    def _slots(self, t):
        f = black()
        f |= rays(t, W / 2, 150, 20, .2)
        stops = STOPS
        with pen(f) as d:
            d.rounded_rectangle((44, 46, 428, 300), 24, 1, 0, 4)
            d.rectangle((30, 296, 442, 342), 1, 0, 3)
            d.rounded_rectangle((60, 14, 412, 74), 16, 0, 1, 4)
            large(d, 236, 22, self.t["name"], 330, (36, 24), 1, .5, style="bold")
            pull = np.sin(min(t / .9, 1) * np.pi)           # the arm
            y = 110 + 120 * pull
            d.line((428, 210, 466, 210), 0, 16); d.line((428, 210, 466, 210), 1, 10)
            d.line((466, 210, 474, y), 0, 14); d.line((466, 210, 474, y), 1, 8)
            d.ellipse((456, y - 20, 494, y + 18), 1, 0, 3)
        face = font(120, "New York", "bold")
        for k in range(3):
            x0, y0, x1, y1 = 68 + k * 116, 96, 172 + k * 116, 236
            cell = np.ones((y1 - y0, x1 - x0), bool)
            left = stops[k] - t
            if left > 0:                                    # it runs down, then clicks into place
                run = self.spin[k] * left + .9 * max(left - .4, 0) ** 2
            else:
                run = .1 * np.exp(left * 6) * np.cos(left * 30)
            for n in range(-1, 2):
                at = n + (run % 1)
                which = int(np.floor(run)) - n
                yy = int((y1 - y0) * (at + .5))
                if which % 5 == 0:
                    s = face.picture("7")
                    s = s[np.ix_(s.any(1), s.any(0))]
                    pic = ~s, s
                else:
                    ink, mask = self.fruit[which % len(self.fruit)]
                    pic = ink, mask
                art.stamp(cell, pic, cell.shape[1] // 2 - pic[0].shape[1] // 2, yy - pic[0].shape[0] // 2)
            if left > .3:
                cell[::3] = True
            f[y0:y1, x0:x1] = cell if left > 0 or int(t * 8) % 2 or t < stops[2] else ~cell
        with pen(f) as d:
            for k in range(3):
                d.rectangle((66 + k * 116, 94, 173 + k * 116, 237), None, 0, 4)
            d.line((56, 166, 66, 166), 0, 5); d.line((406, 166, 416, 166), 0, 5)
            d.rectangle((90, 250, 382, 288), 0)
            if t > stops[2]:
                if int(t * 6) % 2:
                    words(d, 236, 250, "JACKPOT!" if self.big == 3 else "LUCKY!", font(36, "New York", "bold"), 1, .5)
            else:
                for k in range(12):
                    if (k + int(t * 12)) % 3 == 0:
                        d.ellipse((100 + k * 23, 262, 114 + k * 23, 276), 1)
        if t > stops[2]:                                    # and it all comes out
            self._pour(f, t - stops[2], 236, 292)
        return f

    def _pour(self, f, t, x, y):
        for k, (sx, begin, fast, big, turn) in enumerate(self.rain):
            age = t - begin * 1.4
            if age > 0:
                vx, vy = (sx / W - .5) * 560, -330 * fast
                px, py = x + vx * age, y + vy * age + 420 * age * age
                pic = self.coins[big][(turn + int(age * 14)) % 8]
                art.stamp(f, pic, int(px) - 14, int(py) - 14)

    def _sum(self, t):
        f = rays(t, many=18, gray=.25)
        for sx, begin, fast, big, turn in self.rain:        # money, falling
            y = (begin * (H + 60) + t * 190 * fast) % (H + 60) - 40
            if t * 190 * fast > begin * (H + 60) or t > 1.2:
                art.stamp(f, self.coins[big][(turn + int(t * 12)) % 8], int(sx) - 14, int(y))
        say, k = self.say, min(t / 1.8, 1)
        if self.amount and k < 1:                           # counting up
            now = self.amount * k ** 3
            say = f"${now:,.0f}" if self.amount >= 20 else f"${now:,.2f}"
        g = black()
        with pen(g) as d:
            size = next((s for s in (120, 96, 72, 60, 48) if font(s, "New York", "bold").getlength(say) < W - 40), None)
            if size:
                face = font(size, "New York", "bold")
                hop = 8 * abs(np.sin(t * 5)) if k == 1 else 0
                words(d, W / 2, 128 - face.line / 2 - hop, say, face, 1, .5)
            else:
                paragraph(d, W / 2, 60, say, W - 40, 140, (60, 48, 36), 1, .5)
        halo(f, g, 6)
        if t > 1.8:
            g = black()
            with pen(g) as d:
                won = slip.best(self.result)
                how = won[0][1]["prize"]["words"] + (f", and {len(won) - 1} more" if len(won) > 1 else "")
                large(d, W / 2, 212, how, W - 24, (36, 24, 18), 1, .5, style="bold")
                if t > 3:
                    large(d, W / 2, 270, self.words, W - 24, (36, 24, 18), 1, .5, style="bold")
            f[204:H - 14 if t > 3 else 262] = False         # money's hard to read through
            f |= g
        return f if not 1.8 < t < 1.95 else ~f

    def _check(self, t):
        return slip.ticket(self.t, self.plays, self.result, t, f"{self.say}!")

    def _dance(self, t):
        f = black()
        self.shells.draw(f, t)
        g = black()
        with pen(g) as d:
            paragraph(d, W / 2, 14, self.sign, W - 30, 130, (36,), 1, .5)
        halo(f, g, 5)
        f[H - 12:] = True
        for k, who in enumerate(self.dancers):
            pic = art.bigger(cryptids.dance(who, t + k * .13))
            hop = int(12 * abs(np.sin(t * 5 + k)))
            art.stamp(f, pic, int(90 + k * 166 - pic[0].shape[1] / 2), H - 12 - pic[0].shape[0] - hop)
        return f

    def at(self, t):
        for act, long in self.acts:
            if t < long:
                return act(t)
            t -= long
        return act(long - .01)

    def over(self, was):
        """Every frame, at transitions.FPS. Send it True when somebody clicks, and it's over."""
        for n in range(round(DARK * FPS)):                  # lights out, twice
            if (yield ~was if n // 3 % 2 == 0 else was):
                return
        for n in range(round(self.long * FPS)):
            if (yield self.at(n / FPS)):
                return


def _edge(k):
    """A place on the way round the edge of the screen, k from 0 to 1."""
    k = k * 2 * (W + H - 40) % (2 * (W + H - 40))
    for long, at in ((W - 20, lambda s: (10 + s, 10)), (H - 20, lambda s: (W - 10, 10 + s)), (W - 20, lambda s: (W - 10 - s, H - 10)), (H - 20, lambda s: (10, H - 10 - s))):
        if k <= long:
            return at(k)
        k -= long
    return 10, 10
