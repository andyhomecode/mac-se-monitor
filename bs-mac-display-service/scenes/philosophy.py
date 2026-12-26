"""A thought from a philosopher, carved between the columns of a small temple at night. A long one takes more than one slab."""
import numpy as np

import art
import feeds
import icons
from paint import black, fill, large, pen, shape, words, wrapped
from screen import H, W, font

FPS, WIDE, TALL = 15, 336, 174                               # the slab
CARVE, READ = .9, 1.6                                       # seconds to carve a line, and to read one afterwards


class Philosophy:
    name, fps = "philosophy", FPS
    short_for, stays, long_for = None, True, property(lambda self: self.seconds + 12)              # it takes as long as it takes, to read
    uses = needs = "philosophy",
    box, enter, title = None, "barn door", "Philosophy"
    loading = "Asking Socrates\u2026", art.bigger(icons.TEMPLE)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("philosophy", sample)
        f = black()
        rng = np.random.default_rng(399)
        self.stars = [(int(x), int(y)) for x, y in zip(rng.integers(4, W - 4, 90), rng.integers(2, 130, 90))]
        roof = shape([(256, 22), (484, 82), (28, 82)])
        fill(f, roof, .85, 1)
        inner = shape([(256, 36), (430, 77), (82, 77)])
        fill(f, inner, .3, 0)
        art.stamp(f, art.cairo("O", 2), 238, 42)            # an eye over the door
        with pen(f) as p:
            p.rectangle((36, 82, 476, 108), 1)
            for x in range(44, 476, 24):                     # a Greek key along the frieze
                p.line([(x, 116), (x, 111), (x + 16, 111), (x + 16, 119), (x + 7, 119), (x + 7, 115), (x + 11, 115)], 1)
            p.rectangle((36, 122, 476, 124), 1)
            large(p, 256, 80, d["who"], 430, (24, 18), 0, .5, style="bold")
            for n, x in enumerate((44, 436)):       # the columns, fluted
                p.rectangle((x - 3, 126, x + 35, 131), 1); p.polygon([(x, 132), (x + 32, 132), (x + 29, 137), (x + 3, 137)], 1)
                p.polygon([(x + 4, 138), (x + 28, 138), (x + 31, 300), (x + 1, 300)], 1)
                for k in range(4):
                    a = x + 8 + k * 5.3
                    p.line((a, 142, a + (k - 1.5) * .8, 296), 0, 1 + (k > 1))
                p.rectangle((x - 3, 301, x + 35, 306), 1)
            for k in range(3):                               # the steps
                p.rectangle((30 - k * 10, 308 + k * 11, 482 + k * 10, 317 + k * 11), 1)
        self.still = f
        for size in (48, 36, 24):
            self.type = font(size, "New York")
            rows = wrapped(d["words"], self.type, WIDE)
            fit = TALL // self.type.line
            if len(rows) <= fit and max(map(self.type.getlength, rows)) <= WIDE:
                break
        many = -(-len(rows) // fit)
        each = -(-len(rows) // many)                         # shared out evenly
        self.slabs, self.starts, t = [], [], 0
        for k in range(0, len(rows), each):
            part = rows[k:k + each]
            top = 216 - len(part) * self.type.line // 2
            carved = black()
            with pen(carved) as p:
                for n, row in enumerate(part):
                    words(p, 256, top + n * self.type.line, row, self.type, 1, .5)
            self.slabs.append((carved, len(part), top))
            self.starts.append(t)
            t += 2 + len(part) * (CARVE + READ)
        self.seconds = max(t, 14)
        self.frames = round(self.seconds * FPS)

    def _carve(self, f, k, t, i):
        """Slab k, t seconds after they started on it."""
        carved, rows, top = self.slabs[k]
        line = self.type.line
        go = max(t - .8, 0) / CARVE                          # a line at a time
        row = int(go)
        f[:top + min(row, rows) * line] |= carved[:top + min(row, rows) * line]
        if row < rows:
            a, b, x = top + row * line, top + (row + 1) * line, int(256 - WIDE // 2 + WIDE * (go - row))
            f[a:b, :x] |= carved[a:b, :x]
            if t > .8:
                with pen(f) as d:                            # chips of marble
                    for q in range(5):
                        x0, y0 = x + (i * 7 + q * 5) % 14, a + 6 + (i * 5 + q * 9) % 24
                        d.rectangle((x0, y0, x0 + 2, y0 + 2), 1)

    def frame(self, i):
        t = i / FPS
        f = black()
        with pen(f) as d:
            for n, (x, y) in enumerate(self.stars):
                if (i // 6 + n * 7) % 40:
                    d.point((x, y), 1)
            d.ellipse((424, 10, 460, 46), 1); d.ellipse((414, 6, 450, 42), 0)
            if 9 < t < 9.6:                                  # a shooting star
                q = (t - 9) / .6
                d.line((40 + 150 * q, 8 + 40 * q, 70 + 150 * q, 16 + 40 * q), 1, 2)
        solid = shape([(256, 20), (486, 82), (486, 342), (26, 342), (26, 82)])
        f[solid] = self.still[solid]
        f |= self.still
        k = sum(a <= t for a in self.starts) - 1
        self._carve(f, k, t - self.starts[k], i)
        # Athena's owl, awake now and then
        shut, x, y = i % 50 > 44, 256, 21
        with pen(f) as d:
            d.polygon([(x - 9, y), (x - 11, y - 12), (x - 9, y - 21), (x - 5, y - 18), (x + 5, y - 18), (x + 9, y - 21), (x + 11, y - 12), (x + 9, y)], 1, 0)
            for a in (-5, 5):
                if shut:
                    d.line((x + a - 3, y - 12, x + a + 3, y - 12), 0)
                else:
                    d.ellipse((x + a - 4, y - 16, x + a + 4, y - 8), 1, 0); d.rectangle((x + a - 1 + (i // 40 % 3 - 1), y - 13, x + a + 1 + (i // 40 % 3 - 1), y - 11), 0)
            d.polygon([(x - 2, y - 9), (x + 2, y - 9), (x, y - 5)], 0)
        return f
