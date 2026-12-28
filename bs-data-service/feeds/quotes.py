"""Prices, from the endpoint behind Yahoo Finance's own site. Free and keyless but undocumented, so it may break.

Same source and rules as andysbullshitdisplay, src/feeds/quotes.cpp: work out the change from the previous close."""
import json
import time

import net
from feeds import Feed

QUOTES = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range={}&interval={}"


def series(result):
    """Side-by-side lists, without the gaps Yahoo leaves."""
    q = result["indicators"]["quote"][0]
    rows = [r for r in zip(result["timestamp"], q["close"], q["low"], q["high"]) if all(r[1:])]
    time, *prices = zip(*rows)
    return dict(time=time, **{k: [round(v, 4) for v in p] for k, p in zip(("close", "low", "high"), prices)})


def last_day(week):
    """(the last day with prices, when it opened, when it closed, the close before it) from the last five. For a holiday, when today has none."""
    every, before = series(week), week["meta"]["chartPreviousClose"]
    found = None
    for (hours,) in week["meta"]["tradingPeriods"]:
        some = [k for k, t in enumerate(every["time"]) if hours["start"] <= t <= hours["end"]]
        if len(some) > 5:
            found = {k: [v[n] for n in some] for k, v in every.items()}, hours["start"], hours["end"], before
            before = every["close"][some[-1]]
    if not found:
        raise ValueError("no prices all week")
    return found


class Quote(Feed):
    source, every, keep = "Yahoo Finance", 300, 86400

    def __init__(self, name, title, symbol):
        self.name, self.title, self.symbol = name, title, symbol
        self.decade, self.asked = None, 0
        self.year, self.looked = None, 0

    def _get(self, span, step):
        return json.loads(net.get(QUOTES.format(self.symbol, span, step)))["chart"]["result"][0]

    def _decade(self):
        """Ten years, a price a week. Asked once a day, and we can do without it."""
        if time.time() - self.asked > 86400:
            self.asked = time.time() - 86400 + 3600         # if it fails, not again for an hour
            try:
                self.decade = series(self._get("10y", "1wk"))
                self.asked = time.time()
            except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
                print(f"{self.name}: no ten years,", net.clean(e), flush=True)
        return self.decade

    def _year(self):
        """A price a day. Today's comes with the rest of today, so once an hour is plenty."""
        if not self.year or time.time() - self.looked > 3600:
            self.year, self.looked = series(self._get("1y", "1d")), time.time()
        return self.year

    def fetch(self, store, when=None):
        day = self._get("1d", "5m")
        meta = day["meta"]
        if day.get("timestamp") and meta.get("tradingPeriods"):
            hours = meta["tradingPeriods"][0][0]            # the day shown; short before some holidays
            prices, opens, closes, before = series(day), hours["start"], hours["end"], meta["chartPreviousClose"]
        else:
            prices, opens, closes, before = last_day(self._get("5d", "5m"))
        return dict(as_of=meta["regularMarketTime"], price=meta["regularMarketPrice"], previous_close=before,
                    timezone=meta["exchangeTimezoneName"], dollars=meta.get("currency") == "USD" and meta.get("instrumentType") != "INDEX", opens=opens, closes=closes, day=prices, year=self._year(), decade=self._decade())


FEEDS = [Quote("sp500", "S&P 500", "%5EGSPC"), Quote("nasdaq", "Nasdaq", "%5EIXIC"), Quote("gold", "Gold, an ounce", "GC%3DF"),
         Quote("yen", "Yen to the dollar", "JPY%3DX"), Quote("bitcoin", "Bitcoin", "BTC-USD"),
         Quote("vix", "The VIX, how nervous Wall Street is", "%5EVIX")]
