"""Tonight's chance of northern lights. The curtains get taller and wilder with Kp, the size of the magnetic storm, from 0 to 9;
New York only gets to see some at 7 or more. Then the best of the past week, if it was better. A click shows the whole week."""
import datetime as dt

import numpy as np

import art
import cryptids
import feeds
import icons
import sky
from paint import black, large, pen, shape, words
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS, TONIGHT, BEST, GROUND = 12, 12, 9, 236
SAYS = ((2, "All quiet", ""), (4, "A little restless", ""), (5, "Unsettled", ""), (6, "Minor storm", "Look up in Maine"), (7, "Moderate storm", "Look up in Albany"),
        (8, "Strong storm!", "Look up right here!"), (9, "Severe storm!", "Look up right here!"), (99, "Extreme storm!", "Wake everyone up!"))


class Aurora(Slides):
    name, fps = "aurora", FPS
    uses = needs = "aurora",
    box, enter, title = None, "venetian blinds", "Aurora"
    loading = "Waiting for it to get dark\u2026", art.bigger(icons.AURORA)

    def __init__(self, sample=False, when=None):
        self.found, self.time, _ = feeds.facts("aurora", sample)
        self.kp, self.past = self.found["kp"], self.found["past"][-56:]
        f = black()
        sky.draw(f, *sky.looking_north(dt.datetime.now().astimezone(), GROUND, 4.6, 4.6))
        self.stars = f
        x = np.arange(0, W + 8, 8)
        rng = np.random.default_rng(8)
        ridge = GROUND - 14 - 12 * np.sin(x / 61) - 7 * np.sin(x / 23 + 1)
        self.land = shape([(0, H), *zip(x.tolist(), ridge.tolist()), (W, H)])
        trees = black()
        with pen(trees) as d:
            for tx in np.sort(rng.integers(0, W, 44)):
                h = int(rng.integers(16, 42))
                y = np.interp(tx, x, ridge) + 5
                for k in range(3):
                    w = h * (.16 + k * .09)
                    d.polygon([(tx, y - h + k * h * .22), (tx - w, y - h * (.55 - k * .25)), (tx + w, y - h * (.55 - k * .25))], 1)
        self.land |= trees
        self.gy, self.gx = np.mgrid[0:H, 0:W]
        _, big, small = next(s for s in SAYS if self.kp < s[0])
        slides = [(self._scene(self.kp, big, small or f"{self.kp:.0f} out of 9 tonight"), TONIGHT)]
        best = max(self.past, key=lambda p: p["kp"], default=None)
        if best and best["kp"] >= self.kp + 1:
            slides.append((self._scene(best["kp"], f"{dt.datetime.fromtimestamp(best['time']):%A} was better", f"{best['kp']:.0f} out of 9"), BEST))
        self.lay_out(slides)

    def _scene(self, kp, big, small):
        front = black()
        with pen(front) as d:
            large(d, W / 2, 244, big, W - 20, (48, 36), align=.5, style="bold")
            words(d, W / 2, 302, small, font(24, "New York"), 1, .5)
        walker = cryptids.Sighting(5, cryptids.WOODS)

        def draw(t):
            f = self._lights(kp, t) | front
            walker.draw(f, t, GROUND + 8, 0, W, TONIGHT)
            return f
        return draw

    def _lights(self, kp, t):
        strong = np.clip((kp - 1) / 8, .06, 1)
        x = np.arange(W)
        light = .3 * np.exp(-np.maximum(GROUND - 20 - self.gy, 0) / 16) * (1 + .15 * np.sin(x / 90))        # so the trees stand out
        for n in range(3):                                  # three curtains, one behind another
            if strong < n * .3:
                continue
            foot = GROUND - 46 - n * 26 - 50 * strong + (16 + 14 * strong) * np.sin(x / (70 - n * 12) + t * (.5 + n * .2) + n * 2) + 9 * np.sin(x / 27 - t * .8 + n)
            tall = (70 + 110 * strong) * (.7 + .3 * np.sin(x / 19 + t * 1.3 + n * 4))
            rays = .62 + .38 * np.sin(x / 3.1 + 5 * np.sin(x / 40 + t * .6) + n)
            up = (foot - self.gy) / tall
            light += np.where((up > 0) & (up < 1), np.clip(1 - up, 0, 1) ** 1.5, 0) * rays * (.35 + .55 * strong) * (.85 + .15 * np.sin(x / 55 - t * 1.1))
            light += np.where((up <= 0) & (up > -.07), .5 * strong * rays, 0)
        f = self.stars | bayer(np.clip(light, 0, .92), 8)
        f[self.land] = False
        f[GROUND + 6:] = False
        return f

    def more(self, n, age):
        """The week, three hours to a bar, and where New York starts to see some."""
        f, base, high = black(), 292, 224
        wide = (W - 24) / 56
        with pen(f) as d:
            words(d, 12, 8, "The week in storms", font(36, "New York", "bold"))
            last = None
            for k, p in enumerate(self.past):
                x, day = 12 + k * wide, dt.datetime.fromtimestamp(p["time"])
                if age * 40 > k:
                    d.rectangle((x, base - max(p["kp"], .15) / 9 * high, x + wide - 3, base), 1)
                if day.date() != last and 12 <= x < W - 40 and (last or day.hour < 3):
                    words(d, x, 300, f"{day:%a}", font(24, "New York"))
                last = day.date()
            y = base - self.found["new_york_from"] / 9 * high
            for x in range(0, W, 16):
                d.line((x, y, x + 8, y), 1, 3)
            words(d, 12, y + 6, "New York sees them above here", font(24, "New York"))
        return f
