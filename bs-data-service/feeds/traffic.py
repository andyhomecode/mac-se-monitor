"""Everything in the air around New York, and where each plane has been, from adsb.fi.

A look every half minute, kept for an hour and a half. "path" is where a plane has been, and "past" has the paths of
planes that have since landed or left. A straight stretch is just its two ends."""
import math

import flights
from feeds import Feed

NEARBY = "v3/lat/40.74/lon/-73.93/dist/50"
BOX = 40.34, -74.77, 41.14, -73.09                          # south, west, north, east
REMEMBER = 90 * 60                                          # seconds
GAP = 5 * 60                                                # not heard for this long: it's another flight now
LOOSE_NM, LOOSE_FT = .08, 250                               # how far off a straight line still counts as on it


def planes(reply):
    out = []
    for a in reply["planes"]:
        lat, lon, alt, speed, track = (a.get(k) for k in ("lat", "lon", "alt_baro", "gs", "track"))
        if alt is None:
            alt = a.get("alt_geom") or 0
        if alt == "ground" or None in (lat, lon, speed, track) or speed < 30 or a.get("seen_pos", 0) > 60:
            continue
        if not (BOX[0] <= lat <= BOX[2] and BOX[1] <= lon <= BOX[3]):
            continue
        name = (a.get("flight") or a.get("r") or "").strip()
        out.append(dict(id=a["hex"], name=name, lon=lon, lat=lat, altitude_ft=round(max(alt, 0)), speed_kt=round(speed, 1),
                        track_deg=track, climb_fpm=round(a.get("baro_rate") or a.get("geom_rate") or 0),
                        squawk=a.get("squawk") or "", age_s=round(a.get("seen_pos", 0)), type_code=a.get("t") or ""))
    return out


def straight(a, b, c):
    """Is b on the way from a to c? Each is [time, lat, lon, feet]."""
    k = (b[0] - a[0]) / (c[0] - a[0] or 1)
    lat, lon, ft = (a[n] + (c[n] - a[n]) * k - b[n] for n in (1, 2, 3))
    return math.hypot(lat * 60, lon * 60 * math.cos(math.radians(b[1]))) < LOOSE_NM and abs(ft) < LOOSE_FT


def remember(tracks, found, now):
    """Add this look to the tracks: {id: dict(name, path)}. Forgets the old ones."""
    for p in found:
        at = [round(now - p["age_s"]), round(p["lat"], 4), round(p["lon"], 4), p["altitude_ft"]]
        t = tracks.get(p["id"])
        if not t or at[0] - t["path"][-1][0] > GAP or (p["name"] and t["name"] and p["name"] != t["name"]):
            if t:                                           # the same aircraft on its next flight
                tracks[f"{p['id']}-{t['path'][-1][0]}"] = t
            tracks[p["id"]] = dict(name=p["name"], path=[at])
            continue
        t["name"], path = p["name"] or t["name"], t["path"]
        if at[0] <= path[-1][0]:
            continue
        # The last point only marks the end of a straight stretch, so it can move along. But not for too long, or a slow bend is lost.
        if len(path) > 1 and at[0] - path[-2][0] <= 120 and straight(path[-2], path[-1], at):
            path[-1] = at
        else:
            path.append(at)
    for k, t in list(tracks.items()):
        t["path"] = [p for p in t["path"] if p[0] > now - REMEMBER]
        if not t["path"]:
            del tracks[k]
    return tracks


class Traffic(Feed):
    name, title, source = "traffic", "Air traffic around New York", "adsb.fi, routes from adsb.lol"
    every, keep, gap = 30, 900, 15

    def fetch(self, store, when=None):
        reply = flights.adsb(NEARBY)
        now, found = reply["time"], planes(reply)
        tracks = remember(store.cache("tracks") or {}, found, now)
        store.cache("tracks", tracks)
        known = flights.routes([p["name"] for p in found], store)
        for p in found:
            p.update(airline=flights.airline(p["name"]), route=known[p["name"]], path=tracks[p["id"]]["path"])
        here = {p["id"] for p in found}
        past = [dict(name=t["name"], path=t["path"]) for k, t in tracks.items() if k not in here and len(t["path"]) > 2]
        return dict(as_of=now, box=dict(zip(("south", "west", "north", "east"), BOX)), planes=found, past=past, remembers_s=REMEMBER)

    def empty(self, data):
        return not data["planes"]


FEEDS = [Traffic()]
