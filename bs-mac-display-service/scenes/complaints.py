"""What the neighbors told 311 this month, as phone messages: While You Were Out. A click turns one over."""
import numpy as np

import art
import feeds
import logos
import macui
from paint import ago, black, large, paragraph, pattern, pen, shape, words
from screen import H, W, bayer, font

FPS, EACH, MOST = 15, 6, 7
PHONE = 392, 98                                             # where it is on the desk
SLIP_W, SLIP_H = 376, 308
SAYS = {"Rodent": "Someone met a rat", "Noise - Residential": "It's the neighbors", "Noise - Street/Sidewalk": "It's the street", "Noise - Commercial": "It's the bar",
        "Noise - Vehicle": "It's a car", "Noise - Park": "It's the park", "Noise - Helicopter": "It's a helicopter", "Illegal Parking": "It's in the way",
        "Animal in a Park": "It's loose", "Illegal Animal Kept as Pet": "It's not a dog", "Drinking": "They've had a few", "Graffiti": "It's art, or it isn't"}
PICTURES = (("Noise", "&"), ("Rodent", "z"), ("Parking", "l"), ("Food", "5"), ("Drinking", "4"), ("Animal", "c"), ("Graffiti", "j"), ("Dirty", "\\"), ("Dumping", "_"),
            ("Bike", "e"), ("Taxi", "l"), ("Fireworks", "u"), ("Smoking", "|"), ("Vendor", "!"), ("Poison Ivy", "w"), ("Bees", "d"), ("Mosq", "d"), ("Vehicle", "l"), ("Dining", "6"))


def phone(f, x, y, shown="", key=None):
    """The Calculator desk accessory, if it had been a telephone. key: the one being pressed."""
    small, chicago = font(9, "Geneva"), font(12)
    w, top = 107, y + 30
    with pen(f) as d:
        d.rounded_rectangle((x + 3, top + 3, x + w + 3, y + 235), 7, 0)
        d.rounded_rectangle((x, top, x + w, y + 232), 7, 1, 0)
    body = shape((x + 1, top + 17, x + w - 1, y + 231), "rounded_rectangle", 6)
    body = body[:f.shape[0], :f.shape[1]]
    f[body] = pattern(.5)[:f.shape[0], :f.shape[1]][body]
    with pen(f) as d:
        d.rounded_rectangle((x, top, x + w, y + 232), 7, None, 0)
        d.rounded_rectangle((x, top, x + w, top + 24), 7, 0); d.rectangle((x + 1, top + 18, x + w - 1, top + 24), 0)
        words(d, x + w / 2 + 6, top + 8, "Telephone", chicago, 1, .5); d.rectangle((x + 7, top + 9, x + 17, top + 19), 0, 1)
        d.rectangle((x + 7, top + 32, x + w - 7, top + 51), 1, 0); words(d, x + w - 12, top + 34, shown, chicago, 0, 1)
        for n, c in enumerate("123456789*0#"):
            kx, ky = x + 7 + n % 3 * 33, top + 58 + n // 3 * 28
            d.rectangle((kx + 2, ky + 2, kx + 29, ky + 24), 0); d.rectangle((kx, ky, kx + 27, ky + 22), int(c != key), 0)
            words(d, kx + 14, ky + 5, c, chicago, int(c == key), .5)
        d.rectangle((x + 9, top + 173, x + w - 6, top + 195), 0); d.rectangle((x + 7, top + 171, x + w - 8, top + 193), 1, 0)
        words(d, x + w / 2, top + 176, "Hang Up", chicago, 0, .5)
        # The receiver, lying across the top
        for grow, ink in ((2, 1), (0, 0)):
            d.rounded_rectangle((x - 6 - grow, y + 2 - grow, x + w + 6 + grow, y + 16 + grow), 8, ink)
            for a in (x - 8, x + w - 20):
                d.rounded_rectangle((a - grow, y + 6 - grow, a + 28 + grow, y + 31 + grow), 6, ink)
        d.line((x + 6, y + 6, x + w - 6, y + 6), 1)


def _long(hours):
    """How long, about: 40 minutes, 6 hours, 3 days"""
    n, what = (hours * 60, "minute") if hours < .95 else (hours, "hour") if hours < 36 else (hours / 24, "day")
    n = round(n)
    return what if n == 1 else f"{n} {what}s"


def dial(t):
    """The splash screen: the city's seal, and somebody calling 3-1-1."""
    f = np.ones((264, 400), bool)
    seal = logos.picture("nyc")
    f[8:8 + seal.shape[0], 14:14 + seal.shape[1]] = ~seal
    presses = (.7, "3"), (1.25, "1"), (1.8, "1")
    key = next((c for at, c in presses if at <= t < at + .25), None)
    phone(f, 270, 12, "".join(c for at, c in presses if t >= at), key)
    spots = {c: (270 + 7 + n % 3 * 33 + 15, 12 + 30 + 58 + n // 3 * 28 + 12) for n, c in enumerate("123")}
    at = macui.glide((350, 240), spots["3"], t / .6) if t < .95 else macui.glide(spots["3"], spots["1"], (t - .95) / .25)
    art.stamp(f, art.POINTER, *at)
    return f, np.ones_like(f)


class Complaints:
    name, fps, seconds, frames = "complaints", FPS, EACH * MOST, FPS * EACH * MOST
    turns = True
    uses = needs = "complaints",
    nothing = "nobody has complained about anything. Sorry!"
    box, enter, title = None, "wipe", "311"
    splash, splash_for = staticmethod(dial), 2.9

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("complaints", sample)
        rng = np.random.default_rng(int(self.time) // 3600)
        every, self.days = d["complaints"], d["days"]
        some = self.some = [every[k] for k in rng.permutation(len(every))[:MOST]]
        self.every, self.slip_for = sorted(every, key=lambda c: -c["calls"]), {}
        self.slips = [self._slip(c) for c in some]
        self.frames = FPS * EACH * len(some)
        self.at = [(int(rng.integers(6, 26)), int(rng.integers(6, 26))) for _ in some]
        f = self.desk = black()
        gy, gx = np.mgrid[0:H, 0:W]
        f[:] = bayer(.13 + .05 * np.sin(gy / 3. + 2 * np.sin(gx / 60)) + .04 * np.sin(gy / 13), 4)               # a wooden desk
        phone(f, *PHONE, "311")
        with pen(f) as p:
            p.rectangle((398, 14, 500, 70), 0, 1)
            words(p, 449, 12, "311", font(48, "New York", "bold"), 1, .5)

    def _slip(self, c):
        """The pink slip (it's white here)."""
        f = np.ones((SLIP_H, SLIP_W), bool)
        kind = c["kind"].replace("Noise - ", "Noise: ").replace("/", " / ")
        what = c["what"].replace("/", " / ") or kind
        say = SAYS.get(c["kind"]) or (kind if c["what"] else "")
        with pen(f) as d:
            d.rectangle((0, 0, SLIP_W - 1, SLIP_H - 1), None, 0)
            d.rectangle((6, 6, SLIP_W - 7, 42), 0); words(d, SLIP_W / 2, 8, "While You Were Out", font(24, "New York", "bold"), 1, .5)
            y = paragraph(d, 14, 48, what, SLIP_W - 28, 116, (48, 36, 24), 0)
            if say:
                large(d, 14, max(y + 2, 130) if y < 150 else y, say, SLIP_W - 28, (24, 18), 0)
            d.line((6, 206, SLIP_W - 7, 206), 0, 2)
            words(d, 14, 212, f"{c['calls']} call{'s' * (c['calls'] != 1)}", font(36, "New York", "bold"), 0)
            x, y = 16, 268                                  # the box that's checked
            d.rectangle((x, y, x + 18, y + 18), 1, 0, 2); d.line((x + 1, y, x + 20, y + 18), 0, 4); d.line((x + 20, y - 4, x, y + 18), 0, 4)
            words(d, x + 32, 259, "Wants it to stop" if "Noise" in kind else "Will call again" if c["calls"] > 4 else "Please call", font(24, "New York"), 0)
        ink, mask = art.fitted(next((ch for key, ch in PICTURES if key in c["kind"]), "S"), 100, 88)
        art.stamp(f, (ink, mask), SLIP_W - 14 - ink.shape[1], 212 + (88 - ink.shape[0]) // 2)
        return f

    def _back(self, n):
        """What's on the back of the slip."""
        c = self.every[n]
        f = np.ones((SLIP_H, SLIP_W), bool)
        hours = self.days * 24 / max(c["calls"], 1)
        often = "They only called once." if c["calls"] == 1 else f"That\u2019s a call every {_long(hours)}."
        with pen(f) as d:
            d.rectangle((0, 0, SLIP_W - 1, SLIP_H - 1), None, 0)
            y = paragraph(d, 14, 12, often, SLIP_W - 28, 90, (36,), 0)
            y = paragraph(d, 14, y + 12, f"The last one was {ago(c['last'], self.time).replace('1 day ago', 'yesterday')}.", SLIP_W - 28, 90, (36,), 0)
            words(d, 14, SLIP_H - 40, f"No. {n + 1} of {len(self.every)} complaints", font(24, "New York"), 0)
        return f

    @staticmethod
    def _lay(f, slip, x, y):
        """A slip on the desk, and its shadow."""
        under = np.s_[max(y + 4, 0):max(y + SLIP_H + 4, 0), x + 4:x + slip.shape[1] + 4]
        f[under] &= pattern(.05)[under]
        art.stamp(f, (slip, np.ones_like(slip)), x, y)

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        f = self.desk.copy()
        for m in range(max(k - 3, 0), k + 1):
            x, y = self.at[m]
            if m == k:                                      # it lands from above
                go = min(n / 7, 1)
                y = int(y - (1 - go) ** 2 * 340)
            self._lay(f, self.slips[m], x, y)
        ring = n > FPS * EACH - 10 and n // 2 % 2           # the phone, about the next one
        return np.vstack([f[:92], np.hstack([f[92:, :380], np.roll(f[92:, 380:], 2, 1)])]) if ring else f

    # -- by hand: every complaint there is, the most calls first --------------------

    paged, settle = True, None

    def stops(self):
        return len(self.every)

    def first_stop(self, i):
        return self.every.index(self.some[i // (FPS * EACH)])

    def pick(self, n, opened, t, age):
        f = self.desk.copy()
        for m in (n - 1, n):
            if m not in self.slip_for:
                self.slip_for[m] = self._slip(self.every[m])
            slip, x, y = self.slip_for[m], 16 + m * 37 % 20 - 10, 16 + m * 23 % 20 - 10
            if m == n and opened:                           # it turns over
                c = np.cos(np.pi * min(age / .5, 1))
                slip = slip if c > 0 else self._back(n)
                wide = max(round(abs(c) * SLIP_W), 4)
                slip, x = slip[:, np.arange(wide) * SLIP_W // wide], x + (SLIP_W - wide) // 2
            elif m == n:
                y = int(y - (1 - min(age * 4, 1)) ** 2 * 340)
            self._lay(f, slip, x, y)
        return f
