"""Tonight's chance of northern lights. The curtains get taller and wilder with Kp, the size of the magnetic storm;
New York only gets to see some at 7 or more. The bars are the past week."""
import datetime as dt

import numpy as np

import art
import feeds
import sky
from paint import black, pen, shape, words
from screen import H, W, bayer, font

FPS, SECONDS, GROUND = 12, 18, 230
SAYS = ((2, "All quiet"), (4, "A little restless"), (5, "Unsettled"), (6, "Minor storm. Look up in Maine"), (7, "Moderate storm. Look up in Albany"),
        (8, "Strong storm. Look up right here!"), (9, "Severe storm!"), (99, "Extreme storm! Wake everyone up"))


class Aurora:
    name, fps, seconds = "aurora", FPS, SECONDS
    frames = FPS * SECONDS
    uses = needs = "aurora",
    box, enter, title = None, "venetian blinds", "Aurora"
    loading = "Waiting for it to get dark\u2026", art.bigger(art.cairo("8"))

    def __init__(self, sample=False, when=None):
        found, self.time, _ = feeds.facts("aurora", sample)
        self.kp = found["kp"]
        f = black()
        sky.draw(f, *sky.looking_north(dt.datetime.now().astimezone(), GROUND, 4.6, 4.6))
        self.stars = f
        x = np.arange(0, W + 8, 8)
        rng = np.random.default_rng(8)
        ridge = GROUND - 14 - 12 * np.sin(x / 61) - 7 * np.sin(x / 23 + 1)
        self.land = shape([(0, H), *zip(x.tolist(), ridge.tolist()), (W, H)])
        trees = black()
        with pen(trees) as d:
            for tx in np.sort(rng.integers(0, W, 60)):
                h = int(rng.integers(10, 26))
                y = np.interp(tx, x, ridge) + 5
                for k in range(3):
                    w = h * (.16 + k * .09)
                    d.polygon([(tx, y - h + k * h * .22), (tx - w, y - h * (.55 - k * .25)), (tx + w, y - h * (.55 - k * .25))], 1)
        self.land |= trees
        small, words_ = font(9, "Geneva"), next(s for most, s in SAYS if self.kp < most)
        f = self.front = black()
        with pen(f) as d:
            words(d, 16, 250, f"Kp {self.kp:.1f}".replace(".0", ""), font(36, "New York"))
            words(d, 18, 294, words_, font(12))
            words(d, 18, 312, f"Space weather as of {dt.datetime.fromtimestamp(self.time):%A %-I %p}", small)
        self._bars(f, found, small)
        gy, gx = np.mgrid[0:H, 0:W]
        self.gy, self.gx = gy, gx

    def _bars(self, f, data, small):
        x0, base, high = 250, 320, 64
        with pen(f) as d:
            for k in (0, 3, 6, 9):
                y = base - k / 9 * high
                for x in range(x0, W - 26, 4):
                    d.point((x, y), 1)
                words(d, W - 20, y - 6, k, small)
            y7 = base - data["new_york_from"] / 9 * high
            d.line((x0, y7, W - 26, y7), 1); words(d, x0, y7 - 13, "Seen in New York above this", small)
            past = data["past"][-56:]
            for n, p in enumerate(past):
                x = x0 + n * 4
                d.rectangle((x, base - max(p["kp"], .2) / 9 * high, x + 2, base), 1)
                t = dt.datetime.fromtimestamp(p["time"])
                if t.hour < 3:
                    words(d, x, base + 3, f"{t:%a}"[0], small)

    def frame(self, i):
        t = i / FPS
        strong = np.clip((self.kp - 1) / 8, .06, 1)
        x = np.arange(W)
        light = .3 * np.exp(-np.maximum(GROUND - 20 - self.gy, 0) / 16) * (1 + .15 * np.sin(x / 90))        # so the trees stand out
        for n in range(3):                                  # three curtains, one behind another
            if strong < n * .3:
                continue
            foot = GROUND - 46 - n * 26 - 60 * strong + (16 + 14 * strong) * np.sin(x / (70 - n * 12) + t * (.5 + n * .2) + n * 2) + 9 * np.sin(x / 27 - t * .8 + n)
            tall = (40 + 120 * strong) * (.7 + .3 * np.sin(x / 19 + t * 1.3 + n * 4))
            rays = .62 + .38 * np.sin(x / 3.1 + 5 * np.sin(x / 40 + t * .6) + n)
            up = (foot - self.gy) / tall
            light += np.where((up > 0) & (up < 1), np.clip(1 - up, 0, 1) ** 1.5, 0) * rays * (.35 + .55 * strong) * (.85 + .15 * np.sin(x / 55 - t * 1.1))
            light += np.where((up <= 0) & (up > -.07), .5 * strong * rays, 0)
        f = self.stars | bayer(np.clip(light, 0, .92), 8)
        f[self.land] = False
        f[GROUND + 14:] = False
        return f | self.front
