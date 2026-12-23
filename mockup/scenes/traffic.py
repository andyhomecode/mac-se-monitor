"""Everything flying around New York, on an air traffic controller's radar scope.

One look at OpenSky gives each plane's position, speed and heading. From there they fly
straight on, and each one only moves when the beam passes over it, as on a real scope.

A plane's tag is its callsign, then its altitude in hundreds of feet, an arrow if it's
climbing or descending, and its speed in tens of knots. The line ahead of it is where it
will be in half a minute. Small crosses are private planes flying by eye (squawk 1200)."""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, DATA, bayer, canvas, bits, font
import feeds
import macui

LON, LAT = -73.93, 40.74                                    # the middle: between LaGuardia and Newark
MILE = 7.2                                                  # pixels per nautical mile
RING = 10                                                   # miles between range rings
AHEAD = 30                                                  # seconds of flight the line in front shows
TURN = 5                                                    # seconds for the beam to go round
TAIL = np.radians(50)                                       # how far the glow trails behind it
AIRPORTS = {"LGA", "JFK", "EWR", "TEB"}                     # the ones that get a name
EMERGENCY = {"7500": "HIJ", "7600": "RDO", "7700": "EMRG"}  # what a real scope puts in the tag


class Traffic:
    name, fps, frames = "traffic", 15, 15 * TURN * 4
    box = 0, macui.MENU_H - 1, W, H - macui.MENU_H + 1

    def __init__(self, sample=False, when=None):
        x, y, w, h = self.box
        self.cx, self.cy = W // 2, y + macui.TITLE_H + macui.INFO_H + (h - macui.TITLE_H - macui.INFO_H) // 2
        dlon, dlat = 38 / 60 / np.cos(np.radians(LAT)), 23 / 60
        sky = feeds.traffic(tuple(round(float(v), 2) for v in (LAT - dlat, LON - dlon, LAT + dlat, LON + dlon)), sample)
        self.small = font(9, "Monaco")

        self.desk = macui.desktop(("File", "Edit", "Airport", "Special"), open="traffic")
        spare = self.desk.copy()
        self.inside = macui.window(spare, *self.box, "", info=("",))
        self.planes = [p for p in map(self._plane, sky["planes"]) if p]
        clock = sky["time"].astimezone().strftime("%-I:%M %p")
        self.inside = macui.window(self.desk, *self.box, "New York Approach", info=(
            f"{len(self.planes)} planes", f"{RING}-mile rings", f"OpenSky, {clock}" if sky["live"] else "made-up planes"))

        gy, gx = np.mgrid[0:H, 0:W]
        self.bearing = np.arctan2(gx - self.cx, self.cy - gy) % (2 * np.pi)      # clockwise from north
        self.map = self._map(np.hypot(gx - self.cx, gy - self.cy))
        self._tags()

    def xy(self, lon, lat):
        return (self.cx + (lon - LON) * 60 * np.cos(np.radians(LAT)) * MILE, self.cy - (lat - LAT) * 60 * MILE)

    def _plane(self, p):
        x, y = self.xy(p["lon"], p["lat"])
        per_second = p["knots"] / 3600 * MILE
        dx, dy = per_second * np.sin(np.radians(p["track"])), -per_second * np.cos(np.radians(p["track"]))
        x, y = x + dx * p["age"], y + dy * p["age"]
        rows, cols = self.inside
        if not (cols.start + 3 < x < cols.stop - 3 and rows.start + 3 < y < rows.stop - 3):
            return None
        way = "up" if p["climb"] > 300 else "down" if p["climb"] < -300 else ""
        return dict(x=x, y=y, dx=dx, dy=dy, way=way, vfr=p["squawk"] == "1200",
                    lines=(p["name"] or "?", f"{round(p['alt'] / 100):03d}", f"{round(p['knots'] / 10):02d}"),
                    alarm=EMERGENCY.get(p["squawk"]), tag=None,
                    far=np.hypot(x - self.cx, y - self.cy))

    def _map(self, r):
        with open(os.path.join(DATA, "newyork.json")) as f:
            data = json.load(f)
        im, d = canvas()
        for line in data["lines"]:
            d.line([self.xy(*p) for p in line], 1)
        y, x = np.mgrid[0:H, 0:W]
        f = bits(im) & ((x + y) % 2 == 0)                   # dotted, so the planes stand out
        for k in range(1, 5):
            f |= (abs(r - k * RING * MILE) < .5) & ((self.bearing * k * 30 / np.pi * 2) % 1 < .3)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        ends = {}
        for airport, _, *at in data["runways"]:
            a, b = self.xy(*at[:2]), self.xy(*at[2:])
            d.line([a, b], 1)
            ends.setdefault(airport, []).extend([a, b])
        self.taken = np.zeros((H, W), bool)                 # where tags can't go
        for airport in AIRPORTS:
            tx = int(np.mean([a for a, _ in ends[airport]])) - 9
            ty = int(max(b for _, b in ends[airport])) + 2
            d.rectangle((tx - 1, ty, tx + 18, ty + 10), 0)
            d.text((tx, ty), airport, 1, self.small)
            self.taken[ty:ty + 11, tx - 1:tx + 19] = True
        return np.array(im)

    def _tags(self):
        """Give each plane the first free spot around it for its tag. No room, no tag."""
        span = self.frames / self.fps
        rows, cols = self.inside
        for p in self.planes:                               # nothing may cover a plane, wherever it gets to
            for t in (0, span / 2, span):
                x, y = int(p["x"] + p["dx"] * t), int(p["y"] + p["dy"] * t)
                self.taken[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3] = True
        for p in sorted(self.planes, key=lambda p: (not p["alarm"], p["vfr"], p["far"])):
            w = max(len(p["lines"][0]), 6) * 6 + 1
            h = 20 + 10 * bool(p["alarm"])
            for gap in (6, 14, 24):
                spots = [(gap, -h - gap + 4), (gap, gap - 4), (-w - gap, -h - gap + 4), (-w - gap, gap - 4),
                         (gap + 3, -h // 2), (-w - gap - 3, -h // 2)]
                for ox, oy in spots:
                    x0, x1 = sorted((p["x"] + ox, p["x"] + ox + p["dx"] * span))
                    y0, y1 = sorted((p["y"] + oy, p["y"] + oy + p["dy"] * span))
                    at = np.s_[int(y0):int(y1) + h + 1, int(x0):int(x1) + w + 1]
                    if (x0 > cols.start + 1 and x1 + w < cols.stop - 1 and y0 > rows.start + 1 and y1 + h < rows.stop - 1
                            and not self.taken[at].any()):
                        self.taken[at] = True
                        p["tag"] = ox, oy, w, h
                        break
                if p["tag"]:
                    break

    def _draw(self, d, p, t, blink):
        """One plane as the beam found it at time t."""
        x, y = round(p["x"] + p["dx"] * t), round(p["y"] + p["dy"] * t)
        d.line((x, y, x + p["dx"] * AHEAD, y + p["dy"] * AHEAD), 1)
        if p["vfr"]:
            d.rectangle((x - 2, y - 2, x + 2, y + 2), 0)
            d.line((x - 2, y, x + 2, y), 1); d.line((x, y - 2, x, y + 2), 1)
        else:
            d.rectangle((x - 2, y - 2, x + 2, y + 2), 1, 0)
        if not p["tag"]:
            return
        ox, oy, w, h = p["tag"]
        tx, ty = x + round(ox), y + round(oy)
        d.line((x + np.sign(ox) * 3, y + np.sign(oy + h / 2) * 3 * (abs(oy + h / 2) > 4),
                tx if ox > 0 else tx + w, min(max(y, ty + 4), ty + h - 4)), 1)
        d.rectangle((tx, ty, tx + w - 1, ty + h - 1), 0)
        name, alt, speed = p["lines"]
        if p["alarm"]:
            if blink:
                d.text((tx + 1, ty - 1), p["alarm"], 1, self.small)
            ty += 10
        d.text((tx + 1, ty - 1), name, 1, self.small)
        d.text((tx + 1, ty + 9), alt, 1, self.small)
        d.text((tx + 25, ty + 9), speed, 1, self.small)
        if p["way"]:
            ax, top, tip = tx + 21, ty + 11, 0 if p["way"] == "up" else 6
            d.line((ax, top, ax, top + 6), 1)
            inward = 1 if tip == 0 else -1
            d.point([(ax - 1, top + tip + inward), (ax + 1, top + tip + inward)], 1)

    def frame(self, i):
        t = i / self.fps
        beam = t / TURN * 2 * np.pi
        behind = (beam - self.bearing) % (2 * np.pi)
        glow = np.clip(1 - behind / TAIL, 0, 1) ** 2 * .45
        im = Image.fromarray(self.map | bayer(glow))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.line((self.cx, self.cy, self.cx + 400 * np.sin(beam), self.cy - 400 * np.cos(beam)), 1)
        for p in self.planes:
            at = np.arctan2(p["x"] - self.cx, self.cy - p["y"]) % (2 * np.pi)
            seen = t - ((beam - at) % (2 * np.pi)) / (2 * np.pi) * TURN         # when the beam last hit it
            self._draw(d, p, max(seen, 0), i // 7 % 2 == 0)
        f = self.desk.copy()
        f[self.inside] = np.asarray(im)[self.inside]
        return macui.round_corners(f)
