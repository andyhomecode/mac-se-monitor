"""What people are betting on: the busiest bets at Kalshi and at Polymarket, and what the prices say the odds are."""
import json
import re

import net
from feeds import Feed

KALSHI = "https://api.elections.kalshi.com/v1/search/series?order_by=trending&status=open&page_size=40"          # what their own front page asks for
POLYMARKET = "https://gamma-api.polymarket.com/events?limit=40&active=true&closed=false&order=volume24hr&ascending=false&exclude_tag_id=1"      # 1: sports. Kalshi has plenty
STEPS = re.compile(r"\b(above|below|over|under|or more|or less|at least|before|by)\b|[\u2191\u2193+<>]", re.I)     # "$50,000 or above": more than one of those can come true
MOST, ALIKE = 12, 5                                         # bets from each house, and of one kind


def odds(name, pct, change=None):
    return dict(name=" ".join((name or "").split()), pct=round(pct, 1), change=None if change is None else round(change, 1))


def bet(house, title, kind, outcomes, one, volume):
    """One bet, or None if it's as good as settled. one: only one of the outcomes can come true."""
    live = sorted((o for o in outcomes if 1 <= o["pct"] <= 99), key=lambda o: -o["pct"] if one else abs(o["pct"] - 50))
    if not live or one and max(o["pct"] for o in outcomes) > 99:
        return None
    return dict(house=house, title=" ".join(title.split()), kind=kind, one=one, outcomes=live[:8], volume=round(volume))


def kalshi(found):
    """Kalshi's, busiest first. A contract pays a dollar, so its price in cents is the odds in percent."""
    out = []
    for e in found["current_page"]:
        outcomes = []
        for m in e.get("markets") or []:
            if m.get("result"):
                continue
            bid, ask, last, before = (m.get(k) or 0 for k in ("yes_bid", "yes_ask", "last_price", "previous_price"))
            pct = (bid + ask) / 2 if bid and ask and ask - bid <= 10 else last
            outcomes.append(odds(m.get("yes_subtitle"), pct, last - before if before and last else None))
        if len(outcomes) == 1:
            outcomes[0]["name"] = "Yes"
        # They don't say if only one can win. If so it adds up to about 100: more if the long shots cost too much, less if they've no price.
        # A list of ranges can have an "or above" at one end and an "or below" at the other
        total = sum(o["pct"] for o in outcomes)
        one = len(outcomes) > 1 and 70 <= total <= 160 and not e["event_title"].startswith("Where") and sum(bool(STEPS.search(o["name"])) for o in outcomes) <= 2
        out.append(bet("Kalshi", e["event_title"], (e.get("category") or "").lower(), outcomes, one, e.get("total_volume") or 0))
    return [b for b in out if b]


def polymarket(found):
    """Polymarket's, most money in a day first."""
    out = []
    for e in found:
        outcomes = []
        for m in e.get("markets") or []:
            try:
                price = float(json.loads(m["outcomePrices"])[0])
            except (KeyError, TypeError, ValueError, IndexError):
                continue
            if m.get("closed") or not m.get("active", True):
                continue
            change = m.get("oneDayPriceChange")
            outcomes.append(odds(m.get("groupItemTitle") if len(e["markets"]) > 1 else "Yes", price * 100, change * 100 if change else None))
        labels = {t["label"].lower() for t in e.get("tags") or []}
        kind = next((k for k in ("elections", "politics", "crypto", "economy", "culture") if k in labels), "")
        out.append(bet("Polymarket", e["title"], kind, outcomes, bool(e.get("negRisk")) and len(outcomes) > 1, e.get("volume") or 0))
    return [b for b in out if b]


def varied(bets):
    """No more than a few of a kind, and only the busiest of those that start the same, such as Bitcoin's price by five dates."""
    seen, kinds, out = set(), {}, []
    for b in bets:
        start = " ".join(re.sub(r"[^\w ]", "", b["title"].lower()).split()[:4])
        if start in seen or kinds.get(b["kind"], 0) >= ALIKE:
            continue
        seen.add(start)
        kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
        out.append(b)
    return out[:MOST]


class Bets(Feed):
    name, title, source = "bets", "What people are betting on", "Kalshi and Polymarket"
    every, keep = 900, 6 * 3600

    def fetch(self, store, when=None):
        houses, wrong = [], None
        for read, url in (kalshi, KALSHI), (polymarket, POLYMARKET):
            try:
                houses.append(varied(read(net.get_json(url, 40))))
            except (OSError, ValueError, KeyError, TypeError) as e:            # the other one will do
                wrong = e
                print(f"bets: {read.__name__}: {net.clean(e)}", flush=True)
        if not any(houses):
            raise wrong or ValueError("nobody's betting")
        mixed = [h[k] for k in range(MOST) for h in houses if k < len(h)]       # one from each in turn
        return dict(bets=mixed)


FEEDS = [Bets()]
