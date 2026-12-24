"""Tokyo as a woodblock print: the weather there now, the hour, and which of Japan's 72 tiny seasons it is.

Then the latest earthquakes nearby, on a map."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import wx
from paint import ago, black, fill, lines, pattern, pen, shape, words
from screen import H, W, bayer, font
from world import Map

FPS, EACH = 12, 15
JST = dt.timezone(dt.timedelta(hours=9))


class Japan:
    name, fps, seconds = "japan", FPS, EACH * 2
    frames = FPS * EACH * 2
    uses, needs = ("tokyo", "sun", "tokyo_quakes", "holidays"), ("tokyo",)
    box, enter, title = None, "iris", "Tokyo"
    loading = "Now arriving in Tokyo\u2026", art.bigger(icons.FUJI)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("tokyo", sample)
        self.d, self.now = d, dt.datetime.now(JST)
        self.sky = wx.kind(d["sky"])
        season = (feeds.maybe("sun", sample) or {}).get("tokyo_micro_season")
        self.print = self._print(season, feeds.maybe("holidays", sample))
        quakes = (feeds.maybe("tokyo_quakes", sample) or {}).get("quakes")
        self.map = self._quakes(quakes) if quakes else None
        if self.map is None:
            self.frames = FPS * EACH

    def _print(self, season, holidays):
        f = black()
        gy, gx = np.mgrid[0:H, 0:W]
        day = self.d["day"]
        sky = np.clip((gy - 20) / 330 + (.12 if day else -.1), 0, .8)               # Hiroshige's band of color, dark at the top
        where = (gx > 10) & (gx < 350) & (gy > 10) & (gy < 332)
        f[where] = bayer(sky, 8)[where]
        sun = (gx - 268) ** 2 + (gy - 84) ** 2 < 34 ** 2
        f[sun & where] = True
        if not day:
            f[(((gx - 284) ** 2 + (gy - 76) ** 2) < 30 ** 2) & sun] = bayer(sky, 8)[(((gx - 284) ** 2 + (gy - 76) ** 2) < 30 ** 2) & sun]
        x = np.arange(10, 351, 4)
        fuji = 232 - 132 * np.exp(-np.abs((x - 150) / 92.) ** 1.25)
        fuji = np.maximum(fuji, 108 + 2 * np.sin(x / 3))
        hill = shape([(10, 262), *zip(x.tolist(), fuji.tolist()), (350, 262)]) & where
        fill(f, hill, .12, 1)
        snow = hill & (gy < 146 + 9 * np.sin(gx / 7.) + 5 * np.sin(gx / 2.7))
        f[snow] = True
        f[(gy > 236) & (gy < 332) & where] = False                                  # the bay
        with pen(f) as d:                                   # a red gate, standing in the water
            for a, b in ((46, 58), (114, 126)):
                d.polygon([(a + 2, 214), (b - 2, 214), (b + 1, 296), (a - 1, 296)], 1, 0)
            d.polygon([(22, 190), (86, 197), (150, 190), (146, 206), (86, 208), (26, 206)], 1, 0)
            d.rectangle((34, 220, 138, 229), 1, 0); d.rectangle((80, 208, 92, 220), 1, 0)
            d.rectangle((10, 10, 350, 332), None, 1); d.rectangle((6, 6, 354, 336), None, 1)
            d.rectangle((362, 6, W - 7, 336), None, 1); d.rectangle((365, 9, W - 10, 333), None, 1)
            small, mid = font(9, "Geneva"), font(12)
            cx = 434
            words(d, cx, 14, "Tokyo", font(24, "New York", "bold"), 1, .5); words(d, cx, 44, f"{self.now:%A %-I:%M %p}", small, 1, .5)
            words(d, cx, 56, f"{self.d['temperature_c']}\u00b0", font(48, "New York"), 1, .5)
            words(d, cx, 108, f"{round(self.d['temperature_c'] * 1.8 + 32)}\u00b0F, {self.d['sky'].lower()}", small, 1, .5)
            y = 126
            for q in self.d["days"][1:3]:
                d_ = dt.date.fromisoformat(q["date"])
                words(d, 374, y, f"{d_:%a}", mid); words(d, W - 18, y, f"{q['low_c']} to {q['high_c']}\u00b0", mid, 1, 1); y += 15
                words(d, 374, y, q["sky"], small); y += 14
            d.line((372, y + 3, W - 17, y + 3), 1)
            if season:
                words(d, cx, y + 9, f"Season {season['number']} of {season['of']}", small, 1, .5)
                y = lines(d, cx, y + 24, 128, season["name"], font(14, "New York", "bold"), most=4, step=17, align=.5)
            mine = next((h for h in (holidays or dict(holidays=[]))["holidays"] if h["country"] == "JP" and h["date"] >= str(self.now.date())), None)
            if mine and y < 296:
                left = (dt.date.fromisoformat(mine["date"]) - self.now.date()).days
                d.line((372, 296, W - 17, 296), 1)
                lines(d, cx, 300, 126, f"{mine['name']}{' is today' if not left else f' in {left} days'}", small, most=2, step=12, align=.5)
        return f

    def _quakes(self, quakes):
        self.last = quakes[:8]
        m = Map((0, 0, 330, H), 134.5, 145.5, 31, 41.2, rings=feeds.japan_land())
        f = black()
        f[m.land] = pattern(.35)[m.land]; f[m.coast] = True
        self.spots = [m.at(q["lon"], q["lat"]) for q in self.last]
        now = dt.datetime.now().timestamp()
        with pen(f) as d:
            tx, ty = m.at(139.69, 35.69)
            d.rectangle((tx - 3, ty - 3, tx + 3, ty + 3), 0, 1); d.rectangle((tx - 1, ty - 1, tx + 1, ty + 1), 1)
            d.rectangle((tx - 52, ty - 22, tx - 8, ty - 7), 0); words(d, tx - 48, ty - 21, "Tokyo")
            d.rectangle((330, 0, W, H), 0); d.line((330, 0, 330, H), 1); d.line((332, 0, 332, H), 1)
            words(d, 344, 10, "Shaking near Tokyo", font(12))
            for n, q in enumerate(self.last[:6]):
                y = 34 + n * 50
                words(d, 344, y, f"{q['magnitude']:.1f}", font(24, "New York", "bold"))
                for k, line in enumerate((q["place"].split(" of ")[-1].split(",")[0], ago(q["time"], now), f"{q['miles']} miles away")):
                    words(d, 386, y + k * 12, line, font(9, "Geneva"))
            for (x, y), q in reversed(list(zip(self.spots, self.last))):
                r = (q["magnitude"] - 3) * 4
                if x < 326:
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1); d.ellipse((x - 2, y - 2, x + 2, y + 2), 1)
        return f

    def frame(self, i):
        t = i / FPS
        if i < FPS * EACH:
            f = self.print.copy()
            gx = np.arange(12, 349)
            for n in range(6):                              # waves, in rows
                y = np.rint(246 + n * 15 + 3 * np.sin(gx / 11 + t * (1.4 - n * .12) + n * 2)).astype(int)
                on = (gx + n * 17 + int(t * 6)) % 46 < 30
                on &= ~(((gx > 44) & (gx < 60)) | ((gx > 112) & (gx < 128))) | (y > 294)
                f[y[on], gx[on]] = True
            if self.sky in ("rain", "storm", "snow", "ice"):
                wet = np.zeros((H, W), bool)
                with pen(wet) as d:
                    for n in range(70):
                        x, y = (n * 53 + (0 if self.sky != "snow" else 5 * np.sin(t + n))) % 330 + 16, (n * 97 + t * (240 if self.sky != "snow" else 34)) % 300 + 14
                        d.line((x, y, x - 3, y + 14) if self.sky != "snow" else (x, y, x + 1, y), 1)
                f[12:330, 12:348] ^= wet[12:330, 12:348]
            return f
        f = self.map.copy()
        n = (i - FPS * EACH) // (FPS * 2) % min(len(self.last), 6)
        x, y = self.spots[n]
        with pen(f) as d:
            for ring in (0, 14):
                r = (i * 1.6 + ring) % 28
                if x + r < 328:
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1)
            if i // 4 % 2:
                d.rectangle((336, 34 + n * 50, 340, 34 + n * 50 + 34), 1)
        return f
