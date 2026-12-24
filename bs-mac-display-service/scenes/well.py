"""How the water is doing in New Paltz: down the college's well, and in the Wallkill River.

The well is cut open, to scale, so the water is where it really is. The band beside it is where it usually is this time of year."""
import datetime as dt

import numpy as np

import art
import feeds
import logos
from paint import black, fill, pattern, pen, shape, words
from screen import H, W, font

FPS, SECONDS = 12, 22
TOP, PER_FOOT = 92, 6.6                                     # where the ground is, and pixels to a foot of well
SHAFT = 60, 104
RIVER_X = 262


class Well:
    name, fps, seconds, frames = "well", FPS, SECONDS, FPS * SECONDS
    uses, needs = ("well", "river"), ("well",)
    box, enter, title, splash = None, "venetian blinds", "New Paltz", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        w, self.time, _ = feeds.facts("well", sample)
        self.river = feeds.maybe("river", sample)
        self.depth, usual = w["depth_ft"], w["usual_ft"]
        self.water = TOP + self.depth * PER_FOOT
        f = black()
        small, big = font(9, "Geneva"), font(24, "New York", "bold")
        # Layers of ground, with the shaft through them
        gx = np.arange(0, 252, 6)
        tops = [TOP + 0 * gx, TOP + 34 + 3 * np.sin(gx / 19), TOP + 86 + 5 * np.sin(gx / 27 + 1), TOP + 150 + 4 * np.sin(gx / 15 + 2), 0 * gx + H + 10]
        for a, b, look in zip(tops, tops[1:], ("dirt", "gravel", .3, "bricks")):
            where = shape([*zip(gx.tolist(), a.tolist()), *zip(gx[::-1].tolist(), b[::-1].tolist())])
            fill(f, where, look)
            if look in ("dirt", "gravel", "bricks"):
                f[where] ^= True                            # white specks on black
        f[:, 246:] = False
        f[TOP:, SHAFT[0]:SHAFT[1]] = False
        with pen(f) as d:
            d.line((0, TOP, SHAFT[0] - 1, TOP), 1, 2); d.line((SHAFT[1] + 1, TOP, 246, TOP), 1, 2)
            for x in SHAFT:
                d.line((x, TOP, x, H), 1, 2)
            for x in range(4, 246, 7):                      # grass
                if not SHAFT[0] - 14 < x < SHAFT[1] + 14:
                    d.line((x, TOP, x - 2, TOP - 5), 1); d.line((x + 1, TOP, x + 3, TOP - 6), 1)
            d.rectangle((SHAFT[0] - 8, TOP - 18, SHAFT[1] + 8, TOP), 0, 1)
            for y, off in ((TOP - 18, 0), (TOP - 9, 6)):
                d.line((SHAFT[0] - 8, y, SHAFT[1] + 8, y), 1)
                for x in range(SHAFT[0] - 2 + off, SHAFT[1] + 8, 12):
                    d.line((x, y, x, y + 9), 1)
            d.line((SHAFT[0] - 3, TOP - 18, SHAFT[0] - 3, 38), 1, 3); d.line((SHAFT[1] + 3, TOP - 18, SHAFT[1] + 3, 38), 1, 3)
            d.polygon([(82, 14), (SHAFT[0] - 16, 40), (SHAFT[1] + 16, 40)], 1); d.line((82, 18, SHAFT[0] - 6, 38), 0); d.line((82, 18, SHAFT[1] + 6, 38), 0)
            d.line((SHAFT[0] - 3, 50, SHAFT[1] + 3, 50), 1, 3)
            for feet in range(5, 40, 5):
                y = TOP + feet * PER_FOOT
                d.line((SHAFT[1], y, SHAFT[1] + 6, y), 1, 1); d.rectangle((SHAFT[1] + 8, y - 6, SHAFT[1] + 25, y + 5), 0); words(d, SHAFT[1] + 10, y - 6, feet, small)
            if usual:
                a, b, m = (TOP + usual[k] * PER_FOOT for k in ("least", "most", "mean"))
                d.rectangle((SHAFT[0] - 26, a - 1, SHAFT[0] - 5, b + 1), 0, 1)
                d.line((SHAFT[0] - 26, m, SHAFT[0] - 5, m), 1, 3)
                d.rectangle((2, m - 14, SHAFT[0] - 29, m + 12), 0); words(d, 4, m - 13, "usual", small); words(d, 4, m - 2, f"{usual['mean']:.1f}", small)
            d.rectangle((134, TOP + 14, 240, TOP + 78), 0, 1)
            words(d, 187, TOP + 17, f"{self.depth:.1f} ft", big, 1, .5); words(d, 187, TOP + 46, "down to the water", small, 1, .5)
            if usual:
                off = usual["mean"] - self.depth
                say = "Highest ever today!" if self.depth < usual["least"] else "Lowest ever today!" if self.depth > usual["most"] else \
                    f"{abs(off):.1f} ft {'higher' if off > 0 else 'lower'} than usual" if abs(off) >= .1 else "just as usual"
                words(d, 187, TOP + 60, say, small, 1, .5)
            days = np.array([v for _, v in w["days"]])
            if len(days) > 10:                              # three months of it
                d.rectangle((134, 262, 240, 322), 0, 1)
                y = 268 + (days - days.min()) / max(np.ptp(days), .5) * 34
                d.line(list(zip(np.linspace(138, 236, len(days)).tolist(), y.tolist())), 1, 2); words(d, 187, 309, "since " + f"{dt.date.fromisoformat(w['days'][0][0]):%B}", small, 1, .5)
            d.line((248, 0, 248, H), 1); d.line((250, 0, 250, H), 1)
            words(d, 126, 6, "The Well", font(12)); words(d, 126, 22, "SUNY New Paltz", small); words(d, 126, 34, f"{dt.datetime.fromtimestamp(self.time):%B %-d, %-I %p}", small)
        art.stamp(f, art.cairo("^", 1, night=True), 214, TOP - art.cairo("^")[0].shape[0])
        if self.river:
            self._bank(f, small, big)
        self.still = f

    def _bank(self, f, small, big):
        """The river, with the Gunks behind, Skytop's tower and all."""
        r = self.river
        ridge = [(250, 108), (276, 92), (300, 88), (318, 74), (338, 72), (352, 64), (366, 66), (380, 82), (410, 86), (440, 98), (476, 100), (W, 112), (W, 156), (250, 156)]
        fill(f, shape(ridge), .3, 1)
        cliffs = shape([(318, 74), (338, 72), (352, 64), (366, 66), (380, 82), (378, 96), (320, 90)])
        f[cliffs & (np.mgrid[0:H, 0:W][1] % 5 < 3)] = True
        with pen(f) as d:
            d.rectangle((354, 48, 360, 65), 1); d.polygon([(352, 48), (362, 48), (357, 42)], 1); d.point((357, 53), 0)
            words(d, RIVER_X, 6, "The Wallkill", font(12)); words(d, RIVER_X, 22, "at Gardiner", small)
            f_ = r["flow_cfs"]
            words(d, 500, 4, f"{r['height_ft']:.1f} ft", big, 1, 1)
            if f_:
                words(d, 500, 32, f"{f_ * 7.48:,.0f} gallons a second", small, 1, 1)
                u = r["usual_cfs"]
                if u:
                    k = f_ / u["mean"]
                    words(d, 500, 44, f"{k:.1f} times the usual flow" if k >= 1.25 else f"{k * 100:.0f}% of the usual flow" if k < .8 else "about as usual", small, 1, 1)
        for x, times in ((262, 1), (284, 1), (470, 2)):
            pic = art.cairo("^", times, night=True)
            art.stamp(f, pic, x, 158 - pic[0].shape[0])

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        a, b = SHAFT
        x = np.arange(a + 2, b - 1)
        top = np.rint(self.water + 1.2 * np.sin(x / 5 + t * 2)).astype(int)
        gy = np.arange(H)[:, None]
        wet = (gy >= top) & (gy < H)
        part = f[:, a + 2:b - 1]
        part[wet] = ~pattern("waves")[:, a + 2:b - 1][wet]
        part[(gy >= top) & (gy < top + 2)] = True
        # the bucket: down, a splash, and back up
        k = (t % 11) / 11
        go = min(k / .4, 1) if k < .5 else max(1 - (k - .5) / .4, 0)
        y = 62 + (self.water - 66) * go * go * (3 - 2 * go)
        with pen(f) as d:
            d.line((82, 50, 82, y), 1)
            d.polygon([(75, y + 4), (89, y + 4), (87, y + 17), (77, y + 17)], 0, 1); d.arc((75, y - 4, 89, y + 10), 180, 360, 1)
            if .4 < k < .5:
                for q in range(-2, 3):
                    d.line((82 + q * 6, self.water - 3, 82 + q * 9, self.water - 3 - 60 * (k - .4) * (3 - abs(q)) - 3), 1)
            spin = t * 3 * (1 if k < .4 else -1 if .5 < k < .9 else 0)
            d.line((b + 4, 50, b + 4 + 8 * np.cos(spin), 50 + 8 * np.sin(spin)), 1, 2)
        if self.river:
            self._flow(f, t)
        return f

    def _flow(self, f, t):
        """The river, faster and higher with more water in it. The staff on the right reads its real height."""
        r = self.river
        level = 262 - np.clip(r["height_ft"], 0, 16) * 6.2
        speed = 14 + 30 * np.clip((r["flow_cfs"] or 500) / 3000, .1, 2.5)
        gy, gx = np.mgrid[150:H, 252:W]
        top = level + 1.8 * np.sin(gx / 13 + t * 2) + 1.2 * np.sin(gx / 6 - t * 2.6)
        sea = gy >= top
        deep = (gy - level) / (H - level)
        roll = (gx - t * speed * (1.3 - .7 * deep)) + 7 * np.sin(gy / 5)
        part = f[150:, 252:]
        part[sea] = ((roll % (22 + 16 * deep) < 9) & ((gy - int(level) + (np.sin(gx / 13) * 1.5).astype(int)) % 6 == 0))[sea]
        part[sea & (gy < top + 2)] = True
        with pen(f) as d:
            d.rectangle((432, 156, 446, H), 1)              # the staff
            for feet in range(-10, 18):
                y = 262 - feet * 6.2
                if 158 < y < H:
                    d.line((432, y, 438 if feet % 5 else 446, y), 0)
                    if feet % 5 == 0:
                        words(d, 449, y - 6, feet, font(9, "Geneva")) if y < level - 4 else None
            d.line((426, level, 452, level), 1, 3)
            bob = 1.8 * np.sin(300 / 13 + t * 2)
        art.stamp(f, art.cairo("~", 1), 274 + int(20 * np.sin(t * .5)), int(level + bob) - 15)          # the duck
        jump = t % 7
        if jump < 1.2:
            art.stamp(f, art.cairo('"', 1, night=True), 372 - int(jump * 40), int(level + 6 - 90 * jump * (1.2 - jump)))
