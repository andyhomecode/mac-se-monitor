"""What the government says about work and prices: the latest numbers, how they've gone for two years, and when the next ones come out.

The numbers are the Bureau of Labor Statistics', and two are from the St. Louis Fed's copy, which needs no key. The Bureau's calendar turns programs away, so a year of its dates
is in data/releases.json, to be typed in again each fall. The Commerce Department hands out its own."""
import csv
import datetime as dt
import io
import json
import os

import net
from feeds import Feed
from feeds.inflation import ASK, read
from places import ZONE, today

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}&cosd={}"
DATES = "https://apps.bea.gov/API/signup/release_dates.json"
PLAIN = {"User-Agent": "Python-urllib"}                     # the Fed's site leaves you waiting if you say you're Mozilla and aren't
RATE, PAYROLLS, PRICES, CORE, WHOLESALE = "LNS14000000", "CES0000000001", "CUUR0000SA0", "CUUR0000SA0L1E", "WPUFD4"
MONTHS, WEEKS, COMING = 25, 26, 8                           # how much of each to hand out
LATE = 120, 1200, 3600, 10800                               # seconds after a release that we look for it
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "releases.json")) as _f:
    BUREAU = {k: v for k, v in json.load(_f).items() if k != "from"}


def yearly(series):
    """[[year, month, percent more than a year before]]. A month nobody counted is left out."""
    return [[y, m, round((v / series[y - 1, m] - 1) * 100, 1)] for (y, m), v in sorted(series.items()) if (y - 1, m) in series][-MONTHS:]


def added(series):
    """[[year, month, thousands more jobs than the month before]]"""
    before = lambda y, m: (y, m - 1) if m > 1 else (y - 1, 12)
    return [[y, m, round(v - series[before(y, m)])] for (y, m), v in sorted(series.items()) if before(y, m) in series][-MONTHS:]


def fred(body):
    """[(date, number)]"""
    return [(day, float(v)) for day, v in list(csv.reader(io.StringIO(body)))[1:] if v not in ("", ".")]


def morning(day):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(8, 30), ZONE).timestamp())


def coming(commerce, now):
    """What's to come, the soonest first: [dict(what, at, year, month)]. what: jobs, cpi, ppi, pce or claims, which come every week."""
    times = [(morning(day), what) for what, days in BUREAU.items() for day in days]
    times += [(int(dt.datetime.fromisoformat(t).timestamp()), "pce") for t in commerce]
    day = dt.datetime.fromtimestamp(now, ZONE).date()
    thursday = morning((day + dt.timedelta((3 - day.weekday()) % 7)).isoformat())
    times.append((thursday if thursday > now else thursday + 7 * 86400, "claims"))
    out = []
    for at, what in sorted(set(times)):
        if at > now:
            about = dt.datetime.fromtimestamp(at, ZONE).date().replace(day=1) - dt.timedelta(1)                   # last month
            out.append(dict(what=what, at=at, year=about.year, month=about.month))
    return out


class Economy(Feed):
    name, title, source = "economy", "Work and prices, from the government", "the Bureau of Labor Statistics"
    every, keep, gap = 12 * 3600, 45 * 86400, 3600

    def __init__(self):
        self.times, self.pce, self.claims, self.commerce = [], [], [], []

    def _nice(self, what, get):
        """Something that isn't the Bureau's. Without it, what we had."""
        try:
            setattr(self, what, get() or getattr(self, what))
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"economy: no {what},", net.clean(e), flush=True)

    def fetch(self, store, when=None):
        year = today().year
        ask = json.dumps(dict(seriesid=[RATE, PAYROLLS, PRICES, CORE, WHOLESALE], startyear=str(year - 3), endyear=str(year))).encode()
        got = read(json.loads(net.get(ASK, 60, headers={"Content-Type": "application/json"}, body=ask)))
        month = lambda day: (int(day[:4]), int(day[5:7]))
        self._nice("pce", lambda: yearly({month(day): v for day, v in fred(net.get(FRED.format("PCEPI", f"{year - 3}-01-01"), 20, headers=PLAIN).decode())}))
        self._nice("claims", lambda: [[day, round(v)] for day, v in fred(net.get(FRED.format("ICSA", today() - dt.timedelta(7 * WEEKS + 14)), 20, headers=PLAIN).decode())][-WEEKS:])
        self._nice("commerce", lambda: net.get_json(DATES, 20)["Personal Income and Outlays"]["release_dates"])
        now = dt.datetime.now().timestamp()
        soon = coming(self.commerce, now)
        self.times = [r["at"] for r in coming(self.commerce, now - max(LATE) - 60)]
        return dict(unemployment=[[y, m, v] for (y, m), v in sorted(got[RATE].items())][-MONTHS:], jobs=added(got[PAYROLLS]), cpi=yearly(got[PRICES]), core=yearly(got[CORE]),
                    ppi=yearly(got[WHOLESALE]), pce=self.pce, claims=self.claims, coming=soon[:COMING])

    def next(self, fetched):
        """Soon after anything new comes out."""
        return min([fetched + self.every, *(t + late for t in self.times for late in LATE if t + late > fetched)])


FEEDS = [Economy()]
