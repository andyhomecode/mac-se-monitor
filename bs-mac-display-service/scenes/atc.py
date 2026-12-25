"""Everything flying around New York, on an air traffic controller's radar scope.

The data service gives each plane's position, speed and heading, and the path it's flown
since it came into range. From there they fly straight on, and each one only moves when the beam passes over it, as on a real scope.

A plane's tag is its callsign, then its altitude in hundreds of feet, an arrow if it's
climbing or descending, and its speed in tens of knots. The line behind it is the path
it has really flown: solid for the last few minutes, dotted before that. Small crosses are private planes flying by eye (squawk 1200).

Now and then the arrow drags a box around an airport and the scope zooms in on it. There it
shows only airliners going in or out, with where from or where to. One whose route isn't on
file is shown too, without a city. The arrow points at a couple, and Balloon Help says who they are. The faint dots are the paths of the planes that came before.

At the end, everything that's flown over in the last hour and a half goes by in a few seconds:
just the coast, the airports, and each plane with the last ten miles it flew behind it.

If the FAA has delays at one of those airports, a box pops up in the top right corner to say so."""
import datetime as dt
import itertools
import json
import os
import re
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, DATA, bayer, canvas, bits, font
import art
import cockpit
import feeds
import macui
import transitions
import world
from places import compass
from scenes.gazette import plain, wrap

LON, LAT = -73.93, 40.74                                    # the middle: between LaGuardia and Newark
MILE = 7.2                                                  # pixels per nautical mile
CLOSER = 2.5                                                # times bigger, zoomed in on an airport
RING = 10                                                   # miles between range rings; 5 up close
TRAIL = 30                                                  # seconds of flight the line behind shows, if we don't know its path
RECENT = 300                                                # seconds of a path drawn solid; before that it's dotted
LOW = 9000                                                  # feet. Up close, only paths below this: the ones using the airports
TURN = 5                                                    # seconds for the beam to go round
TAIL = np.radians(50)                                       # how far the glow trails behind it
AIRPORTS = {"LGA", "JFK", "EWR", "TEB"}                     # the ones that get a name
TOUR = (("LGA", "LaGuardia"), ("JFK", "Kennedy"), ("EWR", "Newark"))
EMERGENCY = {"7500": "HIJ", "7600": "RDO", "7700": "EMRG"}  # what a real scope puts in the tag
FPS = 15
# One leg of the tour, in frames: the region, the arrow, dragging the box, zooming in, the airport, zooming out.
ZOOM = 7 + transitions.TRAIL
LOOK, REACH, DRAG, STAY = 5 * FPS, 12, 14, 13 * FPS
HELP, EACH = round(2.2 * FPS), round(5.2 * FPS)            # when the first balloon comes up close, and how long each one gets
LEG = LOOK + REACH + DRAG + ZOOM + STAY + ZOOM
POP_AT, POP = FPS, 6                                        # when the delays pop up, and how long that takes
LAST = FPS                                                  # one more look at the region
LAPSE, HOLD = 14 * FPS, FPS                                 # then the last hour and a half again, and a moment on where it ends
_y, _x = np.mgrid[0:H, 0:W]
BEHIND = 10                                                 # miles of path behind each plane in the replay
DOTS, FAINT = (_x + 2 * _y) % 5 < 2, (_x + 2 * _y) % 5 == 0


# What to call an airplane, by the start of its type code
MAKES = (("B73", "Boeing 737"), ("B3", "Boeing 737"), ("B74", "Boeing 747"), ("B75", "Boeing 757"), ("B76", "Boeing 767"), ("B77", "Boeing 777"), ("B78", "Boeing 787"),
         ("BCS", "Airbus A220"), ("A19", "Airbus A319"), ("A20", "Airbus A320"), ("A21", "Airbus A321"), ("A31", "Airbus A31"), ("A32", "Airbus A32"), ("A33", "Airbus A330"),
         ("A35", "Airbus A350"), ("A38", "Airbus A380"), ("E17", "Embraer 170"), ("E75", "Embraer 175"), ("E19", "Embraer 190"), ("CRJ", "Canadair jet"))


def make(code):
    """"B738" is a Boeing 737. Empty if we don't know."""
    name = next((n for start, n in MAKES if code.startswith(start)), "")
    return name + code[3] if name in ("Airbus A31", "Airbus A32") else name


class View:
    """A piece of the sky at one scale, for one stretch of time: its map, and the planes to show."""

    def __init__(self, lon, lat, mile, ring, start, end):
        self.lon, self.lat, self.mile, self.ring, self.start, self.end = lon, lat, mile, ring, start, end

    def xy(self, lon, lat):
        return (W / 2 + (lon - self.lon) * 60 * np.cos(np.radians(LAT)) * self.mile,
                H / 2 - (lat - self.lat) * 60 * self.mile)


class ATC:
    name, fps, frames = "atc", FPS, LEG * len(TOUR) + LAST
    seconds = frames // FPS
    uses, needs = ("traffic", "airport_delays"), ("traffic",)
    nothing = "nobody is flying around New York right now."
    box, enter, title = None, "iris", "ATC"
    loading = "Counting the airplanes\u2026", art.bigger(art.SCOPE)

    def __init__(self, sample=False, when=None):
        self.sample, sky = sample, feeds.traffic(sample)
        self.small, self.sky = font(9, "Monaco"), sky["planes"]
        clock = sky["time"].astimezone().strftime("%-I:%M %p")
        self.source = f"adsb.fi, {clock}" if sky["live"] else "all made up"
        with open(os.path.join(DATA, "newyork.json")) as f:
            self.data = json.load(f)
        gy, gx = np.mgrid[0:H, 0:W]
        self.far = np.hypot(gx - W // 2, gy - H // 2)
        self.bearing = np.arctan2(gx - W // 2, H // 2 - gy) % (2 * np.pi)       # clockwise from north

        # Every path flown lately, whether the plane's still here or not
        self.now, self.past = sky["time"].timestamp(), [p for p in sky["past"] if len(p) > 1]
        self.tracks = self.past + [p["path"] for p in sky["planes"] if len(p["path"]) > 1]
        self.since = min((p[0][0] for p in self.tracks), default=self.now)
        if self.now - self.since > 600:                     # enough to be worth playing back
            self.frames = LEG * len(TOUR) + LAST + LAPSE + HOLD
        self.seconds = self.frames / FPS

        self.region, self.close, self.boxes = [], [], []
        delays = feeds.airport_delays([code for code, _ in TOUR], sample)
        everywhere = self._delay_box(delays)
        flights = {}                                        # what to show up close, per airport
        for k, (code, _) in enumerate(TOUR):
            ends = np.array([r[2:] for r in self.data["runways"] if r[0] == code]).reshape(-1, 2)
            zoomed = (k * LEG + LOOK + REACH + DRAG) / FPS
            v = View(*ends.mean(0), MILE * CLOSER, 5, zoomed, zoomed + (2 * ZOOM + STAY) / FPS)
            flights[code] = [p for p in map(lambda p: self._plane(p, v), sky["planes"])
                             if p and re.fullmatch(r"[A-Z]{3}\d\w*", p["name"])]
            self.close.append(v)
        for k, ((code, name), v) in enumerate(zip(TOUR, self.close)):
            v.pop, v.pop_at = self._delay_box([e for e in delays if e["code"] == code]), round(v.start * FPS) + ZOOM + POP_AT // 2
            v.planes = [p for p in flights[code] if self._route(p, code)]
            self._map(v, f"{name}: {len(v.planes)} airliner{'s' * (len(v.planes) != 1)}, {self.source}")
            self._tags(v)
            self._helps(v, name)
            r = View(LON, LAT, MILE, RING, 0 if k == 0 else self.close[k - 1].end - ZOOM / FPS, v.start + ZOOM / FPS)
            r.pop, r.pop_at = everywhere, POP_AT if k == 0 else -POP            # only pops up the first time
            r.planes = [p for p in map(lambda p: self._plane(p, r), sky["planes"]) if p]
            self._map(r, f"{len(r.planes)} planes, {self.source}")
            self._tags(r)
            self.region.append(r)
            x, y = r.xy(v.lon, v.lat)
            w, h = W / CLOSER, H / CLOSER
            self.boxes.append((round(x - w / 2), round(y - h / 2), round(w), round(h)))
        # Zooming out of the last airport shows the region as the tour ends.
        r = View(LON, LAT, MILE, RING, self.close[-1].end - ZOOM / FPS, self.frames / FPS)
        r.pop, r.pop_at = everywhere, -POP
        r.planes = [p for p in map(lambda p: self._plane(p, r), sky["planes"]) if p]
        self._map(r, f"{len(r.planes)} planes, {self.source}")
        self._tags(r)
        self.region.append(r)
        self.lapse = View(LON, LAT, MILE, RING, 0, 1)
        self.lapse.pop, self.lapse.planes = None, []
        n = len(self.tracks)
        self._map(self.lapse, f"{n} planes since {dt.datetime.fromtimestamp(self.since):%-I:%M %p}, {self.source}", plain=True)

    def _helps(self, v, airport):
        """Which planes get a balloon up close, and what it says. One coming and one going, if there are."""
        v.helps, v.help_at = [], round(v.start * FPS) + ZOOM + HELP
        middle = v.start + (ZOOM + HELP + EACH) / FPS

        def clear(p):
            x, y = p["x"] + p["dx"] * middle, p["y"] + p["dy"] * middle
            return 24 < x < W - 24 and 30 < y < H - 30 and not (v.pop is not None and y < v.pop.shape[0] + 20 and x > W - v.pop.shape[1] - 20)
        known = sorted((p for p in v.planes if p["city"] and clear(p)), key=lambda p: p["far"])
        first = known[:1]
        other = [p for p in known if first and p["place"][:2] != first[0]["place"][:2]] or known[1:]
        for p in first + other[:1]:
            trip = f"from {airport} to {p['city']}" if p["place"].startswith("to") else f"from {p['city']} to {airport}"
            what = make(p["type"])
            what = f" {'An' if what[0] in 'AE' else 'A'} {what} at" if what else " It's at"
            v.helps.append((p, p["name"], (f"{p['airline']}, {trip}." if p["airline"] else f"F{trip[1:]}.") + f"{what} {round(p['alt'], -2):,.0f} feet."))

    def _help(self, f, v, i):
        """The arrow visits those planes, and a balloon says who each one is."""
        n, into = divmod(i - v.help_at, EACH)
        if not 0 <= n < len(v.helps):
            return
        t = i / self.fps
        p, title, text = v.helps[n]
        at = self._seen(p, t)
        start = self._seen(v.helps[n - 1][0], t) if n else (W - 60, H - 50)
        h, w = v.pop.shape if v.pop is not None else (0, 0)
        macui.explain(f, at, title, text, into, start, 150, (W - w - 8, 8, w, h) if h else None)

    @staticmethod
    def _last(p, t):
        """When the beam last passed over a plane."""
        x, y, turn = p["x"] + p["dx"] * t, p["y"] + p["dy"] * t, t / TURN
        at = np.arctan2(x - W // 2, H // 2 - y) / (2 * np.pi)
        return max(t - (turn - at) % 1 * TURN, 0)

    def _seen(self, p, t):
        """Where a plane was then."""
        seen = self._last(p, t)
        return p["x"] + p["dx"] * seen, p["y"] + p["dy"] * seen

    def _delay_box(self, delays):
        """A little alert listing the delays, or None if there aren't any."""
        if not delays:
            return None
        head, small = font(12), font(9, "Geneva")
        im, d = canvas()
        rows = [(e["code"], plain(e["what"]), wrap(d, plain(e["why"]), small, 170, 1)) for e in delays]
        w = max(max(int(head.getlength(f"{code}  {what}")) for code, what, _ in rows) + 66, 190)
        h = max(sum(16 + 12 * bool(why) for _, _, why in rows) + 4 * (len(rows) - 1) + 18, 50)
        macui.alert(d, w, h)
        y = (h - sum(16 + 12 * bool(why) for _, _, why in rows) - 4 * (len(rows) - 1)) // 2
        for code, what, why in rows:
            d.text((54, y), f"{code}  {what}", 0, head)
            y += 16
            if why:
                d.text((54, y - 1), why[0], 0, small)
                y += 12
            y += 4
        f = np.array(im)[:h, :w]
        art.stamp(f, art.original("note"), 12, 9)
        return f

    def _pop_up(self, f, v, i):
        """The delays, in the corner that's clear of the airports and the arrow. Zooms open like any Mac window."""
        if v.pop is None or i < v.pop_at:
            return
        h, w = v.pop.shape
        x, y, k = W - w - 8, 8, (i - v.pop_at + 1) / POP
        if k >= 1:
            f[y:y + h, x:x + w] = v.pop
            return
        for kk in (k, max(k - .25, .05)):
            transitions.outline(f, x + w * (1 - kk) / 2, y + h * (1 - kk) / 2, w * kk, h * kk, i % 2 == 0)

    def _plane(self, p, v):
        """A plane as this view shows it, or None if it's outside halfway through."""
        x, y = v.xy(p["lon"], p["lat"])
        per_second = p["knots"] / 3600 * v.mile
        dx, dy = per_second * np.sin(np.radians(p["track"])), -per_second * np.cos(np.radians(p["track"]))
        x, y = x + dx * p["age"], y + dy * p["age"]
        half = (v.start + v.end) / 2
        mx, my = x + dx * half, y + dy * half
        if not (3 < mx < W - 3 and 3 < my < H - 3):
            return None
        way = "up" if p["climb"] > 300 else "down" if p["climb"] < -300 else ""
        return dict(id=p["id"], x=x, y=y, dx=dx, dy=dy, path=p["path"], type=p["type"], alt=p["alt"], city="", way=way, spots=p["spots"], knots=p["knots"], track=p["track"], squawk=p["squawk"], vfr=p["squawk"] == "1200", name=p["name"], place="", airline=p["airline"], stops=p["stops"],
                    lines=(p["name"] or "?", f"{round(p['alt'] / 100):03d}", f"{round(p['knots'] / 10):02d}"),
                    last=v.xy(*p["path"][-1][1:3]) if p["path"] else (x, y), alarm=EMERGENCY.get(p["squawk"]), tag=None,
                    far=np.hypot(mx - W / 2, my - H / 2))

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

    def _paths(self, v, tracks, until, solid=None):
        """Where some paths go on a view, up to a time. The part from `solid` on is solid, the rest is dotted. None: all faint."""
        old, new = Image.new("1", (W, H), 0), Image.new("1", (W, H), 0)
        a, b = ImageDraw.Draw(old), ImageDraw.Draw(new)
        for path in tracks:
            points = [(t, *v.xy(lon, lat)) for t, lon, lat, _ in path if t <= until]
            if len(points) < len(path) and points:          # on its way to the next point
                (t0, x0, y0), (t1, lon, lat, _) = points[-1], path[len(points)]
                x1, y1 = v.xy(lon, lat)
                k = (until - t0) / max(t1 - t0, 1)
                points.append((until, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k))
            for (t0, *p), (t1, *q) in zip(points, points[1:]):
                (b if solid is not None and t1 >= solid else a).line((*p, *q), 1)
        return np.array(old) & (FAINT if solid is None else DOTS) | np.array(new)

    def _map(self, v, credit, plain=False):
        """Draw a view's map. Plain: only the coast and the airports, no range rings or paths."""
        im, d = canvas()
        for line in self.data["lines"]:
            d.line([v.xy(*p) for p in line], 1)
        y, x = np.mgrid[0:H, 0:W]
        f = bits(im) & ((x + y) % 2 == 0)                   # dotted, so the planes stand out
        for k in range(1, 6) if not plain else ():
            f |= (abs(self.far - k * v.ring * v.mile) < .5) & ((self.bearing * k * 30 / np.pi * 2) % 1 < .3)
        if not plain:
            if v.mile != MILE:
                f |= self._paths(v, [p for p in self.past if min(q[3] for q in p) < LOW], self.now)
            f |= self._paths(v, [p["path"] for p in v.planes if len(p["path"]) > 1], self.now, self.now - RECENT)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        ends = {}
        for airport, _, *at in self.data["runways"]:
            a, b = v.xy(*at[:2]), v.xy(*at[2:])
            d.line([a, b], 1, 1 if v.mile == MILE else 3)
            ends.setdefault(airport, []).extend([a, b])
        v.taken = np.zeros((H, W), bool)                    # where tags can't go
        for airport in AIRPORTS:
            tx = int(np.mean([a for a, _ in ends[airport]])) - 9
            ty = int(max(b for _, b in ends[airport])) + 2
            if not (2 < tx < W - 22 and 2 < ty < H - 14):
                continue
            d.rectangle((tx - 1, ty, tx + 18, ty + 10), 0)
            d.text((tx, ty), airport, 1, self.small)
            v.taken[ty:ty + 11, tx - 1:tx + 19] = True
        v.map = np.array(im)
        macui.caption(v.map, credit, 12, H - 18)
        if v.pop is not None:
            h, w = v.pop.shape
            v.taken[:h + 12, W - w - 12:] = True
        v.taken[H - 20:, :20 + int(font(9, "Geneva").getlength(credit))] = True

    def _tags(self, v):
        """Give each plane the first free spot around it for its tag. No room, no tag."""
        for p in v.planes:                                  # nothing may cover a plane, wherever it gets to
            for t in (v.start, (v.start + v.end) / 2, v.end):
                x, y = int(p["x"] + p["dx"] * t), int(p["y"] + p["dy"] * t)
                v.taken[max(y - 2, 0):max(y + 3, 0), max(x - 2, 0):max(x + 3, 0)] = True
        for p in sorted(v.planes, key=lambda p: (not p["alarm"], p["vfr"], p["far"])):
            w = max(len(p["lines"][0]), len(p["place"]), 6) * 6 + 1
            h = 20 + 10 * bool(p["alarm"]) + 10 * bool(p["place"])
            for gap in (6, 9):                              # close by, so it's clear whose it is
                spots = [(gap, -h - gap + 4), (gap, gap - 4), (-w - gap, -h - gap + 4), (-w - gap, gap - 4),
                         (gap + 3, -h // 2), (-w - gap - 3, -h // 2)]
                for ox, oy in spots:
                    x0, x1 = sorted(p["x"] + ox + p["dx"] * t for t in (v.start, v.end))
                    y0, y1 = sorted(p["y"] + oy + p["dy"] * t for t in (v.start, v.end))
                    at = np.s_[int(y0):int(y1) + h + 1, int(x0):int(x1) + w + 1]
                    if x0 > 1 and x1 + w < W - 1 and y0 > 1 and y1 + h < H - 1 and not v.taken[at].any():
                        v.taken[at] = True
                        p["tag"] = ox, oy, w, h
                        break
                if p["tag"]:
                    break

    def _draw(self, d, p, t, blink):
        """One plane as the beam found it at time t."""
        x, y = round(p["x"] + p["dx"] * t), round(p["y"] + p["dy"] * t)
        if len(p["path"]) > 1:
            d.line((x, y, p["x"], p["y"], *p["last"]), 1)
        else:
            d.line((x, y, x - p["dx"] * TRAIL, y - p["dy"] * TRAIL), 1)
        if p["vfr"]:
            d.rectangle((x - 2, y - 2, x + 2, y + 2), 0)
            d.line((x - 2, y, x + 2, y), 1); d.line((x, y - 2, x, y + 2), 1)
        else:
            d.rectangle((x - 2, y - 2, x + 2, y + 2), 1, 0)
        if not p["tag"]:
            return
        ox, oy, w, h = p["tag"]
        tx, ty = x + round(ox), y + round(oy)
        d.rectangle((tx, ty, tx + w - 1, ty + h - 1), 0)
        name, alt, speed = p["lines"]
        if p["alarm"]:
            if blink:
                d.text((tx + 1, ty - 1), p["alarm"], 1, self.small)
            ty += 10
        d.text((tx + 1, ty - 1), name, 1, self.small)
        if p["place"]:
            ty += 10
            d.text((tx + 1, ty - 1), p["place"], 1, self.small)
        d.text((tx + 1, ty + 9), alt, 1, self.small)
        d.text((tx + 25, ty + 9), speed, 1, self.small)
        if p["way"]:
            ax, top, tip = tx + 21, ty + 11, 0 if p["way"] == "up" else 6
            d.line((ax, top, ax, top + 6), 1)
            inward = 1 if tip == 0 else -1
            d.point([(ax - 1, top + tip + inward), (ax + 1, top + tip + inward)], 1)

    def _scope(self, v, i):
        """A view as it looks on frame i."""
        t = i / self.fps
        beam = t / TURN * 2 * np.pi
        behind = (beam - self.bearing) % (2 * np.pi)
        glow = np.clip(1 - behind / TAIL, 0, 1) ** 2 * .45
        im = Image.fromarray(v.map | bayer(glow))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        cx, cy = W // 2, H // 2
        d.line((cx, cy, cx + 400 * np.sin(beam), cy - 400 * np.cos(beam)), 1)
        for p in v.planes:
            x, y = p["x"] + p["dx"] * t, p["y"] + p["dy"] * t
            at = np.arctan2(x - cx, cy - y) % (2 * np.pi)
            seen = t - ((beam - at) % (2 * np.pi)) / (2 * np.pi) * TURN         # when the beam last hit it
            self._draw(d, p, min(max(seen, 0), v.end), i // 7 % 2 == 0)
        f = np.array(im)
        self._pop_up(f, v, i)
        return f

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        """The planes on the scope, clockwise from north, as the beam finds them. After a minute with no news of them they stop where they are."""
        if not hasattr(self, "hand"):
            v = self.hand = View(LON, LAT, MILE, RING, 0, 60)
            self.papers, self.printers, self.looked = {}, {}, None
            v.pop, v.planes = None, []
            v.planes = sorted((p for p in map(lambda p: self._plane(p, v), self.sky) if p),
                              key=lambda p: np.arctan2(p["x"] - W / 2, H / 2 - p["y"]) % (2 * np.pi))
            self._map(v, f"{len(v.planes)} planes, {self.source}", plain=True)
            im, d = canvas()
            for p in v.planes:
                if len(p["path"]) > 1:
                    d.line(self._trail(p["path"], self.now), 1)
            v.map |= bits(im) & ~v.taken
            self._tags(v)
        return len(self.hand.planes)

    OPEN = 15                                               # seconds the details stay up, or longer if there's something to read
    open_for, ASK = OPEN, 1                                 # and seconds before we ask what it's been saying, so turning past one doesn't

    def pick(self, n, opened, t, age):
        """The scope with a box around one plane and its trail blinking, and its details if it's open."""
        v = self.hand
        p = v.planes[n]
        f = self._scope(v, round(t * self.fps))
        beam_at = min(self._last(p, t), v.end)
        x, y = round(p["x"] + p["dx"] * beam_at), round(p["y"] + p["dy"] * beam_at)
        r = 9 + round(10 * max(1 - age * 5, 0))              # it closes in on the plane
        im, d = canvas()
        trail = self._trail(p["path"], self.now) if len(p["path"]) > 1 else [(x - p["dx"] * TRAIL, y - p["dy"] * TRAIL)]
        d.line([(x, y), *trail], 1, 3)
        f[bits(im)] = age * 3 % 1 < .6
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.rectangle((x - 2, y - 2, x + 2, y + 2), 1, 0)
        for a in (-1, 1):
            for b in (-1, 1):
                d.line((x + a * r, y + b * (r - 5), x + a * r, y + b * r, x + a * (r - 5), y + b * r), 1, 2)
        f = np.array(im)
        trip = " to ".join(dict.fromkeys(city for _, city in p["stops"]))
        if not opened:
            self.looked = None
            macui.caption(f, ", ".join(filter(None, (p["name"] or "No name", p["airline"] or ("private plane" if p["vfr"] else ""), trip))), W - 10, H - 18, True)
            return f
        if self.looked is None or self.looked[0] != n:
            self.looked = n, t, W - 250 if x < W / 2 else 8      # it stays on that side, wherever the plane gets to
            self.open_for = self.OPEN
            self.papers.pop(n, None)
            if n in self.printers:                          # it's been open before: print it again
                self.printers[n].began = None
        box = self.looked[2], 12, 242, 312
        if age < .3:
            macui.opening(f, (x - 9, y - 9, 18, 18), box, age / .3)
            return f
        if n not in self.papers:
            self.papers[n] = self._paper(p, box, trip)
        look, ways, m = self.papers[n]
        bx, by, bw, bh = box
        f[by:by + bh + 1, bx:bx + bw + 1] = look[by:by + bh + 1, bx:bx + bw + 1]
        self._route_line(f, p, ways, m, age)
        self._messages(f, n, p, 14 if bx > W / 2 - 10 else W - 240, t)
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

    def _paper(self, p, box, trip):
        """A plane's details, with a map of where it's going: (the window, the ways to draw on the map, the map)."""
        x, y, w, h = box
        small = font(12)
        rows = [("Airline", p["airline"] or ("Private" if p["vfr"] else "Not on file")), ("Airplane", make(p["type"]) or p["type"] or "Not on file"), ("Route", trip or "Not on file"),
                ("Altitude", f"{p['alt']:,.0f} ft" + dict(up=", climbing", down=", descending").get(p["way"], "")),
                ("Speed", f"{p['knots']:.0f} knots, {p['knots'] * 1.151:.0f} mph"), ("Heading", f"{compass(p['track'])}, {p['track']:.0f}\u00b0"),
                ("Squawk", (p["squawk"] or "None") + (f", {p['alarm']}!" if p["alarm"] else ", flying by eye" if p["vfr"] else ""))]
        f = np.zeros((H, W), bool)
        for k, (what, answer) in enumerate(rows):
            answer = plain(answer)
            while small.getlength(answer) > w - 88:
                answer = answer[:-2].rstrip() + "\u2026"
            rows[k] = what, answer
        macui.info(f, box, p["name"] or "No name", rows)
        lat = self.hand.lat - (p["y"] - H / 2) / self.hand.mile / 60                      # where it is, back from the scope
        lon = self.hand.lon + (p["x"] - W / 2) / self.hand.mile / 60 / np.cos(np.radians(LAT))
        p["here"] = lon, lat
        spots = [(a, b) for _, a, b in p["spots"]]
        if len(spots) > 1:
            ways = [world.great_circle(a, b) for a, b in zip(spots, spots[1:])]
            for one, two in zip(ways, ways[1:]):            # keep them on the same side of the world
                two[:, 0] += 360 * round((one[-1, 0] - two[0, 0]) / 360)
        else:                                               # nobody says where to, so only straight on
            far = 4.
            ways = [np.array([(lon + k * far * np.sin(np.radians(p["track"])) / np.cos(np.radians(lat)), lat + k * far * np.cos(np.radians(p["track"]))) for k in np.linspace(0, 1, 30)])]
        frame = x + 10, y + 152, w - 20, h - 162
        m = world.around(frame, np.vstack([*ways, [(lon, lat)]]))
        mx, my, mw, mh = frame
        f[m.inside] = False
        f[m.land] = bayer(np.full((H, W), .22))[m.land]
        f[m.states] = True
        f[m.coast] = True
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.rectangle((mx - 1, my - 1, mx + mw, my + mh), None, 0)
        known = {code: way[k] for way, pair in zip(ways, zip(p["spots"], p["spots"][1:])) for (code, _, _), k in zip(pair, (0, -1))}
        for code, spot in known.items():
            ax, ay = m.at(*spot)
            tx, ty = min(max(ax - 9, mx + 2), mx + mw - 21), ay + 5 if ay + 17 < my + mh else ay - 17
            d.rectangle((tx - 1, ty, tx + len(code) * 6, ty + 10), 0)
            d.text((tx, ty), code, 1, self.small)
            d.ellipse((ax - 3, ay - 3, ax + 3, ay + 3), 1, 0)
        if not known:
            macui_words = f"Headed {compass(p['track'])}"
            d.rectangle((mx + 3, my + 3, mx + 7 + int(self.small.getlength(macui_words)), my + 14), 0)
            d.text((mx + 5, my + 3), macui_words, 1, self.small)
        return np.array(im), ways, m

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
        if leg >= len(TOUR):
            k = i - LEG * len(TOUR)
            return self._scope(self.region[-1], i) if k < LAST else self._replay(k - LAST)
        near, box, full = self.close[leg], self.boxes[leg], (0, 0, W, H)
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
            f = self._scope(near, i)
            self._help(f, near, i)
            return f
        a, b, n, r = (box, full, k, leg) if k < ZOOM else (full, box, k - ZOOM - STAY, leg + 1)
        under = self._scope(self.region[r], i)
        return next(itertools.islice(transitions.zoom(under, a, b, ZOOM - transitions.TRAIL), n, None))

    def _replay(self, k):
        """Everything that's flown by lately, sped up, with a clock to say when it is."""
        go = min(k / LAPSE, 1)
        t = self.since + (self.now - self.since) * go
        im, d = canvas()
        trails = [self._trail(path, t) for path in self.tracks if path[0][0] <= t <= path[-1][0] + 20]
        for trail in trails:
            if len(trail) > 1:
                d.line(trail, 1)
        im = Image.fromarray(self.lapse.map | bits(im) & ~self.lapse.taken)       # nothing runs through the names
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for (x, y), *_ in trails:                           # planes last, so no trail crosses one
            d.rectangle((x - 2, y - 2, x + 2, y + 2), 1, 0)
        d.rounded_rectangle((8, 8, 142, 58), 6, 0, 1)
        d.ellipse((14, 13, 54, 53), 1)
        clock = dt.datetime.fromtimestamp(t)
        for n in range(12):
            s, c = np.sin(n * np.pi / 6), np.cos(n * np.pi / 6)
            d.point((34 + 17 * s, 33 - 17 * c), 0)
        for turn, long, wide in (((clock.hour % 12 + clock.minute / 60) / 12, 9, 3), (clock.minute / 60 + clock.second / 3600, 15, 2)):
            d.line((34, 33, 34 + long * np.sin(turn * 2 * np.pi), 33 - long * np.cos(turn * 2 * np.pi)), 0, wide)
        d.text((64, 19), f"{clock:%-I:%M %p}", 1, font(12))
        d.text((64, 36), f"{round((self.now - self.since) / 60)} minutes", 1, font(9, "Geneva"))
        return np.array(im)

    def _trail(self, path, t):
        """Where a plane was at a time, then back along the way it came for ten miles, in pixels."""
        n = next((n for n, p in enumerate(path) if p[0] > t), len(path))
        points = [self.lapse.xy(*p[1:3]) for p in path[:n]][::-1]
        if n < len(path):                                   # on its way to the next point
            (x0, y0), (x1, y1) = points[0], self.lapse.xy(*path[n][1:3])
            k = (t - path[n - 1][0]) / max(path[n][0] - path[n - 1][0], 1)
            points.insert(0, (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k))
        trail, left = points[:1], BEHIND * self.lapse.mile
        for x, y in points[1:]:
            x0, y0 = trail[-1]
            step = np.hypot(x - x0, y - y0)
            if step >= left:                                # the last bit, cut to length
                return trail + [(x0 + (x - x0) * left / step, y0 + (y - y0) * left / step)]
            trail.append((x, y))
            left -= step
        return trail

    def _ants(self, f, x0, y0, x1, y1, i):
        """MacPaint's selection box: dashes that crawl along the edge."""
        for y in (y0, y1):
            f[y, x0:x1 + 1] = (np.arange(x0, x1 + 1) + y + i) % 8 < 5
        for x in (x0, x1):
            f[y0:y1 + 1, x] = (np.arange(y0, y1 + 1) + x + i) % 8 < 5
