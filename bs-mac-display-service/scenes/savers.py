"""Screen savers, for the Screen Saver button. They never come round by themselves. The Flying Toasters are in toasters.py.

Night Lights: a city's windows go on, and one by one off again, and then it's another city.
Mirror Lines: two points bounce around, the line between them leaves a trail, and mirrors make the most of it.
Wire Maze: a walk through a maze of straight lines, to whoever's waiting at the end.
Snowed Under: a snowman on a desert island. It's not where he meant to go."""
import collections
import random

import numpy as np

import art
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

    def __init__(self, sample=False, when=None):
        self.city = None, None

    def _build(self, n):
        """A city: (stars, where buildings hide them, windows: x, y, when they go on and off, beacons)"""
        rng = np.random.default_rng(1200 + n)
        hidden, windows, beacons = black(), [], []
        x = -int(rng.integers(0, 30))
        while x < W:
            wide, tall = int(rng.integers(5, 12)) * 8, int(rng.triangular(60, 120, 285))
            top = H - tall
            hidden[max(top, 0):, max(x, 0):x + wide] = True
            if tall > 190:                                  # the tall ones step in, and have a mast
                step = wide // 4 // 8 * 8
                hidden[top - 24:top, max(x + step, 0):max(x + wide - step, 0)] = True
                hidden[top - 52:top - 24, max(x + wide // 2, 0):max(x + wide // 2 + 2, 0)] = True
                beacons.append((x + wide // 2, top - 54))
            asleep = rng.random() * .5
            for wx in range(x + 4, x + wide - 4, 8):
                for wy in range(top + 8, H, 11):
                    if rng.random() > asleep:
                        windows.append((wx, wy))
            x += wide + int(rng.integers(-1, 5))
        w = np.array([(a, b) for a, b in windows if 0 <= a < W - 3 and b < H - 5])
        on = 1 + 46 * rng.random(len(w)) ** .8
        off = 58 + 34 * rng.random(len(w)) ** .7
        stars = np.column_stack([rng.integers(0, W, 130), rng.integers(0, 260, 130)])
        return stars[~hidden[stars[:, 1], stars[:, 0]]], hidden, w, on, off, beacons

    def frame(self, i):
        n, t = divmod(i / self.fps, self.NIGHT)
        if self.city[0] != n:
            self.city = n, self._build(int(n))
        stars, hidden, w, on, off, beacons = self.city[1]
        f = black()
        up = stars[np.arange(len(stars)) < t * 14]
        f[up[:, 1], up[:, 0]] = np.random.default_rng(i // 3).random(len(up)) > .04    # they twinkle
        lit = w[(on < t) & (t < off)]
        for dy in range(5):
            for dx in range(3):
                f[lit[:, 1] + dy, lit[:, 0] + dx] = True
        with pen(f) as d:
            if t % 23 > 22:                                 # a shooting star
                go, k = t % 23 - 22, int(t // 23)
                x, y = 60 + k * 97 + go * 150, 14 + k * 9 + go * 46
                d.line((x - 34 * (1 - go), y - 10 * (1 - go), x, y), 1)
            for k, (x, y) in enumerate(beacons):
                if (t + k * .4) % 1.6 < .5 and 1 < t < 94:
                    d.ellipse((x - 2, y - 2, x + 3, y + 3), 1)
            far = t * 9 - 60                                # the late flight
            if (t % 1) < .5:
                d.rectangle((far, 34, far + 1, 35), 1); d.rectangle((far + 9, 34, far + 10, 35), 1)
        return f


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


# -- the maze ---------------------------------------------------------------------


class WireMaze(Saver):
    name, title = "wiremaze", "Wire Maze"
    loading = "Leaving a trail of crumbs\u2026", art.bigger(icons.MAZE)
    ROOMS, STEP, TURN = 7, 8, 9                             # rooms each way; frames to walk one square, and to turn a corner
    LENS = 380

    def __init__(self, sample=False, when=None):
        self.walks, self.friend = [], self._outlined(icons.SNOWMAN)
        self.across = (np.arange(W) - W / 2 + .5) / self.LENS

    @staticmethod
    def _outlined(pic):
        """With a white edge, so his hat shows in the dark."""
        ink, mask = (np.pad(a, 1) for a in pic)
        fat = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        return ink | (fat & ~mask), fat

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
        return wall, way[-1], poses + [(*a, look[-1])] * 60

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
        if ahead > .3:                                      # the snowman, waiting at the end, out of the sun
            ink, mask = self.friend
            size = self.LENS * .5 / ahead / ink.shape[0]
            high, wide = int(ink.shape[0] * size), int(ink.shape[1] * size)
            if high > 3:
                x0, y0 = int(W / 2 + aside / ahead * self.LENS - wide / 2), int(H / 2 + self.LENS / 2 / ahead + bob - high)
                hop = int(8 * abs(np.sin(i * .5))) if len(poses) - i < 55 else 0
                ys, xs = np.mgrid[min(max(y0 - hop, 0), H):max(min(y0 - hop + high, H), 0), min(max(x0, 0), W):max(min(x0 + wide, W), 0)]
                if ys.size:
                    py, px = ((ys - y0 + hop) / size).astype(int).clip(0, ink.shape[0] - 1), ((xs - x0) / size).astype(int).clip(0, ink.shape[1] - 1)
                    show = mask[py, px] & (far[xs] > ahead)
                    f[ys[show], xs[show]] = ink[py, px][show]
        if 10 < len(poses) - i < 50:
            with pen(f) as d:
                d.rounded_rectangle((330, 40, 456, 84), 12, 1); d.polygon([(342, 82), (316, 104), (366, 82)], 1)
                words(d, 393, 47, "Shade!", font(24, "New York", "bold"), 0, .5)
        left = min(i, len(poses) - 1 - i)                   # the lights go down between mazes
        if left < 10:
            f &= np.random.default_rng(5).random((H, W)) < left / 10
        return f


# -- the snowman ------------------------------------------------------------------


SEA, SAND = 212, 262                                        # the horizon, and where he stands


class SnowedUnder(Saver):
    name, title = "snowedunder", "Snowed Under"
    loading = "Checking the forecast\u2026", art.bigger(icons.SNOWMAN)
    LONG = 16                                               # seconds for each thing that happens to him

    def __init__(self, sample=False, when=None):
        self.palm = art.cairo("1", 5, night=True)
        self.sand = shape((96, SAND - 6, 416, SAND + 58), "ellipse")

    def frame(self, i):
        n, t = divmod(i / self.fps, self.LONG)
        acts = [self._bottle, self._fishing, self._heat, self._ship, self._crab, self._snow]
        f = black()
        act = acts[int(n) % len(acts)]
        night = act == self._snow
        with pen(f) as d:
            if night:
                rng = np.random.default_rng(3)
                for x, y in zip(rng.integers(0, W, 60), rng.integers(0, SEA - 8, 60)):
                    d.point((int(x), int(y)), 1)
            else:
                self._sun(d, 70 + (n % 5) * 80, 48, t, 1 + .5 * (act == self._heat))
        if night:
            art.stamp(f, art.cairo("7", 2, night=False), 400, 24)
        act(f, t, True)
        with pen(f) as d:
            d.line((0, SEA, W, SEA), 1)
            for k in range(26):                             # the sea
                y = SEA + 8 + k % 13 * 9
                x = (k * 167 + t * (6 + k % 13) * (1 if k % 2 else -1)) % (W + 80) - 40
                d.arc((x, y, x + 14 + k % 13, y + 6), 180, 360, 1); d.arc((x + 14 + k % 13, y, x + 28 + 2 * (k % 13), y + 6), 180, 360, 1)
        fill(f, self.sand & (np.arange(H)[:, None] < SAND + 24), .85, 1)
        art.stamp(f, self.palm, 316, SAND + 12 - self.palm[0].shape[0])
        act(f, t, False)
        return f

    @staticmethod
    def _sun(d, x, y, t, big):
        r = 18 * big
        d.ellipse((x - r, y - r, x + r, y + r), 1)
        for k in range(12):
            a = k * np.pi / 6 + t * .2
            q = r + 7, r + 13 + 5 * big * (k % 2)
            d.line([(x + s * np.cos(a), y + s * np.sin(a)) for s in q], 1, 2)

    @staticmethod
    def _man(f, x, look=1, melt=0, left=-.5, right=-.5, nose=True, hat=True, foot=SAND + 14, blink=False):
        """Him. look: -1 left, 1 right. melt: 0 to 1. left, right: how his arms point, radians, up is negative. Returns (head, left hand, right hand)."""
        wide, tall = 1 + .5 * melt, 1 - .62 * melt
        parts, y = [], foot
        for r in (30, 22, 16):
            rx, ry = r * wide, r * tall
            parts.append((x, y - ry, rx, ry))
            y -= 1.72 * ry
        with pen(f) as d:
            if melt > .1:
                d.ellipse((x - 34 - 40 * melt, foot - 7, x + 34 + 40 * melt, foot + 7), 1, 0)
            hands = []
            (mx, my, mrx, _), (hx, hy, hrx, hry) = parts[1], parts[2]
            for side, a in ((-1, left), (1, right)):
                p, q = (mx + side * mrx * .8, my), (mx + side * (mrx * .8 + 30 * np.cos(a)), my + 30 * np.sin(a))
                d.line((*p, *q), 0, 6); d.line((*p, *q), 1, 3)
                for b in (-.6, .5):
                    d.line((*q, q[0] + side * 7 * np.cos(a + b), q[1] + 7 * np.sin(a + b)), 1, 2)
                hands.append(q)
            for cx, cy, rx, ry in parts:
                d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), 1, 0, 2)
            for k in (-1, 0, 1):                            # buttons
                d.ellipse((mx + look * 5 - 2, my + k * 9 * tall - 2, mx + look * 5 + 2, my + k * 9 * tall + 2), 0)
            for k in (0, 1):
                ex = hx + look * (1 + k * 8)
                d.rectangle((ex - 1, hy - 5 * tall, ex + 1, hy - 5 * tall + (0 if blink else 3)), 0)
            if nose:
                d.polygon([(hx + look * 5, hy - 1), (hx + look * 5, hy + 5), (hx + look * 27, hy + 3)], 1, 0)
            if hat:                                         # half a coconut
                top = hy - hry * .55
                d.pieslice((hx - 17, top - 17, hx + 17, top + 13), 180, 360, 0, 1)
                for k in (-9, -2, 6):
                    d.line((hx + k, top - 9, hx + k + 3, top - 5), 1)
        return (hx, hy), hands[0], hands[1]

    def _fishing(self, f, t, behind):
        if behind:
            return
        bite = 6 < t < 10
        up = np.clip((t - 10) / .7, 0, 1)
        _, hand, _ = self._man(f, 186, -1, left=-.35 - .7 * up + .12 * np.sin(t * 18) * bite, right=.6, blink=t % 4 < .2)
        tip = hand[0] - 62, hand[1] - 46 - 24 * up + 7 * np.sin(t * 18) * bite
        with pen(f) as d:
            d.line((*hand, *tip), 1, 2)
            low = SAND + 34 + 4 * np.sin(t * 2) + 8 * bite * np.sin(t * 14) - 92 * up
            d.line((*tip, tip[0], low), 1)
            if not up:
                d.ellipse((tip[0] - 4, low - 4, tip[0] + 4, low + 4), 1, 0)
        if up:                                              # not a fish. But he can use it
            cone = art.cairo("!", 2, night=True)
            art.stamp(f, cone, round(tip[0] - cone[0].shape[1] / 2), round(low))
            if 11.5 < t < 15:
                self._say(f, 214, 112, "Family!")

    def _heat(self, f, t, behind):
        if behind:
            return
        melt = np.clip((t - 1) / 7, 0, .85) * (1 - np.clip((t - 11) / 3.5, 0, 1))
        inside = np.clip((t - 8.5) / 2, 0, 1) * (1 - np.clip((t - 14.8) / 1.2, 0, 1))
        x = 186 + 128 * inside                              # he shuffles into the shade
        head, *_ = self._man(f, x, 1, melt, left=.5 * melt - .5 * (1 - melt), right=.5 * melt - .5 * (1 - melt), blink=melt > .5)
        with pen(f) as d:
            if .1 < melt and t < 9:                         # drops
                for k in range(3):
                    y = (t * 40 + k * 23) % 60
                    d.ellipse((x - 24 + k * 24, SAND - 50 + y, x - 21 + k * 24, SAND - 45 + y), 1, 0)

    def _ship(self, f, t, behind):
        far = W + 60 - t * 50
        if behind:                                          # it goes by behind his back
            with pen(f) as d:
                d.polygon([(far - 50, SEA - 14), (far + 50, SEA - 14), (far + 38, SEA), (far - 38, SEA)], 1)
                d.rectangle((far - 28, SEA - 26, far + 24, SEA - 15), 1); d.rectangle((far - 6, SEA - 42, far + 6, SEA - 27), 1)
                for k in range(8):
                    d.point((far - 24 + k * 6, SEA - 21), 0)
                for k in range(4):
                    r = 4 + 3 * k
                    d.ellipse((far + 8 + k * 14 - r, SEA - 56 - k * 6 - r, far + 8 + k * 14 + r, SEA - 56 - k * 6 + r), None, 1)
            return
        late = t > 11
        wave = -1.1 + .5 * np.sin(t * 12) if late and t < 15 else -.5
        look = 1 if t < 10.4 else -1
        self._man(f, 186, look, left=wave, right=wave, blink=t % 5 < .2)
        if 2 < t < 5:
            self._say(f, 214, 112, "Nobody.")
        if 11.5 < t < 15:
            self._say(f, 214, 112, "Hey!")

    def _bottle(self, f, t, behind):
        if behind:
            return
        throw = np.clip((t - 2) / 1.2, 0, 1)
        _, _, hand = self._man(f, 186, 1 if t < 9 else -1, right=-.5 - 1 * (1.4 < t < 2.2), left=-.5, blink=t % 4 < .2)
        if t < 2:
            x, y = hand[0], hand[1] - 18
        elif throw < 1:
            x, y = hand[0] + 236 * throw, hand[1] - 20 + 110 * throw - 190 * throw * (1 - throw)
        else:                                               # away it goes, right round the world
            x = hand[0] + 236 + (t - 3.2) * 34
            if x > W + 20:
                x = -20 + (t - 7) * 14
            y = SAND + 30 + 3 * np.sin(t * 3)
        pic = self._edged(art.cairo("4", 1, night=False), 2)
        turn = int(throw * 7) if 0 < throw < 1 else 1 if throw == 1 else 0
        pic = tuple(np.rot90(a, turn) for a in pic)
        art.stamp(f, pic, round(x - pic[0].shape[1] / 2), round(y - pic[0].shape[0] / 2))
        if t > 11.5:
            self._say(f, 214, 112, "Mail!")

    def _crab(self, f, t, behind):
        if behind:
            return
        # Up the beach, a jump, and off with his nose. A little later it thinks better of it
        x = 420 - 46 * t if t < 4 else 236 if t < 5 else 236 + 60 * (t - 5) if t < 8 else 416 if t < 10 else 416 - 60 * (t - 10) if t < 13 else 236 if t < 14 else 236 + 60 * (t - 14)
        has = 4.5 < t < 13.5
        hop = 62 * np.sin(np.clip((t - 4) if t < 6 else (t - 13), 0, 1) * np.pi)
        self._man(f, 186, 1, nose=not has, right=-.5 + .4 * np.sin(t * 14) * (5 < t < 8), left=-.5, blink=t % 4 < .2 or 4.5 < t < 5)
        pic = self._edged(art.cairo("K", 1, night=True), 2)
        y = SAND + 22 - pic[0].shape[0] - hop - 2 * (int(t * 8) % 2)
        art.stamp(f, pic, round(x), round(y))
        if has:
            with pen(f) as d:
                d.polygon([(x + 14, y - 4), (x + 14, y + 2), (x + 34, y - 1)], 1, 0)
        if 5.4 < t < 9:
            self._say(f, 214, 112, "By dose!")
        if 14 < t < 15.8:
            self._say(f, 214, 112, "Thank you!")

    def _snow(self, f, t, behind):
        if behind:
            return
        rng = np.random.default_rng(8)
        falls = np.clip((t - 3) / 2, 0, 1) * np.clip((15.5 - t) / 1.5, 0, 1)
        arms = -1.1 + .3 * np.sin(t * 7) if 6 < t < 14 else -.5
        self._man(f, 186 + (6 * np.sin(t * 7) if 6 < t < 14 else 0), 1 if int(t) % 4 < 2 else -1, left=arms, right=arms, blink=t % 4 < .2)
        with pen(f) as d:
            for k in range(int(90 * falls)):
                x, y, v = rng.random() * W, rng.random() * H, 30 + 30 * rng.random()
                y = (y + v * t) % H
                x = (x + 9 * np.sin(t + k)) % W
                d.ellipse((x - 1, y - 1, x + 1, y + 1), 1)
        if 7 < t < 13:
            self._say(f, 214, 112, "At last!")

    @staticmethod
    def _edged(pic, times):
        """A picture with black around it, so it shows on the sand."""
        ink, mask = (np.pad(a, 2) for a in art.bigger(pic, times))
        for _ in range(2):
            mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        return ink, mask

    @staticmethod
    def _say(f, x, y, what):
        big = font(24, "New York", "bold")
        w = big.getlength(what)
        with pen(f) as d:
            d.rounded_rectangle((x, y, x + w + 22, y + 36), 10, 1, 0)
            d.polygon([(x + 6, y + 35), (x - 6, y + 52), (x + 24, y + 35)], 1)
            words(d, x + 11, y + 2, what, big, 0)
