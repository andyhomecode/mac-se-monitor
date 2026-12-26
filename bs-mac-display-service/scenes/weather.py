"""Local on the 8s: the forecast the way cable showed it in 1988, crawl and all, and large enough to read from the couch.

Right now, tonight and tomorrow, three days, the sun, the tide, and far away places. A click has the numbers behind each."""
import datetime as dt

import numpy as np

import art
import feeds
import wx
from paint import bayer, black, fill, large, lines, paragraph, pen, sentences, words, wrapped
from alarms import serious
from places import compass
from scenes.gazette import plain
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 15, 8                                           # EACH: seconds a page stays
CRAWL_Y = 306
BOLD = "bold"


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


class Weather(Slides):
    name, fps = "weather", FPS
    uses, needs = ("weather", "weather_alerts", "air", "tides", "sun", "tokyo", "south_pole"), ("weather",)
    box, enter, title, splash = None, "wipe", "Local 8s", staticmethod(channel_logo)

    def __init__(self, sample=False, when=None):
        w, self.time, _ = feeds.facts("weather", sample)
        get = lambda n: feeds.maybe(n, sample)
        self.sun, self.air, self.tide = get("sun"), get("air"), get("tides")
        self.now, self.periods = w["now"], w["forecast"]
        self.day = not self.sun or self.sun["rises"] < self.time < self.sun["sets"]
        tokyo, pole = get("tokyo"), get("south_pole")
        pages = [(self._now(), None)]                       # (its picture and what moves on it, what a click shows)
        pages += [(self._period(p), p) for p in self.periods[:2]]
        pages += [(p, None) for p in (self._days(), self._sun(), self._tides(), self._travel(tokyo, pole)) if p]
        self.pages, self.about = [p for p, _ in pages], [a for _, a in pages]
        self.lay_out([lambda t, n=n: self._show(n, t) for n in range(len(pages))], EACH)
        alerts = sorted((get("weather_alerts") or dict(alerts=[]))["alerts"], key=lambda a: not serious(a))
        text = "     \u2022     ".join(a["headline"] for a in alerts) or \
            f"{w['place']} at {clock(self.time)}     \u2022     " + "     \u2022     ".join(f"{p['name']}: {p['sky']}, {p['temperature_f']}\u00b0" for p in w["forecast"][:6])
        self.crawl = font(24).picture(plain(text))

    @staticmethod
    def _page(title):
        """What every page has: the channel's box, and a title over the evening sky."""
        f = black()
        gy = np.mgrid[0:H, 0:W][0]
        f[:58] = bayer(np.clip(.3 - gy / 190, 0, 1))[:58]
        with pen(f) as d:
            d.rectangle((14, 6, 88, 54), 0); d.rectangle((17, 9, 85, 51), 1)
            for n, line in enumerate(("The", "Weather", "Channel")):
                words(d, 22, 10 + n * 13, line, font(12, "Geneva", BOLD), 0)
            big = font(36, "New York", BOLD)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (3, 3)):       # a black shadow, off the dots
                words(d, 104 + dx, 6 + dy, title, big, 0)
            words(d, 104, 6, title, big)
            d.line((0, 60, W, 60), 1, 2)
        return f

    def _now(self):
        n, f = self.now, self._page("Right Now")
        with pen(f) as d:
            words(d, 366, 62, f"{n['temperature_f']}\u00b0", font(144, "New York"), 1, .5)
            feels = n["feels_like_f"]
            off = feels is not None and abs(feels - n["temperature_f"]) > 2
            large(d, W // 2, 246, f"{n['sky']}, feels like {feels}\u00b0" if off else n["sky"], W - 24, (36, 24), align=.5)
        return f, [(122, 158, wx.kind(n["sky"]), 2.1, self.day)]

    def _period(self, p):
        """One stretch of the forecast: how warm, and what they say about it."""
        f = self._page(p["name"])
        with pen(f) as d:
            words(d, 112, 192, f"{p['temperature_f']}\u00b0", font(96, "New York"), 1, .5)
            big = font(36, "New York")
            text = sentences(p["words"], 3, big, W - 250, 5)
            if len(wrapped(text, big, W - 250)) > 5:
                text = p["sky"]
            y = 66 + (236 - len(wrapped(text, big, W - 250)) * big.line) // 2
            lines(d, 236, y, W - 250, text, big, most=5)
        return f, [(112, 132, wx.kind(p["sky"]), 1.4, p["day"])]

    def _days(self):
        f, moving = self._page("Coming Up"), []
        days = [(p, next(iter(self.periods[k + 1:k + 2]), None)) for k, p in enumerate(self.periods) if p["day"]]
        days = [x for x in days if x[0]["starts"] > self.time + 6 * 3600][:3]
        for k, (p, night) in enumerate(days):
            x = 86 + k * 170
            with pen(f) as d:
                words(d, x, 66, f"{dt.datetime.fromtimestamp(p['starts']):%a}", font(36, "New York", BOLD), 1, .5)
                words(d, x + 6, 194, f"{p['temperature_f']}\u00b0", font(72, "New York"), 1, .5)
                if night:
                    words(d, x, 272, f"low {night['temperature_f']}\u00b0", font(24, "New York"), 1, .5)
                if k:
                    d.line((x - 85, 72, x - 85, 296), 1, 2)
            moving.append((x, 158, wx.kind(p["sky"]), 1.2, True))
        return (f, moving) if days else None

    def _sun(self):
        """It goes over in an arc, from when it's up to when it's down."""
        if not self.sun:
            return None
        s = self.sun
        done = self.time > s["sets"]
        f = self._page("The Sun")
        with pen(f) as d:
            d.arc((96, 92, W - 96, 412), 180, 360, 1, 2)
            d.rectangle((0, 218, W, H), 0); d.line((14, 218, W - 14, 218), 1, 3)
            for x, what, at in ((14, "Up", s["next_rises"] if done else s["rises"]), (W - 14, "Down", s["sets"])):
                words(d, x, 176, what, font(24, "New York"), 1, float(x > 99)); words(d, x, 218, clock(at), font(48, "New York"), 1, float(x > 99))
            change = s["change_s"]
            more = f"{round(abs(change) / 60)} minutes" if abs(change) >= 90 else f"{abs(change)} seconds"
            words(d, W // 2, 272, f"{more} {'more' if change >= 0 else 'less'} light tomorrow" if change else "The same light tomorrow", font(24, "New York"), 1, .5)
            left = round((s["season"]["starts"] - self.time) / 86400)
            words(d, W // 2, 122, str(left) if left > 1 else "Any day", font(48, "New York"), 1, .5)
            words(d, W // 2, 174, f"days to {s['season']['name'].lower()}" if left > 1 else s["season"]["name"].lower(), font(24, "New York"), 1, .5)
        go = np.clip((self.time - s["rises"]) / (s["sets"] - s["rises"]), 0, 1)
        up = [(256 - 160 * np.cos(go * np.pi), 252 - 160 * np.sin(go * np.pi), "clear", .7, True)] if self.day else []
        return f, up

    def _tides(self):
        """The next high tide or low one at the Battery, and a day of water with a dot for now."""
        tide = self.tide
        if not tide or len(tide["tides"]) < 4:
            return None
        coming = next((p for p in tide["tides"] if p["time"] > self.time), None)
        if not coming:
            return None
        f = self._page(f"{coming['kind'].capitalize()} Tide")
        t0, t1 = self.time - 4 * 3600, self.time + 18 * 3600
        x = np.arange(W)
        t = t0 + x / W * (t1 - t0)
        at, feet = np.array([p["time"] for p in tide["tides"]]), np.array([p["feet"] for p in tide["tides"]])
        k = np.clip(np.searchsorted(at, t) - 1, 0, len(at) - 2)
        go = np.clip((t - at[k]) / (at[k + 1] - at[k]), 0, 1)
        level = feet[k] + (feet[k + 1] - feet[k]) * (1 - np.cos(go * np.pi)) / 2
        y = np.round(256 - (level - feet.min()) / max(np.ptp(feet), 1) * 66).astype(int)
        gy = np.arange(H)[:, None]
        sea = (gy > y) & (gy < CRAWL_Y)
        fill(f, sea, "waves")
        f[sea] = ~f[sea]
        with pen(f) as d:
            d.line(list(zip(x.tolist(), y.tolist())), 1, 4)
            large(d, 14, 70, clock(coming["time"]), 316, (72, 60, 48))
            words(d, W - 14, 72, f"{coming['feet']:.1f} ft", font(36, "New York"), 1, 1)
            words(d, W - 14, 114, "at the Battery", font(24, "New York"), 1, 1)
            for p, r in ((self.time, 11), (coming["time"], 6)):
                px = int((p - t0) / (t1 - t0) * W)
                if 0 <= px < W:
                    d.ellipse((px - r, y[px] - r, px + r, y[px] + r), 0, 1, 3)
        return f, []

    def _travel(self, tokyo, pole):
        f, rows = self._page("Far Away"), []
        if tokyo:
            rows.append(("Tokyo", round(tokyo["temperature_c"] * 1.8 + 32), wx.kind(tokyo["sky"]), tokyo["day"]))
        if pole:
            rows.append(("South Pole", pole["temperature_f"], "windy", not 80 < dt.datetime.fromtimestamp(self.time).timetuple().tm_yday < 265))      # one long day, from September to March
        if self.tide and self.tide["water_f"]:
            rows.append(("The Harbor", round(self.tide["water_f"]), "fish", True))
        if not rows:
            return None
        moving = []
        with pen(f) as d:
            for k, (city, temp, _, _) in enumerate(rows):
                y = 66 + k * 80
                words(d, 108, y + 12, city, font(36, "New York")); words(d, W - 10, y - 6, f"{temp}\u00b0", font(72, "New York"), 1, 1)
                if k:
                    d.line((14, y - 3, W - 14, y - 3), 1, 2)
        for k, r in enumerate(rows):
            if r[2] == "fish":
                art.stamp(f, art.cairo('"', 3, night=True), 22, 66 + k * 80 + 14)
            else:
                moving.append((54, 66 + k * 80 + 36, r[2], .8, r[3]))
        return f, moving

    def _show(self, n, t):
        f, moving = self.pages[n]
        f = f.copy()
        for x, y, what, size, day in moving:
            wx.draw(f, x, y, what, t, size, day)
        if t < .4:                                          # each page wipes on from the left
            f[63:CRAWL_Y, int(W * t / .4):] = False
        return self._crawl(f, t + n * EACH)

    def _crawl(self, f, t):
        f[CRAWL_Y - 2:] = False
        f[CRAWL_Y - 2:CRAWL_Y] = True
        wide, tall = self.crawl.shape[1], min(self.crawl.shape[0], H - CRAWL_Y - 3)
        a = W - int(t * FPS) * 7 % (wide + W)
        x0, x1 = max(a, 0), min(a + wide, W)
        if x1 > x0:
            f[CRAWL_Y + 3:CRAWL_Y + 3 + tall, x0:x1] = self.crawl[:tall, x0 - a:x1 - a]
        return f

    def more(self, n, age):
        """The rest of the forecast for a page with one. For the others, the instruments in Central Park."""
        p, w = self.about[n], self.now
        f = self._page(p["name"] if p else "Central Park")
        with pen(f) as d:
            if p:
                paragraph(d, 14, 70, p["words"], W - 28, 232, (36, 24, 18))
            else:
                rows = [("Humidity", w["humidity_pct"] is not None and f"{w['humidity_pct']}%"), ("Dew point", w["dew_point_f"] is not None and f"{w['dew_point_f']}\u00b0"),
                        ("Wind", f"{compass(w['wind_from_deg']) if w['wind_from_deg'] is not None else ''} {w['wind_mph']} mph" if w["wind_mph"] else "calm"),
                        ("Gusts", w["gust_mph"] and f"{w['gust_mph']} mph"), ("Pressure", w["pressure_in"] and f"{w['pressure_in']:.2f}"),
                        ("Air quality", self.air and str(self.air["aqi"])), ("See for", w["visibility_mi"] is not None and f"{w['visibility_mi']:g} miles")]
                for k, (what, value) in enumerate([r for r in rows if r[1]][:5]):
                    words(d, 14, 72 + k * 46, what, font(24, "New York")); words(d, W - 14, 64 + k * 46, value, font(36, "New York"), 1, 1)
        return self._crawl(f, n * EACH + age)
