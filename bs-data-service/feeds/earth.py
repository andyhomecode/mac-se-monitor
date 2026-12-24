"""The Earth being restless: quakes, volcanoes, icebergs, hurricanes, and the carbon dioxide on Mauna Loa."""
import datetime as dt

import net
from feeds import Feed
from places import miles, unix

QUAKES = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
TOKYO_QUAKES = "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude=35.68&longitude=139.77&maxradiuskm=300&minmagnitude=4&orderby=time&limit=12"
KITA = 35.7528, 139.7336
VOLCANOES = "https://volcanoes.usgs.gov/hans-public/api/volcano/"
ICE = "https://eonet.gsfc.nasa.gov/api/v3/events?category=seaLakeIce&status=open&days=30&magID=sq_NM&magMin=300"
STORMS = "https://www.nhc.noaa.gov/CurrentStorms.json"
CO2 = "https://gml.noaa.gov/webdata/ccgg/trends/co2/"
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
        return dict(volcanoes=sorted(found, key=lambda v: order.index(v["color"]) if v["color"] in order else 9))

    def empty(self, data):
        return not data["volcanoes"]


class Iceberg(Feed):
    name, title, source = "iceberg", "The biggest iceberg", "NASA EONET"
    every, keep = 12 * 3600, 5 * 86400

    def fetch(self, store, when=None):
        best = None
        for e in net.get_json(ICE, 40)["events"]:
            path = [g for g in e["geometry"] if g["type"] == "Point"]
            sizes = [g for g in path if g["magnitudeValue"] and g["magnitudeUnit"] == "NM^2"]
            size = sizes[-1]["magnitudeValue"] * 1.32432 if sizes else 0
            if size and (not best or size > best["square_miles"]):
                best = dict(name=e["title"].replace("Iceberg ", ""), square_miles=round(size), manhattans=round(size / MANHATTAN, 1),
                            lat=path[-1]["coordinates"][1], lon=path[-1]["coordinates"][0], seen=unix(path[-1]["date"]), tracked_since=unix(path[0]["date"]),
                            path=[[unix(g["date"]), round(g["coordinates"][1], 2), round(g["coordinates"][0], 2)] for g in path[::max(len(path) // 200, 1)]])
        return dict(iceberg=best)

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


def rows(text):
    return [[float(v) for v in line.split()] for line in text.splitlines() if line.strip() and not line.startswith("#")]


class CO2Level(Feed):
    """Charles Keeling started measuring in 1958. "since" has a number for every month."""
    name, title, source = "co2", "Carbon dioxide on Mauna Loa", "NOAA"
    every, keep = 12 * 3600, 10 * 86400

    def fetch(self, store, when=None):
        y, m, d, _, ppm = rows(net.get(CO2 + "co2_daily_mlo.txt", headers={"Range": "bytes=-300"}).decode().split("\n", 1)[1])[-1]
        months = [[round(r[2], 3), r[3]] for r in rows(net.get(CO2 + "co2_mm_mlo.txt").decode()) if r[3] > 0]
        year = [v for t, v in months if t > months[-1][0] - 1.01]
        return dict(as_of=dt.datetime(int(y), int(m), int(d), 12, tzinfo=dt.timezone.utc).timestamp(), ppm=ppm, before_industry=280, since=months,
                    a_year_ago=year[0], rise_in_year=round(year[-1] - year[0], 1))


FEEDS = [Quakes(), TokyoQuakes(), Volcanoes(), Iceberg(), Hurricanes(), CO2Level()]
