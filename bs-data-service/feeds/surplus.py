"""What the government's selling: airplanes, typewriters, hospital beds. From the General Services Administration, https://gsaauctions.gov

It's everything that's up for auction now or will be soon, a few hundred lots, with what's been bid. When one's sold it's only gone. Its pictures aren't in the feed: one's fetched when a display asks for it, and kept.
Needs DATA_GOV_KEY."""
import collections
import datetime as dt
import html
import os
import re
import threading
import urllib.parse

import net
from feeds import Feed

SITE = "https://api.gsa.gov/assets/gsaauctions/v2/auctions?format=JSON"
PICTURES = "https://www.ppms.gov/gw/auction/ppms/api/v1/auction/image/"
NAME = re.compile(r"[0-9A-Z]{8,24}")                        # the sale's number and the lot's, without the dashes
FEWEST = 20                                                 # with fewer than this, something's wrong with the list
SAID = 1200                                                 # most letters of what they say about one
KEPT, HEAVY = 40, 12 << 20                                  # how many pictures we keep, and most bytes in one
PRIVATE = re.compile(r"@|\b\d{3}[)\s.-]{1,3}\d{3}[\s.-]\d{4}\b|\bcontact\b|\bcall\b|https?:|www\.", re.I)               # whom to ask: nobody on a screen needs that
HEADINGS = re.compile(r"(overview|specifications?|key features|condition( & markings)?|description|additional information|features|general)\W*$", re.I)
ENOUGH = re.compile(r"(inspection|removal|disclaimer|vehicle documentation|terms|payment|property inspection|shipping)\b", re.I)                      # from here on it's the same in every one
SAME = re.compile(r"parts may be missing, and repairs|\b(vin|icn|serial (number|no)|stock) ?[:#]|new policy|not warranted|deficienc\w+ .*\bexist\b|documents section", re.I)


def said(page):
    """What they say about it, as plain paragraphs, without the people to call or what's the same in every one."""
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page or "")
    page = re.sub(r"(?i)</?(p|li|ul|ol|br|div|h\d|tr|table)\b[^>]*>", "\n", page)
    rows = (" ".join(html.unescape(re.sub(r"<[^>]*>", "", r)).split()) for r in page.split("\n"))
    out, room = [], SAID
    for r in rows:
        if out and ENOUGH.match(r):
            break
        if len(r) > 2 and not HEADINGS.fullmatch(r) and not SAME.search(r) and not PRIVATE.search(r) and r not in out and room > 0:
            out.append(r if len(r) <= room else r[:room].rsplit(" ", 1)[0] + "\u2026")
            room -= len(r)
    return out


def _day(text):
    return dt.date.fromisoformat(str(text)[:10]).isoformat()


def listed(rows):
    """Their list, as we hand it out."""
    out = {}
    for r in rows:
        try:
            _lot(r, out)
        except (KeyError, TypeError, ValueError) as e:      # one bad one doesn't spoil the rest
            print(f"surplus: skipped a lot: {e!r}", flush=True)
    return list(out.values())


def _lot(r, out):
    """One of theirs, into out."""
    name, one = " ".join(str(r["itemName"] or "").split()), re.sub(r"\W", "", f"{r['saleNo']}{r['lotNo']}")
    if not name or not NAME.fullmatch(one):
        return
    out[one] = dict(id=one, name=name[:160], bid=float(r.get("highBidAmount") or 0), bidders=int(r.get("biddersCount") or 0), open=r.get("auctionStatus") == "Active", starts=_day(r["aucStartDt"]), ends=_day(r["aucEndDt"]),
                    city=" ".join(str(r.get("propertyCity") or "").split())[:40], state=str(r.get("propertyState") or "")[:2], agency=str(r.get("bureauName") or r.get("agencyName") or "")[:80], about=said(r.get("lotInfo")),
                    picture=bool(r.get("imageURL")))


class Surplus(Feed):
    name, title, source = "surplus", "Government surplus for sale", "GSA Auctions"
    every, keep = 3600, 2 * 86400

    def off(self):
        return "" if os.environ.get("DATA_GOV_KEY") else "needs DATA_GOV_KEY"

    def fetch(self, store, when=None):
        found = listed(net.get_json(SITE, 60, headers={"X-Api-Key": os.environ["DATA_GOV_KEY"]})["Results"])
        if len(found) < FEWEST:
            raise ValueError(f"only {len(found)} lots")
        return dict(lots=found)


FEEDS = [Surplus()]


# ---- the pictures ---------------------------------------------------------------

class Catalog:
    """The first picture of each lot, for whoever's looking. Everyone shares it."""

    def __init__(self):
        self.lock, self.kept = threading.Lock(), collections.OrderedDict()                   # {lot: its picture, or None}

    def picture(self, name):
        """A JPEG, or now and then a PNG. None if there isn't one."""
        if not NAME.fullmatch(name):
            return None
        with self.lock:
            if name in self.kept:
                self.kept.move_to_end(name)
                return self.kept[name]
        try:
            body = net.get(f"{PICTURES}{urllib.parse.quote(name)}.jpg", 20)
        except net.Refused as e:
            if e.code not in (403, 404):
                raise
            body = b""
        if len(body) > HEAVY:
            raise ValueError("a very heavy picture")
        body = body if body.startswith((b"\xff\xd8\xff", b"\x89PNG")) else None
        with self.lock:
            self.kept[name] = body
            while len(self.kept) > KEPT:
                self.kept.popitem(last=False)
        return body


catalog = Catalog()
