"""More screen savers, of the kind people had in 1990.

Game of Life: Conway's. Fractals: a line at a time, as slowly as they really came. Light Speed: stars. Grand Finale: fireworks."""
import functools

import numpy as np

import art
import icons
from paint import black, pen
from scenes.savers import Saver
from screen import H, W, bayer

# -- life ----------------------------------------------------------------------


class Life(Saver):
    name, title = "life", "Game of Life"
    loading = "Adding water\u2026", art.bigger(icons.GLIDER)
    LONG, DOT = 50 * 20, 4                                  # frames until a new one, dots to a cell

    def __init__(self, sample=False, when=None):
        self.n = self.age = None

    def _begin(self, n):
        rng, g = np.random.default_rng(1970 + n), np.zeros((H // self.DOT, W // self.DOT), bool)
        if n % 3 == 1:                                      # a gun, that shoots gliders
            for y, row in enumerate(("........................X...........", "......................X.X...........", "............XX......XX............XX", "...........X...X....XX............XX", "XX........X.....X...XX..............",
                                     "XX........X...X.XX....X.X...........", "..........X.....X.......X...........", "...........X...X....................", "............XX......................")):
                g[y + 8, 10:46] = [c == "X" for c in row]
            g[66:80, 88:112] = rng.random((14, 24)) < .3
        elif n % 3 == 2:                                    # the same both ways
            half = rng.random((22, 34)) < .32
            g[20:42, 30:64], g[20:42, 64:98] = half, half[:, ::-1]
            g[42:64, 30:98] = g[20:42, 30:98][::-1]
        else:
            g[:] = rng.random(g.shape) < .22
        return g

    def frame(self, i):
        n, i = divmod(i, self.LONG)
        age = max(i - 20, 0) // 2
        if self.n != n or self.age > age:
            self.n, self.age, self.cells = n, 0, self._begin(n)
            self.old = self.cells.copy()
        while self.age < age:
            g = self.cells.astype(np.uint8)
            near = sum(np.roll(g, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
            self.old, self.cells = self.cells, (near == 3) | self.cells & (near == 2)
            self.age += 1
        f = black()
        big = self.cells.repeat(self.DOT, 0).repeat(self.DOT, 1)
        was = (self.old & self.cells).repeat(self.DOT, 0).repeat(self.DOT, 1)
        y, x = np.mgrid[0:big.shape[0], 0:big.shape[1]] % self.DOT
        f[:big.shape[0], :big.shape[1]] = big & (x < 3) & (y < 3) & ~(was & (x == 1) & (y == 1))     # a hole in the ones that stay
        return f


# -- fractals --------------------------------------------------------------------


class Fractals(Saver):
    name, title = "fractals", "Fractals"
    loading = "This may take all night\u2026", art.bigger(icons.TRIANGLES)
    LONG = 24 * 20                                          # frames for each, of which the first 18 seconds are drawing
    SPOTS = (-.65, 0, 1.55), (-.7463, .1102, .006), (.2855, .0115, .012), (-1.2535, .0466, .02), (-.1011, .9563, .013), (-.745428, .113009, .0006)

    def __init__(self, sample=False, when=None):
        self.n, self.f, self.at = None, None, 0

    @functools.lru_cache(4)
    def _curve(self, kind):
        """Points, in the order they're drawn."""
        if kind == "dragon":                                # a strip of paper, folded in half 13 times
            z = np.array([0, 1], complex)
            for _ in range(13):
                z = np.concatenate([z, (z[-1] + (z[-2::-1] - z[-1]) * 1j)])
        else:
            rng, many = np.random.default_rng(7), 500       # 500 dots at once, thrown about by dice
            p, out = np.zeros((many, 2)), []
            fern = np.array([[0, 0, 0, .16, 0, 0], [.85, .04, -.04, .85, 0, 1.6], [.2, -.26, .23, .22, 0, 1.6], [-.15, .28, .26, .24, 0, .44]])
            corners = np.array([[0, 0], [1, 0], [.5, .866]])
            for k in range(100):
                if kind == "fern":
                    a, b, c, e, u, v = fern[rng.choice(4, many, p=[.01, .85, .07, .07])].T
                    p = np.column_stack([a * p[:, 0] + b * p[:, 1] + u, c * p[:, 0] + e * p[:, 1] + v])
                else:
                    p = (p + corners[rng.integers(0, 3, many)]) / 2
                if k > 15:
                    out.append(p)
            z = np.concatenate(out) @ [1, -1j]
            if kind == "fern":
                z = z * 1j                                  # lying down, to fill the screen
        lo, hi = complex(z.real.min(), z.imag.min()), complex(z.real.max(), z.imag.max())
        k = min((W - 30) / (hi - lo).real, (H - 24) / (hi - lo).imag)
        z = (z - (lo + hi) / 2) * k + complex(W / 2, H / 2)
        return np.column_stack([z.real, z.imag]).round().astype(int)

    def frame(self, i):
        n, i = divmod(i, self.LONG)
        done = min((i + 1) / (18 * self.fps), 1)
        if n != self.n or i < self.at:
            self.n, self.f = n, black()
            self.row = 0
        self.at = i
        if n % 2:                                           # one of the others
            kind = ("dragon", "fern", "triangles")[n // 2 % 3]
            pts = self._curve(kind)
            to = int(len(pts) * done)
            if kind == "dragon":
                f = black()
                with pen(f) as d:
                    d.line([tuple(p) for p in pts[:max(to, 2)]], 1, 1)
                return f
            f = black()
            f[pts[:to, 1], pts[:to, 0]] = True
            return f
        to = int(H * done)
        if to > self.row:                                   # a few lines more
            cx, cy, wide = self.SPOTS[n // 2 % len(self.SPOTS)]
            c = cx + (np.arange(W) - W / 2) / W * wide * 2 + 1j * (cy + (np.arange(self.row, to)[:, None] - H / 2) / W * wide * 2)
            z, count, going = np.zeros_like(c), np.zeros(c.shape), np.ones(c.shape, bool)
            for k in range(1, 220):
                z[going] = z[going] ** 2 + c[going]
                gone = going & (z.real ** 2 + z.imag ** 2 > 16)
                count[gone] = k
                going &= ~gone
                if not going.any():
                    break
            shade = np.where(count > 0, (count * (1 if wide > 1 else .5) % 8) / 8 * .8, 0)
            self.f[self.row:to] = _bayer(shade, self.row)
            self.row = to
        f = self.f.copy()
        if to < H:
            f[to:to + 2] = True                             # where it's got to
        return f


def _bayer(shade, top):
    """Gray as dots, for part of the screen."""
    whole = np.zeros((H, W))
    whole[top:top + len(shade)] = shade
    return bayer(whole)[top:top + len(shade)] & (shade > 0)


# -- stars and fireworks ----------------------------------------------------------


class LightSpeed(Saver):
    name, title, fps, frames = "lightspeed", "Light Speed", 30, 30 * 600
    loading = "Fastening our seat belts\u2026", art.bigger(icons.WARP)

    def __init__(self, sample=False, when=None):
        rng = np.random.default_rng(1977)
        self.x, self.y, self.z = rng.uniform(-1, 1, 260), rng.uniform(-1, 1, 260), rng.uniform(0, 1, 260)

    def frame(self, i):
        f, t = black(), i / self.fps
        far = lambda t: .16 * t + .75 * (np.floor(t / 20) + np.clip((t % 20 - 14) / 5, 0, 1) ** 2)      # every 20 seconds, a burst
        now, speed = far(t), far(t) - far(t - 1 / self.fps)
        cx, cy = W / 2 + 60 * np.sin(t * .13), H / 2 + 34 * np.sin(t * .17)
        z = (self.z - now) % 1 + .03
        back = z + speed * (1 + 5 * (speed > .008))
        with pen(f) as d:
            for x, y, a, b in zip(self.x, self.y, z, back):
                x1, y1, x2, y2 = cx + x * 90 / a, cy + y * 90 / a, cx + x * 90 / b, cy + y * 90 / b
                if -50 < x1 < W + 50 and -50 < y1 < H + 50:
                    d.line((x1, y1, x2, y2), 1, 1 + (a < .3) + (a < .12))
        return f


class GrandFinale(Saver):
    name, title = "grandfinale", "Grand Finale"
    loading = "Standing well back\u2026", art.bigger(art.as_icon(art.cairo("u")))
    EVERY = 1.1                                             # seconds from one rocket to the next

    def __init__(self, sample=False, when=None):
        pass

    @staticmethod
    @functools.lru_cache(64)
    def _rocket(k):
        rng = np.random.default_rng(1776 + k)
        kind, many = int(rng.integers(0, 4)), 70
        a = rng.uniform(0, 2 * np.pi, many)
        r = np.sqrt(rng.uniform(0, 1, many)) if kind in (0, 3) else np.ones(many) if kind == 1 else .55 + .45 * np.cos(a * 5) ** 2
        return int(rng.integers(70, W - 70)), int(rng.integers(50, 150)), kind, np.cos(a) * r, np.sin(a) * r, rng.uniform(70, 125)

    def frame(self, i):
        f, t = black(), i / self.fps
        rush = t % 60 > 48                                  # the finale
        every = self.EVERY
        starts = [(k, k * every) for k in range(max(int(t / every) - 5, 0), int(t / every) + 1)]
        if rush:
            starts += [(10000 + k, k * .3) for k in range(int(t / .3) - 14, int(t / .3) + 1)]
        with pen(f) as d:
            for k, at in starts:
                x, y, kind, dx, dy, size = self._rocket(k)
                age = t - at
                if age < 1:                                 # on its way up
                    up = 270 - (270 - y) * (1 - (1 - age) ** 2)
                    d.line((x, up, x, min(up + 14 * (1 - age) + 2, 270)), 1, 2)
                elif age < 4:
                    b = age - 1
                    spread, fall = size * (1 - np.exp(-2.4 * b)), 16 * b * b * (2.2 if kind == 3 else 1)
                    px, py = x + dx * spread, y + dy * spread + fall
                    old = max(b - .16, 0)
                    qx, qy = x + dx * size * (1 - np.exp(-2.4 * old)), y + dy * size * (1 - np.exp(-2.4 * old)) + 16 * old * old * (2.2 if kind == 3 else 1)
                    lit = np.random.default_rng(i * 97 + k).random(len(px)) > (b - 1) / 2
                    for a, c, e, g in zip(px[lit], py[lit], qx[lit], qy[lit]):
                        if c < 268:
                            d.line((a, c, e, g), 1, 2 if b < .7 else 1)
        water = f[270 - 2 * (H - 272):270:2][::-1]          # and once more, in the river
        rows = np.arange(H - 272)
        for y in rows[: len(water)]:
            if y % 3:
                f[272 + y] = np.roll(water[y], int(3 * np.sin(y * .7 + t * 4))) & ((np.arange(W) + y) % 2 == 0)
        f[270] = True
        return f
