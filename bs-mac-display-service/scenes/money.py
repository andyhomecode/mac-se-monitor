"""Pages of Macro Econ (macro.py): the yield curve, as the roller coaster it is, and what the government says about work and prices.

The curve is what the Treasury pays to borrow, from a month at the left to 30 years at the right. It should go uphill: a longer loan pays more. When it goes down,
people expect worse times, and they've often been right. It runs through the past year first, and then somebody rides it.
Each page is a function: (what its feed found, seconds since it came up) -> the picture."""
import datetime as dt
import time

import numpy as np

import art
from paint import black, large, pen, words
from screen import H, W, font

FILM, GROUND = 3.2, 244                                     # seconds for the year to go by, and where the coaster stands
ENDS = 26, 486
MARKS = ((1, "1 month", 0), (24, "2 years", .5), (120, "10 yr", .5), (360, "30 yr", 1))
MONTHS = "January February March April May June July August September October November December".split()
PRICES = (("cpi", "Headline CPI"), ("core", "Core CPI"), ("ppi", "PPI"), ("pce", "PCE"))
COMING = dict(jobs="Jobs Report", cpi="CPI", ppi="PPI", pce="PCE", claims="Jobless Claims")


def title(d, left, right):
    words(d, 12, 0, left, font(36, "New York", "bold"))
    large(d, W - 12, 0, right, W - 40 - int(font(36, "New York", "bold").getlength(left)), (36, 24), 1, 1)


# -- the yield curve ------------------------------------------------------------

def verdict(months, rates):
    """Which way it goes, in a few words: by ten years against two, and against three months."""
    at = dict(zip(months, rates))
    more = at[120] - at[3]
    return "Downhill! That can mean a recession" if min(more, at[120] - at[24]) < -.1 else "Nearly flat. Nobody\u2019s sure" if more < .25 else "Uphill, as it should be"


def track(rates, low, high):
    """How high the coaster is at each dot across, with its corners rounded off."""
    xs = np.arange(ENDS[0], ENDS[1] + 1)
    ys = np.interp(xs, np.linspace(*ENDS, len(rates)), [222 - (r - low) / (high - low) * 138 for r in rates])
    k = np.hanning(41)
    return xs, np.convolve(np.pad(ys, 20, "edge"), k / k.sum(), "valid")


def ride(ys):
    """Where the front car is after each thirtieth of a second. Slowly up, and fast down."""
    out, x, fall = [], 0., np.gradient(ys)
    while x < len(ys) + 90:
        out.append(x)
        x += min(max(105 + 330 * fall[min(int(x), len(ys) - 1)], 40), 330) / 30
    return out


def yields(found, t):
    months, days = found["months"], found["days"]
    f, every = black(), [r for _, rates in days for r in rates]
    low, high = min(every), max(max(every), min(every) + .5)
    go = min(t / FILM, 1) * (len(days) - 1)
    n = min(int(go), len(days) - 1)
    after = days[min(n + 1, len(days) - 1)][1]
    now = [a + (b - a) * (go - n) for a, b in zip(days[n][1], after)]
    xs, ys = track(now, low, high)
    day = dt.date.fromisoformat(days[n][0])
    with pen(f) as d:
        title(d, "Yield Curve", f"{day:%b %-d}" if n == len(days) - 1 else f"{day:%b %Y}")
        for x in range(0, len(xs), 20):                     # the trestle
            d.line((xs[x], ys[x] + 8, xs[x], GROUND), 1)
            if x + 20 < len(xs):
                for y in range(GROUND, int(max(ys[x], ys[x + 20])) + 26, -28):
                    d.line((xs[x], y, xs[x + 20], y - 28) if x // 20 % 2 else (xs[x], y - 28, xs[x + 20], y), 1)
        if n == len(days) - 1 and len(days) > 1:            # and where it was a year ago
            _, was = track(days[0][1], low, high)
            for x in range(0, len(xs) - 8, 14):
                d.line((xs[x], was[x], xs[x + 8], was[x + 8]), 0, 5); d.line((xs[x], was[x], xs[x + 8], was[x + 8]), 1, 2)
        rail = [(int(a), float(b)) for a, b in zip(xs[::3], ys[::3])]
        d.line([(a, b + 3) for a, b in rail], 0, 13)
        d.line(rail, 1, 4); d.line([(a, b + 7) for a, b in rail], 1, 2)
        for x in range(4, len(xs), 10):
            d.line((xs[x], ys[x], xs[x], ys[x] + 7), 1)
        d.line((0, GROUND, W, GROUND), 1, 2)
        if t > FILM:
            where = ride(ys)
            _train(d, xs, ys, where[int((t - FILM) * 30) % len(where)])
        for m, name, side in MARKS:
            k = months.index(m)
            x = np.linspace(*ENDS, len(months))[k] + (12 - ENDS[0] if not side else W - 12 - ENDS[1] if side == 1 else 0)
            words(d, x, GROUND + 3, name, font(18, "New York"), 1, side)
            words(d, x, GROUND + 22, f"{now[k]:.1f}%", font(24, "New York", "bold"), 1, side)
        if t > FILM:
            large(d, W // 2, 300, verdict(months, days[-1][1]), W - 20, (36, 24), 1, .5)
    return f


def _train(d, xs, ys, front):
    """Three cars. Going down, everybody's arms are up."""
    for k in range(3):
        at = front - k * 28
        if not 0 <= at < len(xs) - 1:
            continue
        at = int(at)
        x, y, turn = xs[at], ys[at] - 3, np.arctan(np.clip(np.gradient(ys)[at], -1.5, 1.5))
        c, s = np.cos(turn), np.sin(turn)
        put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)
        for a in (-6, 6):                                   # who's in it
            hx, hy = put(a, -19)
            d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), 1, 0, 1)
            up = -30 if turn > .12 else -13
            d.line((*put(a - 3, -12), *put(a - 5, up)), 0, 5); d.line((*put(a - 3, -12), *put(a - 5, up)), 1, 2)
        d.polygon([put(-13, -13), put(13, -13), put(11, 0), put(-11, 0)], 1, 0)
        d.line((*put(-9, -6), *put(9, -6)), 0, 2)


# -- work ---------------------------------------------------------------------------

def _person(d, x, y, out, up=0):
    """One of a hundred. out: looking for work, so only an outline. up: 0 to 1, how far their arms are."""
    y -= round(4 * up)
    if up > .3:
        for a, b in ((x + 3, x), (x + 12, x + 15)):
            d.line((a, y + 11, b, y + 11 - 10 * up), 1, 2)
    d.ellipse((x + 4, y, x + 11, y + 7), None if out else 1, 1)
    d.polygon([(x + 2, y + 9), (x + 13, y + 9), (x + 13, y + 20), (x + 10, y + 20), (x + 10, y + 31), (x + 5, y + 31), (x + 5, y + 20), (x + 2, y + 20)], None if out else 1, 1)


def work(found, t):
    """A hundred people who want to work, and how many of them can't find any. The others do the wave."""
    rows, f = found["unemployment"], black()
    year, month, rate = rows[-1]
    out = round(rate)
    with pen(f) as d:
        title(d, "Unemployment", MONTHS[month - 1])
        large(d, 12, 40, f"{rate:.1f}%", 200, (72,), 1)
        was = next((r for y, m, r in rows if (y, m) == (year - 1, month)), None)
        before = rows[-2][2] if len(rows) > 1 else rate
        words(d, W - 12, 48, "The same as last time" if rate == before else f"{'Down' if rate < before else 'Up'} from {before:.1f}%", font(24, "New York"), 1, 1)
        if was is not None:
            words(d, W - 12, 76, f"and {was:.1f}% a year ago" if rate != before else f"A year ago, {was:.1f}%", font(24, "New York"), 1, 1)
        n = min(int(t * 90), 100)                           # they come in one at a time
        without = {(37 * j + 8) % 100 for j in range(out)}  # they're spread out, as in life
        for k in range(n):
            crest = (t - 2) * 13 % 45 - 6 - k % 25          # it goes round the stadium, and is out of sight for a while
            up = max(np.cos(crest / 3 * np.pi / 2), 0) if t > 2 and abs(crest) < 3 and k not in without else 0
            _person(d, 13 + k % 25 * 19.5, 120 + k // 25 * 37, k in without, up)
        jobs = found["jobs"]
        if jobs:
            many = jobs[-1][2] * 1000
            large(d, W // 2, 272, f"{abs(many):,} {'more' if many >= 0 else 'fewer'} jobs than in {MONTHS[jobs[-1][1] - 2]}", W - 20, (24, 18), 1, .5)
        if found["claims"]:
            large(d, W // 2, 304, f"{found['claims'][-1][1]:,} new claims in a week", W - 20, (24, 18), 1, .5)
    return f


# -- prices -------------------------------------------------------------------------

def prices(found, t):
    """How much more things cost than a year before, four ways, each for the past two years. A truck (Kare's, from Cairo) brings each line along. The dashes are the 2 percent that the Fed's after."""
    f, some, loads = black(), [(name, found[k]) for k, name in PRICES if found.get(k)], []
    most = max([v for _, rows in some for *_, v in rows] + [4])
    least = min([v for _, rows in some for *_, v in rows] + [0])
    x0, x1, deep = 206, 362, 70
    truck = art.cairo("l", 2, night=True)
    high, long = truck[0].shape
    with pen(f) as d:
        title(d, "Inflation", MONTHS[found["cpi"][-1][1] - 1])
        for n, (name, rows) in enumerate(some):
            y = 54 + n * deep
            words(d, 12, y + 14, name, font(24, "New York"))
            words(d, W - 12, y + 4, f"{rows[-1][2]:.1f}%", font(48, "New York", "bold"), 1, 1)
            at = lambda v: y + 62 - (v - least) / (most - least) * 38
            for x in range(x0, x1, 10):
                d.line((x, at(2), x + 4, at(2)), 1)
            last = rows[-1][0] * 12 + rows[-1][1]
            line = [(x1 - (last - yy * 12 - m) * (x1 - x0) / 24, at(v)) for yy, m, v in rows if last - yy * 12 - m <= 24]
            k = min(max((t - n * .35) / 3, 0), 1)
            here = x0 + long + (line[-1][0] - x0 - long) * k * (2 - k)                      # its front bumper
            xs, ys = zip(*line)
            shown = [p for p in line if p[0] < here] + [(here, float(np.interp(here, xs, ys)))]
            if len(shown) > 1:
                d.line(shown, 1, 4)
            under = float(np.interp(np.linspace(here - long + 6, here - 4, 9), xs, ys).mean()) - 1
            loads.append((round(here) - long, round(under) - high - 1 - int(t * (9 if k < 1 else 5)) % 2))
            for puff in range(3) if k < 1 else ():
                r = 1 + puff
                q = here - long - 5 - puff * 8 - t * 20 % 8
                if q > x0 - 14:
                    d.ellipse((q - r, under - 8 - puff * 3 - r, q + r, under - 8 - puff * 3 + r), 1)
            if n:
                d.line((12, y, W - 12, y), 1)
    for x, y in loads:
        art.stamp(f, truck, x, y)
    return f


# -- what's next ----------------------------------------------------------------------

def _watch(t):
    """The one that Macs have you wait with, and its hands go round."""
    ink, mask = art.bigger(art.original("watch"), 3)
    ink = ink.copy()
    ink[15:33, 6:24] |= mask[15:33, 6:24]                   # its face, without the hands
    with pen(ink) as d:
        for turn, far in ((t * 2, 8), (t / 6, 5)):
            d.line((15, 24, 15 + far * np.sin(turn), 24 - far * np.cos(turn)), 0, 2)
    return ink, mask


def coming(found, t):
    """When the next ones come out."""
    f, now = black(), time.time()
    today, seen, rows = dt.date.fromtimestamp(now), set(), []
    for r in found["coming"]:
        if r["at"] > now and r["what"] in COMING and not (r["what"] in seen and r["what"] == "claims"):
            seen.add(r["what"])
            rows.append(r)
    with pen(f) as d:
        title(d, "Coming Up", "at 8:30")
        for k, r in enumerate(rows[:5]):
            y, day = 56 + k * 56, dt.date.fromtimestamp(r["at"])
            left = (day - today).days
            ink = int(k > 0)
            if not k:                                       # the next one, on a bar
                d.rectangle((0, y - 4, W, y + 48), 1)
            words(d, 12, y, f"{day:%a}", font(18, "New York"), ink); words(d, 12, y + 18, f"{day:%b %-d}", font(24, "New York", "bold"), ink)
            words(d, 112, y + 6, COMING[r["what"]], font(24, "New York", "bold"), ink)
            words(d, W - 12, y + 6, "today" if not left else "tomorrow" if left == 1 else f"{left} days", font(24, "New York"), ink, 1)
    if rows:
        art.stamp(f, _watch(t), 336, 55)
    return f
