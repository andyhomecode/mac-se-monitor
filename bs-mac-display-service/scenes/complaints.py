"""What the neighbors told 311 this month, as phone messages: While You Were Out."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import ago, black, lines, pattern, pen, words
from screen import H, W, bayer, font

FPS, EACH, MOST = 15, 5, 7
SLIP_W, SLIP_H = 232, 292
SAYS = {"Rodent": "Someone met a rat", "Noise - Residential": "It's the neighbors", "Noise - Street/Sidewalk": "It's the street", "Noise - Commercial": "It's the bar",
        "Noise - Vehicle": "It's a car", "Noise - Park": "It's the park", "Noise - Helicopter": "It's a helicopter", "Illegal Parking": "It's in the way",
        "Animal in a Park": "It's loose", "Illegal Animal Kept as Pet": "It's not a dog", "Drinking": "They've had a few", "Graffiti": "It's art, or it isn't"}
PICTURES = (("Noise", "&"), ("Rodent", "z"), ("Parking", "l"), ("Food", "5"), ("Drinking", "4"), ("Animal", "c"), ("Graffiti", "j"), ("Dirty", "\\"), ("Dumping", "_"),
            ("Bike", "e"), ("Taxi", "l"), ("Fireworks", "u"), ("Smoking", "|"), ("Vendor", "!"), ("Poison Ivy", "w"), ("Bees", "d"), ("Mosq", "d"), ("Vehicle", "l"), ("Dining", "6"))


class Complaints:
    name, fps, seconds, frames = "complaints", FPS, EACH * MOST, FPS * EACH * MOST
    uses = needs = "complaints",
    nothing = "nobody has complained about anything. Sorry!"
    box, enter, title = None, "wipe", "311"
    loading = "Please hold\u2026", art.bigger(icons.PHONE)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("complaints", sample)
        rng = np.random.default_rng(int(self.time) // 3600)
        every = d["complaints"]
        some = [every[k] for k in rng.permutation(len(every))[:MOST]]
        self.slips = [self._slip(c) for c in some]
        self.frames = FPS * EACH * len(some)
        self.at = [(int(rng.integers(20, 150)), int(rng.integers(8, 42))) for _ in some]
        self.at[0] = 84, 24
        f = self.desk = black()
        gy, gx = np.mgrid[0:H, 0:W]
        f[:] = bayer(.13 + .05 * np.sin(gy / 3. + 2 * np.sin(gx / 60)) + .04 * np.sin(gy / 13), 4)               # a wooden desk
        self._phone(f)
        with pen(f) as p:
            p.rectangle((398, 14, 500, 70), 0, 1)
            words(p, 449, 18, "311", font(24, "New York", "bold"), 1, .5); words(p, 449, 46, f"{sum(c['calls'] for c in every):,} calls", font(9, "Geneva"), 1, .5)
            words(p, 449, 57, f"in {d['days']} days", font(9, "Geneva"), 1, .5)

    def _phone(self, f):
        """A push-button phone, from above."""
        with pen(f) as d:
            d.rounded_rectangle((398, 88, 500, 326), 10, 0, 1)
            d.rounded_rectangle((404, 98, 430, 316), 12, 1); d.rounded_rectangle((409, 134, 425, 280), 6, 0, 1)
            for n, c in enumerate("123456789*0#"):
                x, y = 439 + n % 3 * 19, 170 + n // 3 * 24
                d.rounded_rectangle((x, y, x + 15, y + 17), 3, 1); words(d, x + 8, y + 3, c, font(9, "Geneva"), 0, .5)
            d.rectangle((440, 104, 491, 154), None, 1)
            for y in range(110, 150, 8):
                d.line((445, y, 486, y), 1)
            for n in range(5):
                d.rectangle((440 + n * 11, 280, 446 + n * 11, 288), None, 1)
            d.line((416, 326, 416, 341), 1, 3)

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

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        f = self.desk.copy()
        for m in range(max(k - 3, 0), k + 1):
            x, y = self.at[m]
            if m == k:                                      # it lands from above
                go = min(n / 7, 1)
                y = int(y - (1 - go) ** 2 * 340)
            f[max(y + 4, 0):max(y + SLIP_H + 4, 0), x + 4:x + SLIP_W + 4] &= pattern(.05)[max(y + 4, 0):max(y + SLIP_H + 4, 0), x + 4:x + SLIP_W + 4]
            art.stamp(f, (self.slips[m], np.ones_like(self.slips[m])), x, y)
        ring = n > FPS * EACH - 10 and n // 2 % 2           # the phone, about the next one
        return np.vstack([f[:88], np.hstack([f[88:, :398], np.roll(f[88:, 398:], 2, 1)])]) if ring else f
