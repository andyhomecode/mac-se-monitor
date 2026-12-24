"""Where the sun, moon and planets are around the zodiac, for star charts. All computed, so it needs no network.

Planets: the approximate elements JPL publishes for 1800 to 2050 (ssd.jpl.nasa.gov/planets/approx_pos.html).
The moon: the biggest terms from Meeus, Astronomical Algorithms, chapter 47. Both are good to a small part of a degree."""
import datetime as dt
import math
import os
import re
import time

from feeds import Feed
from places import ZONE

SIGNS = "aries taurus gemini cancer leo virgo libra scorpio sagittarius capricorn aquarius pisces".split()
# a, e, inclination, mean longitude, longitude of perihelion, of the node; then how much each changes in a century
ELEMENTS = {k: tuple(map(float, v.split())) for k, v in {
    "mercury": ".38709927 .20563593 7.00497902 252.25032350 77.45779628 48.33076593 .00000037 .00001906 -.00594749 149472.67411175 .16047689 -.12534081",
    "venus": ".72333566 .00677672 3.39467605 181.97909950 131.60246718 76.67984255 .00000390 -.00004107 -.00078890 58517.81538729 .00268329 -.27769418",
    "earth": "1.00000261 .01671123 -.00001531 100.46457166 102.93768193 0 .00000562 -.00004392 -.01294668 35999.37244981 .32327364 0",
    "mars": "1.52371034 .09339410 1.84969142 -4.55343205 -23.94362959 49.55953891 .00001847 .00007882 -.00813131 19140.30268499 .44441088 -.29257343",
    "jupiter": "5.20288700 .04838624 1.30439695 34.39644051 14.72847983 100.47390909 -.00011607 -.00013253 -.00183714 3034.74612775 .21252668 .20469106",
    "saturn": "9.53667594 .05386179 2.48599187 49.95424423 92.59887831 113.66242448 -.00125060 -.00050991 .00193609 1222.49362201 -.41897216 -.28867794",
    "uranus": "19.18916464 .04725744 .77263783 313.23810451 170.95427630 74.01692503 -.00196176 -.00004397 -.00242939 428.48202785 .40805281 .04240589",
    "neptune": "30.06992276 .00859048 1.77004347 -55.12002969 44.96476227 131.78422574 .00026291 .00005105 .00035372 218.45945325 -.32241464 -.00508664",
    "pluto": "39.48211675 .24882730 17.14001206 238.92903833 224.06891629 110.30393684 -.00031596 .00005170 .00004818 145.20780515 -.04062942 -.01183482",
}.items()}


def _around_the_sun(name, T):
    """(x, y, z) on the plane of the Earth's orbit, in 2000."""
    v = ELEMENTS[name]
    a, e, i, L, peri, node = (p + q * T for p, q in zip(v[:6], v[6:]))
    M, w = math.radians((L - peri + 180) % 360 - 180), math.radians(peri - node)
    i, node, E = math.radians(i), math.radians(node), M
    for _ in range(12):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    x, y = a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E)
    cw, sw, cn, sn, ci, si = math.cos(w), math.sin(w), math.cos(node), math.sin(node), math.cos(i), math.sin(i)
    return ((cw * cn - sw * sn * ci) * x + (-sw * cn - cw * sn * ci) * y, (cw * sn + sw * cn * ci) * x + (-sw * sn + cw * cn * ci) * y, sw * si * x + cw * si * y)


def _moon(T):
    s = lambda a, b: math.sin(math.radians(a + b * T))
    return (218.3165 + 481267.8813 * T + 6.289 * s(134.963, 477198.868) + 1.274 * s(100.737, 413335.355) + .658 * s(235.700, 890534.223)
            + .214 * s(269.926, 954397.735) - .185 * s(357.529, 35999.050) - .114 * s(186.544, 966404.035) + .059 * s(325.774, -63863.514)
            + .057 * s(103.208, 377336.305) + .053 * s(10.664, 1367733.090) + .046 * s(238.171, 854535.173) - .041 * s(222.566, -441199.818)
            - .035 * s(297.850, 445267.111) - .030 * s(132.492, 513197.918))


def longitudes(t):
    """{name: degrees around the zodiac, from the start of Aries} at Unix time t, seen from Earth."""
    T = (t / 86400 + 2440587.5 - 2451545) / 36525
    ex, ey, _ = _around_the_sun("earth", T)
    turn = 1.39697 * T                                      # the zodiac's start has slid this far since 2000
    out = dict(sun=(math.degrees(math.atan2(-ey, -ex)) + turn) % 360, moon=_moon(T) % 360)
    for name in ELEMENTS:
        if name != "earth":
            x, y, _ = _around_the_sun(name, T)
            out[name] = (math.degrees(math.atan2(y - ey, x - ex)) + turn) % 360
    return out


def bodies(t):
    now, soon = longitudes(t), longitudes(t + 3600)
    return [dict(name=k, longitude_deg=round(v, 2), sign=SIGNS[int(v // 30)], in_sign_deg=round(v % 30, 1), backwards=(soon[k] - v + 180) % 360 < 180)
            for k, v in now.items()]


def births(words):
    """Unix times from "1960-09-05 14:30, 1961-01-10". New York time; noon if there isn't one."""
    out = []
    for y, m, d, hh, mm in re.findall(r"(\d{4})-(\d\d?)-(\d\d?)(?:[ T](\d\d?):(\d\d))?", words):
        out.append(dt.datetime(int(y), int(m), int(d), int(hh or 12), int(mm or 0), tzinfo=ZONE).timestamp())
    return out


class Zodiac(Feed):
    name, title, source, replay = "zodiac", "The planets around the zodiac", "computed here", True
    every, keep, gap = 1800, 6 * 3600, 0

    def fetch(self, store, when=None):
        return dict(bodies=bodies(when or time.time()), people=[dict(bodies=bodies(b)) for b in births(os.environ.get("BIRTHDAYS", ""))[:2]])


FEEDS = [Zodiac()]
