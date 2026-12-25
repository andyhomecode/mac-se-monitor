"""Draws the subway as Massimo Vignelli would have it, every line at 0, 45 or 90 degrees, from the stations and lines the data service knows."""
import collections
import heapq
import math

import numpy as np

TILT = 29                                                   # degrees Manhattan's avenues lean from north. They're upright here
LEAST = .42                                                 # km between stations, at least, so downtown has room


def layout(d):
    """dict(places, stations, edges, ways). places: (across, down) in km. stations: {the MTA's number: [its place, its name]}. edges: [station, next one, lines].
    ways: {"a b": every station an express goes past from a to b}. d is the subway_lines feed."""
    found, used = d["stations"], sorted(d["stations"])
    pairs = {(a, b): set(some) for a, b, some in d["links"]}
    turn = math.radians(TILT)

    def flat(s):
        x, y = (s["lon"] + 73.98) * 84.3, (40.75 - s["lat"]) * 111.1
        return x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
    at = {s: np.array(flat(found[s])) for s in used}
    # An express goes past stations without stopping: put it on the local's way, if that's hardly longer
    far = lambda a, b: math.dist(at[a], at[b])
    near = collections.defaultdict(set)
    for a, b in pairs:
        near[a].add(b); near[b].add(a)

    def way(a, b):
        todo, done = [(0, a, None)], {}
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
    for a, b in d["passages"]:
        if far(a, b) < .45:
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
    return dict(places=[[round(float(v), 3) for v in q] for q in p], stations={s: [index[s], found[s]["name"]] for s in used},
                edges=[[a, b, "".join(sorted(t))] for (a, b), t in sorted(edges.items())], ways=ways)
