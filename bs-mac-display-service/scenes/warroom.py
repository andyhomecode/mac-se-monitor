"""The War Room: the big board from a movie of 1983, with real planes and ships on it. Everything's drawn with lines, on a globe that turns.

Where there's trouble, from the news of the day. Where the aircraft carriers are, one at a time. The planes a war would be run from, the
tankers and the spy planes. Whether military planes have gone quiet, which may matter more than a crowd. And what one website guesses the
DEFCON level is: the real one's a secret."""
import datetime as dt
import time

import numpy as np

import effects
import feeds
import prefs
import tank
from paint import black, pattern, pen
from screen import H, W
from vector import Globe, on_sphere, width, wrapped
from vector import write as put

FPS, EACH, MOVE = 15, 8, 1.6                                # seconds for each page, and to swing round to it
LEFT, EDGE = 14, 232                                        # where words start, and where the globe's side does
MOST = 2                                                    # carriers, each with a page of its own
SPOTS, SKY = 6, 214                                         # places with trouble, the same. SKY: how much of the board the globe gets there, with the words under it
FEW = ("command", "Command planes"), ("tankers", "Tankers"), ("watchers", "Spy planes")
NAMES = {5: ("Fade Out", "Normal peacetime"), 4: ("Double Take", "Watching closer"), 3: ("Round House", "Air Force ready in 15 minutes"), 2: ("Fast Pace", "Forces ready in 6 hours"), 1: ("Cocked Pistol", "Nuclear war is near")}
WHISKER, AIMED, BLINK = .38, 5, .45                         # how far planes stand off the globe, how many crosshairs at once, and seconds on or off
RIDGES = 6                                                  # days of military planes, one behind another


def number(v):
    return f"{v:,.0f}" if float(v).is_integer() or abs(v) >= 10 else f"{v:.1f}"


_typing = []                                                # is something in this picture still being written?


def write(d, x, y, text, *how, most=None, **more):
    if most is not None and 0 < most < len(text):           # one that hasn't begun is a pause
        _typing.append(text)
    put(d, x, y, text, *how, most=most, **more)


class WarRoom:
    name, fps = "warroom", FPS
    short = property(lambda self: [k for what in (self._defcon, self._spot, self._status) for k, (draw, _) in enumerate(self.pages) if draw == what])
    uses, needs = ("flying", "carriers", "defcon", "flashpoints"), ("flying",)
    box, enter, title = None, "iris", "War Room"
    intro = tank.drive, tank.LONG

    def __init__(self, sample=False, when=None):
        self.d, at, _ = feeds.facts("flying", sample)
        self.at, self.now = dt.datetime.fromtimestamp(at), time.time()
        self.carriers = (feeds.maybe("carriers", sample) or {}).get("carriers", [])
        self.defcon, self.din = feeds.maybe("defcon", sample), effects.Din()
        self.wrote = None, 0                                # the page that was last being written on, and when
        self.fresh = False                                  # for the show: is there something new to keep?
        newest = max((c["seen"] for c in self.carriers), default=0)
        self.at_sea = [c for c in self.carriers if not c["in_port"] and newest - c["seen"] < 15 * 86400]
        some = self.at_sea[:MOST]
        self.spots = [s for s in (feeds.maybe("flashpoints", sample) or {}).get("spots", ()) if s.get("title")][:SPOTS]
        self.jets = [(on_sphere(lon, lat), lon, lat, n) for lat, lon, n in self.d["places"]]
        self.pages = [(self._status, None)] + [(self._spot, s) for s in self.spots] + [(self._carrier, c) for c in some] + [(self._few, k) for k in FEW] + [(self._quiet, None)]
        if self.defcon:
            self.pages += [(self._defcon, None)]
        self.seconds = EACH * len(self.pages)
        self.frames = FPS * self.seconds

    # -- the globe --------------------------------------------------------------

    def _globe(self, f, lon, lat, r, t, planes=(), ships=True, jets=False, aim=False):
        """The right side of the board. Returns the globe, to find places on."""
        g, side = Globe(lon, lat, r, (EDGE + W) // 2, H // 2), black()
        with pen(side) as d:
            g.draw(d)
            if jets:                                        # a pin for each square with jets in it, as tall as there are many
                for _, a, b, n in self.jets:
                    x, y, seen = g.at(a, b)
                    if seen:
                        u, v, _ = g.at(a, b, 1 + min(.04 + n * .012, .5))
                        d.line((x, y, u, v), 1, 2)
            spots = [(g.at(p["lon"], p["lat"]), g.at(p["lon"], p["lat"], 1 + (WHISKER if aim else .22))) for p in planes]
            spots = [(a[:2], b[:2]) for a, b in spots if a[2]]
            teams = max(-(-len(spots) // AIMED), 1)         # with a crowd of them, they take turns to stand out
            up = [aim and n % teams == int(t / BLINK / 2) % teams for n in range(len(spots))]
            spots, up = [[v[k] for k in sorted(range(len(up)), key=lambda k: up[k])] for v in (spots, up)]              # those on top
            for n, ((x, y), (u, v)) in enumerate(spots):    # a long whisker, with the plane at the end of it
                d.line((x, y, u, v), 0, 7 if up[n] else 4); d.line((x, y, u, v), 1, 3 if up[n] else 1 if aim else 2)
            for n, (_, (u, v)) in enumerate(spots):
                if up[n] and t / BLINK % 2 < 1.4:
                    for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        d.line((u + a * 12, v + b * 12, u + a * 25, v + b * 25), 0, 7); d.line((u + a * 12, v + b * 12, u + a * 25, v + b * 25), 1, 3)
                    d.ellipse((u - 17, v - 17, u + 17, v + 17), None, 1, 2)
                q = 1.3 if up[n] else .6 if aim else 1
                d.polygon([(u, v - 9 * q), (u + 8 * q, v + 6 * q), (u, v + 2 * q), (u - 8 * q, v + 6 * q)], 1, 0)
            if ships:
                for c in self.at_sea:
                    x, y, seen = g.at(c["lon"], c["lat"])
                    if seen:
                        d.rectangle((x - 6, y - 6, x + 6, y + 6), 0, 1, 3)
        side[:, :EDGE] = False
        side[:, EDGE] = True
        f |= side
        return g

    def _board(self, d, title, t):
        """The lines at the top of the left side."""
        for n, line in enumerate(wrapped(title, 20, EDGE - LEFT - 6)):
            write(d, LEFT, 16 + n * 30, line, 20, most=int(t * 24))
        d.line((LEFT, 24 + (n + 1) * 30 - 8, EDGE - 14, 24 + (n + 1) * 30 - 8), 1, 2)
        return 24 + (n + 1) * 30 + 8

    # -- the pages --------------------------------------------------------------

    def _status(self, _, t, age):
        f = black()
        self._globe(f, -112 + age * 5, 28, 128, t, self.d.get("few", ()), jets=True)
        with pen(f) as d:
            y = self._board(d, "Big Board", age)
            rows = [("Jets", self.d["business"]["now"]), ("Military", self.d["military"]["now"])] + [("Carriers", len(self.at_sea))] * bool(self.carriers) + [("Command", self.d["command"]["now"])] * ("command" in self.d)
            for n, (what, many) in enumerate(rows):
                if age > .5 + n * .4:
                    write(d, LEFT, y + 6 + n * 46, what, 18)
                    write(d, EDGE - 14, y + 6 + n * 46, number(many), 18, align=1)
            write(d, LEFT, H - 34, f"{self.at:%a %H:%M}", 18)
        return f

    def _carrier(self, c, t, age, before=None):
        f = black()
        go = min(age / MOVE, 1)
        go = go * go * (3 - 2 * go)
        lon0, lat0 = before or (c["lon"] - 90, 20)
        lon = lon0 + ((c["lon"] - lon0 + 180) % 360 - 180) * go
        g = self._globe(f, lon, lat0 + (c["lat"] - lat0) * go, 128 + 190 * go, t)
        with pen(f) as d:
            y = self._board(d, f"CVN-{c['number']}", age)
            for n, line in enumerate(wrapped(c["name"], 24 if len(c["name"]) < 9 else 20, 400)):
                write(d, LEFT, y + 4, line, 24 if len(c["name"]) < 9 else 20, most=int(max(age - .4, 0) * 20))
            y += 46
            tall = 18 if all(width(w, 18) < EDGE - LEFT - 10 for w in c["where"].split()) else 16
            for n, line in enumerate(wrapped(c["where"], tall, EDGE - LEFT - 10)):
                write(d, LEFT, y + n * 28, line, tall, most=int(max(age - .8 - n * .4, 0) * 20))
            y += (n + 1) * 28 + 14
            if c.get("was") and c.get("moved") and age > 2:
                write(d, LEFT, y, "Was in", 18)
                tall = 18 if all(width(w, 18) < EDGE - LEFT - 10 for w in c["was"].split()) else 16
                for n, line in enumerate(wrapped(c["was"], tall, EDGE - LEFT - 10)):
                    write(d, LEFT, y + 28 + n * 28, line, tall)
            write(d, LEFT, H - 34, f"As of {dt.datetime.fromtimestamp(c['seen']):%b %-d}", 18)
            x, y, seen = g.at(c["lon"], c["lat"])
            if seen:                                        # locked on
                q = 16 + 90 * max(1 - max(age - .8, 0) / 1.2, 0)
                if age < 2 or t * 2 % 1 < .7:
                    for a in (-1, 1):
                        for b in (-1, 1):
                            d.line([(x + a * q, y + b * (q - 9)), (x + a * q, y + b * q), (x + a * (q - 9), y + b * q)], 1, 3)
                d.line((max(x - q - 200, EDGE), y, x - q, y), 1, 1); d.line((x + q, y, W, y), 1, 1); d.line((x, 0, x, y - q), 1, 1); d.line((x, y + q, x, H), 1, 1)
        return f

    def _few(self, which, t, age):
        kind, name = which
        f, k = black(), self.d.get(kind) or dict(now=0, usual=None, over=None)
        planes = [p for p in self.d.get("few", ()) if p["kind"] == kind]
        middle = planes[0]["lon"] if planes else -95
        self._globe(f, middle - 36 + age * 9, 13, 116, t, planes, ships=False, aim=True)     # from low down, so the whiskers stand up
        with pen(f) as d:
            y = self._board(d, name, age)
            write(d, LEFT, y + 8, number(k["now"]), 60, wide=4)
            write(d, LEFT, y + 84, "in the air", 18, most=int(age * 20))
            if k["usual"] is not None:
                write(d, LEFT, y + 116, f"Usually {number(round(k['usual']) if k['usual'] >= 1 else k['usual'])}", 18, most=int(max(age - .5, 0) * 20))
            types = sorted({p["type"] for p in planes}, key=lambda n: -sum(p["type"] == n for p in planes))
            if types:
                write(d, LEFT, H - 34, types[0], 18)
        return f

    def _quiet(self, _, t, age):
        """The last days of military planes as mountains, today in front, and whether they've gone quiet."""
        f, k = black(), self.d["military"]
        v = [np.nan if x is None else x for x in self.d["hours"]["military"][-24 * RIDGES:]]
        v = np.array([np.nan] * (24 * RIDGES - len(v)) + v, float).reshape(RIDGES, 24)
        most = np.nanmax(v) if (~np.isnan(v)).any() else 1
        sway = 10 * np.sin(age * .6)
        with pen(f) as d:
            for day in range(RIDGES):
                near = (day + 1) / RIDGES                    # 1 is today
                if age < (RIDGES - 1 - day) * .12:
                    continue
                left, right = 130 - 96 * near + sway * (1 - near), 382 + 96 * near + sway * (1 - near)
                y = 170 + 120 * near
                ok = np.flatnonzero(~np.isnan(v[day]))
                if len(ok) < 2:
                    continue
                pts = [(left + (right - left) * h / 23, y - 88 * (.55 + .45 * near) * v[day, h] / most * min(age / 1.2, 1)) for h in ok]
                d.polygon([(pts[0][0], y), *pts, (pts[-1][0], y)], 0)
                for (a, b) in pts[::3]:
                    d.line((a, b, a, y), 1, 1)
                d.line([(left, y), (right, y)], 1, 1)
                d.line(pts, 1, 3 if day == RIDGES - 1 else 1)
            write(d, LEFT, 14, "Military planes", 20, most=int(age * 24))
            write(d, W - 14, 14, number(k["now"]), 20, align=1)
            quiet = k.get("quiet")
            says = "Gone dark?" if quiet == 5 else "Very quiet" if quiet == 4 else "Still learning" if k["over"] is None else "Not dark"
            if quiet != 5 or t * 2 % 1 < .7:
                write(d, LEFT, 48, says, 30, wide=3, most=int(max(age - .5, 0) * 16))
            if k["over"] is not None:
                write(d, LEFT, 96, f"{abs(k['over']):,} {'more' if k['over'] >= 0 else 'fewer'} than usual", 18, most=int(max(age - 1, 0) * 24))
            write(d, W // 2, H - 30, f"{RIDGES} days, today in front", 18, align=.5)
        return f

    def _defcon(self, _, t, age):
        f, level, was = black(), self.defcon["level"], prefs.get(self.name, "level")
        if self.din.on and was != level:                    # not what it was when somebody last looked
            prefs.put(self.name, "level", level)
            self.fresh = True
            if was:
                self.din.play("Klaxon")
        for n in range(1, 6):                               # the sign on the wall
            y, on = 14 + (n - 1) * 63, n == level
            tall = 54
            if on and (age > 1.2 or age * 6 % 1 < .5):
                f[y:y + tall, 14:106] = True
            elif not on:
                f[y + 3:y + tall - 3, 17:103] = pattern(.12)[y + 3:y + tall - 3, 17:103]
            with pen(f) as d:
                d.rectangle((14, y, 105, y + tall - 1), None, 1, 2)
                if on:
                    write(d, 60, y + 11, str(n), 32, 0 if f[y + 5, 20] else 1, 4, .5)
                else:
                    d.rectangle((44, y + 8, 76, y + tall - 9), 0); write(d, 60, y + 13, str(n), 28, 1, 2, .5)
        name, means = NAMES[level]
        with pen(f) as d:
            write(d, 128, 18, f"DEFCON {level}", 42, wide=4)
            write(d, 128, 88, name, 26, wide=3, most=int(max(age - .6, 0) * 18))
            for n, line in enumerate(wrapped(means, 20, W - 142)):
                write(d, 128, 142 + n * 32, line, 20, most=int(max(age - 1.4 - n, 0) * 24))
        return f

    def _spot(self, s, t, age, before=None):
        """Somewhere with trouble: the globe swings round to it and closes in, and what happened comes in under it."""
        f = black()
        go = min(age / MOVE, 1)
        go = go * go * (3 - 2 * go)
        lon0, lat0 = before or (s["lon"] - 90, 20)
        lon = lon0 + ((s["lon"] - lon0 + 180) % 360 - 180) * go
        g = Globe(lon, lat0 + (s["lat"] - lat0) * go, 104 + 226 * go, 336, SKY // 2)
        with pen(f) as d:
            g.draw(d)
            x, y, seen = g.at(s["lon"], s["lat"])
            if seen:                                        # rings going out from it, and the crosshairs
                for k in range(3):
                    r = 10 + (age * 26 + k * 22) % 66
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3 if r < 40 else 2)
                d.ellipse((x - 6, y - 6, x + 6, y + 6), 1, 0)
                q = 78 + 60 * max(1 - max(age - .8, 0) / 1.2, 0)
                for a in (-1, 1):
                    d.line((x + a * q, y, x + a * 400, y), 1, 1); d.line((x, y + a * q, x, y + a * 400), 1, 1)
            tall = next((n for n in (30, 26, 22, 18) if width(s["place"], n) <= W // 2), 16)
            d.rectangle((0, 0, LEFT + width(s["place"], tall) + 14, 24 + tall), 0)
            write(d, LEFT, 14, s["place"], tall, wide=4, most=int(age * 20))
            old = max(self.now - s["time"], 0) / 3600
            told = f"{old * 60:.0f} min ago" if old < 1 else f"{old:.0f} h ago" if old < 36 else f"{old / 24:.0f} days ago"
            more = s.get("papers", 1) - 1
            paper = s["paper"] + f" and {more} more" * (more > 0)
            if age > 1:
                d.rectangle((0, SKY - 62, LEFT + max(width(told, 18), width(paper, 18)) + 12, SKY), 0)
                write(d, LEFT, SKY - 58, told, 18); write(d, LEFT, SKY - 28, paper, 18)
            d.rectangle((0, SKY, W, H), 0); d.line((0, SKY, W, SKY), 1, 2)
            room, text = W - 2 * LEFT, s["title"]
            tall = next((n for n in (24, 22, 20, 18) if len(wrapped(text, n, room)) * (n + 11) <= H - SKY - 12), 18)
            rows = wrapped(text, tall, room)
            most = (H - SKY - 12) // (tall + 11)
            if len(rows) > most:
                rows = rows[:most]
                rows[-1] = rows[-1][:int(room / (5.7 * tall / 6)) - 3].rstrip(" ,") + "..."
            left = int(max(age - .8, 0) * 40)
            for n, line in enumerate(rows):
                write(d, LEFT, SKY + 14 + n * (tall + 11), line, tall, most=max(left, 0))
                left -= len(line)
        return f

    def _draw(self, n, t, age):
        draw, what = self.pages[n]
        last = self.pages[n - 1][1] if n > 1 and draw in (self._carrier, self._spot) else None
        _typing.clear()
        f = draw(what, t, age, (last["lon"], last["lat"])) if last else draw(what, t, age)
        if _typing:
            self.wrote = n, age
        page, then = self.wrote                             # a picture more, so it doesn't stutter from one line to the next
        self.din.loop = "Chatter" if page == n and 0 <= age - then < 1.5 / FPS else ""
        return f

    def frame(self, i):
        n, k = divmod(i % self.frames, FPS * EACH)
        return self._draw(n, i / FPS, k / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return i // (FPS * EACH)

    def pick(self, n, opened, t, age):
        return self._draw(n, t, age)
