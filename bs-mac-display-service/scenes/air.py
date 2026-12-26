"""The air in New York and New Paltz: the view from here, with as much haze in it as there is out there. There's a canary, as they had in the mines.
Then the next few days.

A click shows the last three months, against what's usual at this time of year."""
import datetime as dt

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
from paint import black, large, pen, words
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS, EACH = 8, 12
FOOT = 292                                                  # where the strip along the bottom starts
WORDS = [(50, "Good"), (100, "Moderate"), (150, "Unhealthy for some"), (200, "Unhealthy"), (300, "Very unhealthy"), (9999, "Hazardous")]
THICK = [(0, .04), (50, .16), (100, .5), (150, 1.), (200, 1.7), (300, 3.), (500, 6.)]           # how thick the haze looks, by how bad the air is


def called(aqi):
    return next(w for most, w in WORDS if aqi <= most)


def _layer(paint):
    im = Image.new("1", (W, H), 0)
    paint(ImageDraw.Draw(im))
    return np.asarray(im).copy()


def _city():
    """Midtown from the Lower East Side: the far shore, the skyline, and the roofs nearby. Each is (how far off, where it is, lit windows at night)."""
    rng = np.random.default_rng(11)

    def far(d):
        x = 0
        while x < W:
            w = int(rng.integers(14, 34))
            d.rectangle((x, 236 - int(rng.integers(6, 30)), x + w, H), 1)
            x += w

    def skyline(d):
        x = -6
        while x < W:
            w, tall = int(rng.integers(18, 34)), int(rng.integers(34, 78))
            d.rectangle((x, 262 - tall, x + w - 2, H), 1)
            x += w
        for a, w, y in ((168, 44, 210), (174, 32, 170), (179, 22, 140), (185, 10, 126)):        # the Empire State Building
            d.rectangle((a, y, a + w, H), 1)
        d.line((190, 98, 190, 128), 1, 3)
        d.rectangle((286, 176, 314, H), 1); d.polygon([(287, 176), (313, 176), (306, 150), (300, 118), (294, 150)], 1)         # and Chrysler's
        d.rectangle((352, 166, 384, H), 1); d.polygon([(352, 166), (384, 166), (384, 148)], 1)         # and Citicorp's, with the slanted roof

    def roofs(d):
        for a, b, y in ((0, 74, 262), (74, 150, 250), (150, 236, 270), (236, 318, 256), (318, 404, 266), (404, W, 248)):
            d.rectangle((a, y, b, H), 1); d.rectangle((a - 2, y - 4, b + 2, y), 1)
        for x, y in ((100, 246), (440, 244)):               # water tanks
            d.line((x - 12, y, x - 9, y - 16), 1, 3); d.line((x + 12, y, x + 9, y - 16), 1, 3)
            d.rectangle((x - 14, y - 42, x + 14, y - 15), 1); d.polygon([(x - 17, y - 42), (x + 17, y - 42), (x, y - 56)], 1)
        d.line((262, 252, 262, 226), 1, 2); d.line((252, 230, 272, 230), 1, 2); d.line((255, 236, 269, 236), 1, 2)
    gy, gx = np.mgrid[:H, :W]
    out = []
    for away, paint, every in ((3.4, far, 0), (2., skyline, 6), (.45, roofs, 14)):
        shape = _layer(paint)
        lit = np.zeros_like(shape)
        if every:
            on = rng.random((H // every + 1, W // every + 1)) < .34
            lit = shape & on[gy // every, gx // every] & (gy % every < every // 2) & (gx % every < every // 3 + 1) & np.roll(shape, every, 0)
        out.append((away, shape, lit))
    return out


def _country():
    """New Paltz: the Shawangunk Ridge with its tower, the woods, and a field with somebody in it."""
    rng = np.random.default_rng(4)
    gx = lambda x: (x - 250) * W / 262

    def ridge(d):
        d.polygon([(gx(x), 178 + (y - 64) * 1.35) for x, y in ((250, 108), (276, 92), (300, 88), (318, 74), (338, 72), (352, 64), (366, 66), (380, 82), (410, 86), (440, 98), (476, 100), (W, 112), (W, 260), (250, 260))], 1)
        x = gx(357)
        d.rectangle((x - 7, 152, x + 7, 186), 1); d.polygon([(x - 12, 153), (x + 12, 153), (x, 136)], 1)

    def woods(d):
        for x in range(-10, W + 20, 13):
            r, y = int(rng.integers(10, 19)), 246 + int(rng.integers(-5, 6))
            d.ellipse((x - r, y - r, x + r, y + r), 1)
        d.rectangle((0, 246, W, H), 1)

    def field(d):
        d.polygon([(0, 274), (120, 266), (300, 270), (W, 262), (W, H), (0, H)], 1)
        d.polygon([(34, 268), (34, 232), (44, 216), (64, 206), (84, 216), (94, 232), (94, 268)], 1); d.rectangle((102, 210, 118, 268), 1); d.pieslice((102, 201, 118, 219), 180, 360, 1)
        for x in range(150, W, 30):
            d.line((x, 270, x, 250), 1, 3)
        d.line((146, 255, W, 255), 1, 2); d.line((146, 263, W, 263), 1, 2)
    out = [(away, _layer(paint), np.zeros((H, W), bool)) for away, paint in ((3., ridge), (1.5, woods), (.4, field))]
    lit = out[2][2]
    lit[236:246, 58:70] = True
    return out


BIRD = 60


def _bird(state):
    """The canary, BIRD dots wide. 0 and 1: singing. 2: sitting. 3: hunched up. 4: on its back."""
    big = lambda p: [(x * 1.5, y * 1.5) for x, y in p]
    down = 5 * (state == 3)

    def paint(s, l):
        oval = lambda a, b, c, d, ink=1: s([(a * 1.5, b * 1.5), (c * 1.5, d * 1.5)], ink, "ellipse")
        oval(6, 14, 28, 34); oval(18, 5 + down, 33, 20 + down)
        s(big([(9, 22), (0, 34), (4, 36), (14, 31)]), 1)
        if state == 1:
            s(big([(31, 9), (39, 5), (32, 12)]), 1); s(big([(31, 13), (38, 15), (31, 16)]), 1)
        else:
            s(big([(31, 10 + down), (38, 13 + down * 1.2), (31, 15 + down)]), 1)
        if state == 4:
            l(big([(24, 8), (29, 13)]), 0, 3); l(big([(29, 8), (24, 13)]), 0, 3)
        elif state == 3:
            l(big([(24, 16), (29, 16)]), 0, 3)
        else:
            oval(25, 9, 28, 12, 0)
        l(big([(11, 20), (17, 28), (24, 25)]), 0, 3)
        l(big([(15, 33), (15, 39)]), 1, 3); l(big([(21, 33), (21, 39)]), 1, 3)
    return art._draw(BIRD, BIRD, paint)


class Air(Slides):
    name, fps = "air", FPS
    uses = needs = "air_quality",
    box, enter, title = None, "iris", "Air"
    loading = "Taking a deep breath\u2026", art.bigger(icons.CANARY)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("air_quality", sample, when)
        self.places = d["places"]
        self.hour = dt.datetime.fromtimestamp(when or self.time).hour if when or not sample else 13
        self.views = {"New York": _city(), "New Paltz": _country()}
        rng = np.random.default_rng(8)                      # the haze has drifts in it, which go by
        x, y = np.arange(2 * W) / (2 * W) * 2 * np.pi, np.arange(H)[:, None]
        self.drift = sum(np.sin(x * k + y / rng.uniform(16, 40) + rng.uniform(0, 6)) for k in (2, 3, 5, 9)) / 4
        self.birds = [_bird(k) for k in range(5)]
        self.lay_out([lambda t, p=p: self._view(p, t) for p in self.places] + [self._ahead] * all(len(p["ahead"]) > 1 for p in self.places), EACH)

    # -- the view ---------------------------------------------------------------

    def _view(self, p, t):
        aqi, night = p["aqi"], not 7 <= self.hour < 17
        thick = np.interp(aqi, *zip(*THICK))
        sky, haze = (.03, .34) if night else (1., .72)
        by = int(t * 14) % (2 * W)
        drift = 1 + .45 * np.concatenate([self.drift, self.drift], 1)[:, by:by + W] * min(thick * 2, 1)
        low = np.clip((np.arange(H)[:, None] - 40) / 190, 0, 1)                                 # it lies low
        light = sky + (haze - sky) * (1 - np.exp(-thick * 1.6 * low * drift))
        for away, shape, lit in self.views[p["name"]]:
            clear = np.exp(-thick * away * drift)
            light = np.where(shape, haze * (1 - clear) + (lit * clear * (.95 if night else .25)), light)
        f = bayer(np.clip(light, 0, 1))
        if not night:
            f[light > .97] = True
        elif thick < .5:
            f[self._stars()] = True
        if p["name"] == "New Paltz":                        # somebody's in the field
            cow = art.cairo("z", 1)
            art.stamp(f, cow, 330 + round(8 * np.sin(t / 3)), 238)
        self._cage(f, aqi, t)
        ink = int(night)
        g, m = black(), black()
        with pen(g) as d:
            words(d, 14, 4, p["name"], font(36, "New York"))
            wide = large(d, 12, 34, str(aqi), 220, (96, 72), style="bold")
        for a, b in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (1, -1), (-1, 1)):
            m |= np.roll(g, (a, b), (0, 1))
        f[m] = not ink; f[g] = ink
        f[FOOT:] = False
        with pen(f) as d:
            d.line((0, FOOT, W, FOOT), 1, 3)
            says = [called(aqi)]
            usual, worst = p["usual"], p["ahead"][0][1] if p["ahead"] else aqi
            if usual:
                says.append("Cleaner than usual" if worst < usual["median"] * .8 else "Worse than usual" if worst > usual["median"] * 1.25 else "About as usual")
            if aqi > 50 and p["mostly"]:
                says.append(f"Mostly {p['mostly']}")
            large(d, W / 2, FOOT + 5, says[int(t // 4) % len(says)], W - 20, (36, 24), align=.5, style="bold" if t % (4 * len(says)) < 4 else "")
        return f

    @staticmethod
    def _stars():
        s, rng = black(), np.random.default_rng(2)
        s[rng.integers(4, 110, 40), rng.integers(4, W - 4, 40)] = True
        return s

    def _cage(self, f, aqi, t):
        """The canary. It sings while the air's good."""
        x, y, w, h = 392, 0, 100, 150
        state = (0, 1)[int(t * 4) % 2 if t % 3 < 1.8 else 0] if aqi <= 50 else 2 if aqi <= 100 else 3 if aqi <= 150 else 4
        g, m = black(), black()
        with pen(m) as d:
            d.line((x + w / 2, 0, x + w / 2, 30), 1, 7); d.pieslice((x - 4, 22, x + w + 4, 130), 180, 360, 1); d.rectangle((x - 4, 76, x + w + 4, h + 4), 1)
        with pen(g) as d:
            d.line((x + w / 2, 0, x + w / 2, 27), 1, 3)
            d.arc((x, 26, x + w, 126), 180, 360, 1, 4)
            for k in range(1, 6):                           # its bars
                q = x + w * k / 6
                d.line([(x + w / 2, 27), (x + w / 2 + (q - x - w / 2) * .8, 42), (q, 76), (q, h - 12)], 1, 1)
            d.line((x + 1, 76, x + 1, h - 10), 1, 4); d.line((x + w - 2, 76, x + w - 2, h - 10), 1, 4)
            d.line((x, 78, x + w, 78), 1, 3); d.rectangle((x - 3, h - 12, x + w + 3, h), 1)
        f[m] = False
        f |= g
        ink, mask = self.birds[state]
        hop = round(2 * abs(np.sin(t * 5))) if state == 1 else 0
        if state == 4:
            ink, mask, at = ink[::-1], mask[::-1], h - 12 - BIRD + 6
        else:
            at = 121 - BIRD
            with pen(f) as d:
                d.rectangle((x + 8, 119, x + w - 8, 122), 1)
        body = np.pad(mask, 2)
        dark = body | np.roll(body, 2, 0) | np.roll(body, -2, 0) | np.roll(body, 2, 1) | np.roll(body, -2, 1)
        art.stamp(f, (np.pad(ink, 2), dark), x + 18, at - 2 - hop)
        if state < 2:                                       # notes
            for k in range(3):
                p = (t * .7 + k / 3) % 1
                if t % 3 < 2.4:
                    self._note(f, round(x - 6 - p * 56), round(74 - 34 * p + 7 * np.sin(p * 9 + k)))

    @staticmethod
    def _note(f, x, y):
        for dx, dy, ink in ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, 1)):
            with pen(f) as d:
                d.ellipse((x + dx - 5, y + dy + 9, x + dx + 2, y + dy + 14), ink)
                d.line((x + dx + 2, y + dy + 11, x + dx + 2, y + dy - 4), ink, 2); d.line((x + dx + 2, y + dy - 4, x + dx + 9, y + dy), ink, 2)

    # -- the next few days ------------------------------------------------------

    def _ahead(self, t):
        f = black()
        days = min(len(p["ahead"]) for p in self.places)
        days = min(days, 3)
        with pen(f) as d:
            words(d, 14, 6, "The next few days", font(36, "New York", "bold"))
            d.line((0, 58, W, 58), 1, 3)
            for k in range(days):
                day = dt.date.fromisoformat(self.places[0]["ahead"][k][0])
                words(d, 222 + k * 112, 64, "Today" if k == 0 else f"{day:%a}", font(24, "New York"), 1, .5)
            for r, p in enumerate(self.places):
                y = 100 + r * 122
                first, *rest = p["name"].split()
                words(d, 14, y + 8, first, font(36, "New York")); words(d, 14, y + 46, " ".join(rest), font(36, "New York"))
                for k in range(days):
                    if t < .3 + k * .5:
                        continue
                    a, x = p["ahead"][k][1], 222 + k * 112
                    bad = a > 100
                    if bad:                                 # these are the ones to know about
                        d.rounded_rectangle((x - 52, y + 2, x + 52, y + 94), 8, 1)
                    large(d, x, y + 6, str(a), 100, (48, 36), int(not bad), .5, style="bold")
                    word = {"Unhealthy for some": "bad for some", "Very unhealthy": "very bad", "Unhealthy": "bad", "Hazardous": "terrible"}.get(called(a), called(a).lower())
                    large(d, x, y + 64, word, 100, (18, 14), int(not bad), .5)
                if r == 0:
                    d.line((14, y + 106, W - 14, y + 106), 1, 1)
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        return self._months(self.places[n], age) if n < len(self.places) else None

    def _months(self, p, t):
        """The worst of each day, for three months. The dashes are what's usual at this time of year."""
        f, days = black(), p["days"]
        top, foot = 112, 298
        most = max(max(a for _, a in days), 110)
        there = lambda a: foot - a / most * (foot - top)
        wide = (W - 8) / len(days)
        n = min(int(len(days) * t / 2), len(days))
        shade = black()
        with pen(f) as d, pen(shade) as e:
            for k, (_, a) in enumerate(days[:n]):
                x = 4 + k * wide
                (d if a > 100 else e).rectangle((x, there(a), x + wide - 2, foot), 1)
        f |= shade & bayer(np.full((H, W), .5))
        with pen(f) as d:
            worst = max(days, key=lambda v: v[1])
            day = dt.date.fromisoformat(worst[0])
            words(d, 14, 6, p["name"], font(36, "New York"))
            large(d, 14, 48, f"Worst: {worst[1]}, {day:%B} {day.day}", W - 28, (36, 24), style="bold")
            if p["usual"]:
                y = there(p["usual"]["median"])
                for a in range(0, W, 24):
                    d.line((a, y, a + 12, y), 0, 7); d.line((a + 1, y, a + 11, y), 1, 3)
                name = f"usual: {p['usual']['median']}"
                long = font(24, "New York").getlength(name)
                d.rectangle((8, y - 32, 20 + long, y - 6), 0); words(d, 14, y - 34, name, font(24, "New York"))
            d.line((0, foot, W, foot), 1, 3)
            words(d, 12, 304, f"{dt.date.fromisoformat(days[0][0]):%B}", font(24, "New York")); words(d, W - 12, 304, "today", font(24, "New York"), 1, 1)
        return f
