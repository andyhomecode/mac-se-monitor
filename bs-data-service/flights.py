"""Who's flying where: airline and aircraft names, and the route on file for a flight number. Shared by two feeds."""
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import net

ADSB = "https://opendata.adsb.fi/api/"
ROUTES = "https://vrs-standing-data.adsb.lol/routes/"
KEEP = 7 * 86400                                            # seconds; airlines rarely move a flight number
AIRLINER = re.compile(r"[A-Z]{3}\d\w*")                     # a callsign like DAL2140, not a tail number
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "aircraft_names.json")) as _f:
    _names = json.load(_f)
_one_at_a_time = threading.Lock()


_asking = threading.Lock()
_asked = [0.0]


def adsb(path):
    """Planes from adsb.fi, which asks for no more than one question a second from all of us together."""
    with _asking:
        time.sleep(min(max(_asked[0] + 1.2 - time.time(), 0), 1.2))
        try:
            reply = net.get_json(ADSB + path, 10)
        finally:
            _asked[0] = time.time()
    return dict(planes=reply.get("ac") or [], time=reply["now"] / 1000)


def airline(callsign):
    return _names["airlines"].get(callsign[:3], "")


def aircraft(code):
    return _names["aircraft"].get(code, code)


def _stops(callsign):
    try:
        found = json.loads(net.get(f"{ROUTES}{callsign[:2]}/{callsign}.json", 5))
    except net.Refused as e:
        if e.code != 404:
            raise
        found = {}                                          # no route on file
    return [dict(code=s.get("iata") or "", city=s.get("location") or "", lat=s.get("lat"), lon=s.get("lon")) for s in found.get("_airports") or []]


def routes(callsigns, store):
    """{callsign: [{code, city, lat, lon}, ...]} in flying order. None if there's no route on file, or no answer."""
    with _one_at_a_time:
        now = time.time()
        known = {cs: e for cs, e in (store.cache("routes") or {}).items() if now - e["asked"] < KEEP and all("lat" in s for s in e["stops"])}
        new = sorted({cs for cs in callsigns if cs not in known and AIRLINER.fullmatch(cs)})
        down = []                                           # two failures: stop asking

        def look(cs):
            if len(down) < 2:
                try:
                    known[cs] = dict(asked=round(now), stops=_stops(cs))
                except (OSError, ValueError) as e:
                    down.append(e)
        if new:
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(look, new))
            store.cache("routes", known)
        return {cs: (known[cs]["stops"] or None) if cs in known else None for cs in callsigns}
