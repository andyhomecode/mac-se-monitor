#!/usr/bin/env python3
"""Makes data/subway.json, the subway as Massimo Vignelli would have it: every line at 0, 45 or 90 degrees. Run it again when a line changes.

  python3 bs-mac-display-service/getsubway.py google_transit.zip

The timetable is the MTA's: http://web.mta.info/developers/data/nyct/subway/google_transit.zip"""
import collections
import csv
import heapq
import io
import json
import math
import os
import sys
import zipfile

import numpy as np

TILT = 29                                                   # degrees Manhattan's avenues lean from north. They're upright here
LINES = {**{c: c for c in "1234567ACEBDFMGJZLNQRW"}, "GS": "S", "FS": "S", "H": "S"}
LEAST = .42                                                 # km between stations, at least, so downtown has room


def tables(path, *names):
    with zipfile.ZipFile(path) as z:
        return [list(csv.DictReader(io.StringIO(z.read(n + ".txt").decode("utf-8-sig")))) for n in names]


def main(path, to):
    stops, trips, times, transfers = tables(path, "stops", "trips", "stop_times", "transfers")
    parents = {s["stop_id"]: s for s in stops if not s.get("parent_station")}
    home = {s["stop_id"]: s.get("parent_station") or s["stop_id"] for s in stops}
    line = {t["trip_id"]: t["route_id"].removesuffix("X") for t in trips}
    runs = collections.defaultdict(list)
    for s in times:
        if line[s["trip_id"]] in LINES:
            runs[s["trip_id"]].append((int(s["stop_sequence"]), home[s["stop_id"]]))
    pairs = collections.defaultdict(set)                    # (station, next one): the lines between them
    for trip, run in runs.items():
        run = [s for _, s in sorted(run)]
        for a, b in zip(run, run[1:]):
            pairs[tuple(sorted((a, b)))].add(LINES[line[trip]])
    used = sorted({s for p in pairs for s in p})
    turn = math.radians(TILT)

    def flat(s):
        x, y = (float(s["stop_lon"]) + 73.98) * 84.3, (40.75 - float(s["stop_lat"])) * 111.1
        return x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
    at = {s: np.array(flat(parents[s])) for s in used}
    # An express goes past stations without stopping: put it on the local's way, if that's hardly longer
    far = lambda a, b: float(np.hypot(*(at[a] - at[b])))
    near = collections.defaultdict(set)
    for a, b in pairs:
        near[a].add(b); near[b].add(a)

    def way(a, b):
        todo, done, whence = [(0, a, None)], {}, far(a, b)
        while todo:
            d, s, was = heapq.heappop(todo)
            if s in done:
                continue
            done[s] = was
            if s == b:
                out = [b]
                while done[out[-1]]:
                    out.append(done[out[-1]])
                return out[::-1]
            for n in near[s]:
                if n not in done:
                    heapq.heappush(todo, (d + far(s, n) ** 1.6, n, s))
    ways, edges = {}, collections.defaultdict(set)
    for (a, b), lines in pairs.items():
        w = way(a, b)
        if sum(far(p, q) for p, q in zip(w, w[1:])) > far(a, b) * 1.25 + .15:
            w = [a, b]
        if len(w) > 2:
            ways[f"{a} {b}"] = w
        for p, q in zip(w, w[1:]):
            edges[tuple(sorted((p, q)))] |= lines
    # Stations joined by a passage are one place
    place = {s: s for s in used}
    find = lambda s: s if place[s] == s else find(place[s])
    for t in transfers:
        a, b = t["from_stop_id"], t["to_stop_id"]
        if a in place and b in place and far(a, b) < .45:
            place[find(a)] = find(b)
    groups = collections.defaultdict(list)
    for s in used:
        groups[find(s)].append(s)
    index = {s: k for k, g in enumerate(groups.values()) for s in g}
    start = np.array([np.mean([at[s] for s in g], 0) for g in groups.values()])
    links = sorted({tuple(sorted((index[a], index[b]))) for a, b in edges if index[a] != index[b]})
    i, j = np.array(links).T
    p, degree = start.copy(), np.bincount(np.concatenate([i, j]), minlength=len(start))[:, None]
    for step in range(1500):                                # nudge every link toward the nearest of the eight directions
        d = p[j] - p[i]
        long = np.maximum(np.hypot(*d.T), LEAST)
        angle = np.round(np.arctan2(d[:, 1], d[:, 0]) / (math.pi / 4)) * math.pi / 4
        want = np.stack([np.cos(angle), np.sin(angle)], 1) * long[:, None]
        push = np.zeros_like(p)
        np.add.at(push, i, (d - want) / 2); np.add.at(push, j, (want - d) / 2)
        p += push / degree + (start - p) * (.02 if step < 900 else .004)
    d = p[j] - p[i]
    off = np.degrees(np.abs((np.arctan2(d[:, 1], d[:, 0]) + math.pi / 8) % (math.pi / 4) - math.pi / 8))
    print(f"{len(used)} stations in {len(p)} places, {len(links)} links, {np.mean(off < 4):.0%} of them straight, {np.hypot(*(p - start).T).max():.1f} km moved at most")
    out = dict(about="Made by getsubway.py from the MTA's timetable. Places are in km, with Manhattan's avenues upright",
               places=[[round(float(v), 3) for v in q] for q in p],
               stations={s: [index[s], parents[s]["stop_name"]] for s in used},
               edges=[[a, b, "".join(sorted(t))] for (a, b), t in sorted(edges.items())], ways=ways)
    with open(to, "w") as f:
        json.dump(out, f, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "subway.json"))
