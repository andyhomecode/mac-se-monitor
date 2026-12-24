"""Prices, from the endpoint behind Yahoo Finance's own site. Free and keyless but undocumented, so it may break.

Same source and rules as andysbullshitdisplay, src/feeds/quotes.cpp: work out the change from the previous close."""
import json

import net
from feeds import Feed

QUOTES = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range={}&interval={}"


def series(result):
    """Side-by-side lists, without the gaps Yahoo leaves."""
    q = result["indicators"]["quote"][0]
    rows = [r for r in zip(result["timestamp"], q["close"], q["low"], q["high"]) if all(r[1:])]
    time, *prices = zip(*rows)
    return dict(time=time, **{k: [round(v, 4) for v in p] for k, p in zip(("close", "low", "high"), prices)})


class Quote(Feed):
    source, every, keep = "Yahoo Finance", 300, 86400

    def __init__(self, name, title, symbol):
        self.name, self.title, self.symbol = name, title, symbol

    def _get(self, span, step):
        return json.loads(net.get(QUOTES.format(self.symbol, span, step)))["chart"]["result"][0]

    def fetch(self, store, when=None):
        day, year = self._get("1d", "5m"), self._get("1y", "1d")
        meta = day["meta"]
        hours = meta["tradingPeriods"][0][0]                # the day shown; short before some holidays
        return dict(as_of=meta["regularMarketTime"], price=meta["regularMarketPrice"], previous_close=meta["chartPreviousClose"],
                    timezone=meta["exchangeTimezoneName"], opens=hours["start"], closes=hours["end"],
                    day=series(day), year=series(year))


FEEDS = [Quote("sp500", "S&P 500", "%5EGSPC"), Quote("yen", "Yen to the dollar", "JPY%3DX"), Quote("bitcoin", "Bitcoin", "BTC-USD")]
