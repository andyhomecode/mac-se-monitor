"""The front page from this day a hundred years ago, and its headlines, each cut out. The library has where every word is, so we know which are large."""
import datetime as dt
import io
import re
import urllib.parse
import xml.etree.ElementTree as ET

from PIL import Image

import net
from feeds import Feed
from places import ZONE, today

STAR = "sn83045462", "The Evening Star", "Washington, D.C."             # every day from 1854 to 1963
ITEM = "https://www.loc.gov/item/{}/{}/ed-1/?fo=json"
OTHERS = "https://www.loc.gov/collections/chronicling-america/?"
MOST, PAGE, CLIP = 7, 1000, 1100                            # headlines, and how wide the pictures are


def then(day):
    """A hundred years before. There was no February 29 in 1900."""
    try:
        return day.replace(year=day.year - 100)
    except ValueError:
        return day.replace(year=day.year - 100, day=28)


def page(item):
    """(where its picture is, where its words are, how many pixels wide it is) from the library's answer about a paper or a page."""
    files = item["resources"][0]["files"][0]
    scan = next(f for f in files if f.get("info"))
    return scan["info"].removesuffix("/info.json"), next(f["url"] for f in files if f.get("mimetype") == "text/xml" and f["url"].endswith(".xml")), scan.get("width", 0)


def headlines(alto):
    """[dict(text, x, y, w, h)], largest first, with places from 0 to 1 across and down the page."""
    root = ET.fromstring(alto)
    ns = root.tag.split("}")[0] + "}"
    p = next(root.iter(ns + "Page"))
    wide, high = float(p.get("WIDTH")), float(p.get("HEIGHT"))
    rows = []
    for row in root.iter(ns + "TextLine"):
        said = [s for s in row if s.tag == ns + "String"]
        tall = sorted(float(s.get("HEIGHT", 0)) for s in said)
        words = " ".join(s.get("CONTENT", "") for s in said)
        good = sum(c.isalpha() or c in " ,;.'\u2019-$" or c.isdigit() for c in words) / max(len(words), 1)
        if said and tall[len(tall) // 2] / high > .0085 and good > .93 and sum(map(str.isalpha, words)) > 4:
            x, y = float(row.get("HPOS")), float(row.get("VPOS"))
            rows.append([x, y, x + float(row.get("WIDTH")), y + float(row.get("HEIGHT")), tall[len(tall) // 2], [words]])
    rows.sort(key=lambda r: r[1])
    groups = []
    for r in rows:                                          # lines right under each other, in the same size, are one headline
        for g in groups:
            over = min(g[2], r[2]) - max(g[0], r[0])
            if over > .6 * min(g[2] - g[0], r[2] - r[0]) and r[1] - g[3] < r[4] and .72 < r[4] / g[4] < 1.4:
                g[0], g[1], g[2], g[3] = min(g[0], r[0]), min(g[1], r[1]), max(g[2], r[2]), max(g[3], r[3])
                g[5] += r[5]
                break
        else:
            groups.append(r)
    out = [dict(text=" ".join(" ".join(g[5]).split()), x=g[0] / wide, y=g[1] / high, w=(g[2] - g[0]) / wide, h=(g[3] - g[1]) / high, tall=g[4]) for g in groups]
    out = [g for g in out if len(g["text"]) > 15 and " " in g["text"] and g["h"] < .25]
    out.sort(key=lambda g: -g["tall"] * len(g["text"]) ** .5)
    return [{k: round(v, 4) if isinstance(v, float) else v for k, v in g.items() if k != "tall"} for g in out]


class OldPaper(Feed):
    name, title, source = "old_paper", "The paper, a hundred years ago today", "Library of Congress, Chronicling America"
    every, keep = 6 * 3600, 26 * 3600

    @staticmethod
    def _find(day):
        number, name, city = STAR
        try:
            return page(net.get_json(ITEM.format(number, day), 60)), name, city
        except (OSError, ValueError, LookupError, StopIteration) as e:
            print("old_paper: no Evening Star:", net.clean(e) or "not there", flush=True)
        ask = dict(dl="page", start_date=day, end_date=day, searchType="advanced", fo="json", c=40, at="results")
        for r in net.get_json(OTHERS + urllib.parse.urlencode(ask), 60)["results"]:
            if r.get("date") == str(day) and r.get("title", "").startswith("Image 1 of") and "english" in r.get("language", ["english"]):
                name, city = re.match(r"Image 1 of (.*?)(?: \((.*?)\))?, ", r["title"]).groups()
                return page(net.get_json(r["id"].replace("http:", "https:") + ("&" if "?" in r["id"] else "?") + "fo=json", 60)), name.title(), (city or "").rstrip(".")
        raise ValueError("no paper from that day")

    def fetch(self, store, when=None):
        day = then(today())
        old = store.cache("old_paper") or {}
        if old.get("date") == str(day) and store.has_picture(old["picture"]):
            return old
        (image, words, wide), name, city = self._find(day)
        found = headlines(net.get(words, 60))[:MOST]
        whole = net.get(f"{image}/full/{PAGE},/0/default.jpg", 60)
        size = Image.open(io.BytesIO(whole)).size
        out = dict(date=str(day), paper=name, city=city, picture=store.picture(f"pictures/old_paper/{day}.jpg", whole), width=size[0], height=size[1], headlines=[])
        for n, g in enumerate(found):
            edge = .004
            x, y, w, h = max(g["x"] - edge, 0), max(g["y"] - edge * .8, 0), g["w"] + 2 * edge, g["h"] + 2 * edge * .8
            size = f"{CLIP}," if w * wide > CLIP else "full"           # asked for more than there is, it sends a blur
            try:
                clip = net.get(f"{image}/pct:{x * 100:.2f},{y * 100:.2f},{min(w, 1 - x) * 100:.2f},{min(h, 1 - y) * 100:.2f}/{size}/0/default.jpg", 60)
                out["headlines"].append(dict(g, picture=store.picture(f"pictures/old_paper/{day}-{n}.jpg", clip)))
            except (OSError, ValueError) as e:
                print("old_paper: no clipping:", net.clean(e), flush=True)
        if not out["headlines"]:
            raise ValueError("no headlines")
        store.cache("old_paper", out)
        return out

    def next(self, fetched):
        """Tomorrow's paper comes out at midnight."""
        t = dt.datetime.fromtimestamp(fetched, ZONE)
        return min(fetched + self.every, dt.datetime.combine(t.date() + dt.timedelta(1), dt.time(0, 1), ZONE).timestamp())


FEEDS = [OldPaper()]
