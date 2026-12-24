"""New York's own numbers: what the neighbors complain about, and where the state's electricity comes from."""
import datetime as dt
import urllib.parse

import net
from feeds import Feed
from places import ZONE, today, unix

CALLS = "https://data.cityofnewyork.us/resource/erm2-nwe9.json?"
# Only ones worth reading: no leaks, boilers or people in trouble. As in andysbullshitdisplay, src/feeds/complaints_311.cpp
KINDS = """Noise|Noise - Residential|Noise - Commercial|Noise - Street/Sidewalk|Noise - Vehicle|Noise - Park|Noise - Helicopter
Noise - House of Worship|Rodent|Panhandling|Urinating in Public|Drinking|Illegal Fireworks|Smoking or Vaping|Graffiti|Illegal Parking
Abandoned Vehicle|Abandoned Bike|Bike/Roller/Skate|Vendor Enforcement|Outdoor Dining|Food Poisoning|Food Establishment|Lost Property
Dirty Condition|Illegal Dumping|Animal in a Park|Unsanitary Animal Pvt Property|Special Projects Inspection Team (SPIT)|Street Condition
Obstruction|Mosquitoes|Illegal Animal Kept as Pet|Harboring Bees/Wasps|Poison Ivy|Consumer Complaint|Taxi Complaint""".replace("\n", "|").split("|")
ZIP, DAYS = "10002", 30
POWER = "https://mis.nyiso.com/public/csv/rtfuelmix/{:%Y%m%d}rtfuelmix.csv"
FUELS = {"Dual Fuel": "gas_oil", "Natural Gas": "gas_oil", "Other Fossil Fuels": "gas_oil", "Nuclear": "nuclear", "Hydro": "hydro", "Wind": "wind"}


class Complaints(Feed):
    """Grouped by kind, so loud music counts once. No addresses."""
    name, title, source = "complaints", "311 complaints on the Lower East Side", "NYC Open Data"
    every, keep = 3 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        kinds = ",".join(f"'{k}'" for k in KINDS)
        where = f"incident_zip='{ZIP}' AND complaint_type in({kinds}) AND created_date>'{today() - dt.timedelta(days=DAYS)}'"
        rows = net.get_json(CALLS + urllib.parse.urlencode({
            "$select": "complaint_type,descriptor,max(created_date) as last,count(*) as n", "$group": "complaint_type,descriptor",
            "$order": "last DESC", "$limit": 60, "$where": where}), 40)
        out = []
        for r in rows:
            kind, what = r.get("complaint_type", ""), r.get("descriptor", "")
            out.append(dict(kind="" if kind.startswith("Special Projects") else kind, what="" if what in ("N/A", kind) else what,
                            last=unix(r["last"], ZONE), calls=int(r["n"])))
        return dict(days=DAYS, complaints=out)

    def empty(self, data):
        return not data["complaints"]


def mix(csv):
    """The last few minutes' megawatts by fuel, from the end of the day's list."""
    rows = [line.split(",") for line in csv.strip().splitlines() if line.count(",") == 3]
    last, mw = rows[-1][0], dict.fromkeys(("gas_oil", "nuclear", "hydro", "wind", "other"), 0)
    for when, _, fuel, n in rows:
        if when == last:
            mw[FUELS.get(fuel, "other")] += round(float(n))
    return dt.datetime.strptime(last, "%m/%d/%Y %H:%M:%S").replace(tzinfo=ZONE).timestamp(), mw


class Power(Feed):
    name, title, source = "power", "Where New York's electricity comes from", "NYISO"
    every, keep = 600, 3 * 3600

    def fetch(self, store, when=None):
        t, mw = mix(net.get(POWER.format(today()), headers={"Range": "bytes=-700"}).decode())
        return dict(as_of=t, megawatts=mw)


FEEDS = [Complaints(), Power()]
