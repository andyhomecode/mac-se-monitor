"""When the space station can be seen going over: it's lit by the sun, and it's dark enough down here. That's an hour or two after sunset or before sunrise.

Worked out from its orbit, as published a few times a day: an ellipse that turns slowly, since the Earth bulges, and sinks slowly, in the last of the air.
Two days ahead that's within a few seconds of the full model."""
import calendar
import math
import time

import net
from feeds import Feed

ORBIT = "https://api.wheretheiss.at/v1/satellites/25544/tles"
PLACES = {"New York": (40.7168, -73.9861), "New Paltz": (41.7476, -74.0868)}
AHEAD = 2 * 86400                                           # seconds
LOW, GOOD, DARK = 10, 35, -5                                # degrees: where a pass begins and ends, how high it has to get, and how far down the sun has to be
MU, R, J2, FLAT = 398600.4418, 6378.137, 1.08262668e-3, 1 / 298.257223563           # the Earth's pull, km, its bulge


def elements(line1, line2):
    """What the two lines say: radians, and radians a second."""
    year, day = int(line1[18:20]), float(line1[20:32])
    epoch = calendar.timegm((2000 + year, 1, 1, 0, 0, 0)) + (day - 1) * 86400
    turn = 2 * math.pi / 86400
    n, sink = float(line2[52:63]) * turn, float(line1[33:43]) * turn / 86400         # half of how much faster it gets each day
    i, node, e, perigee, mean = math.radians(float(line2[8:16])), math.radians(float(line2[17:25])), float("." + line2[26:33].strip()), math.radians(float(line2[34:42])), math.radians(float(line2[43:51]))
    a = (MU / n ** 2) ** (1 / 3)
    k = 1.5 * J2 * (R / a) ** 2 * n / (1 - e * e) ** 2
    a *= 1 - k / n * (1 - 1.5 * math.sin(i) ** 2) * 2 / 3
    return dict(epoch=epoch, n=n, sink=sink, i=i, e=e, a=a, node=node, node_rate=-k * math.cos(i), perigee=perigee, perigee_rate=k * (2 - 2.5 * math.sin(i) ** 2), mean=mean)


def sidereal(t):
    """How far round the Earth is, in radians."""
    d = (t - 946728000) / 86400
    return math.radians((280.46061837 + 360.98564736629 * d) % 360)


def station(o, t):
    """Where it is at a time: km from the middle of the Earth, among the stars."""
    s = t - o["epoch"]
    m, node, w = o["mean"] + o["n"] * s + o["sink"] * s * s, o["node"] + o["node_rate"] * s, o["perigee"] + o["perigee_rate"] * s
    v = m + 2 * o["e"] * math.sin(m) + 1.25 * o["e"] ** 2 * math.sin(2 * m)
    r, u = o["a"] * (1 - o["e"] ** 2) / (1 + o["e"] * math.cos(v)), v + w
    x, y = math.cos(u), math.sin(u)
    return (r * (x * math.cos(node) - y * math.cos(o["i"]) * math.sin(node)), r * (x * math.sin(node) + y * math.cos(o["i"]) * math.cos(node)), r * y * math.sin(o["i"]))


def sun(t):
    """Which way the sun is, among the stars."""
    d = (t - 946728000) / 86400
    g = math.radians(357.529 + .98560028 * d)
    lon, tilt = math.radians(280.459 + .98564736 * d + 1.915 * math.sin(g) + .02 * math.sin(2 * g)), math.radians(23.439 - 3.6e-7 * d)
    return math.cos(lon), math.cos(tilt) * math.sin(lon), math.sin(tilt) * math.sin(lon)


def seen(o, place, t):
    """(degrees above the horizon, bearing, is it in the sun?, the sun's own height) from a place."""
    lat, lon = math.radians(place[0]), math.radians(place[1]) + sidereal(t)
    up = math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
    n = R / math.sqrt(1 - FLAT * (2 - FLAT) * math.sin(lat) ** 2)
    here = n * up[0], n * up[1], n * (1 - FLAT) ** 2 * up[2]
    east, north = (-math.sin(lon), math.cos(lon), 0), (-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat))
    p, s = station(o, t), sun(t)
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    away = [a - b for a, b in zip(p, here)]
    far, along = math.sqrt(dot(away, away)), dot(p, s)
    lit = along > 0 or dot(p, p) - along ** 2 > R ** 2
    return math.degrees(math.asin(dot(away, up) / far)), math.degrees(math.atan2(dot(away, east), dot(away, north))) % 360, lit, math.degrees(math.asin(dot(s, up)))


def passes(o, place, start, ahead=AHEAD):
    """[dict(starts, peaks, ends, degrees, from_deg, to_deg)], every good one that can be seen."""
    out, run = [], []
    for t in range(int(start), int(start + ahead), 10):
        high, way, lit, sun_ = seen(o, place, t)
        if high >= LOW and lit and sun_ < DARK:
            run.append((t, high, way))
        elif run:
            top = max(run, key=lambda r: r[1])
            if top[1] >= GOOD:
                out.append(dict(starts=run[0][0], peaks=top[0], ends=run[-1][0], degrees=round(top[1]), from_deg=round(run[0][2]), to_deg=round(run[-1][2]), top_deg=round(top[2])))
            run = []
    return out


class Passes(Feed):
    name, title, source = "iss_passes", "The space station, overhead", "wheretheiss.at, and computed here"
    every, keep = 6 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        got = net.get_json(ORBIT)
        o, now = elements(got["line1"], got["line2"]), time.time()
        return dict(places=[dict(name=name, lat=lat, lon=lon, passes=passes(o, (lat, lon), now - 600)) for name, (lat, lon) in PLACES.items()])

    def empty(self, data):
        return not any(p["passes"] for p in data["places"])


FEEDS = [Passes()]
