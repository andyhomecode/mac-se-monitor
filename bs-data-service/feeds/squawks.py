"""Planes near home that are telling everyone they're in trouble. As in andysbullshitdisplay, src/feeds/squawk.cpp.

A pilot says so by setting one of three codes. Usually nobody is, anywhere."""
import flights
from feeds import Feed
from places import HOME, bearing, miles

CODES = {"7500": "hijack", "7700": "emergency", "7600": "radio_failure"}       # most serious first
NEAR = 150                                                  # miles


def near(code, aircraft):
    out = []
    for a in aircraft:
        if a.get("lat") is None:
            continue
        at, alt = (a["lat"], a["lon"]), a.get("alt_baro")
        away = miles(HOME, at)
        if away <= NEAR:
            out.append(dict(squawk=code, kind=CODES[code], flight=(a.get("flight") or "").strip(), type=flights.aircraft(a.get("t", "")),
                            miles=round(away), bearing_deg=round(bearing(HOME, at)), altitude_ft=alt if isinstance(alt, int) else 0))
    return sorted(out, key=lambda p: p["miles"])


class Squawks(Feed):
    name, title, source = "squawks", "Planes in trouble", "adsb.fi"
    every, keep = 120, 600

    def fetch(self, store, when=None):
        return dict(planes=[p for code in CODES for p in near(code, flights.adsb(f"v2/sqk/{code}")["planes"])])

    def empty(self, data):
        return not data["planes"]


FEEDS = [Squawks()]
