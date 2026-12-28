"""The airliners coming and going at New York's airports, on an air traffic controller's scope, lettered like the War Room's big board.

First the whole region, then the arrow drags a box around LaGuardia, Kennedy and Newark in turn, and the scope zooms in. There it goes through the
airliners on their way in or out, one at a time: whose it is, where from or where to, and how high. Only those under 10,000 feet, each with
a tail, the last few miles it really flew. An airport with nobody near it is left out, and late at night, when there's hardly anybody
under 10,000 feet, the ones higher up count too.

The data service gives each plane's position, speed and heading. From there they fly straight on, and each one only moves when the beam
passes over it, as on a real scope.

The wheel picks a plane from the scope that's up, the whole region or one airport, and says who it is. A click opens its details, and the
cockpit's printer starts."""
import copy
import datetime as dt
import itertools
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw

import antenna
import art
import cockpit
import effects
import feeds
import macui
import transitions
import world
from paint import pen
from scenes.gazette import plain
from vector import width, wrapped, write
from screen import DATA, H, W, bayer, bits, canvas

LON, LAT = -73.93, 40.74                                    # the middle: between LaGuardia and Newark
MILE, CLOSER = 5.6, 2.6                                     # pixels per nautical mile, and how many times bigger that is up close
LEFT, EDGE = 12, 204                                        # where the words start, and the scope
CX, CY, ROOM = (EDGE + W) // 2, H // 2, EDGE - 2 * 12
LOW, FEW = 10000, 4                                         # feet. With fewer planes than this under it, the higher ones count too
BEHIND, TRAIL = {False: 6.6, True: 6}, 120                   # miles of tail behind a plane, from afar and up close. TRAIL: seconds of one nobody's followed
TURN = 5                                                    # seconds for the beam to go round
TAIL = np.radians(50)                                       # how far the glow trails behind it
TOUR = (("LGA", "LaGuardia"), ("JFK", "Kennedy"), ("EWR", "Newark"))
EMERGENCY = {"7500": "Hijacked", "7600": "Radio out", "7700": "Emergency"}
FPS, HANDS = 15, 60                                         # HANDS: seconds the planes go on for somebody at the wheel
# One leg of the tour, in frames: the region, the arrow, dragging the box, zooming in, the airport and some of its planes, zooming out.
ZOOM = 7 + transitions.TRAIL
FIRST, LOOK, REACH, DRAG = 7 * FPS, 3 * FPS, 12, 14         # FIRST: the first look at the region is longer
COUNT, EACH, MOST = 5 * FPS, 5 * FPS, 4                     # how many are landing and leaving, then a few of them


# What to call an airplane, by the start of its type code
MAKES = (("B73", "Boeing 737"), ("B3", "Boeing 737"), ("B74", "Boeing 747"), ("B75", "Boeing 757"), ("B76", "Boeing 767"), ("B77", "Boeing 777"), ("B78", "Boeing 787"),
         ("BCS", "Airbus A220"), ("A19", "Airbus A319"), ("A20", "Airbus A320"), ("A21", "Airbus A321"), ("A31", "Airbus A31"), ("A32", "Airbus A32"), ("A33", "Airbus A330"),
         ("A35", "Airbus A350"), ("A38", "Airbus A380"), ("E17", "Embraer 170"), ("E75", "Embraer 175"), ("E19", "Embraer 190"), ("CRJ", "Canadair jet"))


def make(code):
    """"B738" is a Boeing 737. Empty if we don't know."""
    name = next((n for start, n in MAKES if code.startswith(start)), "")
    return name + code[3] if name in ("Airbus A31", "Airbus A32") else name


def fit(text, tall=18):
    """How tall a line's letters can be, so its longest word fits beside the scope."""
    return next((n for n in range(tall, 11, -1) if all(width(w, n) <= ROOM for w in text.split())), 11)


class View:
    """A piece of the sky at one scale, for one stretch of time: its map, and the planes to show."""

    title = "New York"

    def __init__(self, lon, lat, mile, start, end):
        self.lon, self.lat, self.mile, self.start, self.end = lon, lat, mile, start, end

    def xy(self, lon, lat):
        return CX + (lon - self.lon) * 60 * np.cos(np.radians(LAT)) * self.mile, CY - (lat - self.lat) * 60 * self.mile


class ATC:
    name, fps = "atc", FPS
    seconds = 90                                            # about, with all three airports
    too_open, too_for = True, 15
    uses, needs = ("traffic", "airport_delays"), ("traffic",)
    nothing = "nobody is flying around New York right now."
    box, enter, title = None, "iris", "ATC"
    intro = antenna.ping, antenna.LONG

    def __init__(self, sample=False, when=None):
        self.sample, sky, self.din = sample, feeds.traffic(sample), effects.Din()
        self.sky, self.now = sky["planes"], sky["time"].timestamp()
        with open(os.path.join(DATA, "newyork.json")) as f:
            self.data = json.load(f)
        gy, gx = np.mgrid[0:H, 0:W]
        self.bearing = np.arctan2(gx - CX, CY - gy) % (2 * np.pi)       # clockwise from north
        self.scope = gx > EDGE
        delays = {e["code"]: plain(e["what"]) for e in feeds.airport_delays([code for code, _ in TOUR], sample)}

        ends = {code: np.array([r[2:] for r in self.data["runways"] if r[0] == code]).reshape(-1, 2).mean(0) for code, _ in TOUR}
        found = []
        for code, name in TOUR:                             # who's near each airport. Where they'll be by then hardly matters for that
            v = View(*ends[code], MILE * CLOSER, 0, 60)
            planes = [p for p in self._airliners(v, True) if self._route(p, code)]
            if planes or code in delays:
                found.append((code, name))
        self.tour, self.region, self.close, self.boxes, self.legs, at = found, [], [], [], [], 0
        self.busy = dict.fromkeys(dict(TOUR), 0)
        for k, (code, name) in enumerate(found):
            look = (LOOK if k else FIRST) + REACH + DRAG    # frames until it zooms in
            v = View(*ends[code], MILE * CLOSER, (at + look) / FPS, 0)
            v.end = v.start + (2 * ZOOM + COUNT + 2 * EACH) / FPS                  # near enough, to see who's there
            v.planes = [p for p in self._airliners(v, True) if self._route(p, code)]
            v.shown = sorted(v.planes, key=lambda p: (not p["alarm"], not p["place"], p["alt"]))[:MOST]
            stay = COUNT + EACH * len(v.shown)
            v.end = v.start + (2 * ZOOM + stay) / FPS
            v.title, v.trouble = name, delays.get(code)
            v.landing = sum(self._coming(p) for p in v.planes)
            self.busy[code] = len(v.planes)
            self._map(v)
            self.close.append(v)
            r = self._region(self.close[k - 1].end - ZOOM / FPS if k else 0, v.start + ZOOM / FPS)
            x, y = r.xy(v.lon, v.lat)
            w, h = (W - EDGE) / CLOSER, H / CLOSER
            self.boxes.append((round(x - w / 2), round(y - h / 2), round(w), round(h)))
            self.legs.append((at, look, stay))
            at += look + 2 * ZOOM + stay
        self.frames = at + (LOOK if found else FIRST + LOOK)
        self.seconds = self.frames / FPS
        self._region(self.close[-1].end - ZOOM / FPS if self.close else 0, self.seconds)       # as the tour ends

    @staticmethod
    def _coming(p):
        """Is it landing here, not leaving?"""
        return p["place"].startswith("from") or not p["place"] and p["way"] != "up"

    def _region(self, start, end):
        v = View(LON, LAT, MILE, start, end)
        v.planes = self._airliners(v)
        self._map(v)
        self.region.append(v)
        return v

    def _airliners(self, v, near=False):
        """The airliners on a view that are low enough to be using the airports. If that's hardly anybody, all of them."""
        every = [p for p in map(lambda p: self._plane(p, v), self.sky) if p and re.fullmatch(r"[A-Z]{3}\d\w*", p["name"])]
        low = [p for p in every if p["alt"] < LOW]
        return low if near or len(low) >= FEW else every

    @staticmethod
    def _last(p, t):
        """When the beam last passed over a plane."""
        x, y, turn = p["x"] + p["dx"] * t, p["y"] + p["dy"] * t, t / TURN
        at = np.arctan2(x - CX, CY - y) / (2 * np.pi)
        return max(t - (turn - at) % 1 * TURN, 0)

    def _plane(self, p, v):
        """A plane as this view shows it, or None if it's outside halfway through."""
        x, y = v.xy(p["lon"], p["lat"])
        per_second = p["knots"] / 3600 * v.mile
        dx, dy = per_second * np.sin(np.radians(p["track"])), -per_second * np.cos(np.radians(p["track"]))
        x, y = x + dx * p["age"], y + dy * p["age"]
        half = (v.start + v.end) / 2
        mx, my = x + dx * half, y + dy * half
        if not (EDGE + 8 < mx < W - 8 and 8 < my < H - 8):
            return None
        way = "up" if p["climb"] > 300 else "down" if p["climb"] < -300 else ""
        return dict(id=p["id"], x=x, y=y, dx=dx, dy=dy, path=p["path"], type=p["type"], alt=p["alt"], city="", way=way, spots=p["spots"], knots=p["knots"], track=p["track"],
                    vfr=p["squawk"] == "1200", name=p["name"], place="", airline=p["airline"], stops=p["stops"], alarm=EMERGENCY.get(p["squawk"]))

    def _route(self, p, code):
        """Does it use this airport? If so, note where from or where to.

        Not on file counts as yes for the airlines we know; the rest are mostly private jets."""
        if not p["stops"]:
            return bool(p["airline"])
        codes = [c for c, _ in p["stops"]]
        if code not in codes:
            return False
        city = dict(p["stops"])
        legs = [("to", b) for a, b in zip(codes, codes[1:]) if a == code] + \
               [("from", a) for a, b in zip(codes, codes[1:]) if b == code]
        # On a round trip it could be either, so go by whether it's climbing.
        likely = [leg for leg in legs if leg[0] == ("to" if p["way"] == "up" else "from")] or legs
        if likely:
            p["place"], p["city"] = " ".join(likely[0]), city[likely[0][1]]
        return True

    def _map(self, v):
        """Draw a view's map: the coast and the runways."""
        im, d = canvas()
        for line in self.data["lines"]:
            d.line([v.xy(*p) for p in line], 1, 1 if v.mile == MILE else 2)
        y, x = np.mgrid[0:H, 0:W]
        f = bits(im) & ((x + y) % 2 == 0)                   # gray, so the planes stand out
        near = v.mile != MILE
        with pen(f) as d:
            for code, _, *at in self.data["runways"]:
                if code in dict(TOUR):
                    d.line([v.xy(*at[:2]), v.xy(*at[2:])], 1, 7 if near else 3)
            for code, _ in () if near else TOUR:
                ends = [v.xy(*q) for r in self.data["runways"] if r[0] == code for q in (r[2:4], r[4:6])]
                ax, ay = int(np.mean([a for a, _ in ends])), int(max(b for _, b in ends)) + 8
                d.rectangle((ax - 27, ay - 3, ax + 27, ay + 21), 0)
                write(d, ax, ay, code, 18, align=.5)
        f[:, :EDGE] = False
        f[:, EDGE:EDGE + 2] = True
        v.map = f

    # -- the words beside it ----------------------------------------------------

    @staticmethod
    def _title(d, text):
        write(d, LEFT, 14, text, fit(text, 24), wide=3)
        d.line((0, 50, EDGE, 50), 1, 2)

    def _counts(self, f, leg, t):
        """The whole region: how many are near each airport. leg: the one that's next."""
        with pen(f) as d:
            self._title(d, "New York")
            for k, (code, _) in enumerate(TOUR):
                y, on = 72 + k * 48, leg is not None and self.tour[leg][0] == code
                if on:
                    d.rectangle((4, y - 9, EDGE - 6, y + 32), 1)
                write(d, LEFT, y, code, 24, int(not on), 3); write(d, EDGE - 14, y, str(self.busy[code]), 24, int(not on), 3, 1)
            high = sum(p["alt"] >= LOW for p in self.region[0].planes) if self.region else 0
            if high:
                write(d, LEFT, 72 + 3 * 48, "High", 24, wide=3); write(d, EDGE - 14, 72 + 3 * 48, str(high), 24, wide=3, align=1)
            when = dt.datetime.fromtimestamp(self.now + t)
            write(d, LEFT, H - 34, f"{when:%a %H:%M}", 18)
        return f

    def _airport(self, f, v, age):
        """One airport: how many are landing and leaving, and what's holding them up."""
        with pen(f) as d:
            self._title(d, v.title)
            for k, (what, many) in enumerate((("Landing", v.landing), ("Leaving", len(v.planes) - v.landing))):
                if age > .3 + k * .4:
                    write(d, LEFT, 75 + k * 44, what, 18); write(d, EDGE - 14, 72 + k * 44, str(many), 24, wide=3, align=1)
            if v.trouble:
                if age * 2 % 1 < .7:
                    write(d, LEFT, 180, "Delays", 18, wide=3)
                for k, line in enumerate(wrapped(v.trouble, 16, ROOM)[:4]):
                    write(d, LEFT, 210 + k * 26, line, 16, most=int(age * 20) - k * 10 if age * 20 > k * 10 else 0)
        return f

    def _who(self, f, p, title, age):
        """One airliner: whose, its number, where from or to, and how high."""
        place = p["city"] or next(iter([city for _, city in p["stops"]][-1:]), "")
        number = re.fullmatch(r"[A-Z]{3}(\d\w*)", p["name"])
        said = [(p["airline"] or "Flight", 18), (number[1] if number and p["airline"] else p["name"] or "No name", 24)]
        said += [(p["alarm"], 18)] if p["alarm"] else [("to" if not p["place"] or p["place"].startswith("to") else "from", 18), (place, 18)] if place else []
        said += [(f"{round(p['alt'], -2):,.0f} ft" if p["alt"] > 99 else "On the runway", 18)]
        with pen(f) as d:
            self._title(d, title)
            y, typed = 66, int(age * 24)
            for text, tall in said:
                tall = fit(text, tall)
                for line in wrapped(text, tall, ROOM):
                    write(d, LEFT, y, line, tall, wide=3 if tall > 20 else 2, most=max(typed, 0))
                    typed -= len(line)
                    y += tall + 10
                y += 8 if text != "from" and text != "to" else 0
        return f

    def _tail(self, v, p, x, y):
        """Where a plane has been: back along the way it really came, for a few miles, in pixels."""
        left = BEHIND[v.mile != MILE] * v.mile
        points = [v.xy(*q[1:3]) for q in p["path"] if q[0] <= self.now][::-1] if len(p["path"]) > 1 else [(x - p["dx"] * TRAIL, y - p["dy"] * TRAIL)]
        trail = [(x, y)]
        for a, b in points:
            x0, y0 = trail[-1]
            step = np.hypot(a - x0, b - y0)
            if step >= left:                                # the last bit, cut to length
                return trail + [(x0 + (a - x0) * left / step, y0 + (b - y0) * left / step)]
            trail.append((a, b))
            left -= step
        return trail

    def _draw(self, d, v, p, t, blink=False, big=False):
        """One plane as the beam found it at time t: a triangle, pointing where it's going, and its tail."""
        x, y = p["x"] + p["dx"] * t, p["y"] + p["dy"] * t
        d.line(self._tail(v, p, x, y), 1, 2 if v.mile == MILE and not big else 3)
        s = 1.5 if big else 1.15 if v.mile != MILE else .8
        a = np.radians(p["track"])
        shape = [(x + (u * s * np.cos(a) - w * s * np.sin(a)), y + (u * s * np.sin(a) + w * s * np.cos(a))) for u, w in ((0, -9), (6, 7), (-6, 7))]
        d.line([*shape, *shape[:2]], 0, 4)                   # an edge, so two that cross stay two
        d.polygon(shape, int(not blink), 1)

    def _scope(self, v, i, picked=None, age=0):
        """A view as it looks on frame i, with a box around a plane that's picked."""
        t = i / self.fps
        beam = t / TURN * 2 * np.pi
        behind = (beam - self.bearing) % (2 * np.pi)
        glow = np.clip(1 - behind / TAIL, 0, 1) ** 2 * .3
        f = v.map | bayer(glow) & self.scope
        with pen(f) as d:
            d.line((CX, CY, CX + 400 * np.sin(beam), CY - 400 * np.cos(beam)), 1, 2)
            for p in sorted(v.planes, key=lambda p: bool(p["alarm"])):
                if p is not picked:
                    self._draw(d, v, p, min(self._last(p, t), v.end), p["alarm"] and i // 7 % 2)
            if picked:
                self._aim(d, v, picked, min(self._last(picked, t), v.end), age)
        f[:, :EDGE] = False
        f[:, EDGE:EDGE + 2] = True
        return f

    def _aim(self, d, v, p, t, age):
        """The one we're talking about, larger, with a box that closes in on it. Returns where it is."""
        x, y = round(p["x"] + p["dx"] * t), round(p["y"] + p["dy"] * t)
        r = 24 + round(40 * max(1 - age * 4, 0))
        d.ellipse((x - 17, y - 17, x + 17, y + 17), 0)
        self._draw(d, v, p, t, age * 3 % 1 > .6, True)
        for a in (-1, 1):
            for b in (-1, 1):
                d.line((x + a * r, y + b * (r - 9), x + a * r, y + b * r, x + a * (r - 9), y + b * r), 1, 3)
        return x, y

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        """The airliners on the scope, clockwise from north, as the beam finds them. After a minute with no news of them they stop where they are."""
        if not hasattr(self, "hand"):
            v = self.whole = View(LON, LAT, MILE, 0, HANDS)
            self.printers = {}
            v.planes = self._airliners(v) or [p for p in map(lambda p: self._plane(p, v), self.sky) if p]
            self._map(v)
            self._take(v, 0)
        return len(self.hand.planes)

    def _take(self, v, since):
        """These are the ones to pick from. since: how many seconds into the tour."""
        v.planes = sorted(v.planes, key=lambda p: np.arctan2(p["x"] + p["dx"] * since - CX, CY - p["y"] - p["dy"] * since) % (2 * np.pi))
        self.hand, self.since, self.papers, self.looked = v, since, {}, None

    def looking_at(self, i, stop):
        """The wheel starts with the scope that's up, and with the plane it's talking about, if there is one: a click opens that, and a turn goes on to the next."""
        self.stops()
        self.paged = i is None
        if i is None:                                       # one of the extra ones, on the whole region
            self._take(self.whole, 0)
            return stop
        leg = next((n for n, (at, look, stay) in enumerate(self.legs) if i < at + look + 2 * ZOOM + stay), None)
        if leg is None:
            v, who = self.region[-1], None
        else:
            at, look, stay = self.legs[leg]
            k = i - at - look
            near, k = ZOOM // 2 < k < ZOOM + stay + ZOOM // 2, k - ZOOM - COUNT
            v = self.close[leg] if near else self.region[leg if k < 0 else leg + 1]
            who = v.shown[k // EACH] if near and 0 <= k < EACH * len(v.shown) else None
        v, since = copy.copy(v), i / FPS
        v.end = since + HANDS
        on = lambda p, t: EDGE + 8 < p["x"] + p["dx"] * t < W - 8 and 8 < p["y"] + p["dy"] * t < H - 8
        v.planes = [p for p in v.planes if on(p, since) or p is who]
        if not v.planes:                                    # nobody's there any more
            v, since = self.whole, 0
        self._take(v, since)
        self.paged = who in v.planes
        return v.planes.index(who) if self.paged else 0

    @property
    def short_for(self):
        """The first airport."""
        return sum(self.legs[0]) / FPS + 2 * ZOOM / FPS if self.legs else 18

    @property
    def too(self):
        """A few planes that have something to say for themselves, for when there's a long time."""
        many = range(self.stops())
        return sorted(many, key=lambda n: (not self.whole.planes[n]["alarm"], not self.whole.planes[n]["stops"]))[:3]

    def look(self, n, t):
        """One of those, whatever somebody has been picking from since."""
        if self.hand is not self.whole:
            self._take(self.whole, 0)
        return self.pick(n, True, t, t)

    OPEN = 15                                               # seconds the details stay up, or longer if there's something to read
    open_for, ASK = OPEN, 1                                 # and seconds before we ask what it's been saying, so turning past one doesn't
    settle = None                                           # details are for a click

    def pick(self, n, opened, t, age):
        """The scope with a box around one plane, and who it is. Open: its details."""
        v = self.hand
        p, t = v.planes[n], self.since + t
        self.din.steps.setdefault("plane", None)            # the first one, too
        self.din.step("plane", (p["id"], bool(opened)), "Radio" if opened else "Mike")
        f = self._scope(v, round(t * self.fps), p, age)
        beam_at = min(self._last(p, t), v.end)
        x, y = round(p["x"] + p["dx"] * beam_at), round(p["y"] + p["dy"] * beam_at)
        towns = list(dict.fromkeys(city for _, city in p["stops"]))
        if not opened:
            self.looked = None
            return self._who(f, p, v.title, age)
        if self.looked is None or self.looked[0] != n:
            self.looked = n, t, W - 254 if x < 270 else 8      # it stays on that side, wherever the plane gets to
            self.open_for = self.OPEN
            self.papers.pop(n, None)
            if p["id"] in self.printers:                    # it's been open before: print it again
                self.printers[p["id"]].began = None
        box = self.looked[2], 6, 246, 328
        if age < .3:
            macui.opening(f, (x - 9, y - 9, 18, 18), box, age / .3)
            return f
        if n not in self.papers:
            self.papers[n] = self._paper(p, box, towns)
        look, ways, m = self.papers[n]
        bx, by, bw, bh = box
        f[by:by + bh + 1, bx:bx + bw + 1] = look[by:by + bh + 1, bx:bx + bw + 1]
        self._route_line(f, p, ways, m, age)
        self._messages(f, p, 12 if bx > W / 2 - 10 else W - 240, t)
        return f

    def _messages(self, f, p, x, t):
        """What this plane has been telling the ground comes out of the cockpit's printer, beside its details. Private planes don't have one."""
        since = self.looked[1]
        if t - since < self.ASK or not p["id"] or not re.fullmatch(r"[A-Z]{3}\d\w*", p["name"]):
            return
        if p["id"] not in self.printers:
            self.printers[p["id"]] = cockpit.Printer(p["id"], p["name"], self.sample)
        printer = self.printers[p["id"]]
        printer.draw(f, x, t)
        if printer.began is not None:
            self.open_for = max(self.OPEN, printer.began - since + printer.long)

    def _paper(self, p, box, towns):
        """A plane's details, in words large enough for the couch, with a map of where it's going: (the window, the ways to draw on the map, the map)."""
        x, y, w, h = box
        f = np.zeros((H, W), bool)
        macui.window(f, *box, p["name"] or "No name")
        rows = [p["airline"] or ("Private plane" if p["vfr"] else p["name"]), make(p["type"]) or p["type"]]
        rows += [towns[0], "to " + towns[-1]] if len(towns) > 1 else [p["alarm"] or "Route not on file"]
        rows += [f"{round(p['alt'], -2):,.0f} feet" if p["alt"] > 99 else "On the runway", f"{p['knots'] * 1.151:.0f} mph"]
        rows = [r for r in rows if r]
        with pen(f) as d:
            for k, text in enumerate(rows):
                tall = next((q for q in range(18, 11, -1) if width(text, q) <= w - 22), 11)
                write(d, x + 11, y + 27 + k * 28, text, tall, 0, 3 if not k else 2)
        top = y + 28 + len(rows) * 28
        lat = self.hand.lat - (p["y"] - CY) / self.hand.mile / 60                         # where it is, back from the scope
        lon = self.hand.lon + (p["x"] - CX) / self.hand.mile / 60 / np.cos(np.radians(LAT))
        p["here"] = lon, lat
        spots = [(a, b) for _, a, b in p["spots"]]
        if len(spots) > 1:
            ways = [world.great_circle(a, b) for a, b in zip(spots, spots[1:])]
            for one, two in zip(ways, ways[1:]):            # keep them on the same side of the world
                two[:, 0] += 360 * round((one[-1, 0] - two[0, 0]) / 360)
        else:                                               # nobody says where to, so only straight on
            far = 4.
            ways = [np.array([(lon + k * far * np.sin(np.radians(p["track"])) / np.cos(np.radians(lat)), lat + k * far * np.cos(np.radians(p["track"]))) for k in np.linspace(0, 1, 30)])]
        frame = x + 10, top, w - 20, y + h - top - 10
        m = world.around(frame, np.vstack([*ways, [(lon, lat)]]))
        mx, my, mw, mh = frame
        f[m.inside] = False
        f[m.land] = bayer(np.full((H, W), .22))[m.land]
        f[m.coast] = True
        with pen(f) as d:
            d.rectangle((mx - 1, my - 1, mx + mw, my + mh), None, 0)
        return f, ways, m

    @staticmethod
    def _route_line(f, p, ways, m, age):
        """The route, in dashes that move the way the plane does, and the plane where it really is."""
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        for way in ways:
            for run in m.track(way):
                run = np.array(run)
                far = np.r_[0, np.cumsum(np.hypot(*np.diff(run, axis=0).T))]
                for s in np.arange(-8 + age * 14 % 8, far[-1], 8):
                    a, b = max(s, 0), min(s + 5, far[-1])
                    if b > a:
                        d.line([(np.interp(q, far, run[:, 0]), np.interp(q, far, run[:, 1])) for q in (a, (a + b) / 2, b)], 1, 2)
        x, y = m.at(*p["here"])
        r = 4 if age * 2 % 1 < .6 else 2
        d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), 0); d.ellipse((x - r, y - r, x + r, y + r), 1)
        f[m.inside] = np.asarray(im)[m.inside]

    def frame(self, i):
        self.din.steps.pop("plane", None)
        t = i / FPS
        leg = next((n for n, (at, look, stay) in enumerate(self.legs) if i < at + look + 2 * ZOOM + stay), None)
        if leg is None:
            return self._counts(self._scope(self.region[-1], i), None, t)
        at, look, stay = self.legs[leg]
        near, box, full, k = self.close[leg], self.boxes[leg], (EDGE, 0, W - EDGE, H), i - at
        x, y, w, h = box
        if k < look:
            k -= look - REACH - DRAG
            f = self._counts(self._scope(self.region[leg], i), leg if k >= 0 else None, t)
            if k >= REACH:                                  # dragging out the box
                go = min((k - REACH + 1) / (DRAG - 4), 1)
                x1, y1 = macui.glide((x, y), (x + w - 1, y + h - 1), go)
                self._ants(f, x, y, x1, y1, i)
                art.stamp(f, art.POINTER, x1, y1)
            elif k >= 0:
                art.stamp(f, art.POINTER, *macui.glide((W - 60, H - 50), (x, y), k / (REACH - 2)))
            return f
        k -= look
        if ZOOM <= k < ZOOM + stay:
            k -= ZOOM
            if k < COUNT:
                return self._airport(self._scope(near, i), near, k / FPS)
            n, k = divmod(k - COUNT, EACH)
            return self._who(self._scope(near, i, near.shown[n], k / FPS), near.shown[n], near.title, k / FPS)
        a, b, n, r = (box, full, k, leg) if k < ZOOM else (full, box, k - ZOOM - stay, leg + 1)
        under = self._counts(self._scope(self.region[r], i), leg if k < ZOOM else None, t)
        return next(itertools.islice(transitions.zoom(under, a, b, ZOOM - transitions.TRAIL), n, None))

    def _ants(self, f, x0, y0, x1, y1, i):
        """MacPaint's selection box: dashes that crawl along the edge."""
        x0, y0, x1, y1 = max(x0, EDGE + 2), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        for y in (y0, y1):
            f[y, x0:x1 + 1] = (np.arange(x0, x1 + 1) + y + i) % 8 < 5
        for x in (x0, x1):
            f[y0:y1 + 1, x] = (np.arange(y0, y1 + 1) + x + i) % 8 < 5
