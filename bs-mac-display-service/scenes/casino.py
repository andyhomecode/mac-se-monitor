"""The Casino: what people are betting on at Kalshi and Polymarket, each on the game that suits it, at the real odds.

A yes or no is a slot machine, a contest is a race, and anything else is a wheel, with slices as wide as the odds.
The knob goes from game to game. Its click plays one: how it comes out is luck, but at those odds. No money changes hands."""
import random
import re

import numpy as np

import art
import effects
import feeds
import icons
from paint import black, fill, large, paragraph, pen, shape, words
from screen import H, W, font

FPS, SIGN, EACH, MOST = 15, 5, 8, 6                         # seconds for the sign and for each game, and how many games when nobody's choosing
FRUIT = "B", "C", ":", "$", "w", "{"                        # Kare's strawberry, grapes, pineapple, pear, clover and bell
RACERS = "z", "]", "~", "e", "c"                            # the dogcow, a dinosaur, a duck, a turtle, a frog. The favorite goes first
SLICES = 1, "stripes", .25, "grass", .6                     # patterns for the wheel, and for everyone else, black
TABLES, ALIKE = 12, 5                                       # bets from each house, and of one kind
NOT_YET = re.compile(r"\b(A\.?I|LLMs?|GPT\S*|ChatGPT|OpenAI|Anthropic|Claude|Gemini|Grok|H100|FDV)\b|token by")          # it's 1987
BLANK = re.compile(r"\s*(\.\.\.|\u2026|_{2,})\s*")
PRICE = re.compile(r"What price will (.+?) hit (.+)\?")
STEP = re.compile(r"(Above|Below|Over|Under|At least|Before)\b")
TROPHY = "sports", "elections"
SPIN = 4.5                                                  # seconds until a game has come out


def much(b):
    """How much is on it. Kalshi counts contracts, which pay a dollar each."""
    n = b["volume"]
    short = f"{n / 1e6:,.0f} million" if n >= 9.5e6 else f"{n / 1e6:.1f} million" if n >= 1e6 else f"{n:,.0f}"
    return f"{short} contracts" if b["house"] == "Kalshi" else f"${short} bet"


def whole(p):
    return min(max(int(p + .5), 1), 99)


def percent(p):
    return f"{whole(p)}%"


def brief(name):
    """An outcome in fewer letters: "45,000 to 49,999.99" is "45-50,000", and "25 bps increase" is "Up .25%"."""
    m = re.fullmatch(r"\$?([\d,]+) to \$?([\d,]+)\.99", name)
    if m:
        low, high = int(m[1].replace(",", "")), int(m[2].replace(",", "")) + 1
        return f"{low // 1000}-{high:,}" if low % 1000 == high % 1000 == 0 else f"{low:,}-{high:,}"
    m = re.fullmatch(r"(\d+)(\+?) bps (increase|decrease)", name)
    return f"{'Up' if m[3] == 'increase' else 'Down'} {int(m[1]) / 100:.2f}".replace(" 0.", " .") + "%" + m[2] if m else name


def question(title, name):
    """A bet's title and one of its outcomes, as one question."""
    if name in ("", "Yes"):
        return title
    price = PRICE.fullmatch(title)
    if price and name[0] in "\u2191\u2193":
        return f"Will {price[1]} {'reach' if name[0] == chr(0x2191) else 'fall to'} ${name[1:].strip(' $')} {price[2]}?"
    if BLANK.search(title):
        return BLANK.sub(lambda m: f" {name}" + " " * (title[m.end():m.end() + 1] not in ("", "?")), title, count=1)
    return f"{title} {name}" if title.endswith("?") else f"{title}: {name[0].lower() + name[1:] if STEP.match(name) else name}"


def pays(p):
    """What a dollar on it comes back as."""
    back = 100 / p
    return f"${back:,.0f}" if back >= 10 else f"${back:,.2f}"


def slow(t, long):
    """0 to 1 in that many seconds, stopping gently."""
    return 1 - (1 - min(max(t / long, 0), 1)) ** 3


def mixed(bets):
    """Which to play, busiest first and one from each house in turn. No more than a few of a kind, and only the busiest of those that start the same,
    such as Bitcoin's price by five dates."""
    houses = {}
    for b in bets:
        seen, kinds, out = houses.setdefault(b["house"], (set(), {}, []))
        start = " ".join(re.sub(r"[^\w ]", "", b["title"].lower()).split()[:4])
        if start in seen or kinds.get(b["kind"], 0) >= ALIKE or len(out) >= TABLES:
            continue
        seen.add(start)
        kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
        out.append(b)
    return [out[k] for k in range(TABLES) for _, _, out in houses.values() if k < len(out)]


class Casino:
    name, fps = "casino", FPS
    turns, extras, most = range(1, MOST + 1), (), 150
    too, too_for = property(lambda self: [n for n in range(1, self.stops()) if n not in self.tour]), EACH           # every game in the house
    uses = needs = "bets",
    nothing = "the casino is closed."
    box, enter, title = None, "barn door", "Casino"
    loading = "Shuffling the cards\u2026", art.bigger(icons.DICE)
    paged = story = True
    settle, open_for = None, 14                             # only a click plays

    def __init__(self, sample=False, when=None):
        self.games = [self._game(b) for b in mixed([b for b in feeds.facts("bets", sample)[0]["bets"]
                      if b["outcomes"] and not NOT_YET.search(" ".join([b["title"], *(o["name"] for o in b["outcomes"])]))])]
        if not self.games:
            raise feeds.Nothing
        kinds = {}                                          # by itself, some of each game
        for n, (play, _) in enumerate(self.games):
            kinds.setdefault(play.__name__, []).append(n + 1)
        turns = [n for k in range(MOST) for of in kinds.values() for n in of[k:k + 1]]
        self.tour = turns[:MOST]
        self.seconds = SIGN + EACH * len(self.tour)
        self.frames = FPS * self.seconds
        self.played = None                                  # (which, when, how it came out)
        self.wheels, self.din = {}, effects.Din()

    def _game(self, b):
        if b["one"] and len(b["outcomes"]) > 1:
            return (self._race if b["kind"] in TROPHY else self._wheel), b
        o = b["outcomes"][0]                                # the closest call
        return self._slots, dict(b, title=question(b["title"], o["name"]), outcomes=[o])

    # -- the sign ---------------------------------------------------------------

    def _sign(self, f, _, t, won):
        """Bulbs chase around it, and two dice come rolling in."""
        with pen(f) as d:
            for k in range(0, 2 * (480 + 196), 20):         # around the edge, clockwise
                x, y = (16 + k, 14) if k < 480 else (496, 14 + k - 480) if k < 676 else (496 - (k - 676), 210) if k < 1156 else (16, 210 - (k - 1156))
                on = (k // 20 - int(t * 8)) % 3 == 0
                d.ellipse((x - 5, y - 5, x + 5, y + 5), int(on), 1)
            d.rounded_rectangle((32, 30, 480, 194), 16, None, 1, 3)
            f_ = font(72, "New York", "bold")
            words(d, 256, 42, "CASINO", f_, 1, .5)
            words(d, 256, 142, "Look, don\u2019t touch", font(24, "New York"), 1, .5)
            d.line((0, 326, W, 326), 1, 2)
            words(d, 60, 246, f"{len(self.games)} games,", font(24, "New York", "bold"))
            words(d, 60, 278, "real odds.", font(24, "New York", "bold"))
        for k, stop in enumerate((300, 392)):
            go = slow(t - k * .3, 1.6)
            pic = art.cairo("'", 3, night=True)
            turn = int((1 - go) * 9)
            pic = tuple(np.rot90(a, turn) for a in pic)
            hop = abs(np.sin(go * 9)) * 60 * (1 - go)
            art.stamp(f, pic, round(560 - (560 - stop) * go), round(324 - pic[0].shape[0] - hop))

    # -- a yes or no --------------------------------------------------------------

    def _slots(self, f, b, t, won):
        """The reels stop at the odds. Played, they come up three of a kind for a yes."""
        p = b["outcomes"][0]["pct"]
        stops = [1.3 + k * (.7 if won is None else 1.3) for k in range(3)]
        self.din.follow((b["title"], won), t, [(.01, "Lever"), *((s, "Reel Stop") for s in stops)] + [(SPIN, "Jackpot")] * bool(won))
        self.din.loop = "Reels" if .35 < t < stops[-1] else ""
        pull = max(0, 1 - abs(t - .35) / .35)               # the arm goes down and back
        two = f"{whole(p):02d}"
        if won is None:
            stop = [two[0] if two[0] != "0" else "w", two[1], "%"]
        else:
            rng = random.Random(self.played[1])
            stop = [rng.choice(FRUIT)] * 3 if won else rng.sample(FRUIT, 3)
        with pen(f) as d:
            d.rounded_rectangle((8, 8, 236, 334), 22, 0, 1, 3)
            d.rectangle((24, 62, 220, 66), 1)
            done = won is not None and t > SPIN
            if done and won and int(t * 6) % 2:
                d.rounded_rectangle((20, 16, 224, 58), 12, 1)
                words(d, 122, 20, "YES!", font(24, "New York", "bold"), 0, .5)
            else:
                words(d, 122, 20, ("YES!" if won else "NO") if done else "Yes?", font(24, "New York", "bold"), 1, .5)
            d.line((236, 190, 252, 190), 1, 8)              # the arm
            top = 96 + 150 * pull
            d.line((252, 190, 252, top), 1, 5); d.ellipse((242, top - 10, 262, top + 10), 1)
            d.rounded_rectangle((30, 268, 214, 318), 8, 1); d.rounded_rectangle((34, 272, 210, 314), 6, 0)
            if done and won:                                # it pays
                rng = np.random.default_rng(7)
                for k in range(int(min((t - SPIN) * 14, 34))):
                    x, y = 48 + int(rng.integers(0, 146)), 306 - k // 9 * 9
                    d.ellipse((x - 7, y - 4, x + 7, y + 4), 1, 0)
            else:
                large(d, 122, 277, f"$1 pays {pays(p)}", 172, (24, 18), 1, .5, style="bold")
        for k in range(3):
            self._reel(f, 24 + k * 68, 86, stop[k], t, stops[k], k)
        with pen(f) as d:
            y = paragraph(d, 276, 8, b["title"], 230, 220, (36, 24, 18))
            change = b["outcomes"][0].get("change")
            if won is None and change and abs(change) >= 2 and y < 236:
                words(d, 276, 240, f"{'Up' if change > 0 else 'Down'} {abs(change):.0f} today", font(24, "New York", "bold"))
            self._house(d, b, 276, 230)

    def _reel(self, f, x, y, stop, t, until, k):
        """One reel, 60 x 160: what it stops on is in the middle."""
        g = np.ones((160, 60), bool)
        left = max(until - t, 0)
        far = left * 620 if left > .25 else 155 * (left / .25) ** 1.5                # it slows at the end
        order = [FRUIT[(j * (k + 1) + k) % len(FRUIT)] for j in range(6)]
        for j in range(-1, 3):
            slot = int(far // 76) + j
            mid = round(80 - (slot * 76 - far))
            what = stop if slot == 0 else order[slot % 6]
            if len(what) == 1 and (what.isdigit() or what == "%"):
                im = black()[:160, :60]
                with pen(im) as d:
                    face = font(48, "New York", "bold")
                    face = face if face.getlength(what) <= 58 else font(36, "New York", "bold")
                    words(d, 30, mid - face.line // 2, what, face, 1, .5)
                g &= ~im
            else:
                pic = art.cairo(what, 2)
                art.stamp(g, pic, 30 - pic[0].shape[1] // 2, mid - pic[0].shape[0] // 2)
        g[:, 0] = g[:, -1] = g[0] = g[-1] = False
        f[y:y + 160, x:x + 60] = g
        f[y - 3:y + 163, x - 3:x - 1] = f[y - 3:y + 163, x + 61:x + 63] = True

    # -- a contest --------------------------------------------------------------

    def _race(self, f, b, t, won):
        """Everyone as far along as their odds. Played, they run it."""
        field = b["outcomes"][:4]
        self.din.follow((b["title"], won), t, [(.01, "Bell"), (SPIN, "Bell")] if won is not None else [])
        self.din.loop = "Gallop" if t < (SPIN if won is not None else 2.6) else ""
        tall, top, start, line = {2: 110, 3: 74}.get(len(field), 56), 82, 214, 430
        big, middle = (3, 28) if tall > 100 else (2, (tall - 36) // 2)
        rng = np.random.default_rng(len(b["title"]))
        with pen(f) as d:
            self._ask(d, b["title"])
            for k, o in enumerate(field):
                y = top + k * tall
                d.line([(0, y + tall - 3), (W, y + tall - 3)], 1)
                beat = won is not None and t > SPIN and won == k
                if beat and int(t * 6) % 2:
                    d.rectangle((0, y, 204, y + tall - 6), 1)
                    large(d, 6, y + middle, o["name"], 190, (24, 18), 0)
                else:
                    large(d, 6, y + middle, o["name"], 196, (24, 18))
                words(d, W - 4, y + middle, "1st" if beat else percent(o["pct"]), font(24, "New York", "bold"), 1, 1)
            for y in range(top, top + len(field) * tall - 3, 6):                    # the finish, in checks
                d.rectangle((line + (y // 6 % 2) * 6, y, line + 5 + (y // 6 % 2) * 6, y + 5), 1)
            self._house(d, b, 6, 500, one=True)
        for k, o in enumerate(field):
            pic = tuple(a[:, ::-1] for a in art.cairo(RACERS[k], big, night=True))    # Kare's look to the left
            wide = pic[0].shape[1]
            room = line - 8 - wide - start
            if won is None:
                far = room * (o["pct"] / field[0]["pct"]) * slow(t, 2.6)
                moving = t < 2.6 or int(t * 2 + k) % 5 == 0
            else:
                pace = 1 if k == won else .72 + .2 * rng.random()
                go = min(t / SPIN, 1)
                sway = np.sin(go * 9 + k * 2) * .09 * np.sin(go * np.pi)
                far, moving = (room + 12 * (k == won)) * max(go * pace + sway, 0), go < 1 or k == won
            hop = 4 * (moving and int(t * 9 + k) % 2)
            art.stamp(f, pic, round(start + far), top + k * tall + tall - 4 - pic[0].shape[0] - hop)

    # -- anything else --------------------------------------------------------------

    def _wheel(self, f, b, t, won):
        """Slices as wide as the odds. Played, it stops where luck has it."""
        field, cx, cy, r = b["outcomes"][:4], 126, 196, 112
        shares = [o["pct"] for o in field]
        shares.append(max(100 - sum(shares), 0))
        ends = np.cumsum([0, *shares]) / sum(shares)
        if won is None:
            turn = .35 * slow(t, 3) + t * .01
        else:                                               # the pointer, at the top, ends up inside the winner's slice
            into = random.Random(self.played[1]).uniform(.2, .8)
            turn = 5 - (ends[won] + (ends[won + 1] - ends[won]) * into)
            turn *= slow(t, SPIN)
            self.din.follow((b["title"], won), t, [(SPIN, "Bell")] * (won < len(field)))
        self.din.step(b["title"], int(turn * 24), "Peg")    # they go by the pointer
        gy, gx = np.mgrid[0:H, 0:W]
        out = np.hypot(gx - cx, gy - cy)
        around = (np.arctan2(gx - cx, cy - gy) / (2 * np.pi) - turn) % 1             # clockwise from the top
        slice_ = np.searchsorted(ends, around, "right") - 1
        for k in range(len(shares)):
            if shares[k] > 0:
                fill(f, (out < r) & (slice_ == k), SLICES[k] if k < len(field) else 0)
        with pen(f) as d:
            self._ask(d, b["title"])
            for e, s in zip(ends, shares):
                if s > 0:
                    a = (e + turn) * 2 * np.pi
                    d.line((cx, cy, cx + r * np.sin(a), cy - r * np.cos(a)), 0, 5); d.line((cx, cy, cx + r * np.sin(a), cy - r * np.cos(a)), 1, 1)
            d.ellipse((cx - r - 7, cy - r - 7, cx + r + 7, cy + r + 7), None, 1, 3)
            for k in range(24):                             # pegs
                a = (k / 24 + turn) * 2 * np.pi
                x, y = cx + (r + 2) * np.sin(a), cy - (r + 2) * np.cos(a)
                d.ellipse((x - 2, y - 2, x + 2, y + 2), 1)
            d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), 0, 1, 3)
            d.polygon([(cx - 13, cy - r - 16), (cx + 13, cy - r - 16), (cx, cy - r + 14)], 1, 0)
            for k, o in enumerate(field):
                y = 88 + k * 52
                beat = won == k and t > SPIN
                if beat and int(t * 6) % 2:
                    d.rectangle((256, y - 4, W, y + 38), 1)
                ink = int(not (beat and int(t * 6) % 2))
                large(d, 296, y + 2, brief(o["name"]), 146, (24, 18), ink)
                words(d, W - 4, y + 2, percent(o["pct"]), font(24, "New York", "bold"), ink, 1)
            if won is not None and t > SPIN and won == len(field):
                d.rectangle((256, 288, W, 318), 0)
                words(d, 262, 290, "None of those!", font(24, "New York", "bold"))
            else:
                self._house(d, b, 262, 246, one=True)
        for k in range(len(field)):                         # the key
            fill(f, shape((262, 92 + k * 52, 286, 116 + k * 52), "rectangle"), SLICES[k], 1)

    # -- for all of them ------------------------------------------------------------

    @staticmethod
    def _ask(d, title):
        paragraph(d, 256, 4, title, 500, 72, (36, 24, 18), align=.5)

    @staticmethod
    def _house(d, b, x, wide, one=False):
        """Where, and how much is on it."""
        if one:
            large(d, x, 310, f"{b['house']}: {much(b)}" if wide > 300 else b["house"], wide, (24, 18))
        else:
            words(d, x, 276, b["house"], font(24, "New York"))
            large(d, x, 306, much(b), wide, (24, 18))

    def _draw(self, n, t, won=None):
        f = black()
        draw, b = self.games[n - 1] if n else (self._sign, None)
        draw(f, b, t, won)
        return f

    def _luck(self, n):
        """How it comes out this time: at the odds, as if the bet were over now."""
        play, b = self.games[n - 1]
        if play == self._slots:
            return random.random() * 100 < b["outcomes"][0]["pct"]
        shares = [o["pct"] for o in b["outcomes"][:4]]
        if play == self._wheel:
            shares.append(max(100 - sum(shares), 0))
        return random.choices(range(len(shares)), shares)[0]

    def frame(self, i):
        if i < SIGN * FPS:
            return self._draw(0, i / FPS)
        k, i = divmod(i - SIGN * FPS, EACH * FPS)
        return self._draw(self.tour[k % len(self.tour)], i / FPS)

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.games) + 1

    def first_stop(self, i):
        return 0 if i < SIGN * FPS else self.tour[(i // FPS - SIGN) // EACH % len(self.tour)]

    def pick(self, n, opened, t, age):
        if not opened or not n:
            self.played = None
            return self._draw(n, age)
        if not self.played or self.played[0] != n or age < self.played[2]:
            self.played = [n, random.random(), 0, self._luck(n)]
        self.played[2] = age
        return self._draw(n, age, self.played[3])
