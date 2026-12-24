"""Whoever is on approach to LaGuardia over Brooklyn. Same rules as andysbullshitdisplay, src/feeds/plane.cpp."""
import json

import flights
import net
from feeds import Feed

ADSB = "https://opendata.adsb.fi/api/v3/lat/40.6875/lon/-73.9845/dist/6"


def northernmost(aircraft):
    """The airliner closest to touchdown, or None."""
    best = None
    for a in aircraft:
        alt = a.get("alt_baro")                             # "ground" when parked
        if not isinstance(alt, (int, float)) or alt <= 0:
            alt = a.get("alt_geom") or 0
        lat, lon = a.get("lat", 0), a.get("lon", 0)
        if (a.get("category") == "A3" and 800 <= alt <= 5000 and (a.get("flight") or "").strip(" .")
                and 40.61 <= lat <= 40.74 and -73.99 <= lon <= -73.85
                and (best is None or lat > best["lat"])):
            best = dict(a, alt=alt)
    return best


def origin(stops):
    """(is it going to LaGuardia?, where it's from or None). Kennedy's planes come over Brooklyn too."""
    if not stops:
        return True, None                                   # no route on file: still a plane
    codes = [s["code"] for s in stops]
    if "LGA" not in codes:
        return not {"JFK", "EWR"} & set(codes), None        # a route nowhere near New York is just wrong
    i = len(codes) - 1 - codes[::-1].index("LGA")
    return True, stops[i - 1] if i > 0 else None


class Plane(Feed):
    name, title, source = "plane", "Plane on approach to LaGuardia", "adsb.fi, routes from adsb.lol"
    every, keep, gap = 20, 180, 10

    def fetch(self, store, when=None):
        reply = json.loads(net.get(ADSB, 8))
        found = northernmost(reply["ac"] or [])
        if not found:
            return dict(plane=None)
        flight = found["flight"].strip().lstrip(".")
        ours, start = origin(flights.routes([flight], store)[flight])
        if not ours:
            return dict(plane=None)
        code = found.get("t", "")
        return dict(plane=dict(flight=flight, airline=flights.airline(flight), type=flights.aircraft(code), type_code=code,
                               altitude_ft=int(found["alt"]), lat=found["lat"], lon=found["lon"], origin=start))

    def empty(self, data):
        return data["plane"] is None


FEEDS = [Plane()]
