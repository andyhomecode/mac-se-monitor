"""Today in history: Wikipedia's hand-picked list for the date. Changes at midnight, New York time (see $TZ)."""
import datetime as dt
import json
import re

import net
from feeds import Feed

HISTORY = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/%m/%d"
KINDS = {b"\xff\xd8": "jpg", b"\x89P": "png", b"GI": "gif"}


def stories(reply):
    """[dict(year, title, text, picture)], the one Wikipedia illustrates first. picture: a web address, or None."""
    out = []
    for e in reply["selected"]:
        shown = re.search(r" \([^()]*\b(pictured|shown|depicted)\)", e["text"])
        pages = [p for p in e["pages"] if p.get("thumbnail")]
        first = (pages or e["pages"] or [{}])[0]
        out.append((not shown, not pages, dict(
            year=e["year"], text=e["text"].replace(shown[0], "") if shown else e["text"],
            title=first.get("titles", {}).get("normalized", ""), picture=first.get("thumbnail", {}).get("source"))))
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
