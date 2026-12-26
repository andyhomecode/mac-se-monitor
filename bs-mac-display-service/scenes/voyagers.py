"""The two Voyagers, the farthest things anyone ever made. The odometer runs.

Each one and its miles, how long a hello takes to get there, and where they are on a ruler with the planets, to scale.
The stars behind each are the real ones, in the direction it is from here. A click plays the golden record."""
import datetime as dt

import numpy as np

import craft
import feeds
import logos
import sky
from paint import black, lines, pen, words
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 15, 8
WHERE = {"Voyager 1": (258.0, 12.2), "Voyager 2": (301.5, -59.3)}                  # right ascension and declination
PLANETS = (("Earth", 1), ("Jupiter", 5.2), ("Saturn", 9.6), ("Uranus", 19.2), ("Neptune", 30.1), ("Pluto", 39.5))
RECORD = ("\u201cHello from the children of planet Earth.\u201d", "Whales, singing.", "Bach. A lot of Bach.", "Chuck Berry: Johnny B. Goode.", "Hello in 55 languages.")


class Voyagers(Slides):
    name, fps = "voyagers", FPS
    short, extra_for = (0, 2), 20                            # the record takes that long
    uses = needs = "voyagers",
    box, enter, title, splash = None, "iris", "Voyagers", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("voyagers", sample)
        now = dt.datetime.now().timestamp()
        self.craft = [dict(c, miles=c["miles"] + c["miles_a_second"] * (now - at)) for c in d["craft"]]
        self.skies = [self._sky(c) for c in self.craft]
        slides = []
        for k in range(len(self.craft)):
            slides += [lambda t, k=k: self._miles(k, t), lambda t, k=k: self._hello(k, t)]
        self.lay_out([*slides, self._ruler], EACH)

    @staticmethod
    def _sky(c):
        f = black()
        x, y, mag = sky.around(*WHERE[c["name"]], 256, 130, 7, 5.0)
        keep = y < 250
        sky.draw(f, x[keep], y[keep], mag[keep])
        return f

    def _craft(self, f, x, y, s, t):
        """Drawn with lines two dots wide."""
        g = black()
        with pen(g) as d:
            craft.voyager(d, x, y + 4 * np.sin(t * .7), s, t)
        fat = g.copy()
        fat[1:] |= g[:-1]; fat[:, 1:] |= fat[:, :-1].copy()
        f |= fat

    def _miles(self, k, t):
        c, f = self.craft[k], self.skies[k].copy()
        self._craft(f, 140, 108, 1.7, t)
        with pen(f) as d:
            words(d, W - 12, 8, c["name"], font(48, "New York"), 1, 1)
            years = (dt.date.today() - dt.date.fromisoformat(c["launched"])).days // 365.2425
            words(d, W - 12, 72, f"{years:.0f} years out", font(36, "New York"), 1, 1)
            digits = f"{int(c['miles'] + c['miles_a_second'] * (k * 2 * EACH + t)):,}"
            wide = sum(12 if ch == "," else 38 for ch in digits)
            d.rectangle((0, 226, W, H), 0)
            x, big = (W - wide) // 2, font(48, "New York")   # an odometer, a digit in each window
            for ch in digits:
                if ch == ",":
                    d.rectangle((x + 3, 280, x + 7, 284), 1); d.line((x + 7, 284, x + 3, 291), 1, 3)
                    x += 12
                    continue
                d.rectangle((x, 230, x + 35, 284), 1); words(d, x + 18, 228, ch, big, 0, .5)
                x += 38
            words(d, W // 2, 294, "miles away", font(36, "New York"), 1, .5)
        return f

    def _hello(self, k, t):
        """A radio signal on its way there. It goes at the speed of light, so it takes most of a day."""
        c, f = self.craft[k], self.skies[k].copy()
        f[196:] = False
        with pen(f) as d:
            d.ellipse((-70, 40, 60, 170), 0, 1, 3)           # home
            for n in range(5):
                x = 70 + (t * 60 + n * 60) % 300
                r = 10 + (x - 70) * .08
                d.arc((x - r, 105 - r, x + r, 105 + r), -55, 55, 1, 4)
            m = c["light_s"] // 60
            words(d, W // 2, 196, "To say hello takes", font(36, "New York"), 1, .5)
            words(d, W // 2, 244, f"{m // 60} hours {m % 60} min", font(48, "New York", "bold"), 1, .5)
        self._craft(f, 442, 104, .85, t)
        with pen(f) as d:
            words(d, W // 2, 4, c["name"], font(36, "New York"), 1, .5)
        return f

    def _ruler(self, t):
        """To scale: everywhere else anyone's been is at the left end."""
        f = black()
        x0, x1, y = 40, W - 24, 196
        far = max(180, *(c["au"] + 8 for c in self.craft))
        at = lambda au: x0 + au / far * (x1 - x0)
        with pen(f) as d:
            words(d, W // 2, 4, "How far they\u2019ve gone", font(36, "New York", "bold"), 1, .5)
            d.line((x0, y, W, y), 1, 3)
            for _, au in PLANETS:
                d.ellipse((at(au) - 4, y - 4, at(au) + 4, y + 4), 1)
            d.ellipse((x0 - 16, y - 16, x0 + 16, y + 16), 1)
            words(d, 12, y + 24, "Sun", font(24, "New York"))
            words(d, at(30.1), y + 24, "Neptune", font(24, "New York"))
            d.line((at(30.1), y - 12, at(30.1), y + 22), 1, 2)
            for c in self.craft:
                go = min(t / 4, 1)
                px = at(c["au"] * go * (2 - go))
                up = c["name"].endswith("1")
                d.line((px, y - 70 if up else y, px, y if up else y + 70), 1, 3)
                d.rectangle((px - 7, y - 7, px + 7, y + 7), 1)
                words(d, min(px + 8, W - 10), y - 112 if up else y + 72, c["name"], font(36, "New York"), 1, 1)
        return f

    def more(self, n, age):
        """The golden record they carry, going round. Whoever finds it will need a turntable."""
        f = black()
        k = int(age // 3.5) % len(RECORD)
        x, y, r = 124, 166, 112
        with pen(f) as d:
            d.ellipse((x - r, y - r, x + r, y + r), 1)
            for g in range(r - 8, 46, -9):
                d.ellipse((x - g, y - g, x + g, y + g), None, 0)
            d.ellipse((x - 40, y - 40, x + 40, y + 40), 0)
            for a in (0, np.pi):                            # light on the grooves, going round with it
                b = np.degrees(age * 3.4 + a)
                d.pieslice((x - r + 6, y - r + 6, x + r - 6, y + r - 6), b - 9, b + 9, 0)
            d.ellipse((x - 34, y - 34, x + 34, y + 34), 1); d.ellipse((x - 5, y - 5, x + 5, y + 5), 0)
            d.line((238, 30, 222, 120, 176, 160), 1, 5); d.rectangle((228, 20, 250, 40), 1)
            words(d, 262, 8, "The record", font(36, "New York", "bold"))
            lines(d, 262, 72, W - 270, RECORD[k], font(36, "New York"), most=6)
        return f
