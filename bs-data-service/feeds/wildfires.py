"""Wildfires in the United States: what's burning, the biggest ones this year with their real outlines, and who started them. From the National Interagency Fire Center.

New York's own fire danger map isn't here, and neither is the Storm Prediction Center's outlook: both sites ask programs to stay away."""
import re
import time
import urllib.parse

import net
from feeds import Feed

URL = "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_{}/FeatureServer/0/query?{}"
FLAGS = "https://api.weather.gov/alerts/active?event=Red%20Flag%20Warning"
FIELDS = "IncidentName,IncidentSize,PercentContained,FireDiscoveryDateTime,POOState,POOCounty,FireCause,TotalIncidentPersonnel,ResidencesDestroyed,IrwinID"
WILD = "IncidentTypeCategory='WF'"
LEAST, MOST, BIGGEST, DRAWN = 10, 14, 5, 8                  # acres worth a mention, how many fires, how many of the year's, and how many get an outline
FORGOTTEN, BIG = 45 * 86400, 1000                           # a small one that nobody's closed the file on after this long isn't burning
POINTS = 160


def ask(layer, **more):
    more = dict(dict(f="json", outSR=4326), **more)
    d = net.get_json(URL.format(layer, urllib.parse.urlencode(more)), 40)
    if "error" in d:
        raise ValueError(d["error"].get("message") or "the fire center wouldn't say")
    return d["features"]


def called(name):
    """0445 CROSSWHITE is Crosswhite, and BEE HAVEN (2) (24-06) is Bee Haven."""
    short = re.sub(r"\s*\([^)]*\)|^\d{3,}\s+(?=\D)", "", name or "").strip() or name or "No name"
    return short.title() if short.isupper() and len(short) > 3 else short


def fire(f):
    a, at = f["attributes"], f.get("geometry") or {}
    number = lambda k: round(a[k]) if a.get(k) is not None else None
    return dict(name=called(a["IncidentName"]), acres=number("IncidentSize") or 0, contained=number("PercentContained"), state=(a.get("POOState") or "").removeprefix("US-"), county=a.get("POOCounty"),
                found=round(a["FireDiscoveryDateTime"] / 1000), cause={"Human": "people", "Natural": "lightning"}.get(a.get("FireCause")), people=number("TotalIncidentPersonnel"),
                homes=number("ResidencesDestroyed"), lat=round(at["y"], 4) if at else None, lon=round(at["x"], 4) if at else None, id=a["IrwinID"])


def still_burning(f, now):
    if f["contained"] is not None and f["contained"] >= 100 or f["acres"] < LEAST or f["lat"] is None:
        return False
    return now - f["found"] < FORGOTTEN or f["contained"] is not None and f["acres"] >= BIG


def outline(rings):
    """The largest of its parts, in no more points than anyone could see."""
    area = lambda r: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])))
    r = max(rings, key=area)
    step = max(len(r) / POINTS, 1)
    return [[round(v, 4) for v in r[int(k * step)][:2]] for k in range(int(len(r) / step))]


def outlines(fires):
    """Puts one in each that has one."""
    ids = ",".join(f"'{f['id']}'" for f in fires if re.fullmatch(r"\{[0-9A-Fa-f-]+\}", f["id"] or ""))
    if not ids:
        return
    found = {f["attributes"]["attr_IrwinID"]: f["geometry"]["rings"] for f in
             ask("Interagency_Perimeters_YearToDate", where=f"attr_IrwinID IN ({ids})", outFields="attr_IrwinID", maxAllowableOffset=.0015, geometryPrecision=4) if f.get("geometry", {}).get("rings")}
    for f in fires:
        if f["id"] in found:
            f["outline"] = outline(found[f["id"]])


class Wildfires(Feed):
    name, title, source = "wildfires", "Wildfires in the United States", "National Interagency Fire Center"
    every, keep = 2 * 3600, 86400

    def fetch(self, store, when=None):
        now = when or time.time()
        burning = [fire(f) for f in ask("Incident_Locations_Current", where=f"{WILD} AND FireOutDateTime IS NULL AND ControlDateTime IS NULL AND (PercentContained<100 OR PercentContained IS NULL) AND IncidentSize>={LEAST}",
                                        outFields=FIELDS, orderByFields="IncidentSize DESC", resultRecordCount=1000)]
        burning = [f for f in burning if still_burning(f, now)]
        biggest = [fire(f) for f in ask("Incident_Locations_YearToDate", where=WILD, outFields=FIELDS, orderByFields="IncidentSize DESC", resultRecordCount=BIGGEST)]
        causes = ask("Incident_Locations_YearToDate", where=WILD, groupByFieldsForStatistics="FireCause",
                     outStatistics='[{"statisticType":"sum","onStatisticField":"IncidentSize","outStatisticFieldName":"acres"},{"statisticType":"count","onStatisticField":"OBJECTID","outStatisticFieldName":"n"}]')
        causes = {c["attributes"]["FireCause"]: c["attributes"] for c in causes}
        known = sum(causes[k]["n"] for k in ("Human", "Natural") if k in causes)
        try:                                                # nice to have
            outlines(burning[:DRAWN] + biggest)
        except (OSError, ValueError, KeyError) as e:
            print("wildfires: no outlines,", net.clean(e), flush=True)
        try:
            flags = len(net.get_json(FLAGS)["features"])
        except (OSError, ValueError, KeyError):
            flags = None
        for f in burning + biggest:
            f.pop("id", None)
        return dict(burning=burning[:MOST], how_many=len(burning), biggest=biggest, red_flags=flags,
                    year=dict(fires=sum(c["n"] for c in causes.values()), acres=round(sum(c["acres"] or 0 for c in causes.values())), by_people=round(causes["Human"]["n"] / known, 3) if known and "Human" in causes else None))


FEEDS = [Wildfires()]
