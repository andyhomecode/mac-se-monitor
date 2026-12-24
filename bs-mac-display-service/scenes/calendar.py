"""A calendar program for System 7: this month and next, with American and Japanese holidays. A reminder comes up for
what's near, and the arrow opens each holiday in a window of its own.

Later it will show our own events too, from Google Calendar: S5 in PLAN.md."""
import calendar as months
import datetime as dt

import numpy as np

import art
import feeds
import macui
import transitions
from paint import black, lines, pen, words
from screen import H, W, font
from world import sun_overhead

FPS = 15
BOX = 4, 24, 359, 313                                       # the month
CW, HEAD = 51, 15                                           # a day's width, and the names of the days
SOON = 368, 24, 139, 194                                    # the window of what's coming up
SEASONS = 368, 224, 139, 113
# A little picture for each holiday, by a word in its name
PICTURES = (("Christmas", "L"), ("New Year", "\\"), ("Coming of Age", ">"), ("King", "{"), ("Foundation", "g"), ("Presidents", "$"), ("Emperor", "("), ("Vernal", "X"),
            ("Greenery", "#"), ("Children", '"'), ("Memorial", ")"), ("Juneteenth", "8"), ("Independence", "u"), ("Marine", "t"), ("Mountain", "^"), ("Labor", "l"),
            ("Aged", "b"), ("Autumnal", "#"), ("Health", "x"), ("Sports", "x"), ("Columbus", "g"), ("Indigenous", "g"), ("Culture", "i"), ("Veterans", "h"), ("Thanksgiving", "U"),
            ("Thanks", "U"), ("Constitution", "a"), ("Sh\u014dwa", "@"), ("Showa", "@"))
# A line about each, by a word in its name
ABOUT = (("Christmas", "Cookies for Santa, carrots for the reindeer, and a train going round the tree."), ("New Year\u2019s", "Start again. In Times Square a ball drops; in Tokyo the temple bells ring 108 times."),
         ("Coming of Age", "Everyone who has just grown up puts on a kimono and goes to city hall."), ("King", "He had a dream. A day of service, in his memory."),
         ("Foundation", "Japan began on this day in 660 B.C., or so they say."), ("Presidents", "Washington, Lincoln, and a very good price on a mattress."),
         ("Emperor", "The Emperor waves from the balcony, and everyone waves back."), ("Vernal", "Day and night are the same length. Visit your ancestors, and bring them something sweet."),
         ("Greenery", "Go outside and look at a tree."), ("Children", "Fly a paper carp for every child in the house."), ("Memorial", "Remember them. Then the pools open."),
         ("Juneteenth", "In 1865 the news of freedom finally got to Galveston, Texas."), ("Independence", "Hot dogs, and explosions over the East River."),
         ("Marine", "Thank you, ocean."), ("Mountain", "There are a lot of them. Pick one."), ("Labor", "The last hot dog of summer. Nobody labors."),
         ("Aged", "Call your grandparents. They\u2019re up."), ("Autumnal", "Day and night are even again. Red spider lilies come out right on time."), ("Health", "Everyone goes running, once."),
         ("Sports", "Everyone goes running, once."), ("Columbus", "The mail doesn\u2019t come. Parades up Fifth Avenue."), ("Indigenous", "For the people who were already here."),
         ("Culture", "Museums, mostly, and nice weather for them."), ("Veterans", "At the eleventh hour of the eleventh day of the eleventh month. Say thank you."),
         ("Thanksgiving Day", "Turkey, balloons as big as buildings, and a nap."), ("Thanks", "A holiday for hard work, on which nobody does any."),
         ("Constitution", "The rules, since 1947."), ("Sh\u014dwa", "Golden Week begins. Everyone in Japan is on the same train."))
COUNTRY = {"US": "United States", "JP": "Japan"}


def about(name):
    return next((c for part, c in ABOUT if part in name.replace("'", "\u2019")), "Take the day off. You\u2019ve earned it.")


def soon(days):
    return "today!" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"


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
    name, fps, box = "calendar", FPS, BOX
    uses = needs = "holidays",

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("holidays", sample)
        self.today = (when or dt.datetime.now()).date()
        self.days = {}                                      # {day: [(name, [countries])]}
        for h in d["holidays"]:
            names = dict(self.days.setdefault(dt.date.fromisoformat(h["date"]), []))
            names.setdefault(h["name"].strip(), []).append(h["country"])
            self.days[dt.date.fromisoformat(h["date"])] = list(names.items())
        y, m = self.today.year, self.today.month
        self.cells = {}                                     # {(page, day): its box}
        self.pages = [self._page(0, y, m), self._page(1, y + m // 12, m % 12 + 1)]
        self.steps, self.windows = [], {}
        self._plan()
        self.frames = sum(n for n, _ in self.steps)
        self.seconds = self.frames / FPS

    def _plan(self):
        """What happens, as (frames, what draws it)."""
        here = lambda page, most: [(page, day, name, who) for (p, day) in sorted(self.cells) if p == page and day >= self.today
                                   for name, who in self.days.get(day, ())][:most]
        self.steps.append((FPS, lambda i: self.pages[0].copy()))
        near = [(day, name) for day in sorted(self.days) if 0 <= (day - self.today).days <= 7 for name, _ in self.days[day]]
        if near:
            self.near = near[0]
            self.steps.append((FPS * 6, self._reminder))
        self.steps.append((FPS * 6, self._today))
        for event in here(0, 2):
            self.steps.append((FPS * 6, lambda i, e=event: self._event(i, *e)))
        self.steps.append((FPS + 5, self._next))
        self.steps.append((FPS, lambda i: self.pages[1].copy()))
        for event in here(1, 3):
            self.steps.append((FPS * 6, lambda i, e=event: self._event(i, *e)))
        self.steps.append((FPS, lambda i: self.pages[1].copy()))

    # -- the still parts --------------------------------------------------------

    def _flag(self, d, x, y, country):
        d.rectangle((x, y, x + 17, y + 11), 1, 0)
        if country == "JP":
            d.ellipse((x + 6, y + 3, x + 11, y + 8), 0)
        else:
            for k in range(2, 12, 2):
                d.line((x, y + k, x + 17, y + k), 0)
            d.rectangle((x, y, x + 7, y + 6), 0); d.point([(x + a, y + b) for a in (2, 4, 6) for b in (2, 4)], 1)

    @staticmethod
    def _picture(name):
        return next((c for part, c in PICTURES if part in name), ">")

    def _page(self, page, y, m):
        f = macui.desktop(("File", "Edit", "View", "Event", "Window"), open="calendar")
        self._coming(f, max(self.today, dt.date(y, m, 1)))
        self._season(f)
        inside = macui.window(f, *BOX, f"{months.month_name[m]} {y}")
        top, bottom, left = inside[0].start, inside[0].stop, inside[1].start
        weeks = months.Calendar(6).monthdatescalendar(y, m)
        ch = (bottom - top - HEAD) // len(weeks)
        with pen(f) as d:
            d.rectangle((left, top, left + BOX[2] - 3, top + HEAD - 1), 0)
            for k, name in enumerate(("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")):
                words(d, left + k * CW + CW // 2, top + 2, name, font(9, "Geneva", "bold"), 1, .5)
        small = font(9, "Geneva")
        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                x, yy = left + c * CW, top + HEAD + r * ch
                x1, y1 = (inside[1].stop - 1 if c == 6 else x + CW), (bottom - 1 if r == len(weeks) - 1 else yy + ch)
                if day.month != m:
                    gy, gx = np.mgrid[yy:y1, x:x1]
                    f[yy:y1, x:x1] = (gx + 2 * gy) % 4 != 0
                with pen(f) as d:
                    if c:
                        d.line((x, yy, x, y1), 0)
                    if r:
                        d.line((x, yy, x1, yy), 0)
                    if day.month != m:
                        continue
                    self.cells[page, day] = x, yy, x1 - x + 1, y1 - yy + 1
                    if day == self.today:
                        d.rounded_rectangle((x + 2, yy + 2, x + 21, yy + 17), 5, 0)
                    words(d, x + 12, yy + 4, day.day, font(12), int(day == self.today), .5)
                    events = self.days.get(day, ())
                    if events:
                        lines(d, x + 4, yy + 21, CW - 6, events[0][0].replace(" Day", "").replace(", Jr.", "").replace("Martin Luther", "M. L."), small, 0, (ch - 22) // 10, 10)
                    elif day < self.today:                   # done
                        d.line((x + 27, yy + 10, x + 31, yy + 14, x + 40, yy + 4), 0, 1)
                if events:
                    art.stamp(f, art.cairo(self._picture(events[0][0])), x + CW - 21, yy + 2)
        return macui.round_corners(f)

    def _coming(self, f, start):
        x, y, w, h = SOON
        macui.window(f, *SOON, "Coming Up")
        yy = y + 24
        with pen(f) as d:
            for day in sorted(k for k in self.days if k >= start):
                for name, countries in self.days[day]:
                    if yy > y + h - 32:
                        return
                    for k, country in enumerate(countries):
                        self._flag(d, x + 6, yy + 1 + k * 13, country)
                    end = lines(d, x + 30, yy - 1, w - 36, name, font(9, "Geneva", "bold"), 0, 2, 11)
                    words(d, x + 30, end, f"{day:%b %-d}, {soon((day - self.today).days)}", font(9, "Geneva"), 0)
                    yy = end + 17
                    d.line((x + 6, yy - 4, x + w - 8, yy - 4), 0)

    def _season(self, f):
        x, y, w, _ = SEASONS
        macui.window(f, *SEASONS, "Seasons")
        name, day = next_season(self.today)
        if not name:
            return
        art.stamp(f, art.cairo({"Spring": "X", "Summer": "@", "Fall": "#", "Winter": "L"}[name], 2), x + 10, y + 34)
        with pen(f) as d:
            words(d, x + 54, y + 30, name, font(12), 0); words(d, x + 54, y + 46, f"{day:%B %-d}", font(9, "Geneva"), 0)
            words(d, x + 54, y + 60, f"{(day - self.today).days}", font(24), 0); words(d, x + 54, y + 92, "days to go", font(9, "Geneva"), 0)

    def _window(self, day, name, countries):
        """A holiday's own window: (its box, a frame with it on)."""
        x, y, w, h = box = 84, 78, 300, 206
        f = black()
        macui.window(f, *box, name if font(12).getlength(name) < w - 90 else "Event")
        art.stamp(f, art.cairo(self._picture(name), 4), x + 16, y + 34)
        with pen(f) as d:
            left = x + 106
            big = font(18, "New York", "bold")
            yy = lines(d, left, y + 28, w - 116, name, big, 0, 2, 20)
            words(d, left, yy + 2, f"{day:%A, %B %-d}", font(12), 0)
            words(d, left, yy + 18, soon((day - self.today).days).capitalize(), font(12), 0)
            for k, c in enumerate(countries):
                self._flag(d, left + k * 90, yy + 38, c); words(d, left + 22 + k * 90, yy + 38, COUNTRY.get(c, c), font(9, "Geneva"), 0)
            d.line((x + 12, y + 126, x + w - 13, y + 126), 0)
            lines(d, x + 14, y + 132, w - 28, about(name), font(12, "Geneva"), 0, 3, 15)
            macui.check_box(d, x + 14, y + h - 22, "Repeats every year", True)
        return box, f

    # -- the moving parts -------------------------------------------------------

    def _reminder(self, i):
        """An alarm: the menu bar blinks, a box comes up, and the arrow clicks OK."""
        f = self.pages[0].copy()
        n, last = FPS * 6, FPS * 6 - i
        day, name = self.near
        x, y, w, h = 76, 92, 360, 128
        ok = x + w - 92, y + h - 36, 72
        if i < 12:
            if i // 3 % 2:
                f[:macui.MENU_H] ^= True
            if i > 5:
                go = (i - 5) / 7
                transitions.outline(f, x + w * (1 - go) / 2, y + h * (1 - go) / 2, w * go, h * go, i % 2 == 0)
            return f
        if last <= 3:
            return f
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
            lines(d, x + 92, y + 18, w - 110, f"{name} is {'today' if day == self.today else soon((day - self.today).days)}.", font(18, "New York", "bold"), 0, 2, 22)
            words(d, x + 92, y + 66, f"{day:%A, %B %-d}", font(12), 0)
            macui.button(d, ok[0] - 100, ok[1], 80, "Snooze", False); macui.button(d, *ok, "OK", pressed=last < 9)
        shake = (i // 2 % 2) * 2 if i < 40 else 0
        art.stamp(f, art.cairo("{", 3), x + 22 + shake, y + 24)
        if last < 34:
            art.stamp(f, art.POINTER, *macui.glide((250, 320), (ok[0] + 40, ok[1] + 8), (34 - last) / 20))
        return f

    def _today(self, i):
        f = self.pages[0].copy()
        x, y, w, h = self.cells[0, self.today]
        year = dt.date(self.today.year, 12, 31)
        left = (year - self.today).days
        if i < FPS * 6 - 8:
            macui.explain(f, (x + 14, y + 12), "Today", f"{self.today:%A, %B %-d}. Day {self.today.timetuple().tm_yday} of the year, with "
                          + (f"{left} left to go." if left else "none left to go."), i, (400, 180), 150)
        return f

    def _event(self, i, page, day, name, countries):
        """The arrow double-clicks a day, and its window opens."""
        f = self.pages[page].copy()
        cell = x, y, w, h = self.cells[page, day]
        key = page, day, name
        if key not in self.windows:
            self.windows[key] = self._window(day, name, countries)
        box, look = self.windows[key]
        at, last = (x + w // 2, y + h - 12), FPS * 6 - i
        if i < 12:
            art.stamp(f, art.POINTER, *macui.glide((430, 300), at, i / 10))
        elif i < 18:                                        # click, click
            if i in (12, 13, 15, 16, 17):
                f[y + 1:y + h - 1, x + 1:x + w - 1] ^= True
            art.stamp(f, art.POINTER, *at)
        elif i < 25 or last <= 6:
            go = (i - 17) / 7 if i < 25 else last / 7
            a, b = np.array(cell, float), np.array(box, float)
            for q in (go, max(go - .14, 0)):
                transitions.outline(f, *(a + (b - a) * q), i % 2 == 0)
        else:
            bx, by, bw, bh = box
            f[by:by + bh, bx:bx + bw] = look[by:by + bh, bx:bx + bw]
            f[by + bh, bx + 2:bx + bw + 1] = f[by + 2:by + bh + 1, bx + bw] = False       # its shadow
            if last < 24:                                    # the close box
                art.stamp(f, art.POINTER, *macui.glide((bx + 160, by + bh + 20), (bx + 14, by + 9), (24 - last) / 14))
        return f

    def _next(self, i):
        """Next Month, from the View menu."""
        f = self.pages[0].copy()
        x, y, w = 116, macui.MENU_H - 1, 150
        art_at = macui.glide((300, 200), (x + 16, 8), i / 8) if i < 9 else macui.glide((x + 16, 8), (x + 40, y + 27), (i - 9) / 6)
        if i >= 8:
            with pen(f) as d:
                d.rectangle((x + 1, y + 1, x + w + 1, y + 59), 0); d.rectangle((x, y, x + w, y + 58), 1, 0)
                for k, name in enumerate(("Today", "Next Month", "Last Month")):
                    words(d, x + 14, y + 4 + k * 18, name, font(12), 0)
            if i >= 15 and (i < 17 or i % 2):
                f[y + 20:y + 38, x + 1:x + w] ^= True
        art.stamp(f, art.POINTER, *art_at)
        return f

    def frame(self, i):
        i %= self.frames
        for n, draw in self.steps:
            if i < n:
                return draw(i)
            i -= n

    # -- by hand ----------------------------------------------------------------

    def _events(self):
        return [(page, day, name, who) for page, day in sorted(self.cells) for name, who in self.days.get(day, ())]

    def stops(self):
        return len(self._events())

    def first_stop(self, i):
        return next((n for n, e in enumerate(self._events()) if e[1] >= self.today), 0)

    def pick(self, n, opened, t, age):
        """A month with one of its holidays picked, and the holiday's window if it's open."""
        page, day, name, countries = self._events()[n]
        f = self.pages[page].copy()
        x, y, w, h = cell = self.cells[page, day]
        if opened or age > .5 or int(age * 12) % 2 == 0:    # it blinks as you get there
            f[y + 1:y + h - 1, x + 1:x + w - 1] ^= True
        if not opened:
            return f
        key = page, day, name
        if key not in self.windows:
            self.windows[key] = self._window(day, name, countries)
        box, look = self.windows[key]
        if age < .3:
            macui.opening(f, cell, box, age / .3)
            return f
        bx, by, bw, bh = box
        f[by:by + bh, bx:bx + bw] = look[by:by + bh, bx:bx + bw]
        f[by + bh, bx + 2:bx + bw + 1] = f[by + 2:by + bh + 1, bx + bw] = False
        return f
