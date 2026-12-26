"""Tokyo as a woodblock print: the hour and the weather there now, which of Japan's 72 tiny seasons it is, and the next holiday.

Then the latest earthquakes nearby, one at a time, on a map. A click has tomorrow's weather, or how deep the earthquake was."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import wx
from paint import ago, black, fill, large, lines, paragraph, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, bayer, font
from world import Map

FPS = 12
JST = dt.timezone(dt.timedelta(hours=9))
TITLE = 284, 18, 210, 214                                   # the box a print has its title in
SHAKES = 2                                                  # earthquakes, by themselves. By hand it's the same ones


def fahrenheit(c):
    return round(c * 1.8 + 32)


class Japan(Slides):
    name, fps, EACH = "japan", FPS, 8
    uses, needs = ("tokyo", "sun", "tokyo_quakes", "holidays"), ("tokyo",)
    box, enter, title = None, "iris", "Tokyo"
    loading = "Now arriving in Tokyo\u2026", art.bigger(icons.FUJI)

    def __init__(self, sample=False, when=None):
        self.d, _, _ = feeds.facts("tokyo", sample)
        self.now = dt.datetime.now(JST)
        self.sky = wx.kind(self.d["sky"])
        self.print = self._print()
        self.season = (feeds.maybe("sun", sample) or {}).get("tokyo_micro_season")
        days = (feeds.maybe("holidays", sample) or {}).get("holidays", ())
        self.holiday = next((h for h in days if h["country"] == "JP" and h["date"] >= str(self.now.date())), None)
        self.quakes = (feeds.maybe("tokyo_quakes", sample) or {}).get("quakes", ())[:SHAKES]
        slides = [self._weather] + [self._season] * bool(self.season) + [self._holiday] * bool(self.holiday)
        self.prints = len(slides)
        if self.quakes:
            self.map = Map((0, 0, 330, H), 134.5, 145.5, 31, 41.2, rings=feeds.japan_land())
            self.land = black()
            self.land[self.map.land] = pattern(.35)[self.map.land]
            self.land[self.map.coast] = True
            slides += [lambda age, n=n: self._quake(n, age) for n in range(len(self.quakes))]
        self.lay_out(slides)

    # -- the print ---------------------------------------------------------------

    def _print(self):
        """Mount Fuji over the bay, with a gate standing in the water."""
        f = black()
        gy, gx = np.mgrid[0:H, 0:W]
        day = self.d["day"]
        sky = np.clip((gy - 20) / 330 + (.12 if day else -.1), 0, .8)               # Hiroshige's band of color, dark at the top
        where = (gx > 8) & (gx < W - 9) & (gy > 8) & (gy < H - 9)
        f[where] = bayer(sky, 8)[where]
        sun = (gx - 226) ** 2 + (gy - 62) ** 2 < 34 ** 2
        f[sun & where] = True
        if not day:
            gone = (((gx - 242) ** 2 + (gy - 54) ** 2) < 30 ** 2) & sun
            f[gone] = bayer(sky, 8)[gone]
        x = np.arange(8, W - 7, 4)
        fuji = 240 - 140 * np.exp(-np.abs((x - 150) / 108.) ** 1.2)
        fuji = np.maximum(fuji, 110 + 2 * np.sin(x / 3))
        hill = shape([(8, 262), *zip(x.tolist(), fuji.tolist()), (W - 8, 262)]) & where
        fill(f, hill, .12, 1)
        f[hill & (gy < 150 + 9 * np.sin(gx / 7.) + 5 * np.sin(gx / 2.7))] = True    # snow
        f[(gy > 240) & where] = False                                               # the bay
        x, y, w, h = TITLE
        with pen(f) as d:
            for a, b in ((50, 64), (128, 142)):
                d.polygon([(a + 2, 212), (b - 2, 212), (b + 1, 306), (a - 1, 306)], 1, 0)
            d.polygon([(20, 184), (96, 192), (172, 184), (167, 203), (96, 206), (25, 203)], 1, 0)
            d.rectangle((34, 220, 158, 231), 1, 0); d.rectangle((89, 206, 103, 220), 1, 0)
            d.rectangle((8, 8, W - 9, H - 9), None, 1, 2); d.rectangle((3, 3, W - 4, H - 4), None, 1)
            d.rectangle((x - 4, y - 4, x + w + 3, y + h + 3), 0, 1); d.rectangle((x, y, x + w - 1, y + h - 1), 0, 1, 2)
        return f

    def _scene(self, t, write):
        """The print with the sea moving, and write(d, middle, left, top, width) has the title box."""
        f = self.print.copy()
        gx = np.arange(12, W - 12)
        for n in range(6):                                  # waves, in rows
            y = np.rint(252 + n * 14 + 3 * np.sin(gx / 11 + t * (1.4 - n * .12) + n * 2)).astype(int)
            on = (gx + n * 17 + int(t * 6)) % 46 < 30
            on &= ~(((gx > 47) & (gx < 67)) | ((gx > 125) & (gx < 145))) | (y > 304)
            for thick in (0, 1):
                f[y[on] + thick, gx[on]] = True
        x, y, w, h = TITLE
        if self.sky in ("rain", "storm", "snow", "ice"):
            wet, snow = np.zeros((H, W), bool), self.sky == "snow"
            with pen(wet) as d:
                for n in range(80):
                    a, b = (n * 53 + (5 * np.sin(t + n) if snow else 0)) % 484 + 16, (n * 97 + t * (34 if snow else 240)) % 300 + 14
                    d.line((a, b, a + 2, b) if snow else (a, b, a - 3, b + 14), 1, 2)
            wet[y - 4:y + h + 4, x - 4:x + w + 4] = False
            f[12:H - 12, 12:W - 12] ^= wet[12:H - 12, 12:W - 12]
        with pen(f) as d:
            write(d, x + w / 2, x + 10, y + 6, w - 20)
        return f

    def _weather(self, t):
        def write(d, cx, x, y, w):
            now = dt.datetime.now(JST)
            words(d, cx, y - 2, "Tokyo", font(48, "New York", "bold"), 1, .5)
            words(d, cx, y + 50, f"{now:%-I:%M %p}", font(36, "New York"), 1, .5)
            words(d, cx + 6, y + 84, f"{fahrenheit(self.d['temperature_c'])}\u00b0", font(72, "New York", "bold"), 1, .5)
            large(d, cx, y + 168, self.d["sky"], w, (24, 18), 1, .5)
        return self._scene(t, write)

    def _season(self, t):
        def write(d, cx, x, y, w):
            words(d, cx, y, "It\u2019s time for", font(24, "New York"), 1, .5)
            say = self.season["name"]
            for size in (36, 24):
                f = font(size, "New York", "bold")
                tall = lines(d, cx, 400, w, say, f, most=9, align=.5) - 400
                if tall <= 126 and max(map(f.getlength, say.split())) <= w:
                    break
            lines(d, cx, y + 34 + (126 - min(tall, 126)) // 2, w, say, f, most=126 // f.line, align=.5)
            words(d, cx, y + 168, f"Season {self.season['number']} of {self.season['of']}", font(24, "New York"), 1, .5)
        return self._scene(t, write)

    def _holiday(self, t):
        def write(d, cx, x, y, w):
            left = (dt.date.fromisoformat(self.holiday["date"]) - self.now.date()).days
            when = "Today" if not left else "Tomorrow" if left == 1 else f"In {left} days"
            large(d, cx, y, when, w, (48, 36), 1, .5, style="bold")
            paragraph(d, cx, y + 66, self.holiday["name"], w, 126, (36, 24), 1, .5)
        return self._scene(t, write)

    # -- the earthquakes ----------------------------------------------------------

    def _quake(self, n, t, more=False):
        q, f = self.quakes[n], self.land.copy()
        (x, y), (tx, ty) = self.map.at(q["lon"], q["lat"]), self.map.at(139.69, 35.69)
        with pen(f) as d:
            d.rectangle((tx - 5, ty - 5, tx + 5, ty + 5), 0, 1); d.rectangle((tx - 2, ty - 2, tx + 2, ty + 2), 1)
            d.rectangle((tx - 86, ty - 32, tx - 8, ty - 4), 0); words(d, tx - 12, ty - 33, "Tokyo", font(24, "New York", "bold"), 1, 1)
            for ring in range(3):                           # it shakes
                r = (t * 26 + ring * 20) % 60
                d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3 if r < 40 else 1)
            d.ellipse((x - 7, y - 7, x + 7, y + 7), 1, 0)
            d.rectangle((328, 0, W, H), 0); d.line((330, 0, 330, H), 1, 2)
            if more:
                words(d, 344, 12, f"{q['miles']}", font(72, "New York", "bold")); paragraph(d, 346, 84, "miles from Tokyo", 160, 60, (24,))
                words(d, 344, 176, f"{q['depth_mi']}", font(72, "New York", "bold")); paragraph(d, 346, 248, "miles under the ground", 160, 60, (24,))
            else:
                words(d, 344, 8, "Earthquake", font(24, "New York"))
                words(d, 342, 40, f"{q['magnitude']:.1f}", font(72, "New York", "bold"))
                place = q["place"].split(" of ")[-1].split(",")[0]
                yy = paragraph(d, 344, 146, f"near {place}", 162, 90, (36, 24))
                paragraph(d, 344, max(yy + 10, 246), ago(q["time"], dt.datetime.now().timestamp()).replace("1 day ago", "yesterday"), 162, 60, (24,))
        return f

    def more(self, n, age):
        """Tomorrow's weather, or how far away an earthquake was, and how deep."""
        if n >= self.prints:
            return self._quake(n - self.prints, age, True)
        day = next((q for q in self.d["days"] if q["date"] > str(self.now.date())), None)
        if n or not day:
            return None

        def write(d, cx, x, y, w):
            words(d, cx, y, "Tomorrow", font(36, "New York", "bold"), 1, .5)
            words(d, cx + 6, y + 38, f"{fahrenheit(day['high_c'])}\u00b0", font(72, "New York", "bold"), 1, .5)
            words(d, cx, y + 114, f"down to {fahrenheit(day['low_c'])}\u00b0", font(24, "New York"), 1, .5)
            lines(d, cx, y + 146, w, day["sky"], font(24, "New York"), most=2, align=.5)
        return self._scene(age, write)
