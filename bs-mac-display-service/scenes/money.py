"""Applications in Macro Econ (macro.py): the yield curve, as the roller coaster it is, and what the government says about work and prices. Each has a slider for the time (tools.py).

The curve is what the Treasury pays to borrow, from a month at the left to 30 years at the right. It should go uphill: a longer loan pays more. When it goes down,
people expect worse times, and they've often been right. The slider goes through the past year first, and then somebody rides it."""
import datetime as dt
import time

import numpy as np

import art
from paint import fill, large, lines, pen, shape, words
from screen import font
from scenes.tools import TOOL, App, slide, steps

GROUND, FOOT, TALL = 212, 190, 98                           # where the coaster stands, and between which heights its track is
ENDS = 28, 482
WHOLE = 4, 24, 502, 242                                     # a window as wide as the screen
MARKS = ((1, "1 month", 0), (24, "2 years", .5), (120, "10 yr", .5), (360, "30 yr", 1))
MONTHS = "January February March April May June July August September October November December".split()
PRICES = (("cpi", "Headline CPI"), ("core", "Core CPI"), ("ppi", "PPI"), ("pce", "PCE"))
COMING = dict(jobs=("Jobs Report", "Who\u2019s working"), cpi=("CPI", "What we pay"), ppi=("PPI", "What makers charge"), pce=("PCE", "The one the Fed likes"), claims=("Jobless Claims", "Who just lost a job"))


def named(year, month):
    return f"{MONTHS[month - 1][:3]} {year}"


# -- the yield curve ------------------------------------------------------------

def verdict(months, rates):
    """Which way it goes, in a few words: by ten years against two, and against three months."""
    at = dict(zip(months, rates))
    more = at[120] - at[3]
    return "Downhill! That can mean a recession" if min(more, at[120] - at[24]) < -.1 else "Nearly flat. Nobody\u2019s sure" if more < .25 else "Uphill, as it should be"


def track(rates, low, high):
    """How high the coaster is at each dot across, with its corners rounded off."""
    xs = np.arange(ENDS[0], ENDS[1] + 1)
    ys = np.interp(xs, np.linspace(*ENDS, len(rates)), [FOOT - (r - low) / (high - low) * TALL for r in rates])
    k = np.hanning(41)
    return xs, np.convolve(np.pad(ys, 20, "edge"), k / k.sum(), "valid")


def ride(ys):
    """Where the front car is after each thirtieth of a second. Slowly up, and fast down."""
    out, x, fall = [], 0., np.gradient(ys)
    while x < len(ys) + 90:
        out.append(x)
        x += min(max(105 + 330 * fall[min(int(x), len(ys) - 1)], 40), 330) / 30
    return out


class Yields(App):
    kind, menus, seconds, room = "yields", ("File", "Edit", "Borrow", "Lend", "Scream"), 13, 172
    windows, tool = ((WHOLE, "Yield Curve"),), (TOOL, "Date")
    FILM = 3.2                                              # seconds for the year to go by

    def __init__(self, found):
        self.months, self.days = found["months"], found["days"]
        self.many = len(self.days)
        every = [r for _, rates in self.days for r in rates]
        self.low, self.high = min(every), max(max(every), min(every) + .5)
        self.ready()

    def auto(self, t):
        return slide(t, self.many - 1, self.FILM, .6)

    def says(self, n):
        day = dt.date.fromisoformat(self.days[n][0])
        return f"{day:%b %-d}" if n == self.many - 1 else f"{day:%b %Y}"

    def draw(self, f, at, t, age):
        n = min(int(at), self.many - 1)
        after = self.days[min(n + 1, self.many - 1)][1]
        now = [a + (b - a) * (at - n) for a, b in zip(self.days[n][1], after)]
        xs, ys = track(now, self.low, self.high)
        with pen(f) as d:
            for x in range(0, len(xs), 20):                 # the trestle
                d.line((xs[x], ys[x] + 8, xs[x], GROUND), 0)
                if x + 20 < len(xs):
                    for y in range(GROUND, int(max(ys[x], ys[x + 20])) + 26, -28):
                        d.line((xs[x], y, xs[x + 20], y - 28) if x // 20 % 2 else (xs[x], y - 28, xs[x + 20], y), 0)
            if at == self.many - 1 and self.many > 1:       # and where it was a year ago
                _, was = track(self.days[0][1], self.low, self.high)
                for x in range(0, len(xs) - 8, 14):
                    d.line((xs[x], was[x], xs[x + 8], was[x + 8]), 1, 5); d.line((xs[x], was[x], xs[x + 8], was[x + 8]), 0, 2)
            rail = [(int(a), float(b)) for a, b in zip(xs[::3], ys[::3])]
            d.line([(a, b + 3) for a, b in rail], 1, 13)
            d.line(rail, 0, 4); d.line([(a, b + 7) for a, b in rail], 0, 2)
            for x in range(4, len(xs), 10):
                d.line((xs[x], ys[x], xs[x], ys[x] + 7), 0)
            d.line((5, GROUND, 504, GROUND), 0, 2)
            if at == round(at) and (at or self.many == 1 or age):
                where = ride(ys)
                _train(d, xs, ys, where[int(age * 30) % len(where)])
            for m, name, side in MARKS:
                k = self.months.index(m)
                x = 14 if not side else 496 if side == 1 else np.linspace(*ENDS, len(self.months))[k]
                words(d, x, GROUND + 2, name, font(18, "New York"), 0, side)
                words(d, x, GROUND + 22, f"{now[k]:.1f}%", font(24, "New York", "bold"), 0, side)
            large(d, 255, 46, verdict(self.months, self.days[round(at)][1]), 488, (36, 24), 0, .5)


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
            d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), 1, 0, 2)
            up = -30 if turn > .12 else -13
            d.line((*put(a - 3, -12), *put(a - 5, up)), 1, 5); d.line((*put(a - 3, -12), *put(a - 5, up)), 0, 2)
        d.polygon([put(-13, -13), put(13, -13), put(11, 0), put(-11, 0)], 0, 1)
        d.line((*put(-9, -6), *put(9, -6)), 1, 2)


# -- work ---------------------------------------------------------------------------

def _person(d, x, y, out, up=0):
    """One of a hundred. out: looking for work, so only an outline. up: 0 to 1, how far their arms are."""
    y -= round(4 * up)
    if up > .3:
        for a, b in ((x + 3, x), (x + 12, x + 15)):
            d.line((a, y + 11, b, y + 11 - 10 * up), 0, 2)
    d.ellipse((x + 4, y, x + 11, y + 7), None if out else 0, 0)
    d.polygon([(x + 2, y + 9), (x + 13, y + 9), (x + 13, y + 20), (x + 10, y + 20), (x + 10, y + 31), (x + 5, y + 31), (x + 5, y + 20), (x + 2, y + 20)], None if out else 0, 0)


class Work(App):
    """A hundred people who want to work, and how many of them can't find any. The others do the wave."""
    kind, menus, seconds, room = "work", ("File", "Edit", "Hire", "Fire", "Lunch"), 11, 172
    RATE, JOBS = (4, 204, 228, 64), (238, 204, 268, 64)
    windows, tool = (((4, 24, 502, 176), "One Hundred People"), (RATE, "Unemployment"), (JOBS, "Jobs Report")), (TOOL, "Month")

    def __init__(self, found):
        self.rows, self.jobs, self.claims = found["unemployment"], {(y, m): v for y, m, v in found.get("jobs") or ()}, found.get("claims")
        self.rows = [r for r in self.rows if not self.jobs or tuple(r[:2]) >= min(self.jobs)] or self.rows[-1:]         # as far back as we know both
        self.many = len(self.rows)
        self.ready()

    def auto(self, t):
        return slide(t, self.many - 1, 3.5, 1.4)

    def says(self, n):
        return named(*self.rows[n][:2])

    def draw(self, f, at, t, age):
        y, m, rate = self.rows[round(at)]
        without = {(37 * j + 8) % 100 for j in range(round(rate))}                  # they're spread out, as in life
        with pen(f) as d:
            for k in range(min(int(t * 90), 100)):          # they come in one at a time
                crest = (t - 2) * 13 % 45 - 6 - k % 25      # it goes round the stadium, and is out of sight for a while
                up = max(np.cos(crest / 3 * np.pi / 2), 0) if t > 2 and abs(crest) < 3 and k not in without else 0
                _person(d, 13 + k % 25 * 19.5, 53 + k // 25 * 37, k in without, up)
            x, top, w, _ = self.RATE
            end = words(d, x + 12, top + 21, f"{rate:.1f}%", font(36, "New York", "bold"), 0)
            large(d, end + 8, top + 28, "jobless", x + w - end - 12, (24,), 0)
            x, top, w, _ = self.JOBS
            many = self.jobs.get((y, m))
            if round(at) == self.many - 1 and self.claims and (many is None or age % 6 > 3):
                large(d, x + w // 2, top + 28, f"{self.claims[-1][1]:,} new claims", w - 12, (24, 18), 0, .5)
            else:
                large(d, x + w // 2, top + 21, "No number" if many is None else f"{many * 1000:+,} jobs".replace("-", "\u2013"), w - 12, (36, 24), 0, .5)


# -- prices -------------------------------------------------------------------------

class Prices(App):
    """How much more things cost than a year before, four ways, each a shaded chart in its own window for the past two years. It's shaded as far as the slider has got, and the rest is only a line.
    The dashes are the 2 percent that the Fed's after. All four have the same scale, so they can be compared."""
    kind, menus, seconds, room = "prices", ("File", "Edit", "Raise", "Lower", "Blame"), 10, 172
    BOXES = (4, 24, 248, 118), (258, 24, 248, 118), (4, 148, 248, 118), (258, 148, 248, 118)
    TOP, FOOT = 54, 114                                     # how far down its window a chart begins and ends
    tool = TOOL, "Month"

    def __init__(self, found):
        self.some = [(name, {y * 12 + m - 1: v for y, m, v in found[k]}) for k, name in PRICES if found.get(k)]
        last = max(self.some[0][1])
        self.first = max(min(min(rows) for _, rows in self.some), last - 24)
        self.many = last - self.first + 1
        values = [v for _, rows in self.some for month, v in rows.items() if month >= self.first]
        self.most, self.least = max(values + [4]), min(values + [0])
        self.windows = [(box, name) for box, (name, _) in zip(self.BOXES, self.some)]
        self.ready()

    def auto(self, t):
        return slide(t, self.many - 1, 5, .8)

    def says(self, n):
        return named((self.first + n) // 12, (self.first + n) % 12 + 1)

    def draw(self, f, at, t, age):
        for (x, y, w, _), (name, rows) in zip(self.BOXES, self.some):
            x0, x1 = x + 1, x + w - 2                       # from edge to edge
            up = lambda v: y + self.FOOT - (v - self.least) / (self.most - self.least) * (self.FOOT - self.TOP)
            known = [m for m in sorted(rows) if self.first <= m <= self.first + round(at)]                  # they aren't all out at once, and some months nobody counted
            months = sorted(m for m in rows if m >= self.first)
            xs = [x0 + (m - self.first) / max(self.many - 1, 1) * (x1 - x0) for m in months]
            ys = [up(rows[m]) for m in months]
            here = min(x0 + at / max(self.many - 1, 1) * (x1 - x0), xs[-1]) if self.many > 1 else x1
            tip = float(np.interp(here, xs, ys))
            shown = [(xs[0], ys[0]), *(p for p in zip(xs, ys) if xs[0] < p[0] < here), (max(here, xs[0]), tip)]
            hill = shape([(xs[0], up(0)), *shown, (shown[-1][0], up(0))])
            fill(f, hill, .55)
            with pen(f) as d:
                if len(xs) > 1:
                    d.line(list(zip(xs, ys)), 0, 1)
                d.line(shown, 0, 4)
                d.line((x0, up(0), x1, up(0)), 0, 1)
                for a in range(x0 + 4, x1 - 4, 14):         # white around them, so they show on the gray
                    d.rectangle((a - 1, up(2) - 1, a + 8, up(2) + 2), 1); d.rectangle((a, up(2), a + 7, up(2) + 1), 0)
                if here < x1 - 6:                           # where the slider is
                    d.line((here, tip, here, up(0)), 0, 2); d.ellipse((here - 5, tip - 5, here + 5, tip + 5), 1, 0, 2)
                words(d, x + 10, y + 20, name, font(24, "New York"), 0)
                words(d, x + w - 10, y + 20, f"{rows[known[-1]]:.1f}%" if known else "\u2013", font(24, "New York", "bold"), 0, 1)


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


class Coming(App):
    """When the next ones come out. The slider goes from one to the next, and there's a notch at the day of each."""
    kind, menus, room = "coming", ("File", "Edit", "Wait", "Worry", "Revise"), 190
    LIST, WAIT = (4, 24, 322, 242), (332, 24, 174, 242)
    windows, tool = ((LIST, "Coming Up"), (WAIT, "The Wait")), (TOOL, "Date")

    def __init__(self, found):
        self.found = found["coming"]
        self.look()
        self.seconds = 2 * max(self.many, 3)
        self.ready()

    def look(self):
        """The ones that aren't out yet."""
        now, seen, self.rows = time.time(), set(), []
        for r in self.found:
            if r["at"] > now and r["what"] in COMING and r["what"] not in seen:
                seen.add(r["what"])
                self.rows.append(r)
        self.rows.sort(key=lambda r: r["at"])
        self.many, self.today = max(len(self.rows), 1), dt.date.fromtimestamp(now)

    def auto(self, t):
        self.look()
        return steps(t, range(self.many), 2)

    def _days(self, n):
        return (dt.date.fromtimestamp(self.rows[min(n, len(self.rows) - 1)]["at"]) - self.today).days if self.rows else 0

    def where(self, at):
        a, b = self._days(int(at)), self._days(int(at) + 1)
        return (a + (b - a) * (at - int(at))) / max(self._days(self.many - 1), 1)

    def says(self, n):
        return f"{self.today + dt.timedelta(self._days(n)):%a, %b %-d}"

    def draw(self, f, at, t, age):
        n = min(round(at), self.many - 1)
        x, y, w, _ = self.LIST
        with pen(f) as d:
            for k, r in enumerate(self.rows[:5]):
                top, picked = y + 21 + k * 44, k == n
                if picked:
                    d.rectangle((x + 1, top, x + w - 2, top + 42), 0)
                words(d, x + 12, top + 7, f"{dt.date.fromtimestamp(r['at']):%b %-d}", font(24, "New York"), int(picked))
                large(d, x + 104, top + 7, COMING[r["what"]][0], w - 110, (24, 18), int(picked), style="bold")
            x, y, w, _ = self.WAIT
            if self.rows:
                days = self._days(n)
                large(d, x + w // 2, y + 124, "Today" if not days else "Tomorrow" if days == 1 else f"{days} days", w - 12, (36, 24), 0, .5, style="bold")
                lines(d, x + w // 2, y + 168, w - 16, COMING[self.rows[n]["what"]][1], font(24, "New York"), 0, 2, align=.5)
            else:
                lines(d, x + w // 2, y + 124, w - 16, "Nothing yet", font(24, "New York"), 0, 2, align=.5)
        art.stamp(f, _watch(t), x + w // 2 - 24, y + 50)


def apps(found):
    """The ones there are numbers for."""
    return [kind(found) for kind, has in ((Work, "unemployment"), (Prices, "cpi"), (Coming, "coming")) if found.get(has)]
