"""Flight Tracker: the flights somebody's waiting for. A clock with flaps counts down to when one leaves, or once it's up, to when it lands; then a map shows
how far along it is, with night where it's night. A click says the rest: the plane, the gate, how high, and who heard it last.

One is posted to an ntfy.sh topic: the date, perhaps the time, the flight, and a note (../ntfybs, or /post on the data service).
How it's followed is in the data service's feeds/tracker.py, and when it pops up is in alarms.py."""
import datetime as dt
import functools
import time

import numpy as np

import art
import effects
import feeds
import icons
import prefs
from paint import ago, black, halo, large, pattern, pen, shape, words
from places import miles
from scenes import reader
from scenes.slides import Slides
from screen import H, W, bayer, font
from world import around, daylight, great_circle

FPS, EACH, MOST = 15, 10, 4
FLAP_W, FLAP_H, FLIP = 48, 78, .22                          # one digit's flap, and how many seconds it takes to fall
SQUAWKS = dict(hijack="Hijack code", radio="Radio failure", emergency="Emergency", medical="Medical flight", fuel="Low on fuel")
TOLD = dict(given="as you said", usual="as it usually does", seen="we saw it", guess="by our own sums", plane="says the plane")


def local(t, offset, form="%-I:%M %p"):
    """A time on the clock on the wall where it's that many seconds ahead of London."""
    return dt.datetime.fromtimestamp(t + offset, dt.timezone.utc).strftime(form)


def called(f):
    return f["note"] or f["flight"]


def course(a, b):
    """Degrees true, setting out from one (lat, lon) to another."""
    p, q, w = np.radians(a[0]), np.radians(b[0]), np.radians(b[1] - a[1])
    return float(np.degrees(np.arctan2(np.sin(w) * np.cos(q), np.cos(p) * np.sin(q) - np.sin(p) * np.cos(q) * np.cos(w))) % 360)


def whereabouts(f, now):
    """(lat, lon, how much of the way it's gone, is it a guess?), or None if it isn't up. If nobody's heard it for a while, it's gone on toward where it's going."""
    p, a, b = f["plane"], f["from"], f["to"]
    if f["state"] != "air" or not p:
        return None
    at, quiet = (p["lat"], p["lon"]), max(now - p["seen"], 0)
    if not b:
        return *at, .5, False
    end, gone = (b["lat"], b["lon"]), miles((a["lat"], a["lon"]), (p["lat"], p["lon"]))
    left = miles(at, end)
    far = max(p["speed_kt"], 250) * 1.15 * quiet / 3600
    if quiet > 60 and left > 5:
        k = min(far / left, .97)
        lon, lat = great_circle(at[::-1], end[::-1], 100)[round(k * 100)]
        at, gone, left = (float(lat), float(lon)), gone + k * left, left * (1 - k)
    return *at, gone / max(gone + left, 1), quiet > 900


def plane(x, y, degrees, s=1.):
    """An airliner from above, nose toward that heading: a mask."""
    half = [(0, -17), (2.4, -13), (2.6, -5), (16, 6), (16, 9), (2.6, 4), (2, 12), (7, 16), (7, 18), (0, 16)]
    a = np.radians(degrees)
    return shape([(x + s * (px * np.cos(a) - py * np.sin(a)), y + s * (px * np.sin(a) + py * np.cos(a))) for px, py in half + [(-px, py) for px, py in half[::-1]]])


@functools.lru_cache(64)
def flap(c):
    """One card with a character on it."""
    f = np.zeros((FLAP_H, FLAP_W), bool)
    with pen(f) as d:
        d.rounded_rectangle((0, 0, FLAP_W - 1, FLAP_H - 1), 6, 1)
        t = font(72, "New York", "bold") if font(72, "New York", "bold").getlength(c) <= FLAP_W - 4 else font(72, "New York")
        words(d, FLAP_W / 2, (FLAP_H - t.line) / 2 + 1, c, t, 0, .5)
        d.line((0, FLAP_H // 2, FLAP_W, FLAP_H // 2), 0, 2)
    return f


def fallen(old, new, k):
    """A flap on its way from one card to the next: the top half of the old one comes down over its bottom half, with the new one's on its back."""
    if old == new or k >= 1:
        return flap(new)
    a, b, m = flap(old), flap(new), FLAP_H // 2
    out = np.vstack([b[:m], a[m:]])
    tall = max(round(abs(np.cos(k * np.pi)) * m), 1)
    if k < .5:
        out[m - tall:m] = a[:m][np.linspace(0, m - 1, tall).astype(int)]
    else:
        out[m:m + tall] = b[m:][np.linspace(0, FLAP_H - m - 1, tall).astype(int)]
    return out


class Tracker(Slides):
    name, fps, EACH, adds = "tracker", FPS, EACH, "flights"
    uses = needs = "tracker",
    bare = staticmethod(lambda: ("No flights tracked", art.bigger(art.original("note")), "Add More"))
    settings = staticmethod(lambda: [prefs.Button("Add More\u2026")])
    box, enter, title = None, "wipe", "Flight Tracker"
    loading = "Fasten your seat belt\u2026", art.bigger(icons.GLOBETROT)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("tracker", sample)
        self.now, self.sample, self.din = time.time(), sample, effects.Din()
        self.some = d["flights"][:MOST]
        if not self.some:
            raise feeds.Nothing
        self.maps, self.pages, slides, self.whose = {}, {}, [], []
        for f in self.some:
            for draw in [self._clock] + [self._map] * bool(f["from"] and f["to"]):
                slides.append(lambda t, draw=draw, f=f: draw(f, t))
                self.whose.append(f)
        self.lay_out(slides)

    def _time(self, t):
        """It's a real clock, so it goes by the real time, and by t within a slide only so that it always moves."""
        return self.now + t if self.sample else time.time()

    # -- the clock --------------------------------------------------------------

    @staticmethod
    def count(f, now):
        """(what the clock's for, when that is or None, big words instead of a clock)."""
        leaves, lands, day = f["departs"], f["arrives"], dt.date.fromisoformat(f["date"])
        if f["state"] == "landed":
            return "", None, "Landed"
        if f["state"] == "air":
            return ("lands in", lands, "") if lands and lands > now else ("any minute now", None, "Landing")
        if leaves and leaves > now:
            return "leaves in", leaves, ""
        if leaves:
            return f"{round((now - leaves) / 60)} minutes late" if now - leaves > 900 else "any minute now", None, "Leaving"
        away = (day - dt.date.fromtimestamp(now)).days
        return ("leaves in", None, f"{away} days") if away > 1 else ("leaves", None, "Tomorrow" if away == 1 else "Today")

    @staticmethod
    def digits(left):
        """[(two digits, what they're of)] for a clock with that many seconds to go: the four, or fewer, that matter."""
        s = max(int(left), 0)
        parts = [(s // 86400, "days"), (s // 3600 % 24, "hours"), (s // 60 % 60, "min"), (s % 60, "sec")]
        if parts[0][0] > 99:
            return [(str(parts[0][0]), "days"), (f"{parts[1][0]:02}", "hours")]
        return [(f"{n:02}", name) for n, name in parts[0 if s >= 86400 else 1:]]

    def _clock(self, f, t):
        now, g = self._time(t), black()
        what, then, instead = self.count(f, now)
        trouble = f["trouble"]
        with pen(g) as d:
            large(d, W // 2, 4, called(f), W - 20, (48, 36, 24), align=.5, style="bold")
            if trouble:
                what = SQUAWKS.get(trouble, "Trouble")
                if t % 1 < .6:
                    d.rectangle((56, 60, W - 57, 94), 1)
                words(d, W // 2, 62, what, font(24, "New York", "bold"), int(t % 1 >= .6), .5)
            else:
                words(d, W // 2, 62, what, font(24, "New York"), 1, .5)
        if then:
            left = then - now
            was = dict((name, n) for n, name in self.digits(left + 1))
            some, k = self.digits(left), (1 - left % 1) / FLIP
            many = sum(a != b for n, name in some for a, b in zip(was.get(name, n), n))
            self.din.step(f["id"], int(left), "Flaps" if many > 1 else "Flap")
            wide = sum(len(n) * (FLAP_W + 3) for n, _ in some) + 18 * (len(some) - 1)
            x = (W - wide) // 2
            for n, name in some:
                x0, old = x, was.get(name, n)
                for a, b in zip(old if len(old) == len(n) else n, n):
                    g[98:98 + FLAP_H, x:x + FLAP_W] = fallen(a, b, k)
                    x += FLAP_W + 3
                with pen(g) as d:
                    words(d, (x0 + x - 3) // 2, 178, name if int(n) != 1 or name in ("min", "sec") else name[:-1], font(24, "New York"), 1, .5)
                x += 18
        else:
            with pen(g) as d:
                large(d, W // 2, 104, instead, W - 20, (72, 48), align=.5, style="bold")
        self._route(g, f, now, t)
        return g

    def _route(self, g, f, now, t):
        """Along the bottom: from where to where, when by the clocks there, and the plane as far along as it is."""
        a, b, y = f["from"], f["to"], 236
        with pen(g) as d:
            if not (a and b):
                large(d, W // 2, y + 10, f"{f['airline']} {f['flight']}".strip(), W - 20, (36, 24), align=.5)
                words(d, W // 2, y + 60, f"{dt.date.fromisoformat(f['date']):%A, %B %-d}", font(24, "New York"), 1, .5)
                return
            big, small = font(48, "New York", "bold"), font(24, "New York")
            x0, x1 = words(d, 10, y - 8, a["code"], big) + 14, W - 10 - big.getlength(b["code"]) - 14
            words(d, W - 10, y - 8, b["code"], big, 1, 1)
            at = whereabouts(f, now)
            k = 1. if f["state"] == "landed" else at[2] if at else 0.
            px = x0 + 14 + (x1 - x0 - 28) * k
            for x in range(int(x0), int(x1), 8):
                if x < px - 20:
                    d.rectangle((x, y + 19, x + 8, y + 20), 1)
                elif x > px + 20:
                    d.rectangle((x, y + 19, x + 1, y + 20), 1)
            on = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).date()
            for side, s, when in ((0, a, f["departs"]), (1, b, f["arrives"])):
                x = (10, W - 10)[side]
                large(d, x, y + 46, s["city"], W // 2 - 16, (24, 18), align=side)
                if when:
                    day = on(when + s["utc_offset_s"]) != on(now + s["utc_offset_s"])
                    words(d, x, y + 74, local(when, s["utc_offset_s"], ("%b %-d, " if when - now > 5 * 86400 else "%a ") * day + "%-I:%M %p"), small, 1, side)
                elif not side:
                    words(d, x, y + 74, f"{dt.date.fromisoformat(f['date']):%a, %b %-d}", small)
            words(d, W // 2, y + 46 if len(a["city"] + b["city"]) < 22 else y - 30, f["flight"], small, 1, .5)
        g[plane(px, y + 20 + (1.5 * np.sin(t * 3) if at else 0), 90)] = True

    # -- the map ----------------------------------------------------------------

    def _still(self, f):
        """The map under it all, with night on it. The sun doesn't move much while we look."""
        if f["id"] not in self.maps:
            ends = [(s["lon"], s["lat"]) for s in (f["from"], f["to"])]
            way = great_circle(*ends, 120)
            m = around((0, 0, W, H - 40), way, 6)
            sun = daylight(m, self.now)
            g = m.land & bayer(np.where(sun > 0, .5, .14)) | m.coast
            line = black()
            for run in m.track(way):
                with pen(line) as d:
                    for k in range(0, len(run) - 1, 2):
                        d.line([run[k], run[k + 1]], 1, 2)
            halo(g, line, 1)
            self.maps[f["id"]] = m, g
        return self.maps[f["id"]]

    def _map(self, f, t):
        now, (m, still) = self._time(t), self._still(f)
        g, at, a, b = still.copy(), whereabouts(f, now), f["from"], f["to"]
        if at:                                              # the way it's really come, as far as anyone heard
            done = [(a["lon"], a["lat"]), *[(p[2], p[1]) for p in f["path"]], (at[1], at[0])]
            line = black()
            for run in m.track([q for u, v in zip(done, done[1:]) for q in great_circle(u, v, 12)]):
                with pen(line) as d:
                    d.line(run, 1, 3)
            halo(g, line, 2)
        over = black()
        spots = [m.at(s["lon"], s["lat"]) for s in (a, b)]
        with pen(over) as d:
            big = font(36, "New York", "bold")
            for (x, y), s, other in zip(spots, (a, b), spots[::-1]):
                r = 5
                d.ellipse((x - r, y - r, x + r, y + r), 1)
                wide = big.getlength(s["code"])
                up = y - 48 if y > 60 and y <= other[1] or y > H - 100 else y + 8
                words(d, min(max(x, wide / 2 + 6), W - wide / 2 - 6), up, s["code"], big, 1, .5)
        halo(g, over, 3)
        if at or f["state"] in ("ground", "waiting"):
            x, y = m.at(at[1], at[0]) if at else spots[0]
            ahead = course(at[:2], (b["lat"], b["lon"])) if at and (at[3] or f["plane"]["track_deg"] is None) else f["plane"]["track_deg"] if at else course((a["lat"], a["lon"]), (b["lat"], b["lon"]))
            if at:
                jet = plane(x, y, ahead, 1.35)
                halo(g, jet, 3)
                with pen(g) as d:
                    r = 24 + (t * 14) % 16
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1, 1)
        with pen(g) as d:
            d.rectangle((0, H - 40, W, H), 1)
            d.line((0, H - 40, W, H - 40), 0, 1)
            large(d, W // 2, H - 35, self._said(f, at, t), W - 16, (24, 18), 0, .5)
        return g

    def _said(self, f, at, t):
        """What goes under the map: a fact at a time."""
        a, b, p = f["from"], f["to"], f["plane"]
        far = miles((a["lat"], a["lon"]), (b["lat"], b["lon"]))
        if f["state"] == "landed":
            return f"Down after {far:,.0f} miles" if not f["elsewhere"] else "It came down somewhere else"
        if not at:
            return f"{a['city']} to {b['city']}, {far:,.0f} miles"
        left = miles(at[:2], (b["lat"], b["lon"]))
        said = [f"{left:,.0f} miles to {b['city']}", f"Last heard {ago(p['seen'], self._time(t))}" if at[3] else f"{p['altitude_ft']:,} feet, {p['speed_kt'] * 1.15:.0f} miles an hour"]
        return said[int(t / (EACH / 2)) % 2]

    # -- by hand ----------------------------------------------------------------

    def more(self, n, age):
        """Everything we know about one."""
        f, now = self.whose[n], self._time(age)
        a, b, p = f["from"], f["to"], f["plane"]
        when = lambda t, s: f"{local(t, s['utc_offset_s'], '%A, %b %-d, %-I:%M %p')} in {s['city']}"
        rows = []
        if f["trouble"]:
            rows.append(f"Trouble: {SQUAWKS.get(f['trouble'], 'it says something is wrong')}" + (f", squawking {p['squawk']}." if p and p["squawk"] else "."))
        if f.get("diverted") or f["elsewhere"]:
            rows.append(f"It\u2019s not going to {b['city']} after all." if b else "It\u2019s not going where it was going.")
        if a and f["departs"]:
            rows.append(f"{'Left' if f['state'] in ('air', 'landed') else 'Leaves'}: {when(f['departs'], a)}, {TOLD[f['departs_how']]}.")
        elif a:
            rows.append(f"Leaves: {dt.date.fromisoformat(f['date']):%A, %B %-d}, from {a['city']}. Nobody\u2019s told us when. We\u2019ll see when it goes on the days before.")
        if b and f["arrives"]:
            rows.append(f"{'Landed' if f['state'] == 'landed' else 'Lands'}: {when(f['arrives'], b)}, {TOLD[f['arrives_how']]}.")
        if f["gate"] or f["runway"]:
            rows.append(", ".join(filter(None, (f["gate"] and f"Gate {f['gate']}", f["runway"] and f"runway {f['runway']}"))) + ".")
        late = {e["code"]: e for e in feeds.airport_delays([s["code"] for s in (a, b) if s], self.sample)}
        rows += [f"{s['city']} airport: {late[s['code']]['what'].lower()}. {late[s['code']]['why']}" for s in (a, b) if s and s["code"] in late]
        if p:
            rows.append(f"The plane: {' '.join(filter(None, (p['type'], p['tail'])))}.")
            if f["state"] == "air":
                rows.append(f"{p['altitude_ft']:,} feet up, at {p['speed_kt'] * 1.15:.0f} miles an hour" + (f", {'climbing' if p['climb_fpm'] > 0 else 'coming down'}" if abs(p["climb_fpm"]) > 400 else "") + ".")
            rows.append(f"Last heard {ago(p['seen'], now)}." + (" Over an ocean, nobody\u2019s listening." if f["state"] == "air" and now - p["seen"] > 1200 else ""))
        if not a:
            rows.append("We don\u2019t know where it goes. It isn\u2019t on anybody\u2019s list.")
        rows.append("")
        rows.append("Heard by people with antennas: adsb.fi, adsb.lol and Airframes.")
        was, said = self.pages.get(n, (None, None))
        if said != rows:                                    # some of it changes while somebody's reading
            page = reader.Page(self.title, called(f), " ".join(filter(None, (f["airline"], f["flight"]))), rows)
            if was:
                page.scroll.follow(was.scroll)
            self.pages[n] = page, rows
        return reader.show(self, self.pages[n][0], age)
