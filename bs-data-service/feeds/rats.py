"""Where the city's inspectors have found signs of rats on the Lower East Side. These are the city's own public records."""
import datetime as dt
import urllib.parse

import net
from feeds import Feed
from feeds.inspections import nice
from places import today

URL = "https://data.cityofnewyork.us/resource/p937-wjvj.json?"
ZIP, DAYS, MOST = "10002", 90, 40


def reports(rows):
    """How many buildings passed and didn't, by the last word on each, and the ones with rats, newest first."""
    last, baited = {}, set()
    for r in sorted(rows, key=lambda r: r["inspection_date"]):
        where = nice(f"{r.get('house_number', '')} {r.get('street_name', '')}")
        if not r.get("street_name"):
            continue
        if "bait" in (r.get("result") or "").lower():
            baited.add(where)
        elif (r.get("result") or "").startswith(("Passed", "Failed")):
            last[where] = dict(address=where, date=r["inspection_date"][:10], result=r["result"], again=r.get("inspection_type") == "Compliance")
    rats = [v for v in last.values() if "Rat Activity" in v["result"]]
    return dict(looked=len(last), passed=sum(v["result"] == "Passed" for v in last.values()), found=len(rats), baited=len(baited),
                rats=[{k: v[k] for k in ("address", "date", "again")} for v in sorted(rats, key=lambda v: v["date"], reverse=True)[:MOST]])


class Rats(Feed):
    name, title, source = "rats", "Rats on the Lower East Side", "NYC Health, on NYC Open Data"
    every, keep = 6 * 3600, 4 * 86400

    def fetch(self, store, when=None):
        first, last = today() - dt.timedelta(DAYS), today() + dt.timedelta(1)          # some of their dates are in 2045
        rows = net.get_json(URL + urllib.parse.urlencode({
            "$select": "inspection_type,house_number,street_name,inspection_date,result", "$limit": 5000,
            "$where": f"zip_code='{ZIP}' AND inspection_date between '{first}T00:00:00' and '{last}T00:00:00'"}), 40)
        return dict(reports(rows), days=DAYS, zip=ZIP)

    def empty(self, data):
        return not data["looked"]


FEEDS = [Rats()]
