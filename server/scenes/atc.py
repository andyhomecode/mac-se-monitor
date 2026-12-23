"""Everything flying around New York, on an air traffic controller's radar scope.

One look at OpenSky gives each plane's position, speed and heading. From there they fly
straight on, and each one only moves when the beam passes over it, as on a real scope.

A plane's tag is its callsign, then its altitude in hundreds of feet, an arrow if it's
climbing or descending, and its speed in tens of knots. The line behind it is where it's
been for the last half a minute. Small crosses are private planes flying by eye (squawk 1200).

Now and then the arrow drags a box around an airport and the scope zooms in on it. There it
shows only airliners going in or out, with where from or where to. One whose route isn't on
file is shown too, without a city.

If the FAA has delays at one of those airports, a box pops up in the top right corner to say so."""
import itertools
import json
import os
import re
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, DATA, bayer, canvas, bits, font
import art
import feeds
import macui
import transitions
from scenes.gazette import plain, wrap

LON, LAT = -73.93, 40.74                                    # the middle: between LaGuardia and Newark
MILE = 7.2                                                  # pixels per nautical mile
CLOSER = 2.5                                                # times bigger, zoomed in on an airport
RING = 10                                                   # miles between range rings; 5 up close
TRAIL = 30                                                  # seconds of flight the line behind shows
TURN = 5                                                    # seconds for the beam to go round
TAIL = np.radians(50)                                       # how far the glow trails behind it
AIRPORTS = {"LGA", "JFK", "EWR", "TEB"}                     # the ones that get a name
TOUR = (("LGA", "LaGuardia"), ("JFK", "Kennedy"), ("EWR", "Newark"))
EMERGENCY = {"7500": "HIJ", "7600": "RDO", "7700": "EMRG"}  # what a real scope puts in the tag
FPS = 15
# One leg of the tour, in frames: the region, the arrow, dragging the box, zooming in, the airport, zooming out.
ZOOM = 7 + transitions.TRAIL
LOOK, REACH, DRAG, STAY = 5 * FPS, 12, 14, 10 * FPS
LEG = LOOK + REACH + DRAG + ZOOM + STAY + ZOOM
POP_AT, POP = FPS, 6                                        # when the delays pop up, and how long that takes
LAST = 2 * FPS                                              # one more look at the region, to finish


class View:
    """A piece of the sky at one scale, for one stretch of time: its map, and the planes to show."""

    def __init__(self, lon, lat, mile, ring, start, end):
        self.lon, self.lat, self.mile, self.ring, self.start, self.end = lon, lat, mile, ring, start, end

    def xy(self, lon, lat):
        return (W / 2 + (lon - self.lon) * 60 * np.cos(np.radians(LAT)) * self.mile,
                H / 2 - (lat - self.lat) * 60 * self.mile)


class ATC:
    name, fps, frames = "atc", FPS, LEG * len(TOUR) + LAST
    box, enter, title = None, "iris", "ATC"
    loading = "Counting the airplanes\u2026", art.bigger(art.SCOPE)

    def __init__(self, sample=False, when=None):
        dlon, dlat = 38 / 60 / np.cos(np.radians(LAT)), 24 / 60
        sky = feeds.traffic(tuple(round(float(v), 2) for v in (LAT - dlat, LON - dlon, LAT + dlat, LON + dlon)), sample)
        self.small = font(9, "Monaco")
        clock = sky["time"].astimezone().strftime("%-I:%M %p")
        self.source = f"OpenSky, {clock}" if sky["live"] else "all made up"
        with open(os.path.join(DATA, "newyork.json")) as f:
            self.data = json.load(f)
        gy, gx = np.mgrid[0:H, 0:W]
        self.far = np.hypot(gx - W // 2, gy - H // 2)
        self.bearing = np.arctan2(gx - W // 2, H // 2 - gy) % (2 * np.pi)       # clockwise from north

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
        names = sorted({p["name"] for planes in flights.values() for p in planes})
        routes = {} if sample else feeds.routes(names)
        for k, ((code, name), v) in enumerate(zip(TOUR, self.close)):
            v.pop, v.pop_at = self._delay_box([e for e in delays if e["code"] == code]), round(v.start * FPS) + ZOOM + POP_AT // 2
            v.planes = [p for p in flights[code] if self._route(p, code, routes.get(p["name"]))]
            self._map(v, f"{name}: {len(v.planes)} airliner{'s' * (len(v.planes) != 1)}, {self.source}")
            self._tags(v)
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
        return dict(x=x, y=y, dx=dx, dy=dy, way=way, vfr=p["squawk"] == "1200", name=p["name"], place="",
                    lines=(p["name"] or "?", f"{round(p['alt'] / 100):03d}", f"{round(p['knots'] / 10):02d}"),
                    alarm=EMERGENCY.get(p["squawk"]), tag=None,
                    far=np.hypot(mx - W / 2, my - H / 2))

    def _route(self, p, code, stops):
        """Does it use this airport? If so, note where from or where to.

        Not on file counts as yes for the airlines we know; the rest are mostly private jets."""
        if not stops:
            return p["name"][:3] in feeds.NAMES["airlines"]
        codes = [c for c, _ in stops]
        if code not in codes:
            return False
        legs = [("to", b) for a, b in zip(codes, codes[1:]) if a == code] + \
               [("from", a) for a, b in zip(codes, codes[1:]) if b == code]
        # On a round trip it could be either, so go by whether it's climbing.
        likely = [leg for leg in legs if leg[0] == ("to" if p["way"] == "up" else "from")] or legs
        if likely:
            p["place"] = " ".join(likely[0])
        return True

    def _map(self, v, credit):
        im, d = canvas()
        for line in self.data["lines"]:
            d.line([v.xy(*p) for p in line], 1)
        y, x = np.mgrid[0:H, 0:W]
        f = bits(im) & ((x + y) % 2 == 0)                   # dotted, so the planes stand out
        for k in range(1, 6):
            f |= (abs(self.far - k * v.ring * v.mile) < .5) & ((self.bearing * k * 30 / np.pi * 2) % 1 < .3)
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
            self._draw(d, p, max(seen, 0), i // 7 % 2 == 0)
        f = np.array(im)
        self._pop_up(f, v, i)
        return f

    def frame(self, i):
        leg, k = divmod(i, LEG)
        if leg == len(TOUR):
            return self._scope(self.region[-1], i)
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
