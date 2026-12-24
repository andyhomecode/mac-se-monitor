"""What the health inspector found in the restaurants of the Lower East Side, the East Village and around them. These are the city's own public records."""
import datetime as dt
import re
import urllib.parse

import net
from feeds import Feed
from places import HOME, miles, today

URL = "https://data.cityofnewyork.us/resource/43nn-pn8j.json?"
ZIPS = "10002", "10003", "10009", "10012", "10013"          # the Lower East Side, the East Village (two), SoHo and NoHo, Chinatown and Tribeca
DAYS, MOST = 365, 40                                        # how far back, and how many


def nice(words):
    """The city writes in capitals."""
    return re.sub(r"[A-Za-z]+(['\u2019][A-Za-z]+)?", lambda m: m[0][0].upper() + m[0][1:].lower(), " ".join(words.split()))


def cases(rows):
    """A visit to a restaurant is a row for everything that was wrong. This puts them back together, the most interesting first."""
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
    every = sorted(latest.values(), key=lambda v: (not v["closed"], {"C": 0, "B": 1, None: 2, "A": 3}[v["grade"]], -(v["score"] or 0)))
    for v in every:
        v["violations"].sort(key=lambda x: not x["critical"])
    clean = sorted((v for v in every if not v["closed"] and v["grade"] == "A"), key=lambda v: v["date"], reverse=True)[:MOST // 4]
    bad = [v for v in every if v["closed"] or v["grade"] != "A" and (v["score"] or 0) >= 14]
    # a place from each neighborhood in turn, so one of them can't have them all
    turn = {id(v): k for where in {v["zip"] for v in bad} for k, v in enumerate(x for x in bad if x["zip"] == where)}
    bad = sorted(bad, key=lambda v: (turn[id(v)], v["zip"]))[:MOST - len(clean)]
    out = []                                                # and every fourth one's an A
    while bad or clean:
        out += bad[:3] + clean[:1]
        bad, clean = bad[3:], clean[1:]
    return out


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
