"""Sunrise, sunset, the seasons, and Japan's 72 tiny ones. All computed, so it needs no network."""
import datetime as dt
import math
import time

from feeds import Feed
from places import HOME, ZONE, today

# Meeus, Astronomical Algorithms, table 27.C: when each season starts, within about 10 minutes
STARTS = [("Spring", 2451623.80984, 365242.37404, .05169, -.00411, -.00057), ("Summer", 2451716.56767, 365241.62603, .00325, .00888, -.00030),
          ("Autumn", 2451810.21715, 365242.01767, -.11575, .00337, .00078), ("Winter", 2451900.05952, 365242.74049, -.06223, -.00823, .00032)]
# First day, and what nature's up to: the dates are the modern ones, by way of nippon.com and andysbullshitdisplay
KO = """1/1 Wheat sprouts under the snow|1/5 Parsley thrives|1/10 Springs begin to thaw|1/15 Pheasants start to call|1/20 Butterburs bud
1/25 Ice thickens on the streams|1/30 Hens start laying eggs|2/4 East wind melts the ice|2/9 Bush warblers sing in the mountains
2/14 Fish come up through the ice|2/19 Rain wets the soil|2/24 Mist starts to linger|3/1 Grass sprouts, trees bud
3/6 Hibernating insects come out|3/11 First peach blossoms|3/16 Caterpillars become butterflies|3/21 Sparrows start to nest
3/26 First cherry blossoms|3/31 Distant thunder|4/5 Swallows return|4/10 Wild geese fly north|4/15 First rainbows|4/20 First reeds sprout
4/25 Last frost, rice seedlings grow|4/30 Peonies bloom|5/5 Frogs start singing|5/10 Worms surface|5/15 Bamboo shoots sprout
5/21 Silkworms feast on mulberry leaves|5/26 Safflowers bloom|5/31 Wheat ripens for harvest|6/6 Praying mantises hatch
6/11 Rotten grass becomes fireflies|6/16 Plums turn yellow|6/21 Self-heal withers|6/27 Irises bloom|7/2 Crow-dipper sprouts
7/7 Warm winds blow|7/12 First lotus blossoms|7/17 Hawks learn to fly|7/23 Paulownia trees go to seed|7/29 Earth is damp, air is humid
8/3 Great rains sometimes fall|8/8 Cool winds blow|8/13 Evening cicadas sing|8/18 Thick fog descends|8/23 Cotton flowers open
8/28 The heat starts to fade|9/2 Rice ripens|9/8 Dew glistens white on the grass|9/13 Wagtails sing|9/18 Swallows leave
9/23 Thunder goes quiet|9/28 Insects hole up underground|10/3 Farmers drain the fields|10/8 Wild geese return|10/13 Chrysanthemums bloom
10/18 Crickets chirp by the door|10/23 First frost|10/28 Light rains sometimes fall|11/2 Maples and ivy turn yellow|11/7 Camellias bloom
11/12 The ground starts to freeze|11/17 Daffodils bloom|11/22 Rainbows hide|11/27 North wind strips the leaves
12/2 Tachibana leaves start to yellow|12/7 Cold sets in, winter begins|12/12 Bears settle into their dens|12/17 Salmon swim upstream
12/22 Self-heal sprouts|12/27 Deer shed their antlers"""
KO = [(*map(int, k.split(" ", 1)[0].split("/")), k.split(" ", 1)[1]) for k in KO.replace("\n", "|").split("|")]
FIRST = 7                                                   # the traditional year starts on February 4


def season_start(year, k):
    y, (_, *a) = (year - 2000) / 1000, STARTS[k]
    return round((sum(c * y ** n for n, c in enumerate(a)) - 2440587.5) * 86400)


def next_season(t):
    year = dt.datetime.fromtimestamp(t, dt.timezone.utc).year
    return next(dict(name=STARTS[k][0], starts=s) for y in (year, year + 1) for k in range(4) if (s := season_start(y, k)) > t)


def rise_and_set(day, where=HOME):
    """Unix times of sunrise and sunset, within a minute or two (NOAA's formulas)."""
    lat, lon = where
    noon = dt.datetime.combine(day, dt.time(12), dt.timezone.utc).timestamp() - lon * 240
    r, out = math.radians, []
    for way in (-1, 1):
        t = noon
        for _ in range(3):
            T = (t / 86400 + 2440587.5 - 2451545) / 36525
            L, M = 280.46646 + 36000.76983 * T, r(357.52911 + 35999.05029 * T)
            lam = r(L + (1.914602 - .004817 * T) * math.sin(M) + .019993 * math.sin(2 * M) - .00569)
            e = r(23.439291 - .0130042 * T)
            dec, ra = math.asin(math.sin(e) * math.sin(lam)), math.atan2(math.cos(e) * math.sin(lam), math.cos(lam))
            late = (L - math.degrees(ra) + 180) % 360 - 180          # degrees the sun runs ahead of the clock
            c = (math.sin(r(-.833)) - math.sin(r(lat)) * math.sin(dec)) / (math.cos(r(lat)) * math.cos(dec))
            t = noon - late * 240 + way * math.degrees(math.acos(max(-1, min(1, c)))) * 240
        out.append(round(t))
    return out


def ko(day):
    k = max((n for n, (m, d, _) in enumerate(KO) if (m, d) <= (day.month, day.day)), default=71)
    return dict(number=(k - FIRST) % 72 + 1, of=72, name=KO[k][2])


class Sun(Feed):
    name, title, source = "sun", "Sun and seasons", "computed here"
    every, keep, gap, replay = 600, 6 * 3600, 0, True

    def fetch(self, store, when=None):
        t = when or time.time()
        day = today(t)
        (up, down), (up0, down0) = rise_and_set(day), rise_and_set(day - dt.timedelta(days=1))
        after = rise_and_set(day + dt.timedelta(days=1))
        return dict(rises=up, sets=down, daylight_s=down - up, change_s=down - up - down0 + up0, next_rises=after[0],
                    season=next_season(t), micro_season=ko(day), tokyo_micro_season=ko(dt.datetime.fromtimestamp(t + 9 * 3600, dt.timezone.utc)),
                    timezone=str(ZONE))


FEEDS = [Sun()]
