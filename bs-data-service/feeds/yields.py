"""What the government pays to borrow, by for how long: the yield curve, once a week for a year. From the Treasury, which works it out at the end of each day."""
import csv
import datetime as dt
import io

import net
from feeds import Feed
from places import today

DAILY = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{0}/all"
         "?type=daily_treasury_yield_curve&field_tdr_date_value={0}&page&_format=csv")
LOANS = {"1 Mo": 1, "2 Mo": 2, "3 Mo": 3, "6 Mo": 6, "1 Yr": 12, "2 Yr": 24, "3 Yr": 36, "5 Yr": 60, "7 Yr": 84, "10 Yr": 120, "20 Yr": 240, "30 Yr": 360}


def read(body):
    """{day: [percent, for each of LOANS]}, without days that miss any."""
    out = {}
    for row in csv.DictReader(io.StringIO(body)):
        month, day, year = row["Date"].split("/")
        try:
            out[f"{year}-{month}-{day}"] = [float(row[name]) for name in LOANS]
        except (ValueError, TypeError):
            pass
    return out


def weekly(days):
    """The latest, and then every seventh day back from it for a year, or the last one before that. The oldest first."""
    last, out = dt.date.fromisoformat(max(days)), {}
    for back in range(0, 366, 7):
        at = max((d for d in days if d <= (last - dt.timedelta(back)).isoformat()), default=None)
        if at:
            out[at] = days[at]
    return [[d, out[d]] for d in sorted(out)]


class Yields(Feed):
    name, title, source = "yields", "The yield curve", "the U.S. Treasury"
    every, keep, gap = 3 * 3600, 7 * 86400, 900

    def fetch(self, store, when=None):
        days = {}
        for year in (today().year - 1, today().year):
            try:
                days |= read(net.get(DAILY.format(year), 30).decode())
            except net.Refused as e:                        # a new year has none until its first day is over
                if e.code != 404 or year != today().year:
                    raise
        return dict(months=list(LOANS.values()), days=weekly(days))


FEEDS = [Yields()]
