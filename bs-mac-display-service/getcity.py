"""Get data/city.npz: New York's land, streets and neighborhoods, for the map in Traffic Cams (scenes/cams.py). Only needed once; the file's in git.

From NYC Open Data (the street centerlines, the borough boundaries and the 2020 neighborhood tabulation areas), and the counties around from the U.S. Census Bureau, in the public domain.
Everything's in meters, east and south of a corner in New Jersey, as whole numbers. A line or an outline is a run of points, and the runs are one after the other:

  land, land_at          the five boroughs. *_at: where each run begins, and where the last one ends
  far, far_at            the counties around them
  streets, streets_at    streets. rank: 0 an ordinary one, 1 one with three lanes, 2 with four or more, 3 a highway, a bridge or a tunnel
  hoods, hoods_at        neighborhoods. named: the name of each, whose: its borough"""
import collections
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
import re
import struct
import urllib.request
import zipfile

import numpy as np

from screen import DATA

OPEN = "https://data.cityofnewyork.us/resource/"
COUNTIES = "https://www2.census.gov/geo/tiger/GENZ2022/shp/cb_2022_us_county_500k.zip"
AROUND = {"34003", "34013", "34017", "34023", "34025", "34039", "36059", "36119", "36087"}       # Bergen, Essex, Hudson, Middlesex, Monmouth, Union, Nassau, Westchester, Rockland
WEST, NORTH, MIDDLE = -74.36, 41.0, 40.7                    # the corner, and where a degree east is measured
EAST_M, SOUTH_M = 111320 * float(np.cos(np.radians(MIDDLE))), 111320 * .9986
MOST = 65535
HYPHENS = "Bedford-Stuyvesant", "Co-op City", "Green-Wood Cemetery", "Flushing Meadows-Corona Park"


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible)"}), timeout=180) as r:
        return r.read()


def meters(points):
    p = np.asarray(points, float)[:, :2]
    return np.column_stack([(p[:, 0] - WEST) * EAST_M, (NORTH - p[:, 1]) * SOUTH_M])


def simpler(p, off):
    """The same line with fewer points, nowhere more than that many meters off (Douglas and Peucker's way)."""
    keep, todo = np.zeros(len(p), bool), [(0, len(p) - 1)]
    keep[[0, -1]] = True
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        q, along = p[a + 1:b] - p[a], p[b] - p[a]
        long = np.hypot(*along)
        far = np.abs(q[:, 0] * along[1] - q[:, 1] * along[0]) / long if long > 0 else np.hypot(*q.T)
        k = int(far.argmax())
        if far[k] > off:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


def joined(lines):
    """Pieces of streets, end to end where exactly two meet, so there are fewer of them."""
    ends = collections.defaultdict(list)
    key = lambda q: (round(q[0]), round(q[1]))
    for n, p in enumerate(lines):
        ends[key(p[0])].append(n); ends[key(p[-1])].append(n)
    used, out = set(), []
    for n in range(len(lines)):
        if n in used:
            continue
        used.add(n)
        p = lines[n]
        for _ in range(2):                                  # on from one end, and then from the other
            while True:
                here = p[-1]
                some = [m for m in ends[key(here)] if m not in used]
                straight = []
                for m in some:                              # the one that goes on most nearly the same way
                    q = lines[m] if key(lines[m][0]) == key(here) else lines[m][::-1]
                    a, b = p[-1] - p[-2], q[1] - q[0]
                    straight.append((float(a @ b / max(np.hypot(*a) * np.hypot(*b), 1e-6)), m, q))
                best = max(straight, key=lambda s: s[0], default=None)
                if not best or best[0] < .9:
                    break
                used.add(best[1])
                p = np.vstack([p, best[2][1:]])
            p = p[::-1]
        out.append(p)
    return out


def rings(geometry):
    return [ring for poly in geometry["coordinates"] for ring in poly]


def shapes(raw):
    """{a county's number: its rings}, from a shapefile."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    name = next(n[:-4] for n in z.namelist() if n.endswith(".shp"))
    shp, dbf, out = z.read(name + ".shp"), z.read(name + ".dbf"), {}
    many, head, wide = struct.unpack("<IHH", dbf[4:12])
    at, k, fields = 1, 32, {}
    while dbf[k] != 13:
        fields[dbf[k:k + 11].split(b"\0")[0].decode()] = at, dbf[k + 16]
        at, k = at + dbf[k + 16], k + 32
    a, long = fields["GEOID"]
    place = 100
    for n in range(many):
        size = struct.unpack(">I", shp[place + 4:place + 8])[0] * 2
        body, row = shp[place + 8:place + 8 + size], dbf[head + n * wide:]
        number = row[a:a + long].decode().strip()
        if number in AROUND:
            parts, points = struct.unpack("<II", body[36:44])
            starts = [*struct.unpack(f"<{parts}I", body[44:44 + 4 * parts]), points]
            xy = np.frombuffer(body, "<f8", points * 2, 44 + 4 * parts).reshape(-1, 2)
            out[number] = [xy[p:q] for p, q in zip(starts, starts[1:])]
        place += 8 + size
    return out


def packed(runs):
    at = np.cumsum([0, *(len(r) for r in runs)]).astype(np.uint32)
    return np.clip(np.round(np.vstack(runs)), 0, MOST).astype(np.uint16), at


def called(name):
    """A neighborhood as people say it: "Harlem (North)" is Harlem, and one with three names has two."""
    name = re.sub(r"\s*\([^)]*\)", "", name)
    return name if name in HYPHENS else " & ".join(name.split("-")[:2])


if __name__ == "__main__":
    pieces = {0: [], 1: [], 2: [], 3: []}
    ask = lambda k: json.loads(get(f"{OPEN}inkn-q76z.json?$select=the_geom,rw_type,number_travel_lanes&$where=rw_type%20in(%271%27,%272%27,%273%27,%274%27)&$order=physicalid&$limit=30000&$offset={k * 30000}"))
    with ThreadPoolExecutor(3) as pool:
        for r in (r for rows in pool.map(ask, range(6)) for r in rows):                       # there are 107,000
            rank = 3 if r["rw_type"] != "1" else min(max(int(r.get("number_travel_lanes") or 0) - 2, 0), 2)
            pieces[rank] += [meters(line) for line in r["the_geom"]["coordinates"] if len(line) > 1]
    streets, rank = [], []
    for n, lines in pieces.items():
        some = [simpler(p, 4) for p in joined(lines)]
        streets += some
        rank += [n] * len(some)
    land = [simpler(meters(r), 6) for b in json.loads(get(OPEN + "gthc-hcne.json?$limit=10")) for r in rings(b["the_geom"])]
    land = [r for r in land if len(r) > 3]
    far = [simpler(meters(r), 25) for some in shapes(get(COUNTIES)).values() for r in some]
    far = [r for r in far if len(r) > 3]
    hoods, named, whose = [], [], []
    for n in json.loads(get(OPEN + "9nt8-h7nd.json?$select=ntaname,boroname,the_geom&$limit=400")):
        ring = max((simpler(meters(r), 25) for r in rings(n["the_geom"])), key=len)
        hoods.append(ring)
        named.append(called(n["ntaname"]))
        whose.append(n["boroname"])
    parts = {}
    for name, runs in dict(land=land, far=far, streets=streets, hoods=hoods).items():
        parts[name], parts[name + "_at"] = packed(runs)
        print(name, len(runs), "runs,", len(parts[name]), "points")
    to = os.path.join(DATA, "city.npz")
    np.savez_compressed(to, rank=np.array(rank, np.uint8), named=np.array(named), whose=np.array(whose), corner=np.array([WEST, NORTH, EAST_M, SOUTH_M]), **parts)
    print(os.path.getsize(to), "bytes")
