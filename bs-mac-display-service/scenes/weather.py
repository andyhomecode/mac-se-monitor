"""Local on the 8s: the forecast the way cable showed it in 1988, crawl and all.

Current conditions, the next day and a half, the extended forecast, an almanac with the tide, and travelers' cities."""
import datetime as dt

import numpy as np

import feeds
import macui
import wx
from paint import black, bayer, fill, lines, pen, words
from alarms import serious
from places import compass
from scenes.gazette import plain, wrap
from screen import H, W, font

FPS, EACH = 15, 9                                           # EACH: seconds a page stays
CRAWL_Y = 316


def channel_logo(t):
    """The box in the corner, big. The sun comes up behind it."""
    f = np.zeros((190, 300), bool)
    big = black()
    rise = min(t / .8, 1)
    x, y = 150, 150 - 70 * rise
    wx._sun(big, x, y, 46, t * 2)
    big[110:] = False
    with pen(big) as d:
        d.rounded_rectangle((52, 78, 248, 182), 10, 1, 0, 3)
        for n, line in enumerate(("The", "Weather", "Channel")):
            words(d, 66, 84 + n * 30, line, font(24, "Geneva", "bold"), 0)
    f[:] = big[:190, :300]
    return f, np.ones_like(f)


def clock(t, zone=None):
    return f"{dt.datetime.fromtimestamp(t, zone).astimezone(zone):%-I:%M %p}"


class Weather:
    name, fps, seconds = "weather", FPS, EACH * 5
    frames = FPS * EACH * 5
    uses, needs = ("weather", "weather_alerts", "air", "tides", "sun", "tokyo", "south_pole"), ("weather",)
    box, enter, title, splash = None, "wipe", "Local 8s", staticmethod(channel_logo)

    def __init__(self, sample=False, when=None):
        w, self.time, _ = feeds.facts("weather", sample)
        get = lambda n: feeds.maybe(n, sample)
        self.sun, self.air, self.tide = get("sun"), get("air"), get("tides")
        self.day = not self.sun or self.sun["rises"] < self.time < self.sun["sets"]
        self.moving = [[] for _ in range(5)]                # (x, y, picture, size, is it day?) on each page
        self.pages = [self._now(w["now"]), self._forecast(w["forecast"]), self._extended(w["forecast"]), self._almanac(), self._travel(get("tokyo"), get("south_pole"))]
        alerts = sorted((get("weather_alerts") or dict(alerts=[]))["alerts"], key=lambda a: not serious(a))
        text = "     \u2022     ".join(a["headline"] for a in alerts) or \
            f"Conditions at {w['place']} as of {clock(self.time)}     \u2022     " + "     \u2022     ".join(f"{p['name']}: {p['sky']}, {p['temperature_f']}\u00b0" for p in w["forecast"][:6])
        self.crawl = self._strip(text)

    def _strip(self, text):
        f = font(12)
        return f.picture(plain(text))

    def _page(self, top, bottom):
        """The frame every page shares: the logo box, a title in two lines, and a panel."""
        f = black()
        gy = np.mgrid[0:H, 0:W][0]
        fade = bayer(np.clip(.3 - gy / 190, 0, 1))          # the sky getting darker
        f[:58] = fade[:58]
        with pen(f) as d:
            d.rectangle((22, 8, 92, 54), 0); d.rectangle((24, 10, 90, 52), 1)
            for n, line in enumerate(("The", "Weather", "Channel")):
                words(d, 28, 11 + n * 13, line, font(12, "Geneva", "bold"), 0)
            big = font(24, "New York", "bold")
            for n, line in enumerate((top, bottom)):
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (3, 3)):       # a black shadow, off the dots
                    words(d, 112 + dx, 5 + 23 * n + dy, line, big, 0)
                words(d, 112, 5 + 23 * n, line, big, 1)
            d.rectangle((408, 8, 500, 38), 0, 1)
            words(d, 494, 12, f"{dt.datetime.fromtimestamp(self.time):%a %b %-d}".upper(), font(9, "Monaco"), 1, 1)
            words(d, 494, 24, "AS OF " + clock(self.time).replace(" ", ""), font(9, "Monaco"), 1, 1)
            d.line((0, 60, W, 60), 1); d.line((0, 62, W, 62), 1)
        return f

    def _now(self, n):
        f = self._page("Current", "Conditions")
        big, mid = font(72, "New York"), font(18, "New York")
        self.moving[0].append((112, 214, wx.kind(n["sky"]), 1.15, self.day))
        rows = [("Humidity", n["humidity_pct"] is not None and f"{n['humidity_pct']}%"), ("Dewpoint", n["dew_point_f"] is not None and f"{n['dew_point_f']}\u00b0"),
                ("Pressure", n["pressure_in"] and f"{n['pressure_in']:.2f}"), ("Visibility", n["visibility_mi"] is not None and f"{n['visibility_mi']:g} mi"),
                ("Wind", f"{compass(n['wind_from_deg']) if n['wind_from_deg'] is not None else ''} {n['wind_mph']}" if n["wind_mph"] else "Calm"),
                ("Gusts to", n["gust_mph"] and f"{n['gust_mph']}")]
        if n["feels_like_f"] != n["temperature_f"]:
            rows.insert(0, ("Heat Index" if n["feels_like_f"] > n["temperature_f"] else "Wind Chill", f"{n['feels_like_f']}\u00b0"))
        if self.air:
            rows.append(("Air Quality", str(self.air["aqi"])))
        with pen(f) as d:
            words(d, 118, 66, f"{n['temperature_f']}\u00b0", big, 1, .5)
            lines(d, 112, 268, 210, n["sky"], mid, most=2, align=.5, step=22)
            d.line((226, 78, 226, 300), 1)
            for k, (label, value) in enumerate([r for r in rows if r[1]][:8]):
                words(d, 246, 78 + k * 28, label, mid, 1)
                words(d, 488, 78 + k * 28, value, font(18, "New York", "bold"), 1, 1)
        return f

    def _forecast(self, periods):
        f = self._page("Your Local", "Forecast")
        with pen(f) as d:
            y = 74
            for p in periods[:3]:
                head, body = font(18, "New York", "bold"), font(14, "New York")
                most = max((300 - y - 24) // 18, 0)
                if most < 1:
                    break
                words(d, 24, y, f"{p['name'].upper()}...", head, 1)
                text, room = "", min(most, 3)               # as many whole sentences as fit
                for part in p["words"].split(". "):
                    more = f"{text} {part.rstrip('.')}.".strip()
                    if text and len(wrap(d, plain(more), body, W - 48, 9)) > room:
                        break
                    text = more
                y = lines(d, 24, y + 23, W - 48, text, body, most=room, step=18) + 7
        return f

    def _extended(self, periods):
        f = self._page("Extended", "Forecast")
        days = [(p, next(iter(periods[k + 1:k + 2]), None)) for k, p in enumerate(periods) if p["day"]]
        days = [x for x in days if x[0]["starts"] > self.time + 6 * 3600][:3]
        for k, (p, night) in enumerate(days):
            x = 18 + k * 162
            with pen(f) as d:
                d.rectangle((x, 74, x + 152, 304), 0, 1); d.rectangle((x + 2, 76, x + 150, 302), 0, 1)
                d.rectangle((x, 74, x + 152, 98), 1)
                words(d, x + 76, 77, f"{dt.datetime.fromtimestamp(p['starts']):%A}".upper(), font(18, "New York", "bold"), 0, .5)
                lines(d, x + 76, 200, 140, p["sky"].replace("Chance ", "Chance of ").replace(" then ", ", "), font(12, "New York"), most=3, step=15, align=.5)
                for n, (label, value) in enumerate((("Lo", night and night["temperature_f"]), ("Hi", p["temperature_f"]))):
                    if value is not None:
                        words(d, x + 40 + n * 72, 252, label, font(12), 1, .5)
                        words(d, x + 42 + n * 72, 266, f"{value}\u00b0", font(24, "New York", "bold"), 1, .5)
            self.moving[2].append((x + 74, 146, wx.kind(p["sky"]), .92, True))
        return f

    def _almanac(self):
        f = self._page("New York", "Almanac")
        head, body, small = font(18, "New York", "bold"), font(14, "New York"), font(9, "Geneva")
        with pen(f) as d:
            if self.sun:
                words(d, 180, 72, "Today", head, 1, .5); words(d, 270, 72, "Tomorrow", head, 1)
                words(d, 24, 98, "Sunrise", body); words(d, 180, 98, clock(self.sun["rises"]), body, 1, .5); words(d, 270, 98, clock(self.sun["next_rises"]), body)
                words(d, 24, 118, "Sunset", body); words(d, 180, 118, clock(self.sun["sets"]), body, 1, .5)
                h, m = divmod(self.sun["daylight_s"] // 60, 60)
                change = self.sun["change_s"]
                more = f"{abs(change) // 60} min {abs(change) % 60} sec" if abs(change) >= 60 else f"{abs(change)} sec"
                words(d, 270, 118, f"{h} h {m} min of light, {more} {'more' if change >= 0 else 'less'}", font(12, "New York"))
                left = round((self.sun["season"]["starts"] - self.time) / 86400)
                words(d, 24, 138, f"{self.sun['season']['name']} is {left} days away" if left > 1 else f"{self.sun['season']['name']} is almost here", body)
            if self.air:
                uv = self.air["uv"]
                words(d, 270, 138, f"UV index {uv:g}, {'low' if uv < 3 else 'moderate' if uv < 6 else 'high' if uv < 8 else 'very high'}", body)
            d.line((24, 163, W - 24, 163), 1)
        if self.tide and len(self.tide["tides"]) > 3:
            self._tides(f, self.tide)
        return f

    def _tides(self, f, tide):
        """A day of water at the Battery, with a dot for now."""
        t0, t1 = self.time - 4 * 3600, self.time + 22 * 3600
        x = np.arange(24, W - 24)
        t = t0 + (x - 24) / (W - 48) * (t1 - t0)
        at, feet = np.array([p["time"] for p in tide["tides"]]), np.array([p["feet"] for p in tide["tides"]])
        k = np.clip(np.searchsorted(at, t) - 1, 0, len(at) - 2)
        go = np.clip((t - at[k]) / (at[k + 1] - at[k]), 0, 1)
        level = feet[k] + (feet[k + 1] - feet[k]) * (1 - np.cos(go * np.pi)) / 2
        y = np.round(262 - (level - feet.min()) / max(np.ptp(feet), 1) * 42).astype(int)
        gy = np.arange(H)[:, None]
        sea = np.zeros((H, W), bool)
        sea[:, 24:W - 24] = (gy > y) & (gy < 290)
        fill(f, sea, "waves")
        f[sea] = ~f[sea]
        small = font(9, "Geneva")
        with pen(f) as d:
            d.line(list(zip(x.tolist(), y.tolist())), 1, 2)
            words(d, 24, 168, "Tide at the Battery", font(12))
            if tide["water_f"]:
                words(d, W - 24, 168, f"Water {round(tide['water_f'])}\u00b0", font(12), 1, 1)
            for p in tide["tides"]:
                if t0 + 3600 < p["time"] < t1 - 3600:
                    px = 24 + (p["time"] - t0) / (t1 - t0) * (W - 48)
                    py = int(y[int(px) - 24])
                    for n, line in enumerate((p["kind"].capitalize() + f" {p['feet']:.1f} ft", clock(p["time"]))):
                        ty = (py - 25 if p["kind"] == "high" else 291) + n * 11
                        words(d, px, ty, line, small, 1, .5)
            px = 24 + (self.time - t0) / (t1 - t0) * (W - 48)
            py = int(y[int(px) - 24])
            d.ellipse((px - 5, py - 5, px + 5, py + 5), 0, 1); d.ellipse((px - 2, py - 2, px + 2, py + 2), 1)

    def _travel(self, tokyo, pole):
        f = self._page("Travelers'", "Cities")
        rows = []
        if tokyo:
            f1 = round(tokyo["temperature_c"] * 1.8 + 32)
            rows.append(("Tokyo", tokyo["sky"], f"{f1}\u00b0", f"{tokyo['temperature_c']}\u00b0C", wx.kind(tokyo["sky"]), tokyo["day"]))
        if pole:
            rows.append(("South Pole", f"Feels like {pole['feels_like_f']}\u00b0, wind {pole['wind_mph']}", f"{pole['temperature_f']}\u00b0", "", "windy",
                         not 80 < dt.datetime.fromtimestamp(self.time).timetuple().tm_yday < 265))      # one long day, from September to March
        if self.tide and self.tide["water_f"]:
            rows.append(("New York Harbor", "Under water", f"{round(self.tide['water_f'])}\u00b0", "", "fish", True))
        with pen(f) as d:
            for k, (city, sky, temp, other, _, _) in enumerate(rows):
                y = 72 + k * 80
                words(d, 112, y + 10, city, font(24, "New York", "bold")); words(d, 114, y + 42, sky, font(14, "New York"))
                words(d, 486, y + 8, temp, font(36, "New York"), 1, 1); words(d, 486, y + 50, other, font(12), 1, 1)
                if k:
                    d.line((24, y - 4, W - 24, y - 4), 1)
        for k, r in enumerate(rows):
            if r[4] == "fish":
                import art
                art.stamp(f, art.cairo('"', 2, night=True), 36, 72 + k * 80 + 14)
            else:
                self.moving[4].append((62, 72 + k * 80 + 34, r[4], .62, r[5]))
        return f

    def frame(self, i):
        k, n = divmod(i % self.frames, FPS * EACH)
        t = i / FPS
        f = self.pages[k].copy()
        for x, y, what, size, day in self.moving[k]:
            wx.draw(f, x, y, what, t, size, day)
        if n < 6 and k:                                     # each page wipes on from the left
            edge = W * (n + 1) // 6
            f[63:CRAWL_Y - 3, edge:] = False
        f[CRAWL_Y - 2:] = False
        f[CRAWL_Y - 2] = f[CRAWL_Y] = True
        wide = self.crawl.shape[1]
        a = W - i * 5 % (wide + W)
        x0, x1 = max(a, 0), min(a + wide, W)
        if x1 > x0:
            f[CRAWL_Y + 6:CRAWL_Y + 6 + self.crawl.shape[0], x0:x1] = self.crawl[:, x0 - a:x1 - a]
        return f
