"""Stocks, funds and indexes that somebody added, on the page at /post. The same facts about each as in quotes.py, from the same place. Which ones is our own note, in the cache."""
import re
import threading
import time
import urllib.parse

import net
from feeds import Feed
from feeds.quotes import Quote

SEARCH = "https://query1.finance.yahoo.com/v1/finance/search?quotesCount=6&newsCount=0&q="
SYMBOL = re.compile(r"[A-Z0-9.^=-]{1,15}")
MOST = 12
ENDS = re.compile(r"(?:,? (?:Inc|Incorporated|Corp|Corporation|Co|Company|Ltd|Limited|Plc|LLC|L\.P|N\.V|S\.A|AG|SE|Holdings?|Group|Common Stock|\(The\))\b\.?)+$", re.I)
OURS = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "GC=F": "Gold", "^VIX": "VIX"}                    # they're in quotes.py already
SHORT = {"^DJI": "Dow Jones", "^RUT": "Russell 2000", "^N225": "Nikkei 225", "^FTSE": "FTSE 100"}      # what people call them
_mine = threading.Lock()


class Unknown(ValueError):
    """In words for whoever asked."""


def tidy(name):
    """"Apple Inc." -> "Apple"."""
    name = re.sub(r"\s+", " ", name).strip()
    return ENDS.sub("", name).rstrip(" ,&") or name


def ours(store):
    return (store.cache("watched") or {}).get("stocks", [])


def find(words):
    """dict(id, name) of what somebody meant by a name or a ticker."""
    got = [q for q in net.get_json(SEARCH + urllib.parse.quote(words), 15).get("quotes") or [] if SYMBOL.fullmatch(q.get("symbol") or "") and q.get("quoteType") != "OPTION"]
    q = next((q for q in got if q["symbol"] == words.upper()), got[0] if got else None)
    if not q:
        raise Unknown(f"Nobody\u2019s heard of \u201c{words}\u201d. Try its ticker, such as AAPL.")
    return dict(id=q["symbol"], name=SHORT.get(q["symbol"]) or tidy(q.get("shortname") if q.get("quoteType") == "INDEX" else q.get("longname") or q.get("shortname") or q["symbol"])[:40])


def add(store, words):
    words = " ".join(words.split())[:60]
    if not words:
        raise Unknown("It needs a name, or a ticker such as AAPL.")
    new = find(words)
    if new["id"] in OURS:
        raise Unknown(f"{OURS[new['id']]} is there already. It can be turned on in the app\u2019s settings.")
    with _mine:
        some = ours(store)
        if any(s["id"] == new["id"] for s in some):
            raise Unknown(f"{new['name']} is on the list already.")
        if len(some) >= MOST:
            raise Unknown(f"That\u2019s more than {MOST}. Delete one first.")
        store.cache("watched", dict(stocks=[*some, new]))
    return new


def drop(store, name):
    with _mine:
        some = ours(store)
        left = [s for s in some if s["id"] != name]
        if len(left) == len(some):
            raise KeyError(name)
        store.cache("watched", dict(stocks=left))
    return dict(dropped=name)


class Watched(Feed):
    name, title, source, every, keep = "watched", "Stocks somebody added", "Yahoo Finance", 300, 86400

    def __init__(self):
        self.quotes, self.last = {}, {}                     # {id: its Quote}, {id: (when, what that said)}

    def fetch(self, store, when=None):
        out, wrong = [], None
        for s in ours(store):
            quote = self.quotes.setdefault(s["id"], Quote(s["id"], s["name"], urllib.parse.quote(s["id"], safe="")))
            try:
                self.last[s["id"]] = time.time(), quote.fetch(store)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as e:             # the others are still good
                wrong = e
                print(f"watched: nothing about {s['id']},", net.clean(e), flush=True)
            at, facts = self.last.get(s["id"], (0, None))
            if time.time() - at < self.keep:
                out.append(dict(s, **facts))
        if wrong and not out:
            raise wrong
        return dict(stocks=out)

    def empty(self, data):
        return not data["stocks"]


FEEDS = [Watched()]
