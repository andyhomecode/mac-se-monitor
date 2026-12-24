"""A wall calendar: this month and next, with American and Japanese holidays, and how long until the season changes.

Later it will show our own events too, from Google Calendar: S5 in PLAN.md."""
import calendar as months
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, fill, lines, pen, words
from screen import H, W, font
from world import sun_overhead

FPS, EACH, TURN = 12, 13, 12
X, Y, CW, CH = 14, 78, 44, 40
# A little picture for each holiday, by a word in its name
PICTURES = (("Christmas", "L"), ("New Year", "\\"), ("Coming of Age", ">"), ("King", "{"), ("Foundation", "g"), ("Presidents", "$"), ("Emperor", "("), ("Vernal", "X"),
            ("Greenery", "#"), ("Children", '"'), ("Memorial", ")"), ("Juneteenth", "8"), ("Independence", "u"), ("Marine", "t"), ("Mountain", "^"), ("Labor", "l"),
            ("Aged", "b"), ("Autumnal", "#"), ("Health", "x"), ("Sports", "x"), ("Columbus", "g"), ("Indigenous", "g"), ("Culture", "i"), ("Veterans", "h"), ("Thanksgiving", "U"),
            ("Thanks", "U"), ("Constitution", "a"), ("Sh\u014dwa", "@"), ("Showa", "@"))
SEASON = {12: "L", 1: "v", 2: ">", 3: "U", 4: "~", 5: "(", 6: "B", 7: "!", 8: "1", 9: "$", 10: "^", 11: "U"}


def next_season(day):
    """(name, date): when the sun next crosses the equator or turns around."""
    t = dt.datetime.combine(day, dt.time()).timestamp()
    high = [sun_overhead(t + k * 86400)[1] for k in range(-1, 200)]
    for k in range(1, 199):
        a, b, c = high[k - 1:k + 2]
        name = ("Spring" if c > a else "Fall") if b * c <= 0 and b != 0 and k > 0 else "Summer" if b > a and b >= c else "Winter" if b < a and b <= c else None
        if name:
            return name, day + dt.timedelta(k - 1)
    return None, None


class Calendar:
    name, fps, seconds, frames = "calendar", FPS, EACH * 2, FPS * EACH * 2
    uses = needs = "holidays",
    box, enter, title = None, "wipe", "Calendar"

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("holidays", sample)
        self.today = (when or dt.datetime.now()).date()
        self.days = {}
        for h in d["holidays"]:
            self.days.setdefault(dt.date.fromisoformat(h["date"]), []).append((h["name"], h["country"]))
        y, m = self.today.year, self.today.month
        self.pages = [self._page(y, m), self._page(y + m // 12, m % 12 + 1)]

    def _flag(self, d, x, y, country):
        d.rectangle((x, y, x + 17, y + 11), 1, 0)
        if country == "JP":
            d.ellipse((x + 6, y + 3, x + 11, y + 8), 0)
        else:
            for k in range(2, 12, 2):
                d.line((x, y + k, x + 17, y + k), 0)
            d.rectangle((x, y, x + 7, y + 6), 0); d.point([(x + a, y + b) for a in (2, 4, 6) for b in (2, 4)], 1)

    def _picture(self, day):
        for name, _ in self.days.get(day, ()):
            return next((c for part, c in PICTURES if part in name), ">")

    def _page(self, y, m):
        f = black()
        fill(f, np.ones((H, W), bool), .5)
        with pen(f) as d:
            d.rectangle((9, 25, 509, 339), 0); d.rectangle((6, 14, 504, 336), 1, 0)
            for x in range(20, 500, 14):                     # the spiral
                d.ellipse((x - 2, 20, x + 4, 26), 0); d.arc((x - 3, 5, x + 5, 25), 90, 340, 0, 2)
            words(d, X, 30, months.month_name[m], font(24, "New York", "bold"), 0); words(d, X + 7 * CW, 30, str(y), font(24, "New York"), 0, 1)
            for k, name in enumerate(("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")):
                words(d, X + k * CW + CW // 2, 63, name, font(9, "Geneva"), 0, .5)
        weeks = months.Calendar(6).monthdatescalendar(y, m)
        ch = min(CH, 252 // len(weeks))
        self_at = {}
        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                x, yy = X + c * CW, 76 + r * ch
                with pen(f) as d:
                    d.rectangle((x, yy, x + CW, yy + ch), None, 0)
                if day.month != m:
                    f[yy + 1:yy + ch, x + 1:x + CW] = (np.add.outer(np.arange(ch - 1), np.arange(CW - 1)) % 4 != 0)
                    continue
                self_at[day] = x, yy
                pic = self._picture(day)
                if pic:
                    art.stamp(f, art.cairo(pic), x + CW - 22, yy + ch - 21)
                with pen(f) as d:
                    words(d, x + 4, yy + 3, day.day, font(12), 0)
                    if day < self.today:
                        d.line((x + 6, yy + ch - 6, x + CW - 6, yy + 5), 0, 2)
        left = X + 7 * CW + 14
        art.stamp(f, art.cairo(SEASON[m], 4), left + 42, 30)
        with pen(f) as d:
            y0 = 122
            words(d, left, y0, "Coming Up", font(12), 0); d.line((left, y0 + 15, 496, y0 + 15), 0)
            y0 += 20
            start = max(self.today, dt.date(y, m, 1))
            for day in sorted(k for k in self.days if k >= start)[:12]:
                names = {}
                for name, country in self.days[day]:
                    names.setdefault(name, []).append(country)
                for name, countries in names.items():
                    if y0 > 262:
                        break
                    for k, country in enumerate(countries):
                        self._flag(d, left, y0 + 2 + k * 14, country)
                    end = lines(d, left + 24, y0, 136, name, font(12, "Geneva"), 0, 2, 14)
                    away = (day - self.today).days
                    words(d, left + 24, end, f"{day:%b %-d}, " + ("today!" if not away else "tomorrow" if away == 1 else f"in {away} days"), font(9, "Geneva"), 0)
                    y0 = end + 18
            name, day = next_season(self.today)
            if name:
                d.line((left, 306, 496, 306), 0)
                words(d, left, 311, f"{name} in {(day - self.today).days} days", font(12), 0)
        return f, self_at.get(self.today)

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        page, today = self.pages[k % 2]
        if k and into < TURN:                                # the old page lifts off the spiral
            f, old = page.copy(), self.pages[0][0]
            up = round(310 * (1 - np.cos(into / TURN * np.pi)) / 2)
            f[26:336 - up, 6:505] = old[26 + up:336, 6:505] if up < 310 else f[26:26, 6:505]
            f[min(336 - up, 335), 6:505] = False
            return f
        f = page.copy()
        if today and into > 6:                               # today gets a circle, by hand
            x, y = today
            a = np.linspace(-2.2, -2.2 + 6.9 * min((into - 6) / 9, 1), 60)
            pts = [(x + 12 + (17 + q) * np.cos(q_), y + 10 + (13 + q) * np.sin(q_)) for q_, q in zip(a, np.linspace(0, 3, 60))]
            with pen(f) as d:
                d.line(pts, 0, 2)
        return f
