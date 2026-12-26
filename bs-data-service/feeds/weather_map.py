"""The weather map: where the fronts, the highs and lows, and the rain and snow will be, today and the next two days, over the eastern half of the country.
It's the Weather Prediction Center's National Forecast Chart, as shapes."""
import datetime as dt
import re
import urllib.parse

import net
from feeds import Feed

CHART = "https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/natl_fcst_wx_chart/MapServer/{}/query?"
BOX = -100, 30, -55, 54                                     # west, south, east, north: what's kept, more than any display shows
AREAS = {3: "storms", 4: "rain", 5: "mixed", 6: "snow"}     # each day's layers, in the chart's own order. The next day's are LAYERS on
CENTERS, FRONTS, LAYERS = 1, 2, 12
KINDS = {"Cold": "cold", "Warm": "warm", "Occluded": "occluded", "Stationary": "stationary", "Trough": "trough"}


def when(feature):
    """The day it's for, from the words that come up when it's clicked: "Cold Front Valid: Sun Morning Dec 27 2026"."""
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}) (\d{4})", feature["properties"]["popupconte"])
    return dt.datetime.strptime(" ".join(m.groups()), "%b %d %Y").date()


def near(line):
    """Is any of it, or what it goes around, in the box?"""
    x, y = [p[0] for p in line], [p[1] for p in line]
    return max(x) > BOX[0] and min(x) < BOX[2] and max(y) > BOX[1] and min(y) < BOX[3]


def day(layers):
    """One day's map, from {layer: its features}. A front's teeth are on the left, going the way its points do."""
    out = dict(date=None, fronts=[], centers=[], areas=[])
    for layer, features in layers.items():
        for f in features:
            g = f["geometry"]
            if not g:
                continue
            what, at = f["properties"]["feat"].split()[0], g["coordinates"]
            if layer in (CENTERS, FRONTS):
                out["date"] = out["date"] or str(when(f))
            if layer == CENTERS:
                if near([at]):
                    out["centers"].append(dict(kind=what.lower(), lon=at[0], lat=at[1]))
            elif layer == FRONTS:
                if what in KINDS:
                    out["fronts"] += [dict(kind=KINDS[what], path=p) for p in ([at] if g["type"] == "LineString" else at) if near(p)]
            else:
                out["areas"] += [dict(kind=AREAS[layer], rings=p) for p in ([at] if g["type"] == "Polygon" else at) if near(p[0])]
    return out


class WeatherMap(Feed):
    name, title, source = "weather_map", "The weather map, for three days", "NOAA Weather Prediction Center"
    every, keep = 2 * 3600, 18 * 3600

    def fetch(self, store, when=None):
        ask = lambda layer: net.get_json(CHART.format(layer) + urllib.parse.urlencode(dict(where="1=1", outFields="feat,popupconte", f="geojson", geometryPrecision=2)), 25)["features"]
        days = [day({layer: ask(layer + n * LAYERS) for layer in (CENTERS, FRONTS, *AREAS)}) for n in range(3)]
        days = [d for d in days if d["date"]]
        if not days:
            raise ValueError("the chart is blank")
        return dict(days=days)


FEEDS = [WeatherMap()]
