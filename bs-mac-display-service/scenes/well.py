"""How the water is doing in New Paltz: down the college's well, and in the Wallkill River.

The well is cut open, to scale, so the water is where it really is. A mark on its wall says where that usually is on this date. A click on the well
compares today with the best and the worst there's been; on the river, how long it would take to fill a swimming pool. Then three months of each.

Now and then, somebody walks by."""
import datetime as dt

import numpy as np

import art
import cryptids
import feeds
import logos
from paint import black, fill, large, paragraph, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 12, 11
TOP, PER_FOOT = 104, 6.9                                    # where the ground is, and pixels to a foot of well
SHAFT, SIDE = (66, 146), 226                                # the well's walls, and where the ground is cut off for the words
MID = sum(SHAFT) // 2
POOL = 660_000                                              # gallons in an Olympic one


def compared(now, usual):
    """How a flow compares with what's usual, in words."""
    k = now / usual
    return f"{k:.1f} times the usual flow" if k >= 1.25 else f"{k * 100:.0f}% of the usual flow" if k < .8 else "About the usual flow"
BESIDE = 156                                                # where the words start, on the page for today's date


class Well(Slides):
    name, fps = "well", FPS
    uses, needs = ("well", "river"), ("well",)
    box, enter, title, splash = None, "venetian blinds", "New Paltz", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        self.well, self.time, _ = feeds.facts("well", sample)
        self.river = feeds.maybe("river", sample)
        self.depth = self.well["depth_ft"]
        self.water = TOP + self.depth * PER_FOOT
        self.still = self._ground()
        if self.river:
            self.bank = self._bank()
        self.sighting = cryptids.Sighting(3, cryptids.WOODS)
        months = self._months()
        self.lay_out([self._well] + [self._flow] * bool(self.river) + [lambda t: self._drawn(months, t)] * (months is not None) + [self._season] * bool(self.river and len(self.river.get("days_cfs") or []) > 20), EACH)

    # -- the well ---------------------------------------------------------------

    def _ground(self):
        f = black()
        gx = np.arange(0, SIDE + 6, 6)
        tops = [TOP + 0 * gx, TOP + 40 + 3 * np.sin(gx / 19), TOP + 96 + 5 * np.sin(gx / 27 + 1), TOP + 166 + 4 * np.sin(gx / 15 + 2), 0 * gx + H + 10]
        for a, b, look in zip(tops, tops[1:], ("dirt", "gravel", .3, "bricks")):
            where = shape([*zip(gx.tolist(), a.tolist()), *zip(gx[::-1].tolist(), b[::-1].tolist())])
            fill(f, where, look)
            if look in ("dirt", "gravel", "bricks"):
                f[where] ^= True                            # white specks on black
        f[:, SIDE:] = False
        f[TOP:, SHAFT[0]:SHAFT[1]] = False
        a, b = SHAFT
        with pen(f) as d:
            d.line((0, TOP, a - 1, TOP), 1, 3); d.line((b + 1, TOP, SIDE, TOP), 1, 3); d.line((SIDE, TOP, SIDE, H), 1, 3)
            for x in SHAFT:
                d.line((x, TOP, x, H), 1, 3)
            for x in range(4, SIDE, 9):                     # grass
                if not a - 14 < x < b + 14:
                    d.line((x, TOP, x - 3, TOP - 8), 1, 2); d.line((x + 2, TOP, x + 5, TOP - 9), 1, 2)
            d.rectangle((a - 10, TOP - 22, b + 10, TOP), 0, 1, 2)
            for y, off in ((TOP - 22, 0), (TOP - 11, 9)):   # the wall around it
                d.line((a - 10, y, b + 10, y), 1, 2)
                for x in range(a - 2 + off, b + 10, 18):
                    d.line((x, y, x, y + 11), 1, 2)
            for x in (a - 4, b + 4):
                d.line((x, TOP - 22, x, 38), 1, 4)
            d.polygon([(MID, 6), (a - 22, 42), (b + 22, 42)], 1)
            d.line((a - 4, 54, b + 4, 54), 1, 4)
        art.stamp(f, art.cairo("^", 2, night=True), 172, TOP - art.cairo("^", 2)[0].shape[0])
        usual = self.well["usual_ft"]
        if usual:                                           # where the water usually is on this date
            y = round(TOP + usual["mean"] * PER_FOOT)
            if y < H - 12:
                small = font(18, "New York", "bold")
                wide = int(small.getlength("usual"))
                left = b + 14
                with pen(f) as d:
                    d.rectangle((left - 4, y - 13, left + wide + 5, y + 12), 0, 1); words(d, left, y - 13, "usual", small)
                    d.polygon([(b + 2, y), (left - 4, y - 8), (left - 4, y + 8)], 1)
        x, width = SIDE + 16, W - SIDE - 24
        with pen(f) as d:
            words(d, x, 14, "The well at", font(24, "New York")); words(d, x, 44, "New Paltz", font(48, "New York"))
            large(d, x, 118, f"{self.depth:.0f} feet", width, (84, 72, 60), style="bold")
            words(d, x, 206, "down to the water", font(24, "New York"))
            paragraph(d, x, 252, self._news(), width, 88, (36, 24))
        return f

    def _news(self):
        usual = self.well["usual_ft"]
        if not usual:
            return ""
        off = usual["mean"] - self.depth
        return "Highest ever today!" if self.depth < usual["least"] else "Lowest ever today!" if self.depth > usual["most"] else \
            "Just as usual" if abs(off) < .5 else f"{abs(off):.0f} feet {'higher' if off > 0 else 'lower'} than usual".replace("1 feet", "1 foot")

    def _well(self, t):
        f = self.still.copy()
        a, b = SHAFT
        x = np.arange(a + 2, b - 1)
        top = np.rint(self.water + 1.6 * np.sin(x / 6 + t * 2)).astype(int)
        gy = np.arange(H)[:, None]
        wet = gy >= top
        part = f[:, a + 2:b - 1]
        part[wet] = ~pattern("waves")[:, a + 2:b - 1][wet]
        part[(gy >= top) & (gy < top + 4)] = True
        # the bucket: down, a splash, and back up
        k = (t % EACH) / EACH
        go = min(k / .4, 1) if k < .5 else max(1 - (k - .5) / .4, 0)
        y = 66 + (self.water - 74) * go * go * (3 - 2 * go)
        with pen(f) as d:
            d.line((MID, 54, MID, y), 1, 2)
            d.arc((MID - 13, y - 8, MID + 13, y + 16), 180, 360, 1, 2)
            d.polygon([(MID - 13, y + 5), (MID + 13, y + 5), (MID + 9, y + 27), (MID - 9, y + 27)], 1)
            if .4 < k < .5:
                for q in range(-2, 3):
                    d.line((MID + q * 9, self.water - 3, MID + q * 14, self.water - 5 - 110 * (k - .4) * (3 - abs(q))), 1, 3)
            if self.well["usual_ft"]:                       # and a dashed line across, to hold it to
                y = round(TOP + self.well["usual_ft"]["mean"] * PER_FOOT)
                for q in range(a + 4, b - 3, 12):
                    d.line((q, y, q + 6, y), 0, 5); d.line((q, y, q + 6, y), 1, 3)
            spin = t * 3 * (1 if k < .4 else -1 if .5 < k < .9 else 0)
            d.line((b + 6, 54, b + 6 + 13 * np.cos(spin), 54 + 13 * np.sin(spin)), 1, 4)
        self.sighting.draw(f, t, TOP, 0, SIDE - 2, EACH)
        return f

    # -- the river --------------------------------------------------------------

    def _bank(self):
        """The river, with the Gunks behind, Skytop's tower and all."""
        f, r = black(), self.river
        gx = lambda x: (x - 250) * W / 262                  # the ridge was drawn half as wide
        ridge = [(gx(x), 156 + (y - 64) * 1.15) for x, y in ((250, 108), (276, 92), (300, 88), (318, 74), (338, 72), (352, 64), (366, 66), (380, 82), (410, 86), (440, 98), (476, 100), (W, 112), (W, 200), (250, 200))]
        fill(f, shape(ridge), .3, 1)
        cliffs = shape([(gx(x), 156 + (y - 64) * 1.15) for x, y in ((318, 74), (338, 72), (352, 64), (366, 66), (380, 82), (378, 96), (320, 90))])
        f[cliffs & (np.mgrid[0:H, 0:W][1] % 8 < 5)] = True
        x = gx(357)
        with pen(f) as d:
            d.rectangle((x - 6, 132, x + 6, 160), 1); d.polygon([(x - 10, 133), (x + 10, 133), (x, 119)], 1); d.rectangle((x - 1, 140, x + 1, 146), 0)
            words(d, 14, 16, "The Wallkill", font(36, "New York"))
            words(d, W - 14, 0, f"{r['height_ft']:.0f} feet", font(60, "New York", "bold"), 1, 1)
            if r["flow_cfs"] and r["usual_cfs"]:
                words(d, 14, 66, compared(r["flow_cfs"], r["usual_cfs"]["mean"]), font(36, "New York"))
        for x, times in ((18, 2), (66, 2), (424, 3)):
            pic = art.cairo("^", times, night=True)
            art.stamp(f, pic, x, 238 - pic[0].shape[0])
        return f

    def _flow(self, t):
        """The river, faster and higher with more water in it."""
        f, r = self.bank.copy(), self.river
        level = 288 - np.clip(r["height_ft"], 0, 16) * 4
        speed = 30 + 50 * np.clip((r["flow_cfs"] or 500) / 3000, .1, 2.5)
        gy, gx = np.mgrid[200:H, 0:W]
        top = level + 2.6 * np.sin(gx / 22 + t * 2) + 1.8 * np.sin(gx / 10 - t * 2.6)
        sea = gy >= top
        deep = (gy - level) / (H - level)
        roll = (gx - t * speed * (1.3 - .7 * deep)) + 9 * np.sin(gy / 7)
        part = f[200:]
        part[sea] = ((roll % (38 + 26 * deep) < 17) & ((gy - int(level) + (np.sin(gx / 22) * 2).astype(int)) % 10 < 2))[sea]
        part[sea & (gy < top + 4)] = True
        self.sighting.draw(f, t, 242, 0, W, EACH)
        bob = 2.6 * np.sin(180 / 22 + t * 2)
        duck = art.cairo("~", 2)
        art.stamp(f, duck, 160 + int(40 * np.sin(t * .5)), int(level + bob) - duck[0].shape[0] + 3)
        jump = t % 6 - 1
        if 0 < jump < 1.2:
            art.stamp(f, art.cairo('"', 2, night=True), 372 - int(jump * 70), int(level + 6 - 150 * jump * (1.2 - jump)))
        return f

    def _season(self, t):
        """Three months of the river, drawn from the left. The dashes are the usual flow for the date."""
        f, r, long = black(), self.river, 3
        past = [(dt.date.fromisoformat(day), flow) for day, flow in r["days_cfs"] if flow is not None]
        if r["flow_cfs"]:
            past.append((dt.date.fromtimestamp(self.time), r["flow_cfs"]))
        flows = np.array([flow for _, flow in past])
        most, low = max(flows.max(), 1), 290
        there = lambda flow: low - flow / most * 172
        x, y = np.linspace(0, W, len(flows)), there(flows)
        under = shape([(0, low), *zip(x.tolist(), y.tolist()), (W, low)])
        f[under] = ~pattern("waves")[under]
        with pen(f) as d:
            d.line(list(zip(x.tolist(), y.tolist())), 1, 5, "curve")
        f[low:] = f[:low, min(int(W * t / long), W):] = False
        top = int(flows.argmax())
        with pen(f) as d:
            words(d, 14, 6, "The Wallkill", font(36, "New York"))
            words(d, 14, 48, "The most in 3 months!" if top == len(flows) - 1 else f"Most water: {past[top][0]:%B} {past[top][0].day}", font(36, "New York", "bold"))
            usual = r["usual_cfs"] and r["usual_cfs"]["mean"]
            if usual and 24 < usual / most * 172:
                for a in range(0, W, 24):
                    d.line((a, there(usual), a + 12, there(usual)), 0, 5); d.line((a + 1, there(usual), a + 11, there(usual)), 1, 3)
                d.rectangle((8, there(usual) - 32, 82, there(usual) - 5), 0); words(d, 14, there(usual) - 34, "usual", font(24, "New York"))
            d.line((0, low, W, low), 1, 2)
            words(d, 12, 300, f"{past[0][0]:%B}", font(24, "New York")); words(d, W - 12, 300, "today", font(24, "New York"), 1, 1)
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        return self._on_this_date(age) if n == 0 else self._pool(age) if n == 1 and self.river else None

    def _on_this_date(self, age):
        """Today against every other year on this date: the best of them, what's usual, and the worst, down one well."""
        usual, now = self.well["usual_ft"], self.depth
        if not usual:
            return None
        when = lambda beaten: "before" if beaten else "ever"
        marks = sorted([(f"Highest {when(now < usual['least'])}", usual["least"], 24), ("Usual", usual["mean"], 24), (f"Lowest {when(now > usual['most'])}", usual["most"], 24), ("Today", now, 36)], key=lambda m: m[1])
        top, foot, a, b = 88, 316, 20, 134
        lo, hi = marks[0][1], marks[-1][1]
        there = lambda feet: top + (feet - lo) / max(hi - lo, .5) * (foot - top)
        f = black()
        fill(f, shape((0, 62, BESIDE, H), "rectangle"), "gravel"); f[62:, :BESIDE] ^= True
        f[62:, a:b] = False
        go = 1 - (1 - min(age / 2, 1)) ** 3
        level = H - (H - there(now)) * go
        x = np.arange(a, b)
        wave = level + 1.6 * np.sin(x / 6 + age * 2)
        gy = np.arange(H)[:, None]
        part = f[:, a:b]
        wet = gy >= wave
        part[wet] = ~pattern("waves")[:, a:b][wet]; part[wet & (gy < wave + 4)] = True
        ys, tall = [], [40 if size > 24 else 30 for *_, size in marks]                    # where the words go, never on top of each other
        for (_, feet, _), h in zip(marks, tall):
            ys.append(max(there(feet) - h / 2, ys[-1] + tall[len(ys) - 1] if ys else 64))
        over = ys[-1] + tall[-1] - H + 4
        for k in range(len(ys) - 1, -1, -1):
            if over > 0:
                ys[k] -= over
                over = 0 if k == 0 else ys[k - 1] + tall[k - 1] - ys[k]
        with pen(f) as d:
            d.line((a - 2, 62, a - 2, H), 1, 4); d.line((b + 1, 62, b + 1, H), 1, 4); d.rectangle((BESIDE, 62, W, H), 0)
            words(d, 14, 10, f"Every {dt.date.fromtimestamp(self.time):%B %-d}", font(36, "New York", "bold"))
            for (what, feet, size), y, h in zip(marks, ys, tall):
                at, bold = there(feet), what == "Today"
                for q in range(a + 4, b - 6, 12) if not bold else ():
                    d.line((q, at, q + 6, at), 0, 5); d.line((q, at, q + 6, at), 1, 3)
                d.line([(b + 4, at), (b + 18, at), (BESIDE + 4, y + h / 2)], 1, 5 if bold else 2)
                if not bold or age % 1 < .75 or age > 6:
                    words(d, BESIDE + 12, y - 2, f"{what}: {feet:.1f} feet", font(size, "New York", "bold" if bold else ""))
        return f

    @staticmethod
    def _drawn(page, t, long=2.5):
        """A graph, drawn from the left."""
        f = page.copy()
        f[60:290, min(int(W * t / long), W):] = False
        return f

    def _months(self):
        """Three months of the well, water at the bottom."""
        f, past = black(), self.well["days"]
        days = np.array([v for _, v in past])
        if len(days) < 10:
            return None
        lo, hi = days.min(), days.max()
        y = 112 + (days - lo) / max(hi - lo, .5) * 134
        x = np.linspace(0, W, len(days))
        under = shape([(0, H), *zip(x.tolist(), y.tolist()), (W, H)])
        f[under] = ~pattern("waves")[under]
        f[290:] = False
        with pen(f) as d:
            d.line(list(zip(x.tolist(), y.tolist())), 1, 5, "curve")
            words(d, 14, 6, "The well", font(36, "New York")); words(d, 14, 48, f"Highest: {lo:.0f} feet down", font(36, "New York", "bold"))
            d.line((0, 290, W, 290), 1, 2)
            words(d, 12, 300, f"{dt.date.fromisoformat(past[0][0]):%B}", font(24, "New York")); words(d, W - 12, 300, "today", font(24, "New York"), 1, 1)
        return f

    def _pool(self, age):
        """An Olympic pool, filling as fast as this river would."""
        if not self.river["flow_cfs"]:
            return None
        f, long = black(), POOL / (self.river["flow_cfs"] * 7.48)
        full = (age % (long + 2)) / long
        box = 40, 170, W - 40, 318
        y = box[3] - (box[3] - box[1] - 14) * min(full, 1)
        wet = shape((box[0], int(y), box[2], box[3]), "rectangle")
        f[wet] = ~pattern("waves")[wet]
        with pen(f) as d:
            words(d, W / 2, 8, "The Wallkill would fill", font(36, "New York"), 1, .5); words(d, W / 2, 48, "an Olympic pool in", font(36, "New York"), 1, .5)
            large(d, W / 2, 92, f"{long:.0f} seconds" if long < 120 else f"{long / 60:.0f} minutes", W - 24, (60, 48), align=.5, style="bold")
            d.line((box[0], box[1], box[0], box[3], box[2], box[3], box[2], box[1]), 1, 6)
            d.line((box[0], y, box[2], y), 1, 4)
            if full < 1:
                d.line((box[0] + 30, 150, box[0] + 30, y), 1, 10); d.line((0, 154, box[0] + 34, 154), 1, 10)
        return f
