"""The moon's phase. Computed, so it needs no network."""
import math
import time

from feeds import Feed

NAMES = ["New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
         "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"]


def elongation(t):
    """Degrees past new moon, 0..360 (180 = full), at Unix time t. Meeus ch. 48, short form."""
    T = (t / 86400 + 2440587.5 - 2451545.0) / 36525
    r = math.radians
    D, M, Mp = (297.8502 + 445267.1115 * T, 357.5291 + 35999.0503 * T,
                134.9634 + 477198.8676 * T)
    return (D + 6.289 * math.sin(r(Mp)) - 2.100 * math.sin(r(M))
            + 1.274 * math.sin(r(2 * D - Mp)) + 0.658 * math.sin(r(2 * D))
            + 0.214 * math.sin(r(2 * Mp)) + 0.110 * math.sin(r(D))) % 360


def phase(e):
    """The four exact phases get their names for about a day; the rest is in between."""
    k = round(e / 90)
    if abs(e - k * 90) < 6.1:
        return NAMES[k % 4 * 2]
    return NAMES[int(e // 90) * 2 + 1]


def next_time(degrees, t):
    """When the moon next passes this elongation, to the half hour."""
    past = lambda t: (elongation(t) - degrees + 180) % 360 - 180
    while not (past(t) < 0 <= past(t + 3600)):
        t += 3600
    return t + 1800


class Moon(Feed):
    name, title, source = "moon", "Moon", "computed here"
    every, keep, gap, replay = 600, 6 * 3600, 0, True

    def fetch(self, store, when=None):
        t = when or time.time()
        e = elongation(t)
        return dict(phase=phase(e), lit=(1 - math.cos(math.radians(e))) / 2, elongation_deg=e,
                    next_full=round(next_time(180, t)), next_new=round(next_time(0, t)))


FEEDS = [Moon()]
