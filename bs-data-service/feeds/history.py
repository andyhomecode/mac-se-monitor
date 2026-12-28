"""Today in history: Wikipedia's hand-picked list for the date. Changes at midnight, New York time (see $TZ)."""
import datetime as dt
import json
import re

import net
from feeds import Feed

HISTORY = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/%m/%d"
KINDS = {b"\xff\xd8": "jpg", b"\x89P": "png", b"GI": "gif"}


def stories(reply):
    """[dict(year, title, text, picture, about, words, link)], the one Wikipedia illustrates first. picture: a web address, or None. The last three are the page with more about it, and how that begins."""
    out = []
    for e in reply["selected"]:
        shown = re.search(r" \([^()]*\b(pictured|shown|depicted)\)", e["text"])
        pages = [p for p in e["pages"] if p.get("thumbnail")]
        first = (pages or e["pages"] or [{}])[0]
        war = e["text"].split(":")[0]                       # as in "World War II: Somebody took a town"
        own = [p for p in e["pages"] if p.get("titles", {}).get("normalized") != war] or [first]
        about = next((p for p in own if str(e["year"]) in (p.get("extract") or "")), first if first in own else own[0])     # the story's own page, more likely than whoever's in it
        out.append((not shown, not pages, dict(
            year=e["year"], text=e["text"].replace(shown[0], "") if shown else e["text"],
            title=first.get("titles", {}).get("normalized", ""), picture=first.get("thumbnail", {}).get("source"),
            about=about.get("titles", {}).get("normalized", ""), words=about.get("extract") or "", link=about.get("content_urls", {}).get("desktop", {}).get("page"))))
    return [s for _, _, s in sorted(out, key=lambda e: e[:2])]          # stable: newest first after that


def midnight(t):
    """The first moment of the day after Unix time t, here."""
    day = dt.datetime.fromtimestamp(t).date() + dt.timedelta(days=1)
    return int(dt.datetime.combine(day, dt.time()).timestamp())


class History(Feed):
    name, title, source, replay = "history", "Today in history", "Wikipedia, CC BY-SA", True

    def fetch(self, store, when=None):
        day = dt.datetime.fromtimestamp(when) if when else dt.datetime.now()
        found = stories(json.loads(net.get(day.strftime(HISTORY))))
        if not found:
            raise ValueError("no stories")
        for s in found[1:]:                                 # only the top story's picture is ever shown
            s["picture"] = None
        if found[0]["picture"]:
            try:
                body = net.get(found[0]["picture"])
                found[0]["picture"] = store.picture(f"pictures/history/{day:%m%d}.{KINDS[body[:2]]}", body)
            except (OSError, ValueError, KeyError) as e:    # still worth reading
                print("history: no picture,", net.clean(e), flush=True)
                found[0]["picture"] = None
        return dict(date=f"{day:%Y-%m-%d}", stories=found)

    def next(self, fetched):
        return midnight(fetched) + 5

    def expires(self, fetched):
        return midnight(fetched) + 60                       # a minute's grace, to get the new one


FEEDS = [History()]
