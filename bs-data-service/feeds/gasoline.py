"""What a gallon of regular costs in New York City, every week since 2000, and in the whole state. The Energy Information Administration asks the stations on Mondays."""
import datetime as dt
import re

import net
from feeds import Feed

PAGE = "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMM_EPMR_PTE_{}_DPG&f=W"
CITY, STATE = "Y35NY", "SNY"
PLAIN = {"User-Agent": "Python-urllib"}                     # they turn away anything that says it's Mozilla but isn't


def weeks(page):
    """[(date, dollars)], oldest first. The page is a table with a month to a row, and up to five weeks in it."""
    out = []
    for year, row in re.findall(r"<td class='B6'>[^<]*?(\d{4})-[A-Z][a-z]{2}\s*</td>(.*?)</tr>", page, re.S):
        for month, day, dollars in re.findall(r">(\d\d)/(\d\d)[^<\d]*</td>\s*<td[^>]*>\s*(\d+\.\d+)", row):
            out.append((str(dt.date(int(year), int(month), int(day))), float(dollars)))
    if not out:
        raise ValueError("no prices in the page")
    return sorted(out)


class Gasoline(Feed):
    name, title, source = "gasoline", "A gallon of gas", "U.S. Energy Information Administration"
    every, keep = 6 * 3600, 16 * 86400

    def fetch(self, store, when=None):
        city, state = (weeks(net.get(PAGE.format(where), 40, PLAIN).decode("utf-8", "replace")) for where in (CITY, STATE))
        return dict(dollars=city[-1][1], week=city[-1][0], weeks=city, state_dollars=state[-1][1], state_week=state[-1][0])


FEEDS = [Gasoline()]
