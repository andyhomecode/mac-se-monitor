"""What money's worth: inflation since 1917, and what things cost in 1987, the year this Macintosh came out, against now.

The old numbers are in data/prices.json. The Bureau of Labor Statistics allows 25 questions a day without a key; this asks one."""
import json
import os

import net
from feeds import Feed
from places import today

ASK = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
EVERYTHING, THEN = "CUUR0000SA0", 1987
# id: its series. Those starting with AP are average prices. The rest are indexes, so they say what $100's worth then costs now
THINGS = dict(beef="APU0000703112", eggs="APU0000708111", bread="APU0000702111", coffee="APU0000717311", bananas="APU0000711211", gas="APU000074714", power="APU000072610",
              car="CUUR0000SETA01", tv="CUUR0000SERA01", college="CUUR0000SEEB01", rent="CUUR0000SEHA", doctor="CUUR0000SAM", toys="CUUR0000SERE01", flight="CUUR0000SETG01")
FARE, MACINTOSH = (1.00, 3.00, 2026), 2900                  # the subway then, now, and since when. The Mac SE with two floppy drives


def read(reply):
    """{series: {(year, month): value}}"""
    if reply.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError(" ".join(reply.get("message") or ["no prices"])[:120])
    return {s["seriesID"]: {(int(x["year"]), int(x["period"][1:])): float(x["value"]) for x in s["data"]
                            if x["period"][0] == "M" and x["period"] != "M13" and x["value"] not in ("-", "")} for s in reply["Results"]["series"]}


def work_out(old, new):
    cpi = {(int(y), m + 1): v for y, year in old["cpi"].items() for m, v in enumerate(year) if v} | new.get(EVERYTHING, {})
    year, month = last = max(cpi)
    rate = lambda y, m: round((cpi[y, m] / cpi[y - 1, m] - 1) * 100, 1)
    rates = [[y, rate(y, 12)] for y in range(1918, year + 1) if (y, 12) in cpi and (y - 1, 12) in cpi]
    if rates[-1][0] != year:
        rates.append([year, rate(year, month)])
    times = cpi[last] / old["then"][EVERYTHING]
    things = []

    def add(name, was, now, when, real=True):
        """real: are those prices, or $100's worth?"""
        since = cpi.get(when, cpi[last]) / old["then"][EVERYTHING]
        things.append(dict(id=name, was=round(was, 3), now=round(now, 3), year=when[0], price=real, times=round(now / was, 3), against=round(now / was / since, 3)))
    for name, series in THINGS.items():
        was, (month_, now) = old["then"][series], old["latest"][series]
        when = int(month_[:4]), int(month_[4:])
        if new.get(series):
            when = max(new[series])
            now = new[series][when]
        real = series.startswith("AP")
        add(name, was if real else 100, now if real else 100 * now / was, when, real)
    (_, was), (y, now) = old["house"].items()
    add("house", was, now, (int(y), 6))
    add("subway", *FARE[:2], (max(FARE[2], year), month))
    add("macintosh", MACINTOSH, MACINTOSH * times, last)
    return dict(year=year, month=month, rate_pct=rate(*last), year_ago_pct=rate(year - 1, month) if (year - 1, month) in cpi and (year - 2, month) in cpi else None,
                then=THEN, times=round(times, 3), rates=rates, things=things)


class Inflation(Feed):
    name, title, source = "inflation", "What money's worth", "the Bureau of Labor Statistics, and the Census Bureau"
    every, keep, gap = 86400, 60 * 86400, 6 * 3600

    def fetch(self, store, when=None):
        with open(os.path.join(os.path.dirname(__file__), "..", "data", "prices.json")) as f:
            old = json.load(f)
        ask = json.dumps(dict(seriesid=[EVERYTHING, *THINGS.values()], startyear=str(today().year - 2), endyear=str(today().year))).encode()
        return work_out(old, read(json.loads(net.get(ASK, 60, headers={"Content-Type": "application/json"}, body=ask))))


FEEDS = [Inflation()]
