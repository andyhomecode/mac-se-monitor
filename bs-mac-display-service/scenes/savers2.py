"""More screen savers, of the kind people had in 1990.

Tidy Disk: a disk puts itself in order, one block at a time. Fresh Powder: the snowman got off his island, and there's a snowball after him.
Game of Life: Conway's. Fractals: a line at a time, as slowly as they really came. Light Speed: stars. Grand Finale: fireworks."""
import functools

import numpy as np

import art
import icons
from paint import black, large, pattern, pen, words
from scenes.savers import Saver
from screen import H, W, bayer, font

# -- the disk --------------------------------------------------------------------


class TidyDisk(Saver):
    name, title = "tidydisk", "Tidy Disk"
    loading = "Finding somewhere to put things\u2026", art.bigger(icons.PLATTER)
    RINGS, EACH = 9, 5                                      # and frames to move one block
    LOOKS = 0, 1, "stripes", .35, "grass", .75, "waves"      # free, then one for each file
    FILES = "Taxes 1986", "Recipes", "Novel, chapter 1", "Letters to Mom", "Budget", "High scores"

    def __init__(self, sample=False, when=None):
        gy, gx = np.mgrid[0:H, 0:W]
        out, around = np.hypot(gx - 171, gy - 171), np.arctan2(gy - 171, gx - 171) % (2 * np.pi)
        ring = ((165 - out) // 14).astype(int)
        self.start, self.where, n = [], np.full((H, W), -1), 0
        for r in range(self.RINGS):
            many = 60 - r * 5
            at = (around / (2 * np.pi) * many)
            here = (ring == r) & (out < 165) & ((165 - out) % 14 > 1.5) & (np.minimum(at % 1, 1 - at % 1) * 2 * np.pi / many * out > .9)
            self.where[here] = n + at[here].astype(int)
            self.start += [(158 - r * 14, (k + .5) / many * 2 * np.pi) for k in range(many)]
            n += many
        self.many, self.looks, self.disk = n, np.stack([pattern(p) if p not in (0, 1) else np.full((H, W), bool(p)) for p in self.LOOKS]), None

    def _mess(self, n):
        """A disk in a mess, and the moves that tidy it: (from, to, which file)."""
        rng = np.random.default_rng(900 + n)
        now = rng.choice(7, self.many, p=[.3, .16, .13, .12, .11, .1, .08])
        after, moves, start = np.sort(np.where(now == 0, 9, now)), [], now.copy()
        for k, want in enumerate(after):
            want = 0 if want == 9 else want
            if want and now[k] != want:
                last = np.flatnonzero(now == want)[-1]
                moves.append((int(last), k, int(want)))
                now[last], now[k] = now[k], want
        return start, moves

    def frame(self, i):
        n = 0
        while True:
            if not self.disk or self.disk["n"] != n:
                start, moves = self._mess(n)
                self.disk = dict(n=n, start=start, moves=moves, now=start.copy(), done=0)
            long = len(self.disk["moves"]) * self.EACH + 160
            if i < long:
                break
            i, n = i - long, n + 1
        d_ = self.disk
        to, part = divmod(max(i - 60, 0), self.EACH)
        to = min(to, len(d_["moves"]))
        if to < d_["done"]:
            d_["now"], d_["done"] = d_["start"].copy(), 0
        for a, b, _ in d_["moves"][d_["done"]:to]:
            d_["now"][a], d_["now"][b] = d_["now"][b], d_["now"][a]
        d_["done"] = to
        gy, gx = np.mgrid[0:H, 0:W]
        f = (self.where >= 0) & self.looks[d_["now"][self.where], gy, gx]
        f |= (self.where >= 0) & (d_["now"][self.where] == 0) & ((gx + gy * 2) % 7 == 0)
        busy = to < len(d_["moves"]) and i > 60
        with pen(f) as d:
            d.ellipse((171 - 26, 171 - 26, 171 + 26, 171 + 26), 0, 1, 3)
            a = i * .3
            d.ellipse((171 + 14 * np.cos(a) - 4, 171 + 14 * np.sin(a) - 4, 171 + 14 * np.cos(a) + 4, 171 + 14 * np.sin(a) + 4), 1)
            if busy:                                        # the arm goes from one to the other
                a, b, which = d_["moves"][to]
                r, turn = self.start[a if part < self.EACH / 2 else b]
                x, y = 171 + r * np.cos(turn), 171 + r * np.sin(turn)
                d.line((350, 330, x, y), 0, 9); d.line((350, 330, x, y), 1, 4)
                d.ellipse((x - 9, y - 9, x + 9, y + 9), 0, 1, 3)
            d.ellipse((338, 318, 362, 342), 1, 0, 3)
            words(d, 352, 10, "Tidy Disk", font(24, "New York", "bold"))
            left = len(d_["moves"])
            words(d, 352, 60, f"{100 * to // max(left, 1)}%", font(48, "New York", "bold"))
            d.rectangle((352, 128, 502, 146), 0, 1); d.rectangle((355, 131, 355 + 144 * to / max(left, 1), 143), 1)
            if busy:
                words(d, 352, 166, "Now moving", font(24, "New York"))
                large(d, 352, 198, self.FILES[which - 1], 156, (24, 18))
            else:
                large(d, 352, 166, "What a mess!" if i <= 60 else "Much better.", 156, (24, 18))
        return f


# -- the slope -------------------------------------------------------------------


class FreshPowder(Saver):
    name, title = "freshpowder", "Fresh Powder"
    loading = "Waxing the skis\u2026", art.bigger(icons.SKIS)
    LAP, PACE, HIM = 60, 9, 150                             # seconds until the snowball comes again; dots a frame; how far down he is

    def __init__(self, sample=False, when=None):
        self.trees = [art.cairo("L", k, night=True) for k in (2, 3)] + [art.cairo("^", 2, night=True)]

    @staticmethod
    def _path(y):
        """Where he skis, that far down the hill."""
        return 256 + 120 * np.sin(y / 310) + 62 * np.sin(y / 127 + 1)

    @functools.lru_cache(64)
    def _row(self, n):
        """What's on a stretch of the hill, 60 dots of it: [(what, x, y)], never in his way."""
        rng, out = np.random.default_rng(31 + n), []
        for _ in range(3):
            x, y = int(rng.integers(-20, W + 20)), n * 60 + int(rng.integers(0, 60))
            if min(abs(x - self._path(y + k)) for k in (-50, 0, 50)) > 62:
                out.append((int(rng.choice(4, p=[.4, .25, .1, .25])), x, y))
        if n % 13 == 6:                                     # a jump, right where he's going
            out.append((9, int(self._path(n * 60)), n * 60))
        return sorted(out, key=lambda o: o[2])

    def frame(self, i):
        f, down = black(), i * self.PACE
        him = down + self.HIM
        rows = range(max(down // 60 - 2, 0), (down + H) // 60 + 3)
        things = [o for n in rows for o in self._row(n)]
        since = him - (him - 360) // 780 * 780 - 360        # dots since the last jump
        up = 62 * np.sin(np.pi * since / 300) if 0 <= since < 300 and him > 360 else 0
        x, slope = self._path(him), self._path(him + 20) - self._path(him - 20)
        t = i / self.fps % self.LAP
        with pen(f) as d:
            for side in (-6, 6):                            # his tracks
                run = [(self._path(y) + side, y - down) for y in range(down, him, 8) if not ((y - 360) % 780 < 300 and y > 360)]
                d.point([(px + k, py) for px, py in run for k in (0, 1)], 1)
            for what, tx, ty in things:
                if what == 9:
                    d.polygon([(tx - 34, ty - down + 6), (tx + 34, ty - down + 6), (tx + 24, ty - down - 12), (tx - 24, ty - down - 12)], 1)
                    d.line((tx - 28, ty - down, tx + 28, ty - down), 0)
                elif what == 3:                             # a bump
                    d.arc((tx - 14, ty - down - 8, tx + 14, ty - down + 8), 180, 360, 1, 2)
        before = [o for o in things if o[0] < 3 and o[2] <= him]
        for what, tx, ty in before:
            self._tree(f, what, tx, ty - down)
        ball = None
        if t > 28:                                          # here it comes
            go = (t - 28) / 24
            ball = -60 + (self.HIM + 30) * min(go * 1.15, 1) - 20 + (max(go - .87, 0) * 1500), 12 + 44 * min(go, 1)
            if ball[0] < self.HIM:
                self._ball(f, self._path(down + ball[0]) , *ball, i)
        aside = 74 * np.clip((t - 46) / 1.5, 0, 1) * np.clip((55 - t) / 3, 0, 1)        # out of the way, just in time
        self._skier(f, x + aside * (1 if x < 256 else -1), self.HIM - up, np.clip(slope / 24, -1, 1), up, i, ball is not None and t < 47)
        for what, tx, ty in things:
            if what < 3 and ty > him:
                self._tree(f, what, tx, ty - down)
        if ball and ball[0] >= self.HIM:
            self._ball(f, self._path(him), *ball, i)
        if 49 < t < 53 or up > 45 and not ball:
            word = "Phew!" if t > 49 else "Wheee!"
            sx = x + aside * (1 if x < 256 else -1)
            sx = sx + 40 if sx < 340 else sx - 150
            with pen(f) as d:
                d.rounded_rectangle((sx, 26 - 8 * (up > 45), sx + 108, 62 - 8 * (up > 45)), 10, 1, 0)
                words(d, sx + 54, 28 - 8 * (up > 45), word, font(24, "New York", "bold"), 0, .5)
        return f

    def _tree(self, f, what, x, y):
        pic = self.trees[what]
        art.stamp(f, pic, x - pic[0].shape[1] // 2, y - pic[0].shape[0])

    @staticmethod
    def _ball(f, x, y, r, i):
        with pen(f) as d:
            d.ellipse((x - r, y - r, x + r, y + r), 1, 0, 2)
            for k in range(5):                              # lumps, going round
                a = i * .35 + k * 1.26
                if np.cos(a) > -.2:
                    px, py = x + r * .6 * np.sin(k * 2.4), y + r * .75 * np.sin(a)
                    d.arc((px - 7, py - 4, px + 7, py + 4), 0, 180, 0, 2)
            d.line([(x - r - 8, y + r * .3 - 14), (x - r - 4, y + r * .3)], 1); d.line([(x + r + 8, y + r * .3 - 14), (x + r + 4, y + r * .3)], 1)

    @staticmethod
    def _skier(f, x, y, lean, up, i, scared):
        with pen(f) as d:
            if up:                                          # his shadow stays on the snow
                d.ellipse((x - 16, y + up + 4, x + 16, y + up + 10), None, 1)
            dx = lean * 13
            for side in (-7, 7):
                d.line((x + side - dx * .6, y - 6, x + side + dx, y + 18), 0, 7); d.line((x + side - dx * .6, y - 6, x + side + dx, y + 18), 1, 3)
            hx, hy, tail = x + lean * 6, y - 20, 26 + 4 * np.sin(i * .7)
            end = hx - 14 - lean * 16, hy + 9 - tail         # his scarf flies behind him
            d.line((hx, hy + 9, *end), 0, 8); d.line((hx, hy + 9, *end), 1, 4)
            for oy, r in ((0, 15), (-20, 11)):
                d.ellipse((x - r - lean * oy * .3, y + oy - r, x + r - lean * oy * .3, y + oy + r), 1, 0, 2)
            d.line((hx - 9, hy + 10, hx + 9, hy + 10), 0, 4)
            wave = 8 * np.sin(i * .9) if scared or up else 0
            for side in (-1, 1):
                d.line((hx + side * 9, hy + 10, hx + side * 27, hy + (2 - 16 * bool(up or scared)) + wave * side), 1, 3)
            if scared:                                      # looking back up
                d.ellipse((hx - 6, hy - 6, hx - 1, hy - 1), 0); d.ellipse((hx + 1, hy - 6, hx + 6, hy - 1), 0)
            else:
                d.rectangle((hx - 5, hy, hx - 3, hy + 3), 0); d.rectangle((hx + 3, hy, hx + 5, hy + 3), 0); d.polygon([(hx - 2, hy + 3), (hx + 2, hy + 3), (hx, hy + 13)], 1, 0)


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
