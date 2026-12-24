"""Everything in the air around New York, from the OpenSky Network.

Without an account: 400 looks a day per address, 10 seconds apart at best. One look costs one credit
for any box under 25 square degrees. With an account, get a token (OAuth2 client
credentials) and send it as "Authorization: Bearer ..." from here."""
import json

import flights
import net
from feeds import Feed

OPENSKY = "https://opensky-network.org/api/states/all?lamin={}&lomin={}&lamax={}&lomax={}"
BOX = 40.34, -74.77, 41.14, -73.09                          # south, west, north, east


def planes(reply):
    out = []
    for s in reply["states"] or []:
        _, name, _, seen, _, lon, lat, alt, ground, speed, track, climb, _, high, squawk = s[:15]
        if ground or None in (seen, lon, lat, speed, track) or speed < 15 or reply["time"] - seen > 60:
            continue
        alt = alt if alt is not None else high or 0
        out.append(dict(name=(name or "").strip(), lon=lon, lat=lat, altitude_ft=round(max(alt, 0) * 3.28084),
                        speed_kt=round(speed * 1.94384, 1), track_deg=track, climb_fpm=round((climb or 0) * 196.85),
                        squawk=squawk or "", age_s=reply["time"] - seen))
    return out


class Traffic(Feed):
    name, title, source = "traffic", "Air traffic around New York", "OpenSky Network, routes from adsb.lol"
    every, keep, gap = 240, 900, 60                         # 360 looks a day

    def fetch(self, store, when=None):
        reply = json.loads(net.get(OPENSKY.format(*BOX)))
        found = planes(reply)
        known = flights.routes([p["name"] for p in found], store)
        for p in found:
            p.update(airline=flights.airline(p["name"]), route=known[p["name"]])
        return dict(as_of=reply["time"], box=dict(zip(("south", "west", "north", "east"), BOX)), planes=found)

    def empty(self, data):
        return not data["planes"]


FEEDS = [Traffic()]
