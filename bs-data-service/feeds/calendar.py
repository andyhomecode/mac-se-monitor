"""Holidays here and in Japan, and countdowns to the big days."""
import datetime as dt
import time

import net
from feeds import Feed
from places import ZONE, today

URL = "https://date.nager.at/api/v3/NextPublicHolidays/"
STATE = "US-NY"
# name, month, day, from how long before, until how long after (days)
BIG_DAYS = [("Christmas", 12, 25, 24, 1), ("New Year", 1, 1, 6, 1)]


class Holidays(Feed):
    name, title, source = "holidays", "Holidays in New York and Japan", "Nager.Date"
    every, keep = 12 * 3600, 7 * 86400

    def fetch(self, store, when=None):
        out = []
        for country in ("US", "JP"):
            out += [dict(date=h["date"], name=h["name"], country=country) for h in net.get_json(URL + country)
                    if h["global"] or STATE in (h.get("counties") or [])]
        return dict(holidays=sorted(out, key=lambda h: h["date"]))


def countdowns(day):
    out = []
    for name, m, d, before, after in BIG_DAYS:
        for year in (day.year, day.year + 1):
            that = dt.date(year, m, d)
            if that - dt.timedelta(before) <= day < that + dt.timedelta(after):
                out.append(dict(name=name, year=year, time=round(dt.datetime.combine(that, dt.time(), ZONE).timestamp())))
    return out


class Countdowns(Feed):
    """Only when one's near. Computed, so it needs no network."""
    name, title, source = "countdowns", "Countdowns", "computed here"
    every, keep, gap, replay = 600, 6 * 3600, 0, True

    def fetch(self, store, when=None):
        return dict(countdowns=countdowns(today(when or time.time())))

    def empty(self, data):
        return not data["countdowns"]


FEEDS = [Holidays(), Countdowns()]
