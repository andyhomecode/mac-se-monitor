"""The night train: a whole landscape made of Cairo, the first Mac's picture font.

Full screen, because it's a screen saver. It loops without a seam."""
import numpy as np
from PIL import Image, ImageFilter
from screen import W, H
import art

RAIL = 232                                                  # the top of the rails
CARS = (("H", ""), ("F", "z"), ("F", "]"), ("G", ""), ("J", ""))    # back to front, with what's aboard
SCALE = 2


class Train:
    name, fps, frames = "train", 20, 300
    box = None
    enter, title = "barn door", "Night Train"
    loading = "All aboard\u2026", art.cairo("J", 2)

    def __init__(self, sample=False, when=None):
        rng = np.random.default_rng(1984)
        self.sky = np.zeros((H, W), bool)
        for _ in range(70):
            self.sky[rng.integers(4, 170), rng.integers(4, W - 4)] = True
        for _ in range(4):
            art.stamp(self.sky, art.cairo("8", 1, True), int(rng.integers(20, 360)), int(rng.integers(14, 80)))
        moon = art.cairo("7", 2)
        art.stamp(self.sky, moon, 430, 26)
        # Each strip slides past at its own speed and is as wide as it travels in one loop.
        self.city = self._strip(600, RAIL - 34, "ERQTWREQTREW", 2, rng, gap=(-6, 8))
        self.trees = self._strip(1200, RAIL, "^L%#^L1^%LL#*^", 2, rng, gap=(14, 60))
        self.river = self._river(rng)
        self.train = self._train()

    def _strip(self, wide, floor, chars, times, rng, gap):
        ink, mask = np.zeros((H, wide), bool), np.zeros((H, wide), bool)
        x, k = 0, 0
        while True:
            pic = art.cairo(chars[k % len(chars)], times, True)
            h, w = pic[0].shape
            if x + w > wide:
                return ink, mask
            at = np.s_[floor - h:floor, x:x + w]
            ink[at] = np.where(pic[1], pic[0], ink[at])
            mask[at] |= pic[1]
            x += w + int(rng.integers(*gap))
            k += 1

    def _river(self, rng):
        """The water under the bridge, with ducks on it and fish in it."""
        f = np.zeros((H, 600), bool)
        for y in range(RAIL + 34, H - 10, 26):
            for x in range(int(rng.integers(0, 40)), 540, 75):
                art.stamp(f, art.cairo("I", 1, True), x + int(rng.integers(0, 24)), y + int(rng.integers(0, 8)))
        for char, x, y in (("~", 90, RAIL + 28), ("~", 128, RAIL + 32), ('"', 300, RAIL + 66), ('"', 510, RAIL + 72),
                           ("~", 420, RAIL + 30)):
            ink, mask = art.cairo(char, 2 if char == "~" else 1, True)
            f[y - 3:y + ink.shape[0] + 3, x - 4:x + ink.shape[1] + 4] = False
            art.stamp(f, (ink, mask), x, y)
        return f

    def _train(self):
        ink, mask = np.zeros((90, W), bool), np.zeros((90, W), bool)

        def put(pic, x, bottom):
            h, w = pic[0].shape
            at = np.s_[bottom - h:bottom, x:x + w]
            ink[at] = np.where(pic[1], pic[0], ink[at])
            mask[at] |= pic[1]
            return w

        x = 40
        for car, load in CARS:
            pic = art.cairo(car, SCALE)
            if load:
                what = art.cairo(load, SCALE, night=load == "]")
                put(what, x + (pic[0].shape[1] - what[0].shape[1]) // 2, 90 - pic[0].shape[0])
            if car == "F":                                  # the flatcar is a black line: light it up
                pic = pic[1], pic[1]
            x += put(pic, x, 90) - 2
        self.engine = x
        # a dark edge all round, so it stands clear of the trees behind
        return ink, np.asarray(Image.fromarray(mask).convert("L").filter(ImageFilter.MaxFilter(7))) > 0

    def frame(self, i):
        f = self.sky.copy()
        for (ink, mask), speed in ((self.city, 2), (self.trees, 4)):
            cols = (np.arange(W) + i * speed) % ink.shape[1]
            f = np.where(mask[:, cols], ink[:, cols], f)
        self._smoke(f, i)
        art.stamp(f, self.train, 0, RAIL - 90 - (i % 10 in (0, 5)))
        f[RAIL:RAIL + 26] = False                           # the bridge
        f[RAIL:RAIL + 2] = f[RAIL + 10:RAIL + 12] = True
        x = np.arange(W) + i * 4
        f[RAIL + 2:RAIL + 10, x % 12 < 2] = True
        f[RAIL + 12:, x % 150 < 14] = False
        water = self.river[:, (np.arange(W) + i * 2) % 600]
        f[RAIL + 26:] = water[RAIL + 26:]
        pier = x % 150 < 14
        f[RAIL + 12:RAIL + 52, pier] = False
        f[RAIL + 12:RAIL + 52, (x % 150 == 0) | (x % 150 == 13)] = True
        f[RAIL + 50:RAIL + 52, pier] = True
        return f

    def _smoke(self, f, i):
        """Puffs, one every 15 frames, that drift back, grow and thin out."""
        y, x = np.mgrid[0:H, 0:W]
        for age in range(i % 15, 75, 15):
            cx, cy, r = self.engine - 22 - age * 3, RAIL - 50 - age * .8 - 4, 4 + age * .16
            puff = (x - cx) ** 2 + (y - cy) ** 2 < r * r
            f[puff] = ((x + y) % 2 == 0)[puff] if age > 35 else True
