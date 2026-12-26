"""Deep Thoughts, the way Saturday Night Live did them in 1991: a lake at sundown, a harp, and words drifting up over it."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
import feeds
import icons
from paint import black, lines, pen, words
from screen import H, W, atkinson, bayer, font

FPS, CARD, SPEED, SHORE = 15, 4, 20, 206                    # SPEED: pixels a second


def halo(ink, by=5):
    return np.asarray(Image.fromarray(ink).convert("L").filter(ImageFilter.MaxFilter(by))) > 0


class Thoughts:
    name, fps, seconds = "thoughts", FPS, 30
    short_for, stays, long_for = None, True, property(lambda self: self.seconds + 12)
    uses = needs = "deep_thoughts",
    box, enter, title = None, "iris", "Deep Thoughts"
    loading = "Tuning the harp\u2026", art.bigger(icons.THOUGHT)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("deep_thoughts", sample)
        gy, gx = np.mgrid[0:H, 0:W].astype(float)
        sun = np.hypot(gx - 360, gy - 160)
        sky = .12 + .55 * np.clip(gy / SHORE, 0, 1) ** 2 + .3 * np.exp(-sun / 60)
        sky += .10 * np.sin(gy / 7 + np.sin(gx / 60) * 2) * (gy < 150)                      # streaks of cloud
        sky[sun < 30] = 1.2
        for height, bump, tone in ((40, 90, .34), (24, 50, .20)):                            # two rows of hills
            edge = SHORE - height - 16 * np.sin(gx / bump + bump) - 7 * np.sin(gx / bump * 2.7)
            sky = np.where((gy > edge) & (gy < SHORE), tone, sky)
        self.water = np.where(gy >= SHORE, .16 + .4 * np.exp(-abs(gx - 360) / (18 + np.maximum(gy - SHORE, 0) * .5)), sky)
        self.sky = atkinson(np.clip(sky, 0, 1))
        self.gx, self.gy = gx, gy
        f = black()                                          # reeds and a leaning tree, black in front
        with pen(f) as p:
            p.polygon([(0, 342), (0, 300), (60, 306), (150, 326), (230, 342)], 1)
            p.line([(34, 310), (44, 240), (38, 170), (62, 96)], 1, 9); p.line([(40, 190), (96, 130)], 1, 5); p.line([(44, 230), (8, 170)], 1, 4)
            rng = np.random.default_rng(1991)
            for x, y, r in ((62, 84, 44), (104, 112, 30), (20, 116, 38), (6, 160, 24), (74, 50, 34)):
                for _ in range(46):
                    a, q = rng.random() * 6.3, r * rng.random() ** .5
                    p.ellipse((x + q * np.cos(a) - 5, y + q * .7 * np.sin(a) - 3, x + q * np.cos(a) + 5, y + q * .7 * np.sin(a) + 3), 1)
            for n in range(16):
                x = 420 + n * 6 + n % 3
                p.line((x, 342, x + 4 - n % 5 * 3, 276 + n % 4 * 12), 1, 1 + n % 2)
                if n % 3 == 0:
                    p.ellipse((x + 1 - n % 5 * 3, 268 + n % 4 * 12, x + 6 - n % 5 * 3, 286 + n % 4 * 12), 1)
        self.front, self.edge = f, halo(f, 3) & ~f
        text = d["words"]
        type_ = font(24, "New York", "bold")
        tall = H * 4
        im = Image.new("1", (W, tall), 0)
        p = ImageDraw.Draw(im)
        p.fontmode = "1"
        self.tall = lines(p, 256, 0, 440, text, type_, 1, 40, None, .5)
        self.words = np.asarray(im)[:self.tall]
        self.dark = halo(self.words, 9)
        card = black()
        with pen(card) as p:
            words(p, 256, 104, "Deep Thoughts", font(48, "New York", "bold"), 1, .5)
            words(p, 256, 172, f"by {d['who']}", font(24, "New York"), 1, .5)
        self.card, self.card_dark = card, halo(card, 7)
        self.stop = max((H - self.tall) // 2, 20)            # a short one stops in the middle, to be thought about
        self.long = self.tall > H - 60
        way = H + (self.tall if self.long else -self.stop)
        self.scroll = way / SPEED
        self.seconds = CARD + self.scroll + (1 if self.long else max(4, len(text) / 16))
        self.frames = round(self.seconds * FPS)

    def frame(self, i):
        t = i / FPS
        glint = np.sin(self.gy * 1.1 + np.sin(self.gx / 23 + t) * 1.4 - t * 2) > .55
        f = np.where(self.gy < SHORE, self.sky, bayer(np.clip(self.water + glint * .22, 0, 1)))
        with pen(f) as d:                                    # a few geese
            for n in range(5):
                x, y = (t * 14 + 330 - abs(n - 2) * 16) % 620 - 40, 46 + abs(n - 2) * 7 + (n > 2) * 5
                flap = 4 * np.sin(t * 7 + n)
                d.line([(x - 7, y - flap), (x, y), (x + 7, y - flap)], 0, 3); d.line([(x - 7, y - flap), (x, y), (x + 7, y - flap)], 1, 1)
        f[self.edge] = True
        f[self.front] = False
        if t < CARD:
            f[self.card_dark] = False
            f |= self.card
            return f
        y = round(H - min((t - CARD) * SPEED, self.scroll * SPEED))
        a, b = max(y, 0), min(y + self.tall, H)
        if b > a:
            f[a:b][self.dark[a - y:b - y]] = False
            f[a:b] |= self.words[a - y:b - y]
        return f
