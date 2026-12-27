"""New York harbor through a periscope, from off Governors Island. The boats are real ferries, where they really are, as large as they'd look."""
import math

import numpy as np

import art
import cryptids
import feeds
import icons
from paint import black, large, paragraph, pen, shape, words
from screen import H, W, bayer, font

FPS, EACH, TURN, VISIT = 15, 9, 1.8, 5                      # seconds for each boat, and to swing around to it, and how many boats
HERE = 40.6865, -74.0290                                    # lat, lon: in the Upper Bay, between Governors Island and the Statue
CX, CY, R = 166, 171, 158                                   # the eyepiece
HORIZON = 196
WIDE = 26                                                   # degrees across the eyepiece


def bearing(lat, lon):
    """(degrees from north, miles) from here."""
    x, y = math.radians(lon - HERE[1]) * math.cos(math.radians(HERE[0])), math.radians(lat - HERE[0])
    return math.degrees(math.atan2(x, y)) % 360, math.hypot(x, y) * 3958.8


def _off(a, b):
    return (a - b + 180) % 360 - 180


def _skyline():
    """How high the shore stands all the way around, in degrees, at every tenth of one."""
    a = np.arange(3600) / 10
    up = .28 + .10 * np.sin(np.radians(a * 7)) + .07 * np.sin(np.radians(a * 17 + 40))
    r = np.random.default_rng(1886)
    for middle, wide, tall, many in ((26, 17, 5.2, 60), (56, 16, 2.4, 40), (330, 20, 3.4, 40), (356, 12, 2.6, 24), (90, 24, .9, 40)):       # downtown, Brooklyn, Jersey City, midtown, Red Hook
        for _ in range(many):
            at, w = middle + r.normal(0, wide / 2.4), r.uniform(.5, 1.4)
            high = tall * math.exp(-((at - middle) / wide) ** 2) * r.uniform(.35, 1)
            on = abs(_off(a, at)) < w / 2
            up[on] = np.maximum(up[on], high)
    tower = _off(a, 19.5)                                   # One World Trade Center
    up = np.where(abs(tower) < .75, np.maximum(up, 8.4 - abs(tower) * .5), up)
    up = np.where(abs(tower) < .06, 10.6, up)
    return up


class Harbor:
    name, fps = "harbor", FPS
    uses = needs = "harbor",
    box, enter, title = None, "iris", "Harbor"
    loading = "Up periscope\u2026", art.bigger(icons.PERISCOPE)
    nothing = "all the ferries are in for the night."
    paged = flat = True

    def __init__(self, sample=False, when=None):
        d, self.at, _ = feeds.facts("harbor", sample, when)
        self.boats = []
        for b in d["boats"]:
            way, far = bearing(b["lat"], b["lon"])
            if not b.get("docked") and far < 9:
                self.boats.append(dict(b, way=way, far=far))
        if not self.boats:
            raise feeds.Nothing
        self.boats.sort(key=lambda b: (b["kind"] != "staten", b["far"]))                # the big ones, and then the nearest
        show = self.boats[:VISIT]
        self.show = sorted(range(len(show)), key=lambda n: show[n]["way"])
        self.seconds, self.frames = EACH * len(show), FPS * EACH * len(show)
        self.skyline = _skyline()
        self.visitor = cryptids.Somebody(5, ("nessie",))
        self.lens = shape((CX - R, CY - R, CX + R, CY + R), "ellipse")
        self.rim = shape((CX - R - 6, CY - R - 6, CX + R + 6, CY + R + 6), "ellipse") & ~self.lens

    def _where(self, b, t):
        """Its bearing and distance now: it's kept going since we heard from it."""
        gone = b["speed_kt"] * 1.15078 / 3600 * t
        a = math.radians(b["heading_deg"] or 0)
        x, y = b["far"] * math.sin(math.radians(b["way"])) + gone * math.sin(a), b["far"] * math.cos(math.radians(b["way"])) + gone * math.cos(a)
        return math.degrees(math.atan2(x, y)) % 360, max(math.hypot(x, y), .05)

    # -- what's out there -----------------------------------------------------------

    @staticmethod
    def _boat(d, m, kind, x, y, s, right):
        """A ferry side on, s pixels to the meter, going right or left. Its waterline's middle is at x, y."""
        way = 1 if right else -1

        def part(points, ink=1):
            p = [(x + way * a * s, y - b * s) for a, b in points]
            m.polygon(p, 1, 1); d.polygon(p, ink, 0)
        if kind == "staten":                                # orange, and the same at both ends
            part([(-47, 0), (47, 0), (49, 6), (-49, 6)], 0)
            for k, high in ((44, 9), (42, 13), (34, 17)):
                part([(-k, high - 4), (k, high - 4), (k, high), (-k, high)])
            for a in (-30, 27):
                part([(a, 17), (a + 5, 17), (a + 5, 20), (a, 20)])
            part([(-4, 17), (4, 17), (4, 24), (-4, 24)], 0)
            for b in (7, 11, 15):
                for a in range(-38, 39, 5 if s > 1.2 else 9):
                    if b < 14 or abs(a) < 31:
                        d.rectangle(sorted_box(x + way * a * s, y - b * s - max(s, 1), x + way * (a + 2.4) * s, y - b * s), 0)
        else:                                               # NYC Ferry's: a catamaran with a sharp bow and a wheelhouse up front
            part([(-13, 0), (12, 0), (15, 3.2), (-13, 3.2)], 0)
            part([(-12, 3.2), (11, 3.2), (9, 5.6), (-12, 5.6)])
            part([(-10, 5.6), (7, 5.6), (5, 8), (-10, 8)])
            part([(1, 8), (5, 8), (4, 10), (1, 10)])
            for b, last in ((3.9, 8), (6.3, 4)):
                for a in np.arange(-11 if b < 5 else -9, last, 2.4):
                    d.rectangle(sorted_box(x + way * a * s, y - (b + 1.1) * s, x + way * (a + 1.4) * s, y - b * s), 0)
            part([(-9, 8), (-8.4, 8), (-8.4, 12), (-9, 12)], 0)
        for k in range(1, 6):                               # its wake
            d.line((x - way * (14 if kind != "staten" else 48) * s - way * k * 9, y + k * 1.2, x - way * (14 if kind != "staten" else 48) * s - way * (k * 9 + 6), y + k * 1.2), 1, 2)
            m.line((x - way * (14 if kind != "staten" else 48) * s - way * k * 9, y + k * 1.2, x - way * (14 if kind != "staten" else 48) * s - way * (k * 9 + 6), y + k * 1.2), 1, 2)

    def _sights(self, d, look, px):
        at = lambda a: CX + _off(a, look) * px
        x = at(276)
        if abs(x - CX) < R + 60:                            # the Statue of Liberty, on her island
            s, y = 7.2 * px / 93, HORIZON                   # 93 meters to the torch
            p = lambda pts, ink: d.polygon([(x + a * s, y - b * s) for a, b in pts], ink)
            p([(-60, 0), (60, 0), (52, 4), (-52, 4)], 1); p([(-20, 4), (20, 4), (17, 12), (-17, 12)], 1)
            p([(-9, 12), (9, 12), (7, 47), (-7, 47)], 1); p([(-8, 47), (8, 47), (6, 70), (3, 78), (-4, 78), (-7, 68)], 1)
            d.ellipse((x - 4 * s, y - 85 * s, x + 4 * s, y - 76 * s), 1)
            for a in (-35, -15, 5, 25, 45):
                q = math.radians(a - 5)
                d.line((x, y - 81 * s, x + 9 * s * math.sin(q), y - 81 * s - 9 * s * math.cos(q)), 1, 1)
            d.line((x + 5 * s, y - 72 * s, x + 11 * s, y - 91 * s), 1, max(round(3.4 * s), 2))
            d.ellipse((x + 8.6 * s, y - 97 * s, x + 14 * s, y - 90 * s), 1)
        x = at(204)
        if abs(x - CX) < R + 120:                           # the Verrazzano
            w, y = 6.4 * px, HORIZON
            deck, top = y - .75 * px, y - 2.3 * px
            for q in (x - w / 2, x + w / 2):
                d.rectangle((q - 3, top, q + 3, y), 1)
            d.line((x - w, deck, x + w, deck), 1, 3)
            for k in range(-20, 20):
                u, v = k / 20, (k + 1) / 20
                h = lambda u: top + (deck - 6 - top) * (1 - (u / .5) ** 2) if abs(u) <= .5 else top + (deck - top) * (abs(u) - .5) * 2
                d.line((x + u * w, h(u), x + v * w, h(v)), 1, 2)
                d.line((x + u * w, h(u), x + u * w, deck), 1, 1)
        for a in (118, 121, 124.5, 128):                    # the cranes at Red Hook
            x = at(a)
            if abs(x - CX) < R + 30:
                y, s = HORIZON, px / 10
                d.line((x - 5 * s, y, x - 5 * s, y - 22 * s), 1, 2); d.line((x + 5 * s, y, x + 5 * s, y - 22 * s), 1, 2)
                d.line((x - 12 * s, y - 22 * s, x + 22 * s, y - 22 * s), 1, 2); d.line((x + 1 * s, y - 32 * s, x + 20 * s, y - 22 * s), 1, 1); d.line((x + 1 * s, y - 32 * s, x - 5 * s, y - 22 * s), 1, 2)

    def _look(self, look, t, b=None):
        """The view, looking that way."""
        f, px = black(), 2 * R / WIDE
        cols = np.arange(CX - R, CX + R + 1)
        a = (look + (cols - CX) / px) % 360
        high = HORIZON - self.skyline[(a * 10).astype(int) % 3600] * px
        y = np.arange(H)[:, None]
        shore = (y >= high[None, :]) & (y < HORIZON)
        f[:, cols] = shore & bayer(np.full((H, len(cols)), .42))
        with pen(f) as d:
            self._sights(d, look, px)
        depth = np.maximum(y - HORIZON, 0) / (H - HORIZON)  # the water, choppier up close
        x = (cols - CX)[None, :] / (.12 + depth) + look * px * 6
        chop = np.sin(x * .11 + t * 1.3 + depth * 60) + np.sin(x * .053 - t * .9 + depth * 95) + np.sin(depth * 170 - t * 2.2 + x * .02)
        f[:, cols] |= (y >= HORIZON + 2) & (chop > 1.75 - depth * .4)
        others = [q for q in self.boats if q is not b] + ([b] if b else [])
        for q in others:
            way, far = self._where(q, t)
            x = CX + _off(way, look) * px
            s = px * math.degrees(1 / (far * 1609.34))      # pixels to a meter, truly
            long = 48 if q["kind"] == "staten" else 14
            s = max(s * 1.6, (58 if q is b else 16) / long)                 # but never too small to make out
            if abs(x - CX) > R + long * s:
                continue
            g, m = black(), black()
            down = min(HORIZON + 6 + 40 * (s * long / 150), HORIZON + 70)
            with pen(g) as d, pen(m) as e:
                self._boat(d, e, q["kind"], x, down + 1.5 * math.sin(t * 1.7 + far), min(s, 150 / long), math.sin(math.radians((q["heading_deg"] or 0) - way)) >= 0)
            f[m] = g[m]
        who = self.visitor.now(t)
        if who:                                             # not in the ferry's timetable
            pic = cryptids.look(who) if t % 9 > 6.5 else cryptids.walk(who, t / 2)
            x = CX + _off(self.boats[self.show[0]]["way"] + 6 + t * .15, look) * px
            if abs(x - CX) < R + 50:
                g, m = black(), black()
                art.stamp(g, pic, round(x) - 50, HORIZON - 30); art.stamp(m, (pic[1], pic[1]), round(x) - 50, HORIZON - 30)
                f[m] = g[m]
        f &= self.lens
        f |= self.rim
        with pen(f) as d:                                   # the marks in the eyepiece
            for k in range(-12, 13):
                x = CX + (round(look) - look + k) * px
                if abs(x - CX) < R - 20:
                    mark = (round(look) + k) % 360
                    d.line((x, CY - R + 34, x, CY - R + (48 if mark % 5 == 0 else 41)), 1, 2)
                    if mark % 15 == 0:
                        name = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}.get(mark, str(mark))
                        w = font(24, "New York").getlength(name) / 2 + 3
                        d.rectangle((x - w, CY - R + 50, x + w, CY - R + 78), 0); words(d, x, CY - R + 50, name, font(24, "New York"), 1, .5)
            d.line((CX, CY + 96, CX, CY + R), 1, 2); d.line((CX - R, HORIZON, CX - R + 22, HORIZON), 1, 2); d.line((CX + R - 22, HORIZON, CX + R, HORIZON), 1, 2)
        return f

    def _card(self, f, b):
        with pen(f) as d:
            x, w = 338, 166
            end = paragraph(d, x, 14, "Staten Island Ferry" if b["kind"] == "staten" else f"{b['route']} ferry".replace("-", " "), w, 110, (36, 24, 18))
            d.line((x, end + 6, 504, end + 6), 1, 3)
            words(d, x, end + 10, "going to", font(24, "New York"))
            to = "Manhattan" if b["to"] == "Whitehall" else b["to"].split("/")[0].replace("Midtown West 39th St-Pier 79", "Midtown").replace("St.", "St").strip()
            end = paragraph(d, x, end + 38, to, w, 88, (36, 24, 18))
            words(d, 504, 262, f"{b['speed_kt'] * 1.15078:.0f} mph", font(36, "New York"), 1, 1)
            words(d, 504, 306, f"{b['far']:.1f} miles off", font(24, "New York"), 1, 1)
        return f

    def _toward(self, n, was, t, age):
        """Swing around from one boat, or a bearing, to another."""
        b = self.boats[n]
        way, _ = self._where(b, t)
        k = min(age / TURN, 1)
        k = k * k * (3 - 2 * k)
        f = self._look((was + _off(way, was) * k) % 360, t, b)
        return self._card(f, b) if k == 1 else f

    def frame(self, i):
        t = i / FPS
        k, age = divmod(t, EACH)
        k = int(k)
        was = self._where(self.boats[self.show[k - 1]], t)[0] if k else (self.boats[self.show[0]]["way"] - 50) % 360
        return self._toward(self.show[k], was, t, age)

    def stops(self):
        return len(self.boats)

    def first_stop(self, i):
        return self.show[min(i // (FPS * EACH), len(self.show) - 1)]

    def pick(self, n, opened, t, age):
        return self._toward(n, self.boats[n - 1]["way"], t, age)


def sorted_box(a, b, c, d):
    return min(a, c), min(b, d), max(a, c), max(b, d)
