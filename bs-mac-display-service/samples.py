"""Made-up answers, in the data service's own format, for --sample and for when there's nothing real.

Most are real answers from December 24, 2026, in data/samples.json, with their times moved to now."""
import copy
import datetime as dt
import functools
import json
import os
import time

import numpy as np

from screen import DATA

_SKY = ("DAL2140 -73.936 40.706 1225 205 32 -960|SWA2570 -73.977 40.887 9975 265 262 2945|UAL1673 -74.183 40.64 1650 185 206 1800|"
        "EDV5044 -73.884 40.560 1650 207 5 0|JBU1044 -74.164 40.938 2600 237 120 0|THY6013 -73.705 40.479 1625 210 267 0|"
        "N5382F -73.605 40.693 5650 133 220 0|RPA4565 -73.776 40.762 3775 253 20 2560|FDX3622 -74.497 40.505 5625 254 314 0|"
        "N207MH -74.018 40.719 900 90 10 0")


def moon():
    return dict(phase="Waxing Gibbous", lit=.854, elongation_deg=135, next_full=int(time.time()) + 4 * 86400)


def plane():
    return dict(plane=dict(flight="AAL1389", airline="American", type="Airbus A321", altitude_ft=2400,
                           origin=dict(code="MIA", city="Miami")))


def message():
    return dict(urgent=None, latest=dict(title="", text="Dinner\u2019s ready", priority=3, sent=None, until=time.time() + 3600))


def history():
    return dict(date=f"{dt.date.today():%Y-%m-%d}", stories=[dict(
        year=1984, title="Macintosh", picture=None,
        text="Apple introduced the Macintosh, a small beige computer with a mouse, on January 24.")])


def traffic():
    out = []
    for row in _SKY.split("|"):
        name, *n = row.split()
        lon, lat, alt, knots, track, climb = map(float, n)
        private = name[1].isdigit()
        out.append(dict(name=name, lon=lon, lat=lat, altitude_ft=alt, speed_kt=knots, track_deg=track, climb_fpm=climb,
                        squawk="1200" if private else "", age_s=0, airline="" if private else "An airline", type_code="",
                        route=[dict(code="LGA", city="New York", lat=40.777, lon=-73.873), dict(code="ATL", city="Atlanta", lat=33.637, lon=-84.428)] if name == "DAL2140" else None))
    return dict(planes=out)


def airport_delays():
    return dict(airports=[dict(code="LGA", kind="ground_stop", until="5:15 pm EST", reason="Thunderstorms"),
                          dict(code="EWR", kind="late", direction="departure", least_min=16, most_min=30, reason="Low ceilings")])


def sp500():
    rng = np.random.default_rng(500)
    opens = dt.datetime.now().astimezone().replace(hour=9, minute=30, second=0, microsecond=0)
    at = int(opens.timestamp())

    def walk(n, size, step, first):
        w = np.cumsum(rng.normal(.04, 1, n)) * size
        prices = [float(v) for v in 5000 + w - w[-1]]
        return dict(time=[first + step * k for k in range(n)], close=prices, low=prices, high=prices)
    year, day = walk(365, 45, 86400, at - 364 * 86400), walk(60, 5, 300, at)
    decade = walk(522, 60, 7 * 86400, at - 521 * 7 * 86400)
    return dict(as_of=day["time"][-1], price=5000., previous_close=4980., timezone=None, opens=at, closes=at + 23400, day=day, year=year, decade=decade)


def _money(name, price, size):
    def make():
        d = sp500()
        at = price / d["price"]
        for k in ("day", "year", "decade"):
            d[k] = dict(d[k], **{n: [v * at for v in d[k][n]] for n in ("close", "low", "high")})
        return dict(d, price=price, previous_close=price * (1 - size))
    make.__name__ = name
    return make


@functools.lru_cache(None)
def _captured():
    with open(os.path.join(DATA, "samples.json")) as f:
        return json.load(f)


def _again(name):
    def make():
        late = int(time.time()) - _captured()["captured"]

        def move(v):
            if isinstance(v, dict):
                return {k: move(x) for k, x in v.items()}
            if isinstance(v, list):
                return [move(x) for x in v]
            return v + late if isinstance(v, (int, float)) and 1.6e9 < v < 2e9 else v
        return move(copy.deepcopy(_captured()["feeds"][name]))
    make.__name__ = name
    return make


ALL = {f.__name__: f for f in (moon, plane, message, history, traffic, airport_delays, sp500, _money("yen", 161.9, .001), _money("bitcoin", 49534., .05),
                               *map(_again, _captured()["feeds"]))}
