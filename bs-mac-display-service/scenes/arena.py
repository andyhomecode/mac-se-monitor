"""A game being played, in an arena: a huge scoreboard of light bulbs over the crowd, and little players who act out the real plays.

ESPN says where every shot was taken from, who's on which base, and what yard line the ball is on. The rest is imagination."""
import re

import numpy as np

from paint import black, fill, pen, plain, shape, words, wrap
from screen import H, W, font

FPS = 15
PLAY, INTRO, END, MOST = 5, 4, 3, 4                          # seconds for a play, for the start and for the end; plays a game
FAR, NEAR = 196, 298                                        # the floor's far and near edges
BOARD = 26, 5, 460, 132
SIDE = 158                                                  # how wide each team's part of it is
BATTED = re.compile(r"singl|doubl|tripl|homer|struck|walk|out\b|error|fli|fly|ground|lined|popped|hit by|sacrific|bunt|choice|play", re.I)
ORDINAL = {1: "1ST", 2: "2ND", 3: "3RD"}
BOX_HOOP = 5.25 / 94                                        # how far the basket is from the end of the court


def floor(u, v, up=0):
    """A spot on the floor. u: 0 to 1, left to right. v: 0 at the far side, 1 at the near one. up: pixels off the ground."""
    return W / 2 + (u - .5) * 2 * (186 + 62 * v), FAR + v * (NEAR - FAR) - up


def grass(x, y, up=0):
    """A spot on ESPN's picture of a ballpark, where home plate is at 125, 200."""
    out = max(200 - y, -8) / 170
    return W / 2 + (x - 125) * (1.95 - .5 * out), NEAR - 10 - 96 * np.sign(out) * abs(out) ** .85 - up


def bulbs(f, text, x, y, dot, type=None, align=0):
    """Words with a light bulb for every dot. Returns how wide."""
    lit = (type or font(12)).picture(plain(str(text)))
    if not lit.any():
        return 0
    (ys, xs) = np.where(lit)
    lit = lit[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    one = np.ones((dot, dot), bool)
    if dot > 2:
        one[-1] = one[:, -1] = False
    big = np.kron(lit, one)
    x = round(x - big.shape[1] * align)
    part = f[y:y + big.shape[0], max(x, 0):x + big.shape[1]]
    part |= big[:part.shape[0], :part.shape[1]]
    return big.shape[1]


def man(d, x, y, ours, t=0, up=0, running=False, big=1.):
    """A player, standing on (x, y). Ours are solid."""
    y -= up
    h = 17 * big
    ink, edge = (0, 1) if ours else (1, 0)
    step = 3 * np.sin(t * 14) if running else 1.5
    d.line((x, y - h * .4, x - 2 - step, y), 0, 2); d.line((x, y - h * .4, x + 2 + step, y), 0, 2)
    d.rectangle((x - 3 * big, y - h * .78, x + 3 * big, y - h * .35), ink, 0)
    d.ellipse((x - 2.5 * big, y - h - 2, x + 2.5 * big, y - h + 3), ink, 0)
    if running or up:
        d.line((x - 3, y - h * .7, x - 6, y - h * (.95 if up else .5)), 0, 1); d.line((x + 3, y - h * .7, x + 6, y - h * (.95 if up else .5)), 0, 1)


class Game:
    def __init__(self, g):
        self.g, self.w = g, g["watch"]
        self.sport, self.final = g["sport"], g["state"] == "final"
        plays = self.w["big"] if self.final else self.w["plays"]
        ok = dict(basketball=lambda p: p.get("shot"), football=lambda p: p.get("to_end_zone") is not None and p.get("ball") and p.get("down") is not None and "Timeout" not in p["kind"]
                  and "End" not in p["kind"], baseball=lambda p: p["kind"] == "Play Result" and BATTED.search(p["words"]) and "relieved" not in p["words"]).get(self.sport, bool)
        picked = [p for p in plays if ok(p)] or [p for p in self.w["big"] if ok(p)]
        self.plays = picked[-MOST:]
        every = self.w["plays"] + self.w["big"]
        self.before = []                                    # the score before each of them
        for p in self.plays:
            older = [q for q in every if (q["us"] or 0) <= (p["us"] or 0) and (q["them"] or 0) <= (p["them"] or 0) and (q["us"], q["them"]) != (p["us"], p["them"])]
            last = max(older, key=lambda q: q["us"] + q["them"], default=dict(us=0, them=0))
            self.before.append((last["us"], last["them"]) if p["scored"] else (p["us"], p["them"]))
        self.frames = FPS * (INTRO + PLAY * len(self.plays) + END)
        rng = np.random.default_rng(12)
        self.fans = [(x + rng.uniform(-2, 2), y, rng.random()) for y, gap in ((146, 9), (157, 9.5), (168, 10), (180, 11)) for x in np.arange(4 + y % 5, W, gap) if rng.random() < .93]
        self.field = getattr(self, "_" + self.sport, self._basketball)()
        self.jobs = dict(basketball=self._shot, baseball=self._swing, football=self._down)
        self.stand = rng.random((5, 2))

    # -- the floor ---------------------------------------------------------------

    def _basketball(self):
        f = black()
        fill(f, shape([floor(0, 0), floor(1, 0), floor(1, 1), floor(0, 1)]), 1.)
        ring = lambda u, v, r, a, b: [floor(u + r / 94 * np.cos(q), v + r / 50 * np.sin(q)) for q in np.linspace(a, b, 30)]
        with pen(f) as d:
            d.line([floor(u, v) for u, v in ((.01, .02), (.99, .02), (.99, .98), (.01, .98), (.01, .02))], 0, 2)
            d.line([floor(.5, .02), floor(.5, .98)], 0, 2); d.line(ring(.5, .5, 6, 0, 2 * np.pi), 0, 2)
            for side in (0, 1):
                at = lambda u: 1 - u if side else u
                key = [(at(.01), .34), (at(.2), .34), (at(.2), .66), (at(.01), .66)]
                fill_ = [floor(*k) for k in key]
                d.line(fill_, 0, 2)
                turn = np.pi if side else 0
                d.line(ring(at(.2), .5, 6, turn - np.pi / 2, turn + np.pi / 2), 0, 1)
                d.line([floor(at(.01), .06), floor(at(.15), .06), *ring(at(BOX_HOOP), .5, 23.75, turn - 1.18 if not side else turn + 1.18, turn + 1.18 if not side else turn - 1.18), floor(at(.15), .94), floor(at(.01), .94)], 0, 1)
        return f

    def _hoops(self, d, swish=None):
        for side in (0, 1):
            u, out = (1 - BOX_HOOP, 1) if side else (BOX_HOOP, -1)
            x, y = floor(u, .5, 34)
            bx, by = floor(1.01 if side else -.01, .5)
            d.line((bx, by, bx, y - 4), 0, 3); d.line((bx, y - 4, x + out * 7, y - 6), 0, 2)
            d.rectangle((x + out * 7 - 1, y - 19, x + out * 7 + 1, y + 2), 1, 0)
            d.ellipse((x - 6, y - 2, x + 6, y + 2), None, 0)
            deep = 11 if swish == side else 7
            for a in (-5, -2, 2, 5):
                d.line((x + a, y + 1, x + a * .6, y + deep), 0)

    def _baseball(self):
        f = black()
        around = [grass(125 + 158 * np.sin(a), 200 - 158 * np.cos(a)) for a in np.linspace(-np.pi / 4 - .05, np.pi / 4 + .05, 40)]
        fill(f, shape([(-40, NEAR + 6), grass(125 - 118, 88), *around, grass(125 + 118, 88), (W + 40, NEAR + 6)]), .82)
        fill(f, shape([grass(125, 212), grass(168, 172), *[grass(125 + 60 * np.sin(a), 178 - 58 * np.cos(a)) for a in np.linspace(1.2, -1.2, 20)], grass(82, 172)]), .5)
        fill(f, shape([grass(125, 192), grass(148, 170), grass(125, 148), grass(102, 170)]), .82)
        with pen(f) as d:
            d.line([grass(125, 200), grass(14, 89)], 1, 2); d.line([grass(125, 200), grass(236, 89)], 1, 2)
            d.line(around, 0, 3); d.line([(x, y - 3) for x, y in around], 1, 2)
            for b in self.bases():
                d.polygon([(b[0] - 6, b[1]), (b[0], b[1] - 3), (b[0] + 6, b[1]), (b[0], b[1] + 3)], 1, 0)
            x, y = grass(125, 200); d.polygon([(x - 5, y - 2), (x + 5, y - 2), (x + 5, y + 1), (x, y + 4), (x - 5, y + 1)], 1, 0)
            x, y = grass(125, 172); d.ellipse((x - 13, y - 4, x + 13, y + 4), 1, 0)
        return f

    @staticmethod
    def bases():
        return grass(155, 170), grass(125, 140), grass(95, 170)

    def _football(self):
        f = black()
        fill(f, shape([floor(0, 0), floor(1, 0), floor(1, 1), floor(0, 1)]), 1.)
        at = lambda yard: .08 + .84 * yard / 100
        for a, b in ((0, .08), (.92, 1)):
            fill(f, shape([floor(a, 0), floor(b, 0), floor(b, 1), floor(a, 1)]), "stripes")
        with pen(f) as d:
            d.line([floor(0, .01), floor(1, .01), floor(1, .99), floor(0, .99), floor(0, .01)], 0, 2)
            for yard in range(0, 101, 5):
                d.line([floor(at(yard), 0), floor(at(yard), 1)], 0, 2 if yard % 50 == 0 or yard == 100 else 1)
                if yard % 10 == 0 and 0 < yard < 100:
                    for v in (.12, .8):
                        x, y = floor(at(yard), v)
                        d.rectangle((x - 9, y - 6, x + 9, y + 6), 1); words(d, x, y - 6, min(yard, 100 - yard), font(9, "Geneva", "bold"), 0, .5)
        return f

    # -- the board ----------------------------------------------------------------

    def _board(self, f, us, them, play):
        g = self.g
        x, y, w, h = BOARD
        with pen(f) as d:
            d.line((x + 40, 0, x + 40, y), 1, 2); d.line((x + w - 40, 0, x + w - 40, y), 1, 2)
            d.rounded_rectangle((x - 3, y - 3, x + w + 3, y + h + 3), 6, 0); d.rounded_rectangle((x, y, x + w, y + h), 5, 0, 1); d.rounded_rectangle((x + 2, y + 2, x + w - 2, y + h - 2), 4, None, 1)
            d.line((x + 2, y + 95, x + w - 2, y + 95), 1); d.line((x + SIDE, y + 2, x + SIDE, y + 95), 1); d.line((x + w - SIDE, y + 2, x + w - SIDE, y + 95), 1)
        sides = [(g["them"], them), (g["us"], us)] if g["us"]["home"] else [(g["us"], us), (g["them"], them)]          # visitors on the left
        for (side, score), mid in zip(sides, (x + SIDE // 2, x + w - SIDE // 2)):
            bulbs(f, side["name"].upper() if font(12).getlength(side["name"].upper()) * 2 < SIDE - 10 else side["code"].upper(), mid, y + 9, 2, align=.5)
            bulbs(f, score or 0, mid, y + 37, 3, font(24), .5)
        n = play.get("period") or self.w.get("period") or 0
        extra = dict(basketball=4, football=4, baseball=99)[self.sport]
        period = "FINAL" if self.final and not play else ORDINAL.get(n, f"{n}TH") if n <= extra else "OT"
        bulbs(f, period, W // 2, y + 9, 2, align=.5)
        with pen(f) as d:
            if self.sport == "baseball" and play:
                for k, (name, many) in enumerate((("B", 4), ("S", 3), ("O", 3))):
                    yy = y + 40 + k * 18
                    words(d, W // 2 - 40, yy, name, font(12))
                    on = play.get(dict(B="balls", S="strikes", O="outs")[name], 0)
                    for j in range(many - 1 if name != "O" else 3):
                        d.ellipse((W // 2 - 20 + j * 18, yy, W // 2 - 8 + j * 18, yy + 12), int(j < on), 1)
                tip = 1 if play.get("half") == "bottom" else -1
                d.polygon([(W // 2 + 44, y + 16 - 5 * tip), (W // 2 + 56, y + 16 - 5 * tip), (W // 2 + 50, y + 16 + 5 * tip)], 1)
            elif self.sport == "baseball" and not self.final:
                words(d, W // 2, y + 50, "LIVE", font(24), 1, .5)
            elif self.sport == "football" and play and (play.get("down") or 0) > 0:
                words(d, W // 2, y + 76, f"{ORDINAL[play['down']] if play['down'] < 4 else '4TH'} & {play['to_go']}", font(12), 1, .5)
        clock = play.get("clock") if play else self.w.get("clock")
        if self.sport != "baseball" and clock and not (self.final and not play):
            bulbs(f, clock, W // 2, y + 42, 2, align=.5)
        rows = self.w["lines"]                              # the score so far, by quarter or inning
        mono = font(9, "Monaco")
        first, second = ("them", "us") if g["us"]["home"] else ("us", "them")
        many = max(len(rows.get("us", ())), len(rows.get("them", ())), 4)
        step = min(26, 280 // max(many, 1))
        with pen(f) as d:
            for k, who in enumerate((first, second)):
                yy = y + 100 + k * 15
                words(d, x + 12, yy, g[who]["code"], font(9, "Geneva", "bold"))
                for j, v in enumerate(rows.get(who, ())[-14:]):
                    words(d, x + 66 + j * step, yy, v, mono, 1, .5)
                words(d, x + w - 14, yy, g[who]["record"] if "record" in g[who] else g["record"] if who == "us" else "", font(9, "Geneva"), 1, 1)

    # -- the plays ----------------------------------------------------------------

    def _shot(self, d, k, t):
        """Basketball. Ours go to the right, theirs to the left."""
        x, y, points, ours = self.plays[k]["shot"]
        side = 1 if ours else 0
        at = lambda out: 1 - BOX_HOOP - out / 94 if side else BOX_HOOP + out / 94
        spot = at(min(max(y, 1), 60)), min(max(x / 50, .05), .95)
        hoop = at(0)
        others = [(at(8 + 22 * a), .12 + .76 * b, n % 2 == 0) for n, (a, b) in enumerate(self.stand)] + [(at(5 + 16 * b), .15 + .7 * a, n % 2 == 1) for n, (a, b) in enumerate(self.stand[:4])]
        things = []
        for n, (u, v, mate) in enumerate(others):
            sway = .008 * np.sin(t * 3 + n * 2)
            if abs(u - spot[0]) + abs(v - spot[1]) > .09:
                things.append((v, lambda u=u + sway, v=v, m=mate: man(d, *floor(u, v), ours if m else not ours, t)))
        jump = 9 * np.sin(np.clip((t - 1.2) / .7, 0, 1) * np.pi)
        go = np.clip((t - .1) / 1.0, 0, 1)                   # he runs in, stops, and shoots
        start = at(44) * (1 - go) + spot[0] * go
        things.append((spot[1], lambda: man(d, *floor(start, spot[1]), ours, t, jump, go < 1, 1.15)))
        for _, draw in sorted(things, key=lambda q: q[0]):
            draw()
        made = bool(points)
        self._hoops(d, side if made and 2.3 < t < 2.8 else None)
        hx, hy = floor(hoop, .5, 36)
        if t < 1.45:
            bx, by = floor(start, spot[1], 14 + jump + (6 if t > 1.1 else -9 * abs(np.sin(t * 9))))
            bx += 6 * (1 if side else -1)
        elif t < 2.3:
            q = (t - 1.45) / .85
            x0, y0 = floor(spot[0], spot[1], 30)
            peak = 24 + abs(hx - x0) * .16
            bx, by = x0 + (hx - x0) * q, y0 + (hy - y0) * q - peak * 4 * q * (1 - q)
        elif made:
            q = min((t - 2.3) / .5, 1)
            bx, by = hx, hy + 34 * q
        else:
            q = min((t - 2.3) / .7, 1)
            bx, by = hx + (-1 if side else 1) * 46 * q, hy - 18 * 4 * q * (1 - q) + 34 * q
        d.ellipse((bx - 4, by - 4, bx + 4, by + 4), 0, 1); d.arc((bx - 2, by - 4, bx + 6, by + 4), 100, 260, 1)
        if t > 2.4:
            tx = hx - 50 if side else hx + 50
            self._shout(d, tx, 200, f"+{points}" if made else "MISS")

    def _swing(self, d, k, t):
        """Baseball: the pitch, the hit if there was one, and who's on base."""
        p = self.plays[k]
        batting = (p.get("half") == "bottom") == self.g["us"]["home"]                 # is it our turn at bat?
        before = self.plays[k - 1]["bases"] if k and self.plays[k - 1].get("half") == p.get("half") and self.plays[k - 1].get("period") == p.get("period") else [False] * 3
        for x, y in ((125, 172), (125, 213), (150, 160), (138, 146), (110, 146), (99, 160), (60, 104), (125, 78), (190, 104)):
            man(d, *grass(x, y), not batting, t, big=.8)
        on = p["bases"] if t > 3 else before
        moving = 1.5 < t < 3
        for (x, y), here in zip(self.bases(), on):
            if here:
                man(d, x + (8 * (t - 1.5) if moving else 6), y, batting, t, 0, moving, .9)
        px, py = grass(125, 172, 10); hx, hy = grass(125, 200, 7)
        x0, y0 = grass(121, 201)
        if t < 1.5 or not p.get("hit"):
            man(d, x0 - 8, y0, batting, t, big=.95)
            a = -1.9 + 2.6 * np.clip((t - 1.05) / .2, 0, 1)
            d.line((x0 - 4, y0 - 11, x0 - 4 + 13 * np.cos(a), y0 - 11 + 13 * np.sin(a)), 0, 2)
        elif t < 3:                                         # off to first
            q = (t - 1.5) / 1.5
            bx, by = self.bases()[0]
            man(d, x0 + (bx - x0) * q, y0 + (by - y0) * q, batting, t, 0, True, .95)
        if t < 1.2:
            q = np.clip((t - .7) / .5, 0, 1)
            x, y = px + (hx - px) * q, py + (hy - py) * q
        elif p.get("hit"):
            q = np.clip((t - 1.2) / 1.5, 0, 1)
            tx, ty = grass(*p["hit"])
            high = 14 if "ground" in p["words"].lower() else 58
            x, y = hx + (tx - hx) * q, hy + (ty - hy) * q - high * 4 * q * (1 - q)
        else:
            x, y = hx, hy + 4
        d.ellipse((x - 3, y - 3, x + 3, y + 3), 1, 0)
        if t > 2.8:
            said = p["words"].lower()
            shout = next((s for w, s in (("homer", "HOME RUN!"), ("tripl", "TRIPLE!"), ("doubled", "DOUBLE!"), ("struck", "STRIKE THREE"), ("walk", "WALK"), ("singl", "SINGLE"), ("out", "OUT!")) if w in said), "")
            self._shout(d, 256, 200, shout)

    def _down(self, d, k, t):
        """Football. We go to the right, whichever way they really went."""
        p = self.plays[k]
        ours, way = p["ball"] == "us", 1 if p["ball"] == "us" else -1
        end = 100 - p["to_end_zone"] if ours else p["to_end_zone"]
        yards = p.get("yards") or 0
        start = min(max(end - way * yards, 1), 99)
        at = lambda yard: .08 + .84 * yard / 100
        q = np.clip((t - 1.3) / 1.9, 0, 1)
        ball = start + (end - start) * q
        if (p.get("to_go") or 0) > 0 and (p.get("down") or 0) > 0:
            mark = min(max(end + way * p["to_go"], 0), 100)
            a, b = floor(at(mark), 0), floor(at(mark), 1)
            for n in range(0, 100, 8):                       # the line to gain, dashed
                d.line((a[0] + (b[0] - a[0]) * n / 100, a[1] + n * 1.02, a[0] + (b[0] - a[0]) * (n + 4) / 100, a[1] + (n + 4) * 1.02), 0, 3)
        things = []
        for n in range(7):
            v = .2 + n * .1
            push = way * 2.2 * q * (1 if n % 2 else .4)
            wob = .5 * np.sin(t * 9 + n * 2) if 1.3 < t < 3.4 else 0
            things.append((v, start - way * 1.8 + push + wob, ours)); things.append((v + .01, start + way * 1.8 + push - wob, not ours))
        for v, off in ((.3, 9), (.75, 12)):
            things.append((v, start + way * off - way * (off - 3) * q * .6 + (ball - start) * .8 * q, not ours))
        things.append((.5, (start - way * 5) * (1 - q) + ball * q, ours))
        for v, yard, us in sorted(things):
            man(d, *floor(at(min(max(yard, -6), 106)), v), us, t, 0, 1.3 < t < 3.3, .85)
        thrown = "pass" in p["words"].lower() and "sack" not in p["words"].lower()
        x0, y0 = floor(at(start - way * 5), .5, 10); x1, y1 = floor(at(end if yards else start + way * 14), .5, 10)
        bx, by = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - ((34 if thrown else 0) * 4 * q * (1 - q))
        d.ellipse((bx - 5, by - 3, bx + 5, by + 3), 0, 1)
        if t > 3.3:
            said = (p["words"] + p["kind"]).lower()
            what = next((s for w, s in (("touchdown", "TOUCHDOWN!"), ("intercept", "INTERCEPTED!"), ("fumble", "FUMBLE!"), ("sack", "SACK!"), ("field goal", "FIELD GOAL"), ("incompl", "INCOMPLETE")) if w in said),
                        f"{'+' if yards > 0 else ''}{yards} YARDS")
            self._shout(d, 256, 200, what)

    def _shout(self, d, x, y, text):
        if not text:
            return
        f = font(24)
        w = f.getlength(text)
        x = min(max(x, w / 2 + 14), W - w / 2 - 14)
        d.rounded_rectangle((x - w / 2 - 8, y - 2, x + w / 2 + 8, y + 28), 8, 0, 1)
        words(d, x, y + 2, text, f, 1, .5)

    # -- all of it ------------------------------------------------------------------

    def frame(self, i):
        t, f = i / FPS, self.field.copy()
        k, into = divmod(i - INTRO * FPS, PLAY * FPS)
        playing = 0 <= k < len(self.plays)
        play, into = (self.plays[k], into / FPS) if playing else ({}, 0)
        us, them = self.g["us"]["score"], self.g["them"]["score"]
        if playing:
            us, them = (play["us"], play["them"]) if into > 2.6 else self.before[k]
        good = playing and into > 2.6 and play["scored"] and play["team"] == "us" or (self.final and not playing and self.g["us"]["won"])
        with pen(f) as d:
            for x, y, n in self.fans:                        # the crowd: the wave goes round, and they jump when we score
                lift = max(np.sin(x * .02 - t * 3.2), .82) * 26 - 21.4 if not good else 5 * abs(np.sin(t * 9 + n * 6))
                d.ellipse((x - 3, y - lift - 3, x + 3, y - lift + 3), int(n > .18), 1)
                if good or lift > 2:
                    d.line((x - 4, y - lift + 2, x - 5, y - lift - 5), 1); d.line((x + 4, y - lift + 2, x + 5, y - lift - 5), 1)
            if self.sport != "baseball":
                d.rectangle((0, 188, W, 194), 0); d.line((0, 187, W, 187), 1)
            d.rectangle((0, NEAR + 5, W, H), 0)
        self._board(f, us, them, play)
        with pen(f) as d:
            if playing:
                self.jobs.get(self.sport, self._shot)(d, k, into)
                text = re.sub(r"\s*(\([^)]*\)|\[[^\]]*\])", "", play["words"]).strip()      # without who tackled whom
            else:
                if self.sport == "basketball":
                    self._chart(d, t)
                    self._hoops(d)
                chance = self.w.get("chance")
                if i < INTRO * FPS:
                    text = "Highlights" if self.final else f"{self.g['team']}, live!" + (f" ESPN\u2019s computer gives us a {chance * 100:.0f}% chance." if chance is not None else "")
                else:
                    text = ("WE WIN! How about that!" if self.g["us"]["won"] else "Wait till next year.") if self.final else "More after this. Don\u2019t touch that dial."
            if self.g.get("pretend"):                       # on every picture, so nobody's fooled
                text = "Simulation: " + text
            type = font(12)
            rows = wrap(d, plain(text), type, W - 24, 2)
            for n, row in enumerate(rows):
                words(d, W / 2, (308 if len(rows) > 1 else 315) + n * 15, row, type, 1, .5)
        return f

    def _chart(self, d, t):
        """Every shot of the game so far, on the floor: dots went in, crosses didn't."""
        shots = self.w.get("shots") or []
        for x, y, points, ours in shots[:int(len(shots) * min(t / 2.5, 1)) if t < INTRO else None]:
            out = min(y + 5.25, 45) / 94
            a, b = floor(1 - out if ours else out, x / 50)
            if points:
                d.ellipse((a - 2, b - 2, a + 2, b + 2), 0)
            else:
                d.line((a - 2, b - 2, a + 2, b + 2), 0); d.line((a - 2, b + 2, a + 2, b - 2), 0)
