"""The Earth being restless: quakes, volcanoes, icebergs and hurricanes."""
import time

import net
from feeds import Feed
from feeds.reading import about
from places import miles, unix

QUAKES = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
TOKYO_QUAKES = "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude=35.68&longitude=139.77&maxradiuskm=300&minmagnitude=4&orderby=time&limit=12"
KITA = 35.7528, 139.7336
VOLCANOES = "https://volcanoes.usgs.gov/hans-public/api/volcano/"
ICE = "https://eonet.gsfc.nasa.gov/api/v3/events?category=seaLakeIce&status=open&days=30"
STORMS = "https://www.nhc.noaa.gov/CurrentStorms.json"
MANHATTAN = 22.8                                            # square miles


def quakes(reply, near=None):
    """Newest first. Those with near also say how far from it they were."""
    out = []
    for f in reply["features"]:
        p, (lon, lat, deep) = f["properties"], f["geometry"]["coordinates"]
        if p.get("mag") is None:
            continue
        out.append(dict(magnitude=round(p["mag"], 1), place=p["place"] or "", time=round(p["time"] / 1000), lat=lat, lon=lon,
                        depth_mi=round((deep or 0) / 1.609344), tsunami=bool(p.get("tsunami"))))
        if near:
            out[-1]["miles"] = round(miles(near, (lat, lon)))
    return sorted(out, key=lambda q: -q["time"])


class Quakes(Feed):
    name, title, source = "quakes", "Earthquakes this week, 4.5 and up", "USGS"
    every, keep = 600, 6 * 3600

    def fetch(self, store, when=None):
        return dict(quakes=quakes(net.get_json(QUAKES)))

    def empty(self, data):
        return not data["quakes"]


class TokyoQuakes(Feed):
    """The last few, however long ago. A display can decide which are news."""
    name, title, source = "tokyo_quakes", "Earthquakes near Tokyo", "USGS"
    every, keep = 120, 3 * 3600

    def fetch(self, store, when=None):
        return dict(quakes=quakes(net.get_json(TOKYO_QUAKES), KITA))


class Volcanoes(Feed):
    """American ones the USGS is worried about. Colors go green, yellow, orange, red."""
    name, title, source = "volcanoes", "Restless volcanoes", "USGS"
    every, keep = 3600, 24 * 3600

    def fetch(self, store, when=None):
        places = store.cache("volcanoes")
        if not places:
            places = {v["vnum"]: dict(lat=v["latitude"], lon=v["longitude"], region=v["region"], elevation_ft=round((v["elevation_meters"] or 0) * 3.28084))
                      for v in net.get_json(VOLCANOES + "getUSVolcanoes")}
            store.cache("volcanoes", places)
        found = [dict(name=v["volcano_name"], color=v["color_code"].lower(), level=v["alert_level"].lower(), since=v["sent_unixtime"],
                      **places.get(v["vnum"], dict(lat=None, lon=None, region="", elevation_ft=None))) for v in net.get_json(VOLCANOES + "getElevatedVolcanoes")]
        order = ["red", "orange", "yellow"]
        known, now = store.cache("volcanoes_about") or {}, time.time()
        for v in found:                                     # they're old, and so once a week is enough
            page = known.get(v["name"])
            if not page or now - page["asked"] > 7 * 86400 or page["picture"] and not store.has_picture(page["picture"]):
                fresh = about(store, v["name"].replace(" ", "_"), self.name)
                page = dict(fresh, asked=now if fresh["words"] else now - 6 * 86400) if fresh["words"] or not page else page
                known[v["name"]] = page
            v.update(words=page["words"], picture=page["picture"])
        store.cache("volcanoes_about", known)
        return dict(volcanoes=sorted(found, key=lambda v: order.index(v["color"]) if v["color"] in order else 9))

    def empty(self, data):
        return not data["volcanoes"]


def bergs(reply):
    """All that anybody's tracking, biggest first."""
    out = []
    for e in reply["events"]:
        path = [g for g in e["geometry"] if g["type"] == "Point"]
        sizes = [g for g in path if g["magnitudeValue"] and g["magnitudeUnit"] == "NM^2"]
        if not sizes:
            continue
        size = sizes[-1]["magnitudeValue"] * 1.32432
        out.append(dict(name=e["title"].replace("Iceberg ", ""), square_miles=round(size), manhattans=round(size / MANHATTAN, 1),
                        lat=path[-1]["coordinates"][1], lon=path[-1]["coordinates"][0], seen=unix(path[-1]["date"]), tracked_since=unix(path[0]["date"]),
                        path=[[unix(g["date"]), round(g["coordinates"][1], 2), round(g["coordinates"][0], 2)] for g in path[::max(len(path) // 200, 1)]]))
    return sorted(out, key=lambda b: -b["square_miles"])


class Iceberg(Feed):
    name, title, source = "iceberg", "The biggest iceberg, and the next nine", "NASA EONET"
    every, keep = 12 * 3600, 5 * 86400

    def fetch(self, store, when=None):
        found = bergs(net.get_json(ICE, 40))
        return dict(iceberg=found[0] if found else None, icebergs=[{k: v for k, v in b.items() if k != "path"} for b in found[:10]])

    def empty(self, data):
        return not data["iceberg"]


def category(knots):
    return sum(knots >= k for k in (64, 83, 96, 113, 137))


class Hurricanes(Feed):
    """Storms with names, in the Atlantic."""
    name, title, source = "hurricanes", "Atlantic hurricanes", "National Hurricane Center"
    every, keep = 1800, 6 * 3600

    def fetch(self, store, when=None):
        paths, out = store.cache("hurricanes") or {}, []
        for s in net.get_json(STORMS)["activeStorms"]:
            if not s["id"].startswith("al") or s["classification"] in ("TD", "STD", "PTC"):
                continue
            knots, at = int(s["intensity"]), [unix(s["lastUpdate"]), s["latitudeNumeric"], s["longitudeNumeric"]]
            path = paths.setdefault(s["id"], [])
            if not path or path[-1][0] != at[0]:
                path.append(at)
            out.append(dict(id=s["id"], name=s["name"], kind="hurricane" if knots >= 64 else "storm", category=category(knots), wind_mph=round(knots * 1.15078 / 5) * 5,
                            pressure_mb=int(s["pressure"]) if s.get("pressure") else None, lat=at[1], lon=at[2], time=at[0],
                            moving_deg=s.get("movementDir"), moving_mph=s.get("movementSpeed"), path=path))
        store.cache("hurricanes", {k: v for k, v in paths.items() if k in {s["id"] for s in out}})
        return dict(storms=sorted(out, key=lambda s: -s["wind_mph"]))

    def empty(self, data):
        return not data["storms"]


FEEDS = [Quakes(), TokyoQuakes(), Volcanoes(), Iceberg(), Hurricanes()]
