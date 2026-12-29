"""Local on the 8s: the forecast the way cable showed it in 1988, crawl and all, and large enough to read from the couch.

Right now, how comfortable that is, the radar, tonight and tomorrow, the weather map, three days, the chance of rain, the sun, how long the day is, the tide, and far away places.
The knob goes through them. A click has the numbers behind each, or what the map's signs mean."""
import datetime as dt

import numpy as np

import art
import feeds
import logos
import wx
from paint import bayer, black, fill, large, lines, paragraph, pattern, pen, sentences, shape, words, wrapped
from alarms import serious
from places import compass
from scenes import comfort
from scenes.fronts import Fronts, key
from scenes.gazette import plain
from scenes.radar import Radar
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 15, 8                                           # EACH: seconds a page stays
CRAWL_Y = 306
BOLD = "bold"
LOGO = 12, 3                                                # where its corner is


def clock(t, zone=None):
    return f"{dt.datetime.fromtimestamp(t, zone).astimezone(zone):%-I:%M %p}"


class Weather(Slides):
    name, fps = "weather", FPS
    uses, needs = ("weather", "weather_alerts", "weather_map", "radar_newyork", "radar_us", "radar_japan", "air", "tides", "sun", "tokyo", "south_pole"), ("weather",)
    box, enter, title, splash, splash_for = None, "wipe", "Local 8s", staticmethod(logos.weather), 2.4
    short_for = 32                                          # now, the next day and night, and the days after

    def __init__(self, sample=False, when=None):
        self.sample = sample
        w, self.time, _ = feeds.facts("weather", sample)
        get = lambda n: feeds.maybe(n, sample)
        self.sun, self.air, self.tide = get("sun"), get("air"), get("tides")
        self.now, self.periods, self.recent = w["now"], w["forecast"], w.get("recent") or []
        self.day = not self.sun or self.sun["rises"] < self.time < self.sun["sets"]
        self.kind = wx.kind(self.now["sky"] or "")
        pages = self._pages(get)
        if not pages:
            raise feeds.Nothing
        self.pages, self.about = [p for p, _, _ in pages], [a for _, a, _ in pages]
        self.from_top = np.cumsum([0] + [long for _, _, long in pages]).tolist()                       # when each comes on, for the crawl to go on through
        self.lay_out([(lambda t, n=n: self._show(n, t), long) for n, (_, _, long) in enumerate(pages)])
        alerts = sorted((get("weather_alerts") or dict(alerts=[]))["alerts"], key=lambda a: not serious(a))
        text = "     \u2022     ".join(a["headline"] for a in alerts) or \
            f"{w['place']} at {clock(self.time)}     \u2022     " + "     \u2022     ".join(f"{p['name']}: {p['sky']}, {p['temperature_f']}\u00b0" for p in w["forecast"][:6])
        self.crawl = font(24).picture(plain(text))

    def _pages(self, get):
        """Everything it goes through, each (how it looks after so many seconds, what a click shows, how long it's up)."""
        still = lambda page, about=None: [(self._still(*page), about, EACH)] if page else []
        pages = still(self._now()) + self._comfort() + self._radar()
        for p in self.periods[:2]:
            pages += still(self._period(p), p)
        pages += self._maps(get("weather_map"))
        days = still(self._days())
        self.ahead = [len(pages)] if days else []           # where those days are
        pages += days
        for page in (self._rain(), self._sun(), self._daylight(), self._tides(), self._travel(get("tokyo"), get("south_pole"))):
            pages += still(page)
        return pages

    @property
    def short(self):
        """What matters most: now, the next day and night, and the days after."""
        return [0, *(k for k, a in enumerate(self.about) if isinstance(a, dict)), *self.ahead]

    @property
    def extras(self):
        """The instruments once, the whole forecast, and the signs on the maps once."""
        first = next((k for k, a in enumerate(self.about) if a == "map"), None)
        return [0, *(k for k, a in enumerate(self.about) if isinstance(a, dict)), *([] if first is None else [first])]

    @staticmethod
    def _page(title):
        """What every page has: a box for the channel's logo (_logo), and a title over the evening sky."""
        f = black()
        gy = np.mgrid[0:H, 0:W][0]
        f[:58] = bayer(np.clip(.3 - gy / 190, 0, 1))[:58]
        with pen(f) as d:
            d.rectangle((LOGO[0] - 1, LOGO[1] - 1, LOGO[0] + logos.BADGE[1], LOGO[1] + logos.BADGE[0]), 0, 1)
            big = font(36, "New York", BOLD)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (3, 3)):       # a black shadow, off the dots
                words(d, 104 + dx, 6 + dy, title, big, 0)
            words(d, 104, 6, title, big)
            d.line((0, 60, W, 60), 1, 2)
        return f

    # -- its pages: each a picture as a function of seconds, and whether that's the whole screen ---------------

    def _still(self, f, moving):
        """A page whose only moving parts are weather pictures."""
        def look(t):
            g = f.copy()
            for x, y, what, size, day in moving:
                wx.draw(g, x, y, what, t, size, day)
            return g
        return look, False

    def _comfort(self):
        """Is it nice out?"""
        if self.now.get("dew_point_f") is None:
            return []
        times = [self.now, *[r for r in self.recent if self.time - r["time"] > 1800][::-1]]             # the latest first
        still = comfort.page(self._page("Comfort"), self.now)
        return [((lambda t: comfort.look(still, times, t), False), None, 10)]

    def _radar(self):
        """The maps from Radar, as they are there: each twice through."""
        try:
            radar = Radar(self.sample)
        except feeds.Nothing:
            return []
        look = lambda n: lambda t: radar.pick(n, False, t, t)
        once = lambda r: (len(r.shots) * radar.REPEAT + radar.HOLD) / radar.fps
        return [((look(n), True), "nothing", min(max(2 * once(r), 6), 12)) for n, r in enumerate(radar.regions)]

    def _maps(self, found):
        fronts = Fronts((found or {}).get("days", ()))

        def look(n):
            page = self._page(fronts.title(n))
            return lambda t: fronts.look(page.copy(), n, t)
        return [((look(n), False), "map", 10) for n in range(len(fronts.days))]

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

    def _rain(self):
        """How likely it is to rain, or snow, for the next three days and nights: the first time it's likely, and a rain gauge for each."""
        some = [p for p in self.periods if p.get("rain_pct") is not None][:6]
        if len(some) < 4:
            return None
        snow = lambda p: wx.kind(p["sky"]) in ("snow", "ice")
        wet = next((p for p in some if p["rain_pct"] >= 50), None) or max(some, key=lambda p: p["rain_pct"])
        dry = wet["rain_pct"] < 20
        wet_parts = []
        f = self._page("Will It Snow?" if snow(wet) and not dry else "Will It Rain?")
        with pen(f) as d:
            if dry:
                words(d, 14, 72, "No.", font(72, "New York", BOLD))
                last = dt.datetime.fromtimestamp(some[-1]["starts"])
                large(d, W - 14, 92, f"Dry through {last:%A}", 330, (36, 24), align=1)
            else:
                words(d, 14, 64, f"{wet['rain_pct']}%", font(84, "New York"))
                large(d, W - 14, 92, wet["name"], 290, (48, 36, 24), align=1)
            wide = (W - 28) // len(some)
            for k, p in enumerate(some):
                x0, x1, top, low = 14 + k * wide + 10, 14 + (k + 1) * wide - 10, 168, 262
                y = low - (low - top) * p["rain_pct"] / 100
                if low - y >= 2:
                    if int(y) + 2 <= low - 2:               # at 3% there's only the line, and no room for water under it
                        wet_parts.append(shape((x0 + 2, int(y) + 2, x1 - 2, low - 2), "rectangle"))
                    d.line((x0, y, x1, y), 1, 4)
                d.line((x0, top, x0, low, x1, low, x1, top), 1, 3)
                at = dt.datetime.fromtimestamp(p["starts"])
                words(d, (x0 + x1) / 2, 268, f"{at:%a}" if p["day"] else "night", font(24, "New York"), 1, .5)
        for part in wet_parts:
            f[part] = ~pattern("waves")[part]
        return f, []

    def _daylight(self):
        """A whole day as a strip, the light part white, with a line for now."""
        if not self.sun or not self.sun.get("daylight_s"):
            return None
        s = self.sun
        f = self._page("Daylight")
        hours, minutes = divmod(round(s["daylight_s"] / 60), 60)
        noon = dt.datetime.fromtimestamp((s["rises"] + s["sets"]) / 2)
        first = noon.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        there = lambda t: int(np.clip((t - first) / 86400, 0, 1) * W)
        up, down, now = there(s["rises"]), there(s["sets"]), there(self.time)
        rng = np.random.default_rng(7)
        with pen(f) as d:
            large(d, W // 2, 70, f"{hours} hours {minutes} min", W - 24, (72, 60, 48), align=.5)
            for x, y in zip(rng.integers(0, W, 60), rng.integers(164, 252, 60)):
                d.rectangle((int(x), int(y), int(x) + 1, int(y) + 1), 1)
            d.rectangle((up, 158, down, 256), 1)
            d.line((0, 158, W, 158), 1, 2); d.line((0, 256, W, 256), 1, 2)
            light = up <= now <= down
            d.line((now, 150, now, 264), 1, 7); d.line((now, 150, now, 264), 0, 3) if light else None
            change = s["change_s"]
            more = f"{round(abs(change) / 60)} minutes" if abs(change) >= 90 else f"{abs(change)} second{'s' * (abs(change) != 1)}"
            words(d, W // 2, 268, f"{more} {'longer' if change > 0 else 'shorter'} than yesterday" if change else "As long as yesterday", font(24, "New York"), 1, .5)
        return f, []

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
        look, whole = self.pages[n]
        f = look(t)
        if t < .4:                                          # each page wipes on from the left
            f = f.copy()
            f[0 if whole else 63:H if whole else CRAWL_Y, int(W * t / .4):] = False
        return f if whole else self._crawl(f, t + self.from_top[n])

    def _logo(self, f, t):
        """The channel's: a Mac, out in the weather that we're having."""
        (x, y), (h, w) = LOGO, logos.BADGE
        f[y:y + h, x:x + w] = logos.sky(self.kind, self.day, t)

    def _crawl(self, f, t):
        """What goes on through every page: the logo, and the words along the bottom."""
        self._logo(f, t)
        f[CRAWL_Y - 2:] = False
        f[CRAWL_Y - 2:CRAWL_Y] = True
        wide, tall = self.crawl.shape[1], min(self.crawl.shape[0], H - CRAWL_Y - 3)
        a = W - int(t * FPS) * 7 % (wide + W)
        x0, x1 = max(a, 0), min(a + wide, W)
        if x1 > x0:
            f[CRAWL_Y + 3:CRAWL_Y + 3 + tall, x0:x1] = self.crawl[:tall, x0 - a:x1 - a]
        return f

    def more(self, n, age):
        """The rest of the forecast for a page with one, and the signs on the map. For the others, the instruments in Central Park."""
        p, w = self.about[n], self.now
        if p == "nothing":
            return None
        if p == "map":
            return self._crawl(key(self._page("The Signs"), age), self.from_top[n] + age)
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
        return self._crawl(f, self.from_top[n] + age)


class Comfort(Weather):
    """That one page, as an app of its own."""
    name, title = "comfort", "Comfort"
    uses = needs = "weather",
    nothing = "the thermometer has nothing to say."
    short, short_for, extras = (0,), 8, None
    splash = staticmethod(lambda t: logos.weather(t, "Comfort"))

    def _pages(self, get):
        return self._comfort()
