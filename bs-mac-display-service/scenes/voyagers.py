"""The two Voyagers, the farthest things anyone ever made, and how far that is. The odometer runs.

The stars behind each are the real ones, in the direction it is from here."""
import datetime as dt

import numpy as np

import craft
import feeds
import logos
import macui
import sky
from paint import black, pen, words
from screen import H, W, font

FPS, EACH = 15, 12
WHERE = {"Voyager 1": (258.0, 12.2), "Voyager 2": (301.5, -59.3)}                  # right ascension and declination
PLANETS = (("Earth", 1), ("Jupiter", 5.2), ("Saturn", 9.6), ("Uranus", 19.2), ("Neptune", 30.1), ("Pluto", 39.5))


class Voyagers:
    name, fps, seconds = "voyagers", FPS, EACH * 2
    frames = FPS * EACH * 2
    uses = needs = "voyagers",
    box, enter, title, splash = None, "iris", "Voyagers", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("voyagers", sample)
        now = dt.datetime.now().timestamp()
        self.craft = [dict(c, miles=c["miles"] + c["miles_a_second"] * (now - at)) for c in d["craft"]]
        self.stills = [self._still(c, now) for c in self.craft]

    def _still(self, c, now):
        f = black()
        x, y, mag = sky.around(*WHERE[c["name"]], 150, 110, 7, 5.6)
        keep = y < 206
        sky.draw(f, x[keep], y[keep], mag[keep])
        with pen(f) as d:
            words(d, 276, 14, c["name"], font(36, "New York"))
            left = dt.date.fromisoformat(c["launched"])
            words(d, 278, 60, f"Left {left:%B %-d, %Y}", font(12))
            words(d, 278, 78, f"{(dt.date.fromtimestamp(now) - left).days:,} days ago", font(12))
            words(d, 278, 108, "Radio takes", font(12))
            m, s = divmod(c["light_s"], 60)
            words(d, 278, 122, f"{m // 60} h {m % 60} m", font(24, "New York", "bold")); words(d, 278, 150, "to get there, at the speed of light", font(9, "Geneva"))
            words(d, 278, 168, f"{c['au']:.1f} times as far as the Sun", font(12))
            d.line((0, 216, W, 216), 1)
            # A ruler to scale. Everywhere else anyone's been is at the left end of it
            x0, x1, y = 24, W - 40, 300
            at = lambda au: x0 + au / 180 * (x1 - x0)
            d.line((x0, y, x1 + 20, y), 1)
            for au in range(0, 181, 10):
                d.line((at(au), y - 3, at(au), y), 1)
            d.ellipse((x0 - 6, y - 6, x0 + 6, y + 6), 1)
            small = font(9, "Geneva")
            for n, (planet, au) in enumerate(PLANETS):
                d.ellipse((at(au) - 2, y - 2, at(au) + 2, y + 2), 1)
            words(d, 14, y + 10, "Sun", small); words(d, at(30.1), y + 10, "Neptune", small, 1, .5)
            for other in self.craft:
                px, mine = at(other["au"]), other is c
                d.line((px, y - 12, px, y + 4), 1, 2 if mine else 1); words(d, px, y + 10, other["name"].replace("oyager ", ""), small, 1, .5)
            d.line((at(120), y - 7, at(120), y + 7), 1); words(d, at(120), y + 10, "Edge of the Sun's wind", small, 1, .5)
        return f

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        c, t = self.craft[k], n / FPS
        f = self.stills[k].copy()
        with pen(f) as d:
            craft.voyager(d, 138, 116 + 3 * np.sin(t * .7), 1.45, t)
            x = 24                                          # an odometer, a digit in each window
            for ch in f"{int(c['miles'] + c['miles_a_second'] * t):,}":
                if ch == ",":
                    words(d, x + 1, 238, ",", font(24, "New York", "bold")); x += 9
                    continue
                d.rectangle((x, 228, x + 24, 260), 1); words(d, x + 13, 231, ch, font(24, "New York", "bold"), 0, .5)
                d.line((x, 244, x + 24, 244), 0) if n % 15 == 0 and x > 330 else None
                x += 28
            words(d, x + 8, 238, "miles", font(18, "New York", "bold"))
        if FPS * 4 < n < FPS * EACH - 8:
            macui.explain(f, (124, 133 + 3 * np.sin(t * .7)), "The Golden Record", "Hellos in 55 languages, whales, Bach and Chuck Berry. Whoever finds it will need a turntable.",
                          n - FPS * 4, (330, 210), 110)
        return f
