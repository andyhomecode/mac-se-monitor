"""Screen savers, for the Screen Saver button. They never come round by themselves. The Flying Toasters are in toasters.py.

Night Lights: a sky full of stars, and a city under it made only of its windows, which go on, and one by one off again. Then it's another
city. It's after the look of After Dark's Starry Night, but the buildings are real boxes in perspective: we see two sides of each.
Mirror Lines: two points bounce around, the line between them leaves a trail, and mirrors make the most of it.
Happy Mac: it bounces around, and sees the corners coming. If it hits one, the whole screen blinks.
Wire Maze: a walk through a maze of straight lines, to a cup of coffee."""
import collections
import random

import numpy as np

import art
import cryptids
import icons
from paint import black, fill, pen, shape, words
from screen import H, W, font


class Saver:
    fps, seconds, frames = 20, 60, 20 * 600
    box, enter, asked = None, "iris", True                  # asked: only ever by hand


# -- the city ---------------------------------------------------------------------


class NightLights(Saver):
    name, title = "nightlights", "Night Lights"
    loading = "Paying the electric bill\u2026", art.bigger(icons.CITY)
    NIGHT = 100                                             # seconds a city lasts
    STARS, FLIGHTS = 260, ((16, 1), (52, -1), (78, 1))      # FLIGHTS: when a plane comes, and which way it goes
    UFO, UFO_AT = 7, 34                                     # one city in so many has a visitor, this many seconds in
    LENS, EYE, HORIZON = 230, 34, 270                       # we're on a roof, this many meters up

    def __init__(self, sample=False, when=None):
        self.city = None, None

    def _see(self, p):
        """Where points (x, y ahead, height) are on the screen."""
        p = np.asarray(p, float)
        return np.stack([W / 2 + self.LENS * p[..., 0] / p[..., 1], self.HORIZON - self.LENS * (p[..., 2] - self.EYE) / p[..., 1]], -1)

    def _block(self, rng, x, y, wide, deep, tall, turn, base=0):
        """The two sides of a building that we can see: ([its outline], [its windows, as x, y, how wide])"""
        ax, ay = np.array([np.cos(turn), np.sin(turn)]), np.array([-np.sin(turn), np.cos(turn)])
        mid = np.array([x, y], float)
        corners = [mid + ax * a * wide / 2 + ay * b * deep / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        outline, windows, asleep = [], [], rng.uniform(.04, .3)
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            out = np.array([(b - a)[1], -(b - a)[0]])        # which way this side faces
            if out @ a >= 0:
                continue
            quad = self._see([(*a, base), (*a, tall), (*b, tall), (*b, base)])
            outline.append(quad)
            across, near = abs(quad[1][0] - quad[2][0]), min(a[1], b[1])
            front = k in (0, 2)
            cols, rows = int((across - 3) // (5 if front else 4)), int((tall - base) * self.LENS / near // (6 if front else 5))
            if cols < 1 or rows < 1:
                continue
            u, v = (np.arange(cols) + .5) / cols, (np.arange(rows) + .6) / rows
            u, v = (g.ravel() for g in np.meshgrid(u, v))
            lit = rng.random(len(u)) > asleep + (0 if front else .27)            # one side has fewer lights on
            q = a + (b - a) * u[lit, None]
            at = self._see(np.column_stack([q, tall - (tall - base) * v[lit]]))
            windows.append(np.column_stack([at, np.full(len(at), 3 if front else 2)]))
        return outline, windows

    def _build(self, n):
        """A city: (stars, windows: x, y, how wide, when they go on and off, beacons)"""
        rng = np.random.default_rng(1200 + n)
        hidden, kept, beacons, blocks = black(), [], [], []
        for far, tallest, gap in ((140, 92, 12), (215, 178, 16), (320, 270, 26)):              # three rows, nearest first
            x = -far * W / 2 / self.LENS - rng.uniform(0, 30)
            while x < far * W / 2 / self.LENS + 20:
                wide, deep = rng.uniform(54, 84) * far / 300, rng.uniform(44, 70) * far / 300
                room = (wide + deep) * .7
                tall = tallest * rng.triangular(.35, .55, 1)
                blocks.append((x + room / 2, far + rng.uniform(-12, 12), wide, deep, tall))
                x += room + rng.uniform(0, gap) * (1 if rng.random() < .75 else 3)
        turn = rng.choice((-1, 1)) * rng.uniform(.45, .7)    # the streets all go the same way
        for x, y, wide, deep, tall in blocks:
            parts = [(wide, deep, tall, 0)]
            if tall > 110 and rng.random() < .6:            # a smaller top on the tall ones
                parts.append((wide * .6, deep * .6, tall * 1.18, tall))
            mine = black()
            for w, d, top, base in parts:
                outline, windows = self._block(rng, x, y, w, d, top, turn, base)
                for g in windows:
                    gx, gy = np.rint(g[:, 0]).astype(int) - 1, np.rint(g[:, 1]).astype(int)
                    on = (gx >= 0) & (gx < W - 3) & (gy >= 0) & (gy < H - 3)
                    gx, gy, g = gx[on], gy[on], g[on]
                    free = ~hidden[gy, gx] & ~hidden[gy + 2, gx + 2]
                    kept.append(np.column_stack([gx, gy, g[:, 2]])[free])
                for quad in outline:
                    mine |= shape(quad)
            if len(parts) > 1:
                bx, by = self._see((x, y, parts[-1][2] + 14))
                if 4 < bx < W - 4 and not hidden[int(by), int(bx)]:
                    beacons.append((bx, by))
            hidden |= mine
            hidden[:, 2:] |= mine[:, :-2]; hidden[:, :-2] |= mine[:, 2:]; hidden[:-3] |= mine[3:]            # a dark edge, so each one stands out
        w = np.concatenate(kept).astype(int)
        on, off = 3 + 42 * rng.random(len(w)) ** .8, 62 + 30 * rng.random(len(w)) ** .7
        stars = np.column_stack([rng.integers(1, W - 2, self.STARS), rng.integers(1, 300, self.STARS), rng.random(self.STARS) < .3])
        return stars[~hidden[stars[:, 1], stars[:, 0]]], w, on, off, beacons

    def frame(self, i):
        n, t = divmod(i / self.fps, self.NIGHT)
        if self.city[0] != n:
            self.city = n, self._build(int(n))
        stars, w, on, off, beacons = self.city[1]
        f = black()
        up = stars[np.arange(len(stars)) < min(t * 60, (self.NIGHT - t) * 300)]
        up = up[np.random.default_rng(i // 3).random(len(up)) > .03]                   # they twinkle
        big = up[up[:, 2] > 0]
        f[up[:, 1], up[:, 0]] = True
        for dy, dx in ((0, 1), (1, 0), (1, 1)):
            f[big[:, 1] + dy, big[:, 0] + dx] = True
        lit = w[(on < t) & (t < off)]
        for dx in range(3):
            some = lit[lit[:, 2] > dx]
            for dy in range(3):
                f[some[:, 1] + dy, some[:, 0] + dx] = True
        with pen(f) as d:
            if t % 23 > 22:                                 # a shooting star
                go, k = t % 23 - 22, int(t // 23)
                x, y = 60 + k * 97 + go * 150, 14 + k * 9 + go * 46
                d.line((x - 34 * (1 - go), y - 10 * (1 - go), x, y), 1)
            for k, (x, y) in enumerate(beacons):
                if (t + k * .4) % 1.6 < .5 and 1 < t < 94:
                    d.ellipse((x - 2, y - 2, x + 3, y + 3), 1)
        for k, (start, way) in enumerate(self.FLIGHTS):
            if 0 < t - start < 20:
                self._plane(f, t - start, way, 40 + (int(n) * 37 + k * 61) % 130)
        if n % self.UFO == self.UFO - 2 and 0 < t - self.UFO_AT < 11:
            self._ufo(f, t - self.UFO_AT)
        return f

    @staticmethod
    def _plane(f, t, way, y):
        """A jet with no lights on inside. It's darker than the night, and its lights blink."""
        x = W / 2 - way * (W / 2 + 60) + way * t * 32
        y -= t * 1.2
        at = lambda *pts: [(x + way * a, y + b) for a, b in pts]
        with pen(f) as d:
            for pts in (((-34, -3), (24, -4), (34, 0), (28, 4), (-26, 4)), ((-36, -16), (-28, -16), (-18, -2), (-34, -2)), ((-4, 0), (10, 0), (-10, 15), (-17, 15)), ((-4, -2), (4, -2), (-9, -9), (-13, -9))):
                d.polygon(at(*pts), 0)
            spot = lambda a, b, r: d.ellipse((x + way * a - r, y + b - r, x + way * a + r, y + b + r), 1)
            if t % 1.2 < .12 or .24 < t % 1.2 < .36:        # the strobe goes twice
                spot(-14, 14, 3)
            if t % 1.2 > .7:
                spot(-32, -16, 1.5)
            spot(33, 0, 1)

    @staticmethod
    def _ufo(f, t):
        """It comes down out of the stars, has a look at the city from three places, and leaves the way they do."""
        stops = [(-60, 20), (120, 70), (380, 46), (250, 110)]
        k, q = divmod(min(t, 8.99) / 3, 1)
        a, b = stops[int(k)], stops[int(k) + 1]
        q = min(q * 2.2, 1); q = q * q * (3 - 2 * q)
        away = max(t - 9, 0)
        x, y = a[0] + (b[0] - a[0]) * q + 330 * away ** 2, a[1] + (b[1] - a[1]) * q + 2.5 * np.sin(t * 5) - 160 * away ** 2
        if q == 1 and not away:                             # what's it looking for?
            sway = 26 * np.sin(t * 3)
            fill(f, shape([(x - 5, y + 6), (x + 5, y + 6), (x + sway + 34, y + 130), (x + sway - 34, y + 130)]) & ~f, .22)
        with pen(f) as d:
            d.ellipse((x - 11, y - 13, x + 11, y + 7), 0, 1); d.ellipse((x - 25, y - 4, x + 25, y + 7), 1, 0)
            for j in range(5):
                if (j + int(t * 8)) % 3:
                    d.rectangle((x - 17 + j * 8, y + 1, x - 15 + j * 8, y + 3), 0)


# -- the lines ---------------------------------------------------------------------


def bounce(t, far):
    """Back and forth between 0 and far."""
    t = t % (2 * far)
    return far - abs(far - t)


class MirrorLines(Saver):
    name, title, fps = "mirrorlines", "Mirror Lines", 30
    frames = 30 * 600
    loading = "Polishing the mirrors\u2026", art.bigger(icons.MIRROR)
    TURN = 24                                               # seconds until the next arrangement

    def __init__(self, sample=False, when=None):
        self.rng = None

    def frame(self, i):
        n, t = divmod(i, self.TURN * self.fps)
        rng = random.Random(77 + n)
        sides, trail, gap = rng.choice((2, 4, 4, 6, 8)), rng.choice((18, 26, 36)), rng.choice((2, 3, 4))
        speeds, starts = [rng.uniform(1.6, 4.6) for _ in range(4)], [rng.uniform(0, 900) for _ in range(4)]
        born, dies = t // gap, (self.TURN * self.fps - t) // gap
        f = black()
        with pen(f) as d:
            for k in range(min(trail, born + 1, dies)):
                at = (t // gap - k) * gap
                x1, y1, x2, y2 = (bounce(s + v * at, far) for s, v, far in zip(starts, speeds, (W - 1, H - 1, W - 1, H - 1)))
                if sides <= 4:
                    flips = ((0, 0), (1, 1)) if sides == 2 else ((0, 0), (1, 0), (0, 1), (1, 1))
                    for fx, fy in flips:
                        d.line([(W - 1 - x if fx else x, H - 1 - y if fy else y) for x, y in ((x1, y1), (x2, y2))], 1)
                else:                                       # round the middle, like a kaleidoscope
                    a, b = (complex(x - W / 2, (y - H / 2)) * .62 for x, y in ((x1, y1), (x2, y2)))
                    for s in range(sides // 2):
                        turn = np.exp(2j * np.pi * s / (sides // 2))
                        for p, q in ((a * turn, b * turn), (a.conjugate() * turn, b.conjugate() * turn)):
                            d.line((W / 2 + p.real, H / 2 + p.imag, W / 2 + q.real, H / 2 + q.imag), 1)
        return f


# -- the Mac ----------------------------------------------------------------------


class HappyMac(Saver):
    name, title, fps = "happymac", "Happy Mac", 30
    frames = 30 * 600
    loading = "Checking the corners\u2026", art.happy_mac("happy", 2)
    TIMES, SPEED = 3, (3, 2.7)                             # how large, and dots a frame each way
    CLOSE, HIT, NEARLY = 120, 5, 24                         # how far off it sees a corner coming, what counts as a hit, and as heading for one
    START = 20, 200                                         # it hits one after 9 seconds, and then every minute or less

    def __init__(self, sample=False, when=None):
        h, w = art.happy_mac("happy", self.TIMES)[0].shape
        self.far = W - w, H - h
        self.hits, self.looked = [], 0                      # the frames it hit a corner on, as far as we've looked

    def _at(self, i):
        return tuple(int(bounce(s + v * i, far)) for s, v, far in zip(self.START, self.SPEED, self.far))

    def _off(self, i):
        """How far from the nearest corner: (across, down)."""
        return tuple(min(p, far - p) for p, far in zip(self._at(i), self.far))

    def _heading(self, i):
        """Is it on its way into a corner? It has to be close, and going there both ways, not past it or away from it."""
        now, then = self._at(i), self._at(i + 2)
        left = [far - p if q > p else p for p, q, far in zip(now, then, self.far)]     # to the walls it's going to
        a, b = (d / v for d, v in zip(left, self.SPEED))    # frames until it gets to each
        return np.hypot(*left) < self.CLOSE and abs(a - b) * min(self.SPEED) <= self.NEARLY

    def _last_hit(self, i):
        """The last frame it hit a corner on. A hit is when it bounces off one side within HIT dots of the end of it."""
        for k in range(self.looked, i + 1):
            if k and max(self._off(k)) <= self.HIT and not (self.hits and k - self.hits[-1] < 20):
                self.hits.append(k)
        self.looked = max(self.looked, i + 1)
        return max((k for k in self.hits if k <= i), default=-999)

    def frame(self, i):
        x, y = self._at(i)
        since = i - self._last_hit(i)
        mood = "delighted" if since < 75 else "surprised" if self._heading(i) else "happy"
        f = black()
        art.stamp(f, art.happy_mac(mood, self.TIMES), x, y)
        return ~f if since < 30 and since // 5 % 3 == 0 else f                      # the whole screen blinks, twice


# -- the maze ---------------------------------------------------------------------


class WireMaze(Saver):
    name, title = "wiremaze", "Wire Maze"
    loading = "Leaving a trail of crumbs\u2026", art.bigger(icons.MAZE)
    ROOMS, STEP, TURN = 7, 8, 9                             # rooms each way; frames to walk one square, and to turn a corner
    LENS = 380

    def __init__(self, sample=False, when=None):
        self.walks, self.hiding = [], {}
        self.across = (np.arange(W) - W / 2 + .5) / self.LENS

    def _dig(self, n):
        """A maze, as squares that are wall or not, and the way from one corner to the farthest dead end."""
        rng, size = random.Random(4000 + n), self.ROOMS * 2 + 1
        wall, stack = np.ones((size, size), bool), [(1, 1)]
        wall[1, 1] = False
        while stack:
            y, x = stack[-1]
            ways = [(dy, dx) for dy, dx in ((0, 2), (2, 0), (0, -2), (-2, 0)) if 0 < y + dy < size and 0 < x + dx < size and wall[y + dy, x + dx]]
            if not ways:
                stack.pop()
                continue
            dy, dx = rng.choice(ways)
            wall[y + dy // 2, x + dx // 2] = wall[y + dy, x + dx] = False
            stack.append((y + dy, x + dx))
        came, queue = {(1, 1): None}, collections.deque([(1, 1)])
        while queue:
            last = queue.popleft()
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                to = last[0] + dy, last[1] + dx
                if not wall[to] and to not in came:
                    came[to] = last
                    queue.append(to)
        way = [last]
        while came[way[-1]]:
            way.append(came[way[-1]])
        return wall, way[::-1]

    def _walk(self, n):
        """A maze and where we are in it at each frame: (y, x, which way we look)."""
        wall, way = self._dig(n)
        look = [np.arctan2(b[0] - a[0], b[1] - a[1]) for a, b in zip(way, way[1:])]
        poses = [(way[0][0], way[0][1], look[0])] * 12
        for k, (a, b) in enumerate(zip(way, way[1:-1])):    # and stop in front of the last square
            if k and look[k] != look[k - 1]:
                by = (look[k] - look[k - 1] + np.pi) % (2 * np.pi) - np.pi
                for s in range(1, self.TURN + 1):
                    e = s / self.TURN
                    poses.append((*a, look[k - 1] + by * e * e * (3 - 2 * e)))
            poses += [(a[0] + (b[0] - a[0]) * s / self.STEP, a[1] + (b[1] - a[1]) * s / self.STEP, look[k]) for s in range(1, self.STEP + 1)]
        a, b = way[-2], way[-1]
        if len(look) > 1 and look[-1] != look[-2]:
            by = (look[-1] - look[-2] + np.pi) % (2 * np.pi) - np.pi
            poses += [(*a, look[-2] + by * s / self.TURN) for s in range(1, self.TURN + 1)]
        return wall, way[-1], poses + [(*a, look[-1])] * 110

    def _see(self, wall, pose):
        """For each column of the screen: how far the wall is, and which piece of it."""
        y, x, a = pose[0] + .5, pose[1] + .5, pose[2]
        dx, dy = np.cos(a) - np.sin(a) * self.across, np.sin(a) + np.cos(a) * self.across
        dx, dy = (np.where(abs(v) < 1e-9, 1e-9, v) for v in (dx, dy))
        cx, cy = np.full(W, int(x)), np.full(W, int(y))
        sx, sy = np.sign(dx).astype(int), np.sign(dy).astype(int)
        tx, ty = (cx + (sx > 0) - x) / dx, (cy + (sy > 0) - y) / dy
        far, side, going = np.zeros(W), np.zeros(W, int), np.ones(W, bool)
        while going.any():
            first = tx < ty
            for go, t, c, s, d, k in ((going & first, tx, cx, sx, dx, 0), (going & ~first, ty, cy, sy, dy, 1)):
                far[go], side[go] = t[go], k
                c[go] += s[go]
                t[go] += abs(1 / d[go])
            going &= ~wall[cy, cx]
        return np.maximum(far, .05), side, cx, cy

    def frame(self, i):
        n = 0
        while True:                                         # which maze we're in by now
            if n == len(self.walks):
                self.walks.append(self._walk(n))
            if i < len(self.walks[n][2]):
                break
            i -= len(self.walks[n][2])
            n += 1
        wall, goal, poses = self.walks[n]
        pose = poses[i]
        if i == 0 or n not in self.hiding:                  # who it is this time
            self.hiding[n] = cryptids.deal()
        far, side, cx, cy = self._see(wall, pose)
        tall = self.LENS / 2 / far
        bob = 3 * np.sin((pose[0] + pose[1]) * np.pi)
        top, foot = H / 2 - tall + bob, H / 2 + tall + bob
        plane = np.where(side == 0, cx, cy)
        f = black()
        with pen(f) as d:
            cuts = [0, *(np.flatnonzero((np.diff(cx) != 0) | (np.diff(cy) != 0) | (np.diff(side) != 0)) + 1), W]
            for a, b in zip(cuts, cuts[1:]):
                for edge in (top, foot):
                    d.line((a, edge[a], b - 1, edge[b - 1]), 1, 2)
                if a:
                    near = a if far[a] < far[a - 1] else a - 1
                    if side[a] == side[a - 1] and plane[a] == plane[a - 1]:
                        for y in range(int(max(top[near], 0)), int(min(foot[near], H)), 8):          # only a seam
                            d.point((a, y), 1)
                    else:
                        d.line((a, top[near], a, foot[near]), 1, 2)
        gy, gx = goal[0] - pose[0], goal[1] - pose[1]
        ahead, aside = gx * np.cos(pose[2]) + gy * np.sin(pose[2]), gy * np.cos(pose[2]) - gx * np.sin(pose[2])
        if ahead > .3:                                      # what we came for
            ink, mask = cryptids.dance(self.hiding[n], i / self.fps)
            size = 2 / ahead
            high, wide = int(ink.shape[0] * size), int(ink.shape[1] * size)
            if high > 3:
                x0, y0 = int(W / 2 + aside / ahead * self.LENS - wide / 2), int(min(H / 2 + self.LENS / 2 / ahead + bob, H - 2) - high)
                ys, xs = np.mgrid[min(max(y0, 0), H):max(min(y0 + high, H), 0), min(max(x0, 0), W):max(min(x0 + wide, W), 0)]
                if ys.size:
                    py, px = ((ys - y0) / size).astype(int).clip(0, ink.shape[0] - 1), ((xs - x0) / size).astype(int).clip(0, ink.shape[1] - 1)
                    show = mask[py, px] & (far[xs] > ahead)
                    f[ys[show], xs[show]] = ink[py, px][show]
        if 10 < len(poses) - i < 92:
            with pen(f) as d:
                tip = [(286, 78), (268, 146 if self.hiding[n] not in ("jackalope", "tsuchinoko") else 190), (322, 78)]
                d.line([*tip, tip[0]], 0, 5); d.rounded_rectangle((104, 14, 408, 82), 18, 0); d.polygon(tip, 1); d.rounded_rectangle((107, 17, 405, 79), 16, 1)
                words(d, 256, 24, cryptids.FOUND, font(36, "New York", "bold"), 0, .5)
        left = min(i, len(poses) - 1 - i)                   # the lights go down between mazes
        if left < 10:
            f &= np.random.default_rng(5).random((H, W)) < left / 10
        return f
