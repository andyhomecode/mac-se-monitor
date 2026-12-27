"""Holidays here and in Japan, and countdowns to them all."""
import datetime as dt
import time
from zoneinfo import ZoneInfo

import net
from feeds import Feed
from places import ZONE

URL = "https://date.nager.at/api/v3/NextPublicHolidays/"
STATE = "US-NY"
TOKYO = ZoneInfo("Asia/Tokyo")
MON, THU, SUN = 0, 3, 6


def nth(n, weekday):
    """The nth of some weekday in a month, or the last one if n is -1: a function of (year, month)."""
    def day(year, month):
        if n < 0:
            last = dt.date(year + month // 12, month % 12 + 1, 1) - dt.timedelta(1)
            return last - dt.timedelta((last.weekday() - weekday) % 7)
        first = dt.date(year, month, 1)
        return first + dt.timedelta((weekday - first.weekday()) % 7 + 7 * (n - 1))
    return day


def easter(year, _):
    """The Sunday after the full moon after the equinox, by the usual sums."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * n) // 451
    return dt.date(year, (h + n - 7 * m + 114) // 31, (h + n - 7 * m + 114) % 31 + 1)


# Japan's go by the sun. These sums are good from 1980 to 2099
def equinox(first):
    return lambda year, month: dt.date(year, month, int(first + .242194 * (year - 1980)) - (year - 1980) // 4)


def bean_day(year, month):
    """The day before spring begins, by the old calendar."""
    return dt.date(year, month, int(4.8693 + .242713 * (year - 1901)) - (year - 1901) // 4 - 1)


# country, name, month, and a day or how to work it out
BIG_DAYS = [
    ("US", "New Year", 1, 1), ("US", "Martin Luther King Day", 1, nth(3, MON)), ("US", "Groundhog Day", 2, 2), ("US", "Valentine\u2019s Day", 2, 14), ("US", "Presidents\u2019 Day", 2, nth(3, MON)),
    ("US", "St. Patrick\u2019s Day", 3, 17), ("US", "Easter", 4, easter), ("US", "Mother\u2019s Day", 5, nth(2, SUN)), ("US", "Memorial Day", 5, nth(-1, MON)), ("US", "Juneteenth", 6, 19),
    ("US", "Father\u2019s Day", 6, nth(3, SUN)), ("US", "Fourth of July", 7, 4), ("US", "Labor Day", 9, nth(1, MON)), ("US", "Columbus Day", 10, nth(2, MON)), ("US", "Halloween", 10, 31),
    ("US", "Veterans Day", 11, 11), ("US", "Thanksgiving", 11, nth(4, THU)), ("US", "Christmas", 12, 25),
    ("JP", "Oshogatsu", 1, 1), ("JP", "Coming of Age Day", 1, nth(2, MON)), ("JP", "Setsubun", 2, bean_day), ("JP", "Foundation Day", 2, 11), ("JP", "Emperor\u2019s Birthday", 2, 23),
    ("JP", "Hinamatsuri", 3, 3), ("JP", "Spring Equinox", 3, equinox(20.8431)), ("JP", "Showa Day", 4, 29), ("JP", "Constitution Day", 5, 3), ("JP", "Greenery Day", 5, 4),
    ("JP", "Children\u2019s Day", 5, 5), ("JP", "Tanabata", 7, 7), ("JP", "Marine Day", 7, nth(3, MON)), ("JP", "Mountain Day", 8, 11), ("JP", "Obon", 8, 13),
    ("JP", "Respect for the Aged", 9, nth(3, MON)), ("JP", "Autumn Equinox", 9, equinox(23.2488)), ("JP", "Sports Day", 10, nth(2, MON)), ("JP", "Culture Day", 11, 3),
    ("JP", "Shichi-Go-San", 11, 15), ("JP", "Labor Thanksgiving", 11, 23)]


class Holidays(Feed):
    name, title, source = "holidays", "Holidays in New York and Japan", "Nager.Date"
    every, keep = 12 * 3600, 7 * 86400

    def fetch(self, store, when=None):
        out = []
        for country in ("US", "JP"):
            out += [dict(date=h["date"], name=h["name"], country=country) for h in net.get_json(URL + country)
                    if h["global"] or STATE in (h.get("counties") or [])]
        return dict(holidays=sorted(out, key=lambda h: h["date"]))


def countdowns(now):
    """The next one of each, soonest first. A holiday begins at midnight in its own country, and it's the next one until it's over."""
    out = []
    for country, name, month, how in BIG_DAYS:
        zone = TOKYO if country == "JP" else ZONE
        day = dt.datetime.fromtimestamp(now, zone).date()
        for year in (day.year, day.year + 1):
            that = how(year, month) if callable(how) else dt.date(year, month, how)
            if that >= day:
                out.append(dict(name=name, country=country, year=year, date=that.isoformat(), time=round(dt.datetime.combine(that, dt.time(), zone).timestamp())))
                break
    return sorted(out, key=lambda c: c["time"])


class Countdowns(Feed):
    """Computed, so it needs no network."""
    name, title, source = "countdowns", "Countdowns", "computed here"
    every, keep, gap, replay = 600, 6 * 3600, 0, True

    def fetch(self, store, when=None):
        return dict(countdowns=countdowns(when or time.time()))


FEEDS = [Holidays(), Countdowns()]
