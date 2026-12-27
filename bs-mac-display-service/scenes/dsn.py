"""Who NASA's Deep Space Network is talking to: a big dish, and whoever's on the line, with the signal going back and forth.
Then the two Voyagers, which are farther than anything else anyone ever made (voyagers.py).

Dishes are at Goldstone in the Mojave, near Canberra and near Madrid, so one of them can always see any part of the sky."""
import numpy as np

import art
import cryptids
import craft
import feeds
import logos
from paint import black, large, pattern, pen, shape, words
from scenes.slides import Slides
from scenes.voyagers import Voyagers
from screen import H, W, font

FPS, EACH, MOST = 15, 10, 4
SITES = ("Goldstone", "Canberra", "Madrid")
WHERE = {"Goldstone": "California", "Canberra": "Australia", "Madrid": "Spain"}
GROUND = 248


def span(seconds):
    """How long a signal takes, in words."""
    if seconds >= 5400:
        return f"{seconds / 3600:.1f} hours"
    return f"{seconds / 60:.0f} minutes" if seconds >= 90 else f"{seconds:.1f} seconds"


class DSN(Slides):
    name, fps = "dsn", FPS
    turns, short_for, extra_for = True, 20, 7
    uses = any_of = "deep_space_network", "voyagers"
    nothing = "nobody is calling from deep space right now."
    box, enter, title, splash = None, "barn door", "Deep Space", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d = feeds.maybe("deep_space_network", sample) or dict(contacts=[])
        far = feeds.maybe("voyagers", sample)
        if not d["contacts"] and not far:
            raise feeds.Nothing
        # One of each craft, favorites and faraway ones first
        rank = {c: n for n, c in enumerate("VGR1 VGR2 NHPC JNO M20 MSL JWST SPP LUCY PSYC EURC MRO".split())}
        seen, pick = set(), []
        for c in sorted(d["contacts"], key=lambda c: rank.get(c["code"], 99)):
            if c["craft"] not in seen:
                seen.add(c["craft"])
                pick.append(c)
        self.calls = pick[:MOST]
        self.stills = [self._still(c) for c in self.calls]
        self.walker = cryptids.Sighting(12, cryptids.WOODS)
        self.far = Voyagers(sample) if far else None
        self.lay_out([(lambda t, k=k: self._call(k, t), EACH) for k in range(len(self.calls))] + (self.far.slides if far else []))

    @staticmethod
    def _still(c):
        f = black()
        rng = np.random.default_rng(7)
        for x, y in zip(rng.integers(4, W - 4, 40), rng.integers(4, GROUND - 40, 40)):
            f[y:y + 2, x:x + 2] = True
        x = np.arange(W + 1)
        k = SITES.index(c["site"]) if c["site"] in SITES else 0
        hills = GROUND - 18 - np.array([14 * np.sin(x / 47) + 9 * np.sin(x / 21), 5 * np.sin(x / 60) + 3 * np.sin(x / 25), 16 * abs(np.sin(x / 70)) + 4 * np.sin(x / 17)][k])
        far = shape([(0, GROUND), *zip(x.tolist(), hills.tolist()), (W, GROUND)])
        f[far] = pattern(.18)[far]
        near = shape([(0, H), (0, GROUND - 4), (W // 2, GROUND - 12), (W, GROUND - 2), (W, H)])
        f[near] = pattern(.5)[near]
        for char, px, times in ((("*", 206, 2), ("*", 452, 2)), (("^", 210, 3), ("^", 456, 2)), (("W", 214, 2), ("%", 450, 2)))[k]:
            pic = art.cairo(char, times, night=char == "^")
            art.stamp(f, pic, px, GROUND - 4 - pic[0].shape[0])
        with pen(f) as d:
            d.rectangle((0, GROUND, W, H), 0); d.line((0, GROUND, W, GROUND), 1, 2)
        return f

    def _dish(self, f, up):
        """A 70-meter dish, tipped to look at angle up (radians)."""
        x, y = 104, 154
        with pen(f) as d:
            d.polygon([(x - 34, GROUND - 6), (x + 34, GROUND - 6), (x + 16, y + 12), (x - 16, y + 12)], 0, 1)
            for n in range(4):
                a, b = 34 - n * 4.6, 34 - (n + 1) * 4.6
                y0, y1 = GROUND - 6 - n * 18.5, GROUND - 6 - (n + 1) * 18.5
                d.line((x - a, y0, x + b, y1), 1); d.line((x + a, y0, x - b, y1), 1); d.line((x - b, y1, x + b, y1), 1)
            d.rectangle((x - 52, GROUND - 8, x + 52, GROUND + 0), 0, 1)
            p = craft.Pencil(d, x, y, 1, np.pi / 2 - up)
            p.poly((-12, 18), (12, 18), (22, 2), (-22, 2), fill=0)
            bowl = [(a, -14 * (a / 76) ** 2 * 2.1 + 6) for a in range(-76, 77, 8)]
            p.poly(*bowl, *[(a, .75 * b + 8) for a, b in reversed(bowl)], fill=1)
            p.poly(*bowl)
            p.ball(0, -24, 1)
            for a in (-44, 44):
                p.line((a, -6), (0, -62))
            p.poly((-7, -64), (7, -64), (4, -54), (-4, -54), fill=1)
            return p.at((0, -70))

    @staticmethod
    def _far(c):
        """The best thing to say about how far off it is, or who's listening."""
        if c["round_trip_s"] and c["round_trip_s"] > 20:
            return f"Hello and back: {span(c['round_trip_s'])}"
        if c["km"]:
            miles = c["km"] / 1.609344
            return f"{miles / 1e9:.1f} billion miles off" if miles > 1e9 else f"{miles / 1e6:,.0f} million miles off" if miles > 2e6 else f"{miles:,.0f} miles off"
        return f"{'Talking to' if c['up'] else 'Heard in'} {WHERE.get(c['site'], c['site'])}"

    def _call(self, k, t):
        c = self.calls[k]
        f = self.stills[k].copy()
        cx, cy = 372, 118
        tip = self._dish(f, np.radians(52))
        end = cx - 104, cy + 16
        with pen(f) as d:
            for on, back in ((c["up"], False), (c["down"], True)):       # rings of signal, along the way
                if not on:
                    continue
                for m in range(3):
                    go = (t * .4 + m / 3 + .15 * back) % 1
                    go = 1 - go if back else go
                    x, y = tip[0] + (end[0] - tip[0]) * go, tip[1] + (end[1] - tip[1]) * go
                    r = 9 + 13 * (1 - go if back else go)
                    a = np.degrees(np.arctan2(end[1] - tip[1], end[0] - tip[0])) + (180 if back else 0)
                    d.arc((x - r, y - r, x + r, y + r), a - 50, a + 50, 1, 3)
            craft.about(c["code"])[0](d, cx, cy + 4 * np.sin(t * .8), 1.5, t)
        self._thick(f, slice(0, GROUND - 40), slice(cx - 134, W))
        self.walker.draw(f, t, GROUND - 2, 0, W, EACH)
        with pen(f) as d:
            large(d, 14, GROUND + 4, c["craft"], W - 24, (36, 24), style="bold")
            large(d, 14, GROUND + 52, craft.about(c["code"])[1] if t < EACH / 2 else self._far(c), W - 24, (36, 24) if t >= EACH / 2 else (24,))
        return f

    @staticmethod
    def _thick(f, ys, xs):
        """Lines two dots wide, which show from across the room."""
        g = f[ys, xs]
        g[:, 1:] |= g[:, :-1].copy()
        g[1:] |= g[:-1].copy()

    def more(self, n, age):
        """The operator's screen: which dish, how far, and how fast it's coming in. For a Voyager, how long a hello takes."""
        if n >= len(self.calls):
            return self.far.more(n - len(self.calls), age)
        c, f = self.calls[n], black()
        facts = [("Dish", c["dish"].replace("DSS", "")), ("Place", c["site"])]
        if c["km"]:
            facts.append(("Miles", f"{c['km'] / 1.609344 / 1e6:,.1f} million" if c["km"] > 2e6 else f"{c['km'] / 1.609344:,.0f}"))
        if c["round_trip_s"]:
            facts.append(("Round trip", span(c["round_trip_s"])))
        if c["down"] and c["rate_bps"]:
            facts.append(("Bits/sec", f"{c['rate_bps']:,.0f}"))
        facts.append(("Signal", "both ways" if c["up"] and c["down"] else "sending" if c["up"] else "listening"))
        with pen(f) as d:
            d.rectangle((0, 0, W, 50), 1)
            large(d, 14, 3, c["craft"], W - 24, (36, 24), 0, style="bold")
            step = min(276 // len(facts), 60)
            for k, (what, value) in enumerate(facts[:6]):
                if age > .3 + k * .35:
                    words(d, 14, 66 + k * step, what, font(24, "New York")); large(d, W - 14, 60 + k * step, value, 320, (36, 24), align=1)
        return f
