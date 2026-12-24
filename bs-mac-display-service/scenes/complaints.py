"""What the neighbors told 311 this month, as phone messages: While You Were Out."""
import datetime as dt

import numpy as np

import art
import feeds
import logos
import macui
from paint import ago, black, lines, pattern, pen, shape, words
from screen import H, W, bayer, font

FPS, EACH, MOST = 15, 5, 7
PHONE = 392, 98                                             # where it is on the desk
SLIP_W, SLIP_H = 232, 292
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
    uses = needs = "complaints",
    nothing = "nobody has complained about anything. Sorry!"
    box, enter, title = None, "wipe", "311"
    splash, splash_for = staticmethod(dial), 2.9

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("complaints", sample)
        rng = np.random.default_rng(int(self.time) // 3600)
        every = d["complaints"]
        some = self.some = [every[k] for k in rng.permutation(len(every))[:MOST]]
        self.every, self.slip_for = sorted(every, key=lambda c: -c["calls"]), {}
        self.slips = [self._slip(c) for c in some]
        self.frames = FPS * EACH * len(some)
        self.at = [(int(rng.integers(20, 150)), int(rng.integers(8, 42))) for _ in some]
        self.at[0] = 84, 24
        f = self.desk = black()
        gy, gx = np.mgrid[0:H, 0:W]
        f[:] = bayer(.13 + .05 * np.sin(gy / 3. + 2 * np.sin(gx / 60)) + .04 * np.sin(gy / 13), 4)               # a wooden desk
        phone(f, *PHONE, "311")
        with pen(f) as p:
            p.rectangle((398, 14, 500, 70), 0, 1)
            words(p, 449, 18, "311", font(24, "New York", "bold"), 1, .5); words(p, 449, 46, f"{sum(c['calls'] for c in every):,} calls", font(9, "Geneva"), 1, .5)
            words(p, 449, 57, f"in {d['days']} days", font(9, "Geneva"), 1, .5)

    def _slip(self, c):
        """The pink slip (it's white here)."""
        f = np.ones((SLIP_H, SLIP_W), bool)
        small, chicago = font(9, "Geneva"), font(12)
        t = dt.datetime.fromtimestamp(c["last"])
        pic = next((ch for key, ch in PICTURES if key in c["kind"]), "S")
        with pen(f) as d:
            d.rectangle((0, 0, SLIP_W - 1, SLIP_H - 1), None, 0)
            d.rectangle((6, 6, SLIP_W - 7, 32), 0); words(d, SLIP_W / 2, 8, "While You Were Out", font(18, "New York", "bold"), 1, .5)
            hand = font(14, "New York")
            for y, label, value in ((40, "To", "Andy"), (62, "Date", f"{t:%a %b %-d}"), (84, "M", "A neighbor"), (106, "Of", "the Lower East Side")):
                words(d, 10, y + 4, label, small, 0); d.line((38, y + 16, SLIP_W - 10, y + 16), 0); words(d, 44, y, value, hand, 0)
            words(d, 150, 66, "Time", small, 0); words(d, 178, 62, f"{t:%-I:%M}", hand, 0)
            for n, (label, on) in enumerate((("Telephoned", True), ("Please call", False), ("Wants it to stop", True), ("Will call again", c["calls"] > 4))):
                x, y = 12 + n % 2 * 102, 132 + n // 2 * 18
                d.rectangle((x, y, x + 8, y + 8), 1, 0); words(d, x + 13, y - 1, label, small, 0)
                if on:
                    d.line((x, y, x + 10, y + 9), 0, 2); d.line((x + 10, y - 3, x, y + 9), 0, 2)
            d.line((6, 168, SLIP_W - 7, 168), 0); words(d, 10, 171, "Message", small, 0)
            kind = c["kind"].replace("Noise - ", "Noise: ")
            y = lines(d, 12, 184, 168, (c["what"] or kind).replace("/", " / "), font(18, "New York", "bold"), 0, 3, 21)
            if c["what"]:
                y = lines(d, 12, y + 2, 170, kind, chicago, 0, 1)
            say = SAYS.get(c["kind"])
            if say and y < 256:
                words(d, 12, y + 1, say, small, 0)
            words(d, 12, SLIP_H - 18, f"{c['calls']} call{'s' * (c['calls'] != 1)}, the last one {ago(c['last'], self.time)}", small, 0)
        ink, mask = art.cairo(pic, 2)
        art.stamp(f, (ink, mask), SLIP_W - 12 - ink.shape[1], 190)
        return f

    @staticmethod
    def _lay(f, slip, x, y):
        """A slip on the desk, and its shadow."""
        under = np.s_[max(y + 4, 0):max(y + SLIP_H + 4, 0), x + 4:x + SLIP_W + 4]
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

    paged = flat = True

    def stops(self):
        return len(self.every)

    def first_stop(self, i):
        return self.every.index(self.some[i // (FPS * EACH)])

    def pick(self, n, opened, t, age):
        f = self.desk.copy()
        for m in (n - 1, n):
            if m not in self.slip_for:
                self.slip_for[m] = self._slip(self.every[m])
            slip, x, y = self.slip_for[m], 84 + m * 37 % 60 - 30, 24 + m * 23 % 24 - 10
            if m == n:
                y = int(y - (1 - min(age * 4, 1)) ** 2 * 340)
            self._lay(f, slip, x, y)
        with pen(f) as d:
            d.rectangle((398, 74, 500, 88), 0); words(d, 449, 76, f"{n + 1} of {len(self.every)}", font(9, "Geneva"), 1, .5)
        return f
