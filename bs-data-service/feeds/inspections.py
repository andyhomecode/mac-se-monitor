"""What the health inspector found in the restaurants of the Lower East Side, the East Village and around them. These are the city's own public records."""
import datetime as dt
import re
import urllib.parse

import net
from feeds import Feed
from places import HOME, miles, today

URL = "https://data.cityofnewyork.us/resource/43nn-pn8j.json?"
ZIPS = "10002", "10003", "10009", "10012", "10013"          # the Lower East Side, the East Village (two), SoHo and NoHo, Chinatown and Tribeca
DAYS, WORST, CLEANEST = 365, 30, 10                         # how far back, and from each zip code: this many without an A, and with one


def nice(words):
    """The city writes in capitals."""
    return re.sub(r"[A-Za-z]+(['\u2019][A-Za-z]+)?", lambda m: m[0][0].upper() + m[0][1:].lower(), " ".join(words.split()))


def cases(rows):
    """A visit to a restaurant is a row for everything that was wrong. This puts them back together: the last one to each place, the worst first. There are thousands, so it's only some from each zip code."""
    visits = {}
    for r in rows:
        if not r.get("dba") or "inspection_date" not in r or "Cycle" not in r.get("inspection_type", "Cycle") and "Pre-permit" not in r["inspection_type"]:
            continue
        v = visits.setdefault((r["camis"], r["inspection_date"][:10]), dict(
            name=nice(r["dba"]), address=nice(f"{r.get('building', '')} {r.get('street', '')}"), cuisine=r.get("cuisine_description", ""), zip=r.get("zipcode", ""), date=r["inspection_date"][:10],
            score=None, grade=None, closed=False, violations=[],
            miles=round(miles(HOME, (float(r["latitude"]), float(r["longitude"]))), 1) if float(r.get("latitude") or 0) else None))
        v["score"] = int(r["score"]) if r.get("score") else v["score"]
        v["grade"] = r.get("grade") if r.get("grade") in ("A", "B", "C") else v["grade"]
        v["closed"] |= "closed" in r.get("action", "").lower() and "re-opened" not in r.get("action", "").lower()
        if r.get("violation_code") and r["violation_code"] not in [x["code"] for x in v["violations"]]:
            v["violations"].append(dict(code=r["violation_code"], critical=r.get("critical_flag") == "Critical", words=" ".join(r.get("violation_description", "").split())))
    latest = {}                                             # only the last visit to each
    for (camis, date), v in sorted(visits.items()):
        if v["score"] is not None or v["closed"]:
            latest[camis] = v
    # the worst first: closed, then a C, then a B, then the ones without a grade yet that have the most points
    badness = lambda v: (not v["closed"], {"C": 0, "B": 1, None: 2, "A": 3}[v["grade"]], -(v["score"] or 0))
    every = sorted(latest.values(), key=badness)
    for v in every:
        v["violations"].sort(key=lambda x: not x["critical"])
    out = []
    for where in sorted({v["zip"] for v in every}):
        here = [v for v in every if v["zip"] == where]
        out += [v for v in here if v["closed"] or v["grade"] != "A"][:WORST]
        out += sorted((v for v in here if not v["closed"] and v["grade"] == "A"), key=lambda v: v["date"], reverse=True)[:CLEANEST]
    return sorted(out, key=badness)


class Inspections(Feed):
    name, title, source = "inspections", "Restaurant inspections downtown", "NYC Health, on NYC Open Data"
    every, keep = 6 * 3600, 4 * 86400

    def fetch(self, store, when=None):
        since = today() - dt.timedelta(DAYS)
        ask = {"$where": f"inspection_date > '{since}' AND zipcode in{ZIPS}", "$limit": 30000, "$order": "inspection_date DESC"}
        return dict(cases=cases(net.get_json(URL + urllib.parse.urlencode(ask), 60)))

    def empty(self, data):
        return not data["cases"]


FEEDS = [Inspections()]
