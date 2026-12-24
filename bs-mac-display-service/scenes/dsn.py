"""Who NASA's Deep Space Network is talking to: a big dish, and whoever's on the line, with the signal going back and forth.

Dishes are at Goldstone in the Mojave, near Canberra and near Madrid, so one of them can always see any part of the sky."""
import numpy as np

import art
import craft
import feeds
import logos
from paint import black, pattern, pen, shape, words
from screen import H, W, font

FPS, EACH, MOST = 15, 7, 6
SITES = ("Goldstone", "Canberra", "Madrid")
GROUND = 262


def span(seconds):
    """How long a signal takes, in words."""
    if seconds >= 5400:
        return f"{seconds / 3600:.1f} hours"
    return f"{seconds / 60:.0f} minutes" if seconds >= 90 else f"{seconds:.1f} seconds"


def rate(bps):
    return f"{bps / 1e6:.1f} million bits/s" if bps >= 1e6 else f"{bps / 1e3:,.0f}K bits/s" if bps >= 1e4 else f"{bps:,.0f} bits/s"


class DSN:
    name, fps = "dsn", FPS
    seconds = EACH * MOST
    uses = needs = "deep_space_network",
    nothing = "nobody is calling from deep space right now."
    box, enter, title, splash = None, "barn door", "Deep Space Network", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("deep_space_network", sample)
        every = d["contacts"]
        # One of each craft, favorites and faraway ones first
        rank = {c: n for n, c in enumerate("VGR1 VGR2 NHPC JNO M20 MSL JWST SPP LUCY PSYC EURC MRO".split())}
        seen, pick = set(), []
        for c in sorted(every, key=lambda c: rank.get(c["code"], 99)):
            if c["craft"] not in seen:
                seen.add(c["craft"])
                pick.append(c)
        self.calls = pick[:MOST]
        self.frames = FPS * EACH * len(self.calls)
        self.count = {s: sum(c["site"] == s for c in every) for s in SITES}
        self.stills = [self._still(c) for c in self.calls]

    def _still(self, c):
        f = black()
        rng = np.random.default_rng(7)
        for x, y in zip(rng.integers(4, W - 4, 90), rng.integers(4, GROUND - 40, 90)):
            f[y, x] = True
        x = np.arange(W + 1)
        k = SITES.index(c["site"]) if c["site"] in SITES else 0
        hills = GROUND - 18 - np.array([14 * np.sin(x / 47) + 9 * np.sin(x / 21), 5 * np.sin(x / 60) + 3 * np.sin(x / 25), 16 * abs(np.sin(x / 70)) + 4 * np.sin(x / 17)][k])
        far = shape([(0, GROUND), *zip(x.tolist(), hills.tolist()), (W, GROUND)])
        f[far] = pattern(.18)[far]
        near = shape([(0, H), (0, GROUND - 4), (W // 2, GROUND - 12), (W, GROUND - 2), (W, H)])
        f[near] = pattern(.5)[near]
        for char, px, times in ((("*", 20, 2), ("*", 236, 1), ("*", 470, 1)), (("^", 210, 2), ("^", 14, 1), ("^", 480, 1)), (("W", 224, 1), ("1", 14, 1), ("%", 465, 1)))[k]:
            pic = art.cairo(char, times, night=char == "^")
            art.stamp(f, pic, px, GROUND - 4 - pic[0].shape[0])
        with pen(f) as d:
            d.rectangle((0, GROUND, W, H), 0); d.line((0, GROUND, W, GROUND), 1)
            words(d, 12, GROUND + 6, c["craft"], font(24, "New York", "bold"))
            words(d, 13, GROUND + 34, craft.about(c["code"])[1], font(12))
            words(d, 13, GROUND + 56, f"{c['dish'].replace('DSS', 'Dish ')}, {c['site']}", font(9, "Geneva"))
            facts = []
            if c["km"]:
                facts.append(("Distance", f"{c['km'] / 1.609344 / 1e6:,.1f} million mi" if c["km"] > 2e6 else f"{c['km'] / 1.609344:,.0f} mi"))
            if c["round_trip_s"]:
                facts.append(("There and back", span(c["round_trip_s"])))
            if c["down"] and c["rate_bps"]:
                facts.append(("Hearing", rate(c["rate_bps"])))
            facts.append(("Signal", "both ways" if c["up"] and c["down"] else "calling out" if c["up"] else "listening"))
            for n, (label, value) in enumerate(facts):
                words(d, 326, GROUND + 8 + n * 16, label, font(9, "Geneva")); words(d, W - 12, GROUND + 5 + n * 16, value, font(12), 1, 1)
            tab = 12                                        # which site, along the top
            for s in SITES:
                label = f"{s} {self.count[s]}"
                w = int(font(12).getlength(label)) + 16
                on = s == c["site"]
                d.rectangle((tab, 8, tab + w, 26), int(on), 1); words(d, tab + 8, 10, label, ink=int(not on))
                tab += w
        return f

    def _dish(self, f, up):
        """A 70-meter dish, tipped to look at angle up (radians)."""
        x, y = 112, 168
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

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        c, t = self.calls[k], i / FPS
        f = self.stills[k].copy()
        cx, cy = 384, 124
        tip = self._dish(f, np.radians(52))
        end = cx - 96, cy + 16
        with pen(f) as d:
            for on, back in ((c["up"], False), (c["down"], True)):       # rings of signal, along the way
                if not on:
                    continue
                for m in range(4):
                    go = ((n / FPS) * .4 + m / 4 + .12 * back) % 1
                    go = 1 - go if back else go
                    x, y = tip[0] + (end[0] - tip[0]) * go, tip[1] + (end[1] - tip[1]) * go
                    r = 7 + 9 * (1 - go if back else go)
                    side = 180 if back else 0
                    a = np.degrees(np.arctan2(end[1] - tip[1], end[0] - tip[0])) + side
                    d.arc((x - r, y - r, x + r, y + r), a - 50, a + 50, 1, 1 if back else 2)
            craft.about(c["code"])[0](d, cx, cy + 4 * np.sin(t * .8), 1.05, t)
        return f
