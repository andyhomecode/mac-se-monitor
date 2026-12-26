"""The sea, right now, as a buoy off Long Island feels it: waves as high, as far apart and from the direction it says. Everything's to scale but the duck."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, halo, large, pen, words
from screen import H, W, bayer, font

FPS, SECONDS = 12, 40
FOCAL, HORIZON = 1000, 165                                  # a long lens, in pixels, which piles the waves up, and where the horizon is
FEET = 3.28084
EVERY = 3                                                   # slices of water between lines
STEP = 2                                                    # pixels across for each column we work out
AS_HIGH = [(.5, "Ankle deep"), (1.5, "Up to the knees"), (3, "Up to the waist"), (5, "Over your head, nearly"), (7, "Taller than a tall man"), (9, "Up to a basketball hoop"), (12, "Over a basketball hoop"),
           (15, "As high as a London bus"), (19, "As high as a giraffe"), (24, "A two-story house"), (31, "A three-story house"), (999, "Stay home")]


class Water:
    """A sea with the right height and period, from a couple of dozen plain waves on top of each other, as they are out there."""

    def __init__(self, high, period, seed=7):
        r = np.random.default_rng(seed)
        peak = 1 / period
        hz = peak * np.concatenate([np.linspace(.75, 1.5, 11), np.linspace(1.7, 3.6, 9)])
        power = hz ** -5. * np.exp(-1.25 * (peak / hz) ** 4) * np.gradient(hz) * np.where(hz > peak * 1.6, .8, 1)
        amp = np.sqrt(2 * power)
        self.amp = amp * high / 4 / np.sqrt((amp ** 2).sum() / 2)                   # significant height is four standard deviations
        turn = r.normal(0, .32, len(hz)) + .25
        k = (2 * np.pi * hz) ** 2 / 9.81                    # deep water
        self.kx, self.kz, self.w = k * np.sin(turn), k * np.cos(turn), 2 * np.pi * hz
        self.off = r.uniform(0, 2 * np.pi, len(hz))

    def at(self, x, z, t):
        """(height, slope toward us, slope across) at places in meters."""
        a = self.kx[:, None] * np.ravel(x) + self.kz[:, None] * np.ravel(z) + (self.w * t + self.off)[:, None]
        c, s = np.cos(a), np.sin(a)
        shape = np.shape(x)
        return (self.amp @ c).reshape(shape), (-(self.amp * self.kz) @ s).reshape(shape), (-(self.amp * self.kx) @ s).reshape(shape)


class Sea:
    name, fps, seconds, frames = "sea", FPS, SECONDS, FPS * SECONDS
    too, too_for = property(lambda self: range(1, len(self.buoys))), 20
    uses = needs = "sea",
    box, enter, title = None, "wipe", "The Sea"
    loading = "Sounding the depths\u2026", art.bigger(icons.WAVES)
    flat = True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("sea", sample, when)
        self.buoys = d["buoys"]
        self.water = {}
        self.z = np.geomspace(9, 2500, 190)
        self.x = (np.arange(0, W, STEP) + STEP / 2 - W / 2) / FOCAL * self.z[:, None]
        self.dither = np.random.default_rng(3).random((H, W))

    def _paint(self, n, t):
        b = self.buoys[n]
        if n not in self.water:
            self.water[n] = Water(max(b["wave_m"], .15), b["period_s"], 7 + n)
        sea, high = self.water[n], max(b["wave_m"], .15)
        eye = self._eye(sea, t)
        up, slope, across = sea.at(self.x, np.broadcast_to(self.z[:, None], self.x.shape), t)
        y = HORIZON + FOCAL * (eye - up) / self.z[:, None]
        seen = np.minimum.accumulate(y, 0)                  # nearer water hides what's behind it
        rows = np.arange(H)
        which = np.stack([np.searchsorted(-seen[:, c], -rows, "left") for c in range(seen.shape[1])], 1)
        sky = which >= len(self.z)
        w = np.minimum(which, len(self.z) - 1)
        cols = np.arange(seen.shape[1])
        steep = max(np.sqrt((sea.amp ** 2 * sea.kz ** 2).sum() / 2), .02)
        light = .20 + .52 * up / (high / 2) + .10 * across / steep              # dark in the troughs, and light near the top, where it comes through
        lit = np.clip(np.round(light * 6) / 6, 0, .84)[w, cols]
        f = bayer(lit.repeat(STEP, 1))
        # Lines along the water, as an engraver would, closer together further out
        band = np.where(sky, -1, which // EVERY)
        edge = np.zeros_like(sky)
        edge[1:] = band[1:] != band[:-1]
        edge[2:] |= edge[1:-1] & (rows[2:, None] > HORIZON + 50)
        edge, pale = edge.repeat(STEP, 1), (lit > .4).repeat(STEP, 1)
        f[edge] = ~pale[edge]                               # and black on the light parts
        crest = ((up > high * .36) & (abs(slope) < steep * .45) & (self.z[:, None] > 28) & (high > 1))[w, cols].repeat(STEP, 1)               # white horses
        f |= crest & (self.dither > .25)
        f[sky.repeat(STEP, 1)] = False
        return f, which.repeat(STEP, 1), sea

    @staticmethod
    def _eye(sea, t):
        """How high up we are: sitting in a small boat, which goes up and down with everything else."""
        return 2.6 + .55 * float(sea.at(np.array([0.]), np.array([0.]), t)[0][0])

    def _afloat(self, f, which, sea, t, x, z, draw):
        """Something floating x meters across and z meters off. draw(pen, at, scale): at(a, b) is a meters right and b up, tilted with the water."""
        up, _, lean = (float(v[0]) for v in sea.at(np.array([x]), np.array([z]), t))
        eye = self._eye(sea, t)
        s, tilt = FOCAL / z, np.clip(lean * 1.2, -.5, .5)
        cx, cy = W / 2 + x * s, HORIZON + (eye - up) * s

        def at(a, b):
            return cx + (a * np.cos(tilt) - b * np.sin(tilt)) * s, cy - (b * np.cos(tilt) + a * np.sin(tilt)) * s
        g, m = black(), black()
        with pen(g) as d, pen(m) as e:
            draw(d, e, at, s)
        near = int(np.searchsorted(self.z, z))
        show = m & (which >= near)                          # unless a wave's in front of it
        f[show] = g[show]

    @staticmethod
    def _buoy(d, e, at, s):
        """NOAA's three-meter kind: a round hull, a tower on it, and a light."""
        def shape(points, ink):
            p = [at(*q) for q in points]
            e.polygon(p, 1); d.polygon(p, ink, 0)
        hull = [(-1.6, .55), (1.6, .55), (1.25, -.7), (-1.25, -.7)]
        shape([(a * 1.06, b * 1.12 if b > 0 else b * 1.05) for a, b in hull], 0); shape(hull, 1)
        for a, b in (((-1.1, .55), (-.35, 3.6)), ((1.1, .55), (.35, 3.6)), ((-.9, 1.5), (.55, 2.7)), ((.9, 1.5), (-.55, 2.7))):
            for p, ink, wide in ((e, 1, 8), (d, 0, 8), (d, 1, 4)):
                p.line((*at(*a), *at(*b)), ink, wide)
        shape([(-.7, 3.5), (.7, 3.5), (.7, 3.8), (-.7, 3.8)], 1)
        shape([(-.25, 3.8), (.25, 3.8), (.25, 4.5), (-.25, 4.5)], 1)

    def _duck(self, f, which, sea, t, x, z):
        up, _, _ = (float(v[0]) for v in sea.at(np.array([x]), np.array([z]), t))
        eye = self._eye(sea, t)
        ink, mask = art.cairo("~", 3)
        h, w = ink.shape
        px, py = round(W / 2 + x * FOCAL / z), round(HORIZON + (eye - up) * FOCAL / z) - h + 10
        g, m = black(), black()
        art.stamp(g, (ink, mask), px, py); art.stamp(m, (mask, mask), px, py)
        show = m & (which >= int(np.searchsorted(self.z, z)))
        f[show] = g[show]

    def _draw(self, n, t):
        b = self.buoys[n]
        self.high = b["wave_m"]
        f, which, sea = self._paint(n, t)
        far = 44 + self.high * 2
        self._afloat(f, which, sea, t, far * .155, far, self._buoy)
        if t % 80 < 40:
            self._duck(f, which, sea, t, (-.2 + (t % 40) * .0045) * far, far * 1.05)
        feet = b["wave_m"] * FEET
        g = black()
        with pen(g) as d:
            tall = f"{feet:.0f} feet" if round(feet) != 1 else "1 foot"
            large(d, 16, 4, tall, 330, (72,))
            large(d, 496, 14, b["name"], 220 if len(tall) < 7 else 200, (36, 24, 18), align=1)
            words(d, 496, 52, "right now", font(24, "New York"), 1, 1)
            saying = next(s for most, s in AS_HIGH if feet < most)
            low = f"One every {b['period_s']:.0f} seconds" if t % 10 < 5 else f"{saying}"
            words(d, 18, 86, low, font(24, "New York"), 1)
            if b.get("water_c") is not None and t % 20 >= 10:
                words(d, 496, 86, f"Water {b['water_c'] * 1.8 + 32:.0f}\u00b0", font(24, "New York"), 1, 1)
        halo(f, g)
        return f

    def frame(self, i):
        return self._draw(0, i / FPS)

    # -- by hand: other seas ----------------------------------------------------------

    paged = True

    def stops(self):
        return len(self.buoys)

    def pick(self, n, opened, t, age):
        return self._draw(n, t)
