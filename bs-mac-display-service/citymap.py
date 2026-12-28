"""A map of New York, any part of it at any size: the land, the water, and as many of the streets as there's room for. From data/city.npz, which getcity.py makes.

Places are in meters, east and south of a corner in New Jersey. A view is a square: (its left edge, its top edge, how wide it is)."""
import functools
import os

import numpy as np
from PIL import Image, ImageDraw

from screen import DATA

WIDEST = 2500, 7000, 20000                                  # a view this wide or less, in meters, has every street in it, or the ones with three lanes, or with four
WATER = 4                                                   # one dot in so many is white, in the water


@functools.lru_cache(1)
def _city():
    with np.load(os.path.join(DATA, "city.npz")) as z:
        d = {k: z[k] for k in z.files}
    for name in ("land", "far", "streets", "hoods"):
        at, points = d[name + "_at"].astype(int), d[name].astype(np.float32)
        d[name], d[name + "_at"] = points, at
        d[name + "_box"] = np.hstack([np.minimum.reduceat(points, at[:-1]), np.maximum.reduceat(points, at[:-1])])
    return d


def where(lon, lat):
    """Places on the map, from degrees: an array of (east, south)."""
    west, north, east_m, south_m = _city()["corner"]
    return np.column_stack([(np.asarray(lon) - west) * east_m, (north - np.asarray(lat)) * south_m])


@functools.lru_cache(1)
def everything():
    """The view with all five boroughs in it."""
    land = _city()["land"]
    low, high = land.min(0), land.max(0)
    size = float((high - low).max()) * 1.03
    x, y = (low + high) / 2 - size / 2
    return float(x), float(y), size


def _seen(name, view):
    """The runs that are at least partly in that view."""
    d, (x, y, size) = _city(), view
    box = d[name + "_box"]
    for k in np.nonzero((box[:, 0] < x + size) & (box[:, 2] > x) & (box[:, 1] < y + size) & (box[:, 3] > y))[0]:
        yield k, d[name][d[name + "_at"][k]:d[name + "_at"][k + 1]]


@functools.lru_cache(48)
def draw(view, dots):
    """That view, so many dots wide and tall. Land's white, and water's dark."""
    x, y, size = view
    scale = dots / size
    on = lambda p: [tuple(q) for q in ((p - (x, y)) * scale).tolist()]
    land, far, lines = (Image.new("1", (dots, dots)) for _ in range(3))
    for im, name in ((land, "land"), (far, "far")):
        d = ImageDraw.Draw(im)
        for _, p in _seen(name, view):
            d.polygon(on(p), 1)
    d, rank = ImageDraw.Draw(lines), _city()["rank"]
    least = sum(size > w for w in WIDEST)
    for k, p in _seen("streets", view):
        if rank[k] >= least:
            d.line(on(p), 1, 3 if rank[k] == 3 and least < 2 else 1 + int(rank[k] > max(least, 1)))
    land, far, lines = (np.array(im, bool) for im in (land, far, lines))
    v, u = np.mgrid[:dots, :dots]
    water = (u + 2 * (v % 2)) % WATER == 0
    f = np.where(land, True, np.where(far, (u + v) % 2 == 0, water))
    roads = lines & land
    f[lines & ~land] = True                                 # a bridge is white on the water
    f[roads] = False
    edge = land & ~(np.pad(land, 1)[:-2, 1:-1] & np.pad(land, 1)[2:, 1:-1] & np.pad(land, 1)[1:-1, :-2] & np.pad(land, 1)[1:-1, 2:])
    edge[[0, -1]] = edge[:, [0, -1]] = False
    f[edge] = False
    f.flags.writeable = False
    return f


def hoods(places):
    """[(its neighborhood, its borough)] for each of those places. The nearest, for one on a bridge."""
    d = _city()
    p, out = np.asarray(places, float), np.full(len(places), -1)
    for k in range(len(d["named"])):
        a = d["hoods"][d["hoods_at"][k]:d["hoods_at"][k + 1]]
        x0, y0, x1, y1 = d["hoods_box"][k]
        near = np.nonzero((p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1))[0]
        if len(near):
            b, (qx, qy) = np.roll(a, -1, 0), p[near].T[:, :, None]
            over = (a[:, 1] > qy) != (b[:, 1] > qy)
            with np.errstate(divide="ignore", invalid="ignore"):
                left = qx < a[:, 0] + (qy - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
            out[near[(over & left).sum(1) % 2 == 1]] = k
    whose = np.repeat(np.arange(len(d["named"])), np.diff(d["hoods_at"]))
    for n in np.nonzero(out < 0)[0]:
        out[n] = whose[((d["hoods"] - p[n]) ** 2).sum(1).argmin()]
    return [(str(d["named"][k]), str(d["whose"][k])) for k in out]
