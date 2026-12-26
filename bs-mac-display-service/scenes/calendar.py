"""A calendar program for System 7: today, the month, the next few American and Japanese holidays, and the next season, one to a page.

A click opens what's behind each: how the year's going, next month, what a holiday's about, all the seasons.
Later it will show our own events too, from Google Calendar: S5 in PLAN.md."""
import calendar as months
import datetime as dt

import art
import feeds
import macui
from paint import fill, large, paragraph, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font
from world import sun_overhead

FPS, EACH, HOLIDAYS = 15, 7, 4                              # how many holidays to look ahead to
BOX = 4, 24, 502, 312
TOP, BOTTOM = 44, 334                                       # inside the window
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
SEASONS = {"Spring": "X", "Summer": "@", "Fall": "#", "Winter": "L"}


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


class Calendar(Slides):
    name, fps, box = "calendar", FPS, BOX
    short, extra_for = (0, 2), 7
    uses = needs = "holidays",

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("holidays", sample)
        self.today = (when or dt.datetime.now()).date()
        self.days = {}                                      # {day: [(name, [countries])]}
        for h in d["holidays"]:
            names = dict(self.days.setdefault(dt.date.fromisoformat(h["date"]), []))
            names.setdefault(h["name"].strip(), []).append(h["country"])
            self.days[dt.date.fromisoformat(h["date"])] = list(names.items())
        self.coming = [(day, name, who) for day in sorted(self.days) if day >= self.today for name, who in self.days[day]][:HOLIDAYS]
        first = self.today.replace(day=1)
        self.next = (first + dt.timedelta(32)).replace(day=1)
        self.look = {"today": self._today(), "month": self._month(first), "next": self._month(self.next)}
        self.lay_out([lambda t: self.look["today"], lambda t: self.look["month"]]
                     + [lambda t, e=e: self._holiday(t, *e) for e in self.coming] + [lambda t: self._season()], EACH)

    @staticmethod
    def _window(title):
        f = macui.desktop(("File", "Edit", "View", "Event", "Window"), open="calendar")
        macui.window(f, *BOX, title)
        return f

    @staticmethod
    def _flag(d, x, y, country):
        """Sixty dots wide."""
        d.rectangle((x, y, x + 60, y + 39), 1, 0, 2)
        if country == "JP":
            d.ellipse((x + 19, y + 8, x + 42, y + 31), 0)
        else:
            for k in range(3, 39, 6):
                d.rectangle((x, y + k, x + 60, y + k + 2), 0)
            d.rectangle((x, y, x + 27, y + 21), 0)
            for a in range(5, 26, 8):
                for b in range(5, 20, 6):
                    d.rectangle((x + a, y + b, x + a + 1, y + b + 1), 1)

    @staticmethod
    def _picture(name):
        return next((c for part, c in PICTURES if part in name), ">")

    # -- the pages --------------------------------------------------------------

    def _today(self):
        """Today, on a pad with the month across the top."""
        f = self._window("Today")
        x, y, w = 22, 58, 226
        for k in (10, 5, 0):                                # the days still to come, under it
            with pen(f) as d:
                d.rectangle((x + k, y + k, x + w + k, y + 254 + k), 1, 0, 2)
        with pen(f) as d:
            d.rectangle((x, y, x + w, y + 54), 0)
            large(d, x + w / 2, y + 6, f"{self.today:%B}", w - 12, (36,), 1, .5, style="bold")
            words(d, x + w / 2, y + 56, self.today.day, font(144, "New York", "bold"), 0, .5)
            large(d, x + w / 2, y + 204, f"{self.today:%A}", w - 12, (36,), 0, .5)
            left = (dt.date(self.today.year, 12, 31) - self.today).days
            words(d, 380, 84, f"{left}", font(108, "New York", "bold"), 0, .5)
            words(d, 380, 210, "day left" if left == 1 else "days left", font(36, "New York"), 0, .5)
            words(d, 380, 254, f"in {self.today.year}", font(36, "New York"), 0, .5)
        return f

    def _month(self, first):
        """A month. A holiday has its picture where its number would be."""
        f = self._window(f"{first:%B %Y}")
        weeks = months.Calendar(6).monthdatescalendar(first.year, first.month)
        left, cw, head = 6, 71, 32
        ch = (BOTTOM - TOP - head) // len(weeks)
        with pen(f) as d:
            d.rectangle((left, TOP, left + 7 * cw, TOP + head - 2), 0)
            for k, name in enumerate("SMTWTFS"):
                words(d, left + k * cw + cw // 2, TOP + 1, name, font(24, "New York", "bold"), 1, .5)
        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                x, y = left + c * cw, TOP + head + r * ch
                mid, now = x + cw // 2, day == self.today
                if day.month != first.month:
                    fill(f, shape((x, y, x + cw - 1, y + ch - 1), "rectangle"), .8)
                with pen(f) as d:
                    d.line((x, y + ch, x + cw, y + ch), 0); d.line((x + cw, y, x + cw, y + ch), 0)
                    if now:
                        d.rounded_rectangle((x + 4, y + 3, x + cw - 4, y + ch - 3), 8, 0)
                    if day.month == first.month and (now or day not in self.days):
                        words(d, mid, y + ch // 2 - 16, day.day, font(24, "New York", "bold" if now else ""), int(now), .5)
                if day.month == first.month and not now and day in self.days:
                    pic = art.cairo(self._picture(self.days[day][0][0]), 2)
                    art.stamp(f, pic, mid - pic[0].shape[1] // 2, y + (ch - pic[0].shape[0]) // 2 + 1)
        return macui.round_corners(f)

    def _holiday(self, t, day, name, countries):
        f, left = self._window("Coming Up"), (day - self.today).days
        shake = (int(t * 12) % 2) * 5 if left <= 7 and t < 2 else 0         # nearly here!
        pic = art.fitted(self._picture(name), 152, 150)
        art.stamp(f, pic, 98 - pic[0].shape[1] // 2 + shake, 56)
        with pen(f) as d:
            paragraph(d, 192, 56, name, 308, 160, (48, 36, 24), 0)
            for k, c in enumerate(countries):
                self._flag(d, 34 + k * 72, 218, c)
            words(d, 192, 218, f"{day:%A, %b %-d}", font(24, "New York"), 0)
            large(d, W / 2, 262, soon(left).capitalize(), 490, (60, 48), 0, .5, style="bold")
        return f

    def _season(self):
        f, (name, day) = self._window("Seasons"), next_season(self.today)
        if name:
            pic = art.fitted(SEASONS[name], 190, 190)
            art.stamp(f, pic, 118 - pic[0].shape[1] // 2, 54)
            with pen(f) as d:
                words(d, 230, 66, name, font(72, "New York", "bold"), 0)
                words(d, 232, 160, f"{day:%A, %b %-d}", font(24, "New York"), 0)
                large(d, W / 2, 246, soon((day - self.today).days).capitalize(), 490, (72, 60), 0, .5, style="bold")
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        if n == 0:
            return self._year()
        if n == 1:
            return self.look["next"]
        return self._about(self.coming[n - 2][1]) if n - 2 < len(self.coming) else self._seasons()

    def _year(self):
        """How much of the year is gone."""
        f, day = self._window("Today"), self.today.timetuple().tm_yday
        gone = day / dt.date(self.today.year, 12, 31).timetuple().tm_yday
        with pen(f) as d:
            words(d, W / 2, 56, f"Day {day}", font(72, "New York", "bold"), 0, .5)
            d.rectangle((26, 170, W - 28, 222), 1, 0, 3)
        fill(f, shape((32, 176, 32 + (W - 66) * gone, 216), "rectangle"), .3)
        with pen(f) as d:
            words(d, W / 2, 244, f"{self.today.year} is {gone * 100:.0f}% gone", font(36, "New York"), 0, .5)
        return f

    def _about(self, name):
        f = self._window(name if font(12).getlength(name) < 380 else "Event")
        with pen(f) as d:
            paragraph(d, 20, 60, about(name), 474, 200, (48, 36, 24), 0)
        pic = art.cairo(self._picture(name), 4)
        art.stamp(f, pic, W - 28 - pic[0].shape[1], BOTTOM - 10 - pic[0].shape[0])
        return f

    def _seasons(self):
        f, day = self._window("Seasons"), self.today
        for k in range(4):
            name, at = next_season(day)
            if not name:
                break
            y = 52 + k * 70
            pic = art.fitted(SEASONS[name], 70, 64)
            art.stamp(f, pic, 60 - pic[0].shape[1] // 2, y)
            with pen(f) as d:
                words(d, 110, y + 6, name, font(36, "New York", "bold"), 0); words(d, W - 28, y + 6, f"{at:%b %-d}", font(36, "New York"), 0, 1)
            day = at + dt.timedelta(5)
        return f
