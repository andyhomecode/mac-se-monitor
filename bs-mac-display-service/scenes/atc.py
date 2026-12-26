"""The airliners coming and going at New York's airports, on an air traffic controller's radar scope.

First the whole region, then the arrow drags a box around LaGuardia, Kennedy and Newark in turn, and the scope zooms in. There's one airport
to a screen, and only airliners under 10,000 feet: the ones on their way in or out. Each has a short tail, the last few miles it really flew.
No tags: from the couch they were only clutter. An airport with nobody near it is left out, and late at night, when there's hardly anybody
under 10,000 feet, the ones higher up count too.

The data service gives each plane's position, speed and heading. From there they fly straight on, and each one only moves when the beam
passes over it, as on a real scope.

The wheel picks a plane, and says who it is. A click opens its details, and the cockpit's printer starts."""
import itertools
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw

import art
import cockpit
import feeds
import macui
import transitions
import world
from paint import large, pen, words
from places import compass
from scenes.gazette import plain
from screen import DATA, H, W, bayer, bits, canvas, font

LON, LAT = -73.93, 40.74                                    # the middle: between LaGuardia and Newark
MILE, CLOSER = 7.2, 2.8                                     # pixels per nautical mile, and how many times bigger that is up close
STRIP = 290                                                 # the scope is above this, and the words below
CX, CY = W // 2, STRIP // 2
LOW, FEW = 10000, 4                                         # feet. With fewer planes than this under it, the higher ones count too
BEHIND, TRAIL = {False: 4, True: 2.5}, 40                   # miles of tail behind a plane, from afar and up close. TRAIL: seconds of one nobody's followed
TURN = 5                                                    # seconds for the beam to go round
TAIL = np.radians(50)                                       # how far the glow trails behind it
TOUR = (("LGA", "LaGuardia"), ("JFK", "Kennedy"), ("EWR", "Newark"))
EMERGENCY = {"7500": "Hijacked", "7600": "Radio out", "7700": "Emergency"}
FPS = 15
# One leg of the tour, in frames: the region, the arrow, dragging the box, zooming in, the airport, zooming out.
ZOOM = 7 + transitions.TRAIL
LOOK, REACH, DRAG, STAY = 6 * FPS, 12, 14, 12 * FPS
LEG = LOOK + REACH + DRAG + ZOOM + STAY + ZOOM
LAST = 4 * FPS                                              # one more look at the region


# What to call an airplane, by the start of its type code
MAKES = (("B73", "Boeing 737"), ("B3", "Boeing 737"), ("B74", "Boeing 747"), ("B75", "Boeing 757"), ("B76", "Boeing 767"), ("B77", "Boeing 777"), ("B78", "Boeing 787"),
         ("BCS", "Airbus A220"), ("A19", "Airbus A319"), ("A20", "Airbus A320"), ("A21", "Airbus A321"), ("A31", "Airbus A31"), ("A32", "Airbus A32"), ("A33", "Airbus A330"),
         ("A35", "Airbus A350"), ("A38", "Airbus A380"), ("E17", "Embraer 170"), ("E75", "Embraer 175"), ("E19", "Embraer 190"), ("CRJ", "Canadair jet"))


def make(code):
    """"B738" is a Boeing 737. Empty if we don't know."""
    name = next((n for start, n in MAKES if code.startswith(start)), "")
    return name + code[3] if name in ("Airbus A31", "Airbus A32") else name


def flight(p):
    """"DAL2140" is Delta 2140."""
    number = re.fullmatch(r"[A-Z]{3}(\d\w*)", p["name"])
    return f"{p['airline']} {number[1]}" if number and p["airline"] else p["name"] or "No name"


class View:
    """A piece of the sky at one scale, for one stretch of time: its map, and the planes to show."""

    def __init__(self, lon, lat, mile, start, end):
        self.lon, self.lat, self.mile, self.start, self.end = lon, lat, mile, start, end

    def xy(self, lon, lat):
        return CX + (lon - self.lon) * 60 * np.cos(np.radians(LAT)) * self.mile, CY - (lat - self.lat) * 60 * self.mile


class ATC:
    name, fps = "atc", FPS
    frames = LEG * len(TOUR) + LAST
    seconds = frames // FPS
    uses, needs = ("traffic", "airport_delays"), ("traffic",)
    nothing = "nobody is flying around New York right now."
    box, enter, title = None, "iris", "ATC"
    loading = "Counting the airplanes\u2026", art.bigger(art.SCOPE)

    def __init__(self, sample=False, when=None):
        self.sample, sky = sample, feeds.traffic(sample)
        self.sky, self.now = sky["planes"], sky["time"].timestamp()
        with open(os.path.join(DATA, "newyork.json")) as f:
            self.data = json.load(f)
        gy, gx = np.mgrid[0:H, 0:W]
        self.bearing = np.arctan2(gx - CX, CY - gy) % (2 * np.pi)       # clockwise from north
        self.scope = gy < STRIP
        delays = {e["code"]: plain(e["what"]) for e in feeds.airport_delays([code for code, _ in TOUR], sample)}

        ends = {code: np.array([r[2:] for r in self.data["runways"] if r[0] == code]).reshape(-1, 2).mean(0) for code, _ in TOUR}
        found = []
        for code, name in TOUR:                             # who's near each airport. Where they'll be by then hardly matters for that
            v = View(*ends[code], MILE * CLOSER, 0, 60)
            planes = [p for p in self._airliners(v, True) if self._route(p, code)]
            if planes or code in delays:
                found.append((code, name))
        self.tour = found
        self.frames = LEG * len(found) + LAST + (0 if found else LOOK)
        self.seconds = self.frames / FPS
        self.region, self.close, self.boxes = [], [], []
        for k, (code, name) in enumerate(found):
            zoomed = (k * LEG + LOOK + REACH + DRAG) / FPS
            v = View(*ends[code], MILE * CLOSER, zoomed, zoomed + (2 * ZOOM + STAY) / FPS)
            v.planes = [p for p in self._airliners(v, True) if self._route(p, code)]
            coming = sum(p["place"].startswith("from") or not p["place"] and p["way"] != "up" for p in v.planes)
            count = ", ".join(f"{n} {what}" for n, what in ((coming, "landing"), (len(v.planes) - coming, "leaving")) if n) or "nobody near"
            self._map(v, name, delays.get(code) or count, count if code in delays else None)
            self.close.append(v)
            x, y = self._region(self.close[k - 1].end - ZOOM / FPS if k else 0, v.start + ZOOM / FPS).xy(v.lon, v.lat)
            w, h = W / CLOSER, STRIP / CLOSER
            self.boxes.append((round(x - w / 2), round(y - h / 2), round(w), round(h)))
        self._region(self.close[-1].end - ZOOM / FPS if self.close else 0, self.frames / FPS)       # as the tour ends

    def _region(self, start, end):
        v = View(LON, LAT, MILE, start, end)
        v.planes = self._airliners(v)
        n = len(v.planes)
        self._map(v, "New York", f"{n} airliner{'s' * (n != 1)}")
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
        if not (8 < mx < W - 8 and 8 < my < STRIP - 8):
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

    def _map(self, v, title, note, other=None):
        """Draw a view's map: the coast, the runways, and what it is. other: takes turns with the note."""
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
            if not near:
                for code, _ in TOUR:
                    ends = [v.xy(*q) for r in self.data["runways"] if r[0] == code for q in (r[2:4], r[4:6])]
                    ax, ay = int(np.mean([a for a, _ in ends])), int(max(b for _, b in ends))
                    d.rectangle((ax - 27, ay + 5, ax + 27, ay + 27), 0)
                    words(d, ax, ay + 2, code, font(24, "New York"), 1, .5)
        v.maps = [self._strip(f.copy(), title, n) for n in dict.fromkeys((note, other or note))]

    @staticmethod
    def _strip(f, title, note, second=None):
        """The words under the scope."""
        with pen(f) as d:
            top = STRIP if second is None else STRIP - 34
            d.rectangle((0, top, W, H), 0); d.line((0, top, W, top), 1, 2)
            wide = min(font(36, "New York", "bold").getlength(plain(title)), 330)
            large(d, 12, top + 3, title, 330 if second is None else W - 24, (36, 24), style="bold")
            if second is None:
                large(d, W - 12, top + (3 if font(36, "New York").getlength(plain(note)) < W - wide - 44 else 13), note, W - wide - 40, (36, 24), align=1)
            else:
                large(d, 12, top + 44, second, W - 24, (36, 24))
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
        """One plane as the beam found it at time t: an airplane, pointing where it's going, and its tail."""
        x, y = p["x"] + p["dx"] * t, p["y"] + p["dy"] * t
        d.line(self._tail(v, p, x, y), 1, 2 if v.mile == MILE and not big else 3)
        s = 1.5 if v.mile != MILE else 1.35 if big else .95
        a = np.radians(p["track"])
        shape = [(0, -11), (2, -4), (11, 3), (11, 6), (2, 3), (1.6, 8), (5, 11), (5, 13), (0, 11.5)]
        at = lambda q, k: [(x + (u * k * np.cos(a) - w * k * np.sin(a)), y + (u * k * np.sin(a) + w * k * np.cos(a))) for u, w in q]
        whole = shape + [(-u, w) for u, w in reversed(shape[1:-1])]
        d.line([*at(whole, s), at(whole, s)[0]], 0, 5)
        d.polygon(at(whole, s), int(not blink), 1)

    def _scope(self, v, i):
        """A view as it looks on frame i."""
        t = i / self.fps
        beam = t / TURN * 2 * np.pi
        behind = (beam - self.bearing) % (2 * np.pi)
        glow = np.clip(1 - behind / TAIL, 0, 1) ** 2 * .3
        ground = v.maps[int(t / 3) % len(v.maps)]
        f = ground | bayer(glow) & self.scope
        with pen(f) as d:
            d.line((CX, CY, CX + 400 * np.sin(beam), CY - 400 * np.cos(beam)), 1, 2)
            for p in sorted(v.planes, key=lambda p: bool(p["alarm"])):
                self._draw(d, v, p, min(self._last(p, t), v.end), p["alarm"] and i // 7 % 2)
        f[STRIP:] = ground[STRIP:]
        return f

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        """The airliners on the scope, clockwise from north, as the beam finds them. After a minute with no news of them they stop where they are."""
        if not hasattr(self, "hand"):
            v = self.hand = View(LON, LAT, MILE, 0, 60)
            self.papers, self.printers, self.looked = {}, {}, None
            v.planes = sorted(self._airliners(v) or [p for p in map(lambda p: self._plane(p, v), self.sky) if p],
                              key=lambda p: np.arctan2(p["x"] - CX, CY - p["y"]) % (2 * np.pi))
            self._map(v, "New York", "")
        return len(self.hand.planes)

    OPEN = 15                                               # seconds the details stay up, or longer if there's something to read
    open_for, ASK = OPEN, 1                                 # and seconds before we ask what it's been saying, so turning past one doesn't
    settle = None                                           # details are for a click

    def pick(self, n, opened, t, age):
        """The scope with a box around one plane, and who it is. Open: its details."""
        v = self.hand
        p = v.planes[n]
        f = self._scope(v, round(t * self.fps))
        beam_at = min(self._last(p, t), v.end)
        x, y = round(p["x"] + p["dx"] * beam_at), round(p["y"] + p["dy"] * beam_at)
        r = 22 + round(14 * max(1 - age * 5, 0))             # it closes in on the plane
        with pen(f) as d:
            self._draw(d, v, p, beam_at, age * 3 % 1 > .6, True)
            for a in (-1, 1):
                for b in (-1, 1):
                    d.line((x + a * r, y + b * (r - 9), x + a * r, y + b * r, x + a * (r - 9), y + b * r), 1, 3)
        towns = list(dict.fromkeys(city for _, city in p["stops"]))
        if not opened:
            self.looked = None
            going = dict(up="climbing", down="coming down").get(p["way"], f"headed {compass(p['track'])}")
            return self._strip(f, flight(p), "", " to ".join(towns) or f"{round(p['alt'], -2):,.0f} feet, {going}")
        if self.looked is None or self.looked[0] != n:
            self.looked = n, t, W - 254 if x < W / 2 else 8      # it stays on that side, wherever the plane gets to
            self.open_for = self.OPEN
            self.papers.pop(n, None)
            if n in self.printers:                          # it's been open before: print it again
                self.printers[n].began = None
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
        self._messages(f, n, p, 12 if bx > W / 2 - 10 else W - 240, t)
        return f

    def _messages(self, f, n, p, x, t):
        """What this plane has been telling the ground comes out of the cockpit's printer, beside its details. Private planes don't have one."""
        since = self.looked[1]
        if t - since < self.ASK or not p["id"] or not re.fullmatch(r"[A-Z]{3}\d\w*", p["name"]):
            return
        if n not in self.printers:
            self.printers[n] = cockpit.Printer(p["id"], p["name"], self.sample)
        printer = self.printers[n]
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
                large(d, x + 10, y + 21 + k * 28, text, w - 18, (24,), 0, style="bold" if not k else "")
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
        leg, k = divmod(i, LEG)
        if leg >= len(self.tour):
            return self._scope(self.region[-1], i)
        near, box, full = self.close[leg], self.boxes[leg], (0, 0, W, STRIP)
        x, y, w, h = box
        if k < LOOK + REACH + DRAG:
            f = self._scope(self.region[leg], i)
            k -= LOOK
            if k >= REACH:                                  # dragging out the box
                go = min((k - REACH + 1) / (DRAG - 4), 1)
                x1, y1 = macui.glide((x, y), (x + w - 1, y + h - 1), go)
                self._ants(f, x, y, x1, y1, i)
                art.stamp(f, art.POINTER, x1, y1)
            elif k >= 0:
                art.stamp(f, art.POINTER, *macui.glide((W - 60, H - 50), (x, y), k / (REACH - 2)))
            return f
        k -= LOOK + REACH + DRAG
        if ZOOM <= k < ZOOM + STAY:
            return self._scope(near, i)
        a, b, n, r = (box, full, k, leg) if k < ZOOM else (full, box, k - ZOOM - STAY, leg + 1)
        under = self._scope(self.region[r], i)
        return next(itertools.islice(transitions.zoom(under, a, b, ZOOM - transitions.TRAIL), n, None))

    def _ants(self, f, x0, y0, x1, y1, i):
        """MacPaint's selection box: dashes that crawl along the edge."""
        for y in (y0, y1):
            f[y, x0:x1 + 1] = (np.arange(x0, x1 + 1) + y + i) % 8 < 5
        for x in (x0, x1):
            f[y0:y1 + 1, x] = (np.arange(y0, y1 + 1) + x + i) % 8 < 5
