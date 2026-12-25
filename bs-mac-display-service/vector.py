"""Drawing the way a vector screen did, with nothing but straight lines: its letters, and the Earth as a wire globe."""
import functools

import numpy as np

from world import _rings

# Strokes from point to point on a grid 5 wide and 7 tall: "40" is the top right corner, "06" the bottom left
_LETTERS = {
    "A": "06 02 20 42 46|04 44", "B": "00 06 36 45 44 33 03|33 42 41 30 00", "C": "41 30 10 01 05 16 36 45", "D": "00 06 26 44 42 20 00", "E": "40 00 06 46|03 33", "F": "40 00 06|03 33",
    "G": "41 30 10 01 05 16 36 45 43 23", "H": "00 06|40 46|03 43", "I": "10 30|20 26|16 36", "J": "40 45 36 16 05", "K": "00 06|40 03 46", "L": "00 06 46", "M": "06 00 23 40 46", "N": "06 00 46 40",
    "O": "10 30 41 45 36 16 05 01 10", "P": "06 00 30 41 42 33 03", "Q": "10 30 41 45 36 16 05 01 10|24 46", "R": "06 00 30 41 42 33 03|23 46", "S": "41 30 10 01 02 13 33 44 45 36 16 05", "T": "00 40|20 26",
    "U": "00 05 16 36 45 40", "V": "00 26 40", "W": "00 16 23 36 40", "X": "00 46|40 06", "Y": "00 23 40|23 26", "Z": "00 40 06 46",
    "0": "10 30 41 45 36 16 05 01 10|41 05", "1": "11 20 26|16 36", "2": "01 10 30 41 42 06 46", "3": "00 40 23 33 44 45 36 16 05", "4": "36 30 04 44", "5": "40 00 03 33 44 45 36 16 05",
    "6": "40 20 02 05 16 36 45 44 33 03", "7": "00 40 16", "8": "10 30 41 42 33 13 02 01 10|13 04 05 16 36 45 44 33", "9": "06 26 44 41 30 10 01 02 13 43",
    "-": "13 33", ".": "26 26", ",": "25 16", "'": "20 21", ":": "22 22|25 25", "/": "06 40", "+": "21 25|03 43", "?": "01 10 30 41 42 23 24|26 26", "!": "20 24|26 26", "(": "30 21 25 36", ")": "10 21 25 16", "&": "46 01 10 20 21 04 05 16 26 44"}
_STROKES = {c: [[(int(p[0]), int(p[1])) for p in run.split()] for run in v.split("|")] for c, v in _LETTERS.items()}
STEP = 5.7                                                  # from one letter to the next, on that grid


def width(text, tall):
    return (len(text) * STEP - (STEP - 4)) * tall / 6 if text else 0


def write(d, x, y, text, tall=18, ink=1, wide=2, align=0, most=None):
    """One line in capitals. align: as in paint.words. most: only this many letters, for typing it out."""
    text = text.upper().replace("\u2019", "'").replace("\u2014", "-").replace("\u2013", "-")
    k = tall / 6
    x -= width(text, tall) * align
    for n, c in enumerate(text[:most]):
        for run in _STROKES.get(c, ()):
            pts = [(round(x + (n * STEP + a) * k), round(y + b * k)) for a, b in run]
            if len(set(pts)) == 1:
                d.rectangle((*pts[0], pts[0][0] + wide - 1, pts[0][1] + wide - 1), ink)
            else:
                d.line(pts, ink, wide)


def wrapped(text, tall, room):
    """The lines a text takes in that much room."""
    out = [""]
    for word in text.split():
        longer = (out[-1] + " " + word).strip()
        if out[-1] and width(longer, tall) > room:
            out.append(word)
        else:
            out[-1] = longer
    return out


def on_sphere(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)


@functools.lru_cache(None)
def _coasts():
    """Every coastline as points on the sphere, and where one line stops and the next begins."""
    pts = [on_sphere(*np.array(r, float).T) for r in _rings()]
    return np.concatenate(pts), np.concatenate([np.r_[np.ones(len(p) - 1, bool), False] for p in pts])


@functools.lru_cache(None)
def _grid():
    """Lines of latitude and longitude, the same way."""
    runs = [on_sphere(np.full(37, lon), np.linspace(-80, 80, 37)) for lon in range(-180, 180, 30)] + [on_sphere(np.linspace(-180, 180, 73), np.full(73, lat)) for lat in range(-60, 61, 30)]
    return np.concatenate(runs), np.concatenate([np.r_[np.ones(len(p) - 1, bool), False] for p in runs])


class Globe:
    """The Earth, seen from FAR times its radius away, with (lon, lat) in the middle. r: how large it is on the screen."""
    FAR = 4.

    def __init__(self, lon, lat, r, x, y):
        a, b = np.radians(lon), np.radians(lat)
        turn = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        tip = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
        self.turn, self.x, self.y, self.r = tip @ turn, x, y, r
        self.k = r * np.sqrt(self.FAR ** 2 - 1)

    def _see(self, p):
        q = p @ self.turn.T
        away = self.FAR - q[..., 2]
        return self.x + self.k * q[..., 0] / away, self.y - self.k * q[..., 1] / away, q[..., 2] > 1 / self.FAR

    def at(self, lon, lat, up=1.):
        """(x, y, can we see it?). up: how far from the middle of the Earth, where its surface is 1."""
        x, y, seen = self._see(on_sphere(lon, lat) * up)
        return float(x), float(y), bool(seen) if up == 1 else self.at(lon, lat)[2]

    def _lines(self, d, pts, joined, ink, wide):
        x, y, seen = self._see(pts)
        ok = joined[:-1] & seen[:-1] & seen[1:]
        for a, b, c, e in np.stack([x[:-1], y[:-1], x[1:], y[1:]], 1)[ok].round().astype(int).tolist():
            d.line((a, b, c, e), ink, wide)

    def draw(self, d, grid=True, coast=1):
        if grid:
            fine = np.concatenate([_grid()[0], (_grid()[0][:-1] + _grid()[0][1:])[_grid()[1][:-1]] / 2])     # as dots
            x, y, seen = self._see(fine / np.linalg.norm(fine, axis=1, keepdims=True))
            d.point(list(zip(x[seen].round().tolist(), y[seen].round().tolist())), 1)
        self._lines(d, *_coasts(), 1, coast)
        d.ellipse((self.x - self.r, self.y - self.r, self.x + self.r, self.y + self.r), None, 1)
