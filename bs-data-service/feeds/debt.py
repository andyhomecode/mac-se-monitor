"""The national debt to the penny, once each business day, from the Treasury."""
import net
from feeds import Feed
from places import ZONE, unix

URL = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny"
       "?sort=-record_date&page%5Bsize%5D=260&fields=record_date,tot_pub_debt_out_amt")


class Debt(Feed):
    """dollars_a_second is the average over about a year, so a display can count along."""
    name, title, source = "debt", "The national debt", "U.S. Treasury"
    every, keep = 6 * 3600, 5 * 86400

    def fetch(self, store, when=None):
        days = [(unix(r["record_date"], ZONE), float(r["tot_pub_debt_out_amt"])) for r in net.get_json(URL)["data"]]
        (t, now), (_, before), (t0, first) = days[0], days[1], days[-1]
        return dict(as_of=t, dollars=now, change=round(now - before, 2), dollars_a_second=round((now - first) / (t - t0)))


FEEDS = [Debt()]
