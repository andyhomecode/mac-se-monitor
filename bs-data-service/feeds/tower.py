"""What color the Empire State Building is tonight, and why, from the calendar inside its own web page."""
import json
import re

import net
from feeds import Feed
from places import today

PAGE = "https://www.esbnyc.com/about/tower-lights"
NIGHT = re.compile(r'\{"date":"(\d{4}-\d\d-\d\d)","title":"(?:[^"\\]|\\.)*".*?\}')
HUES = ((0, "red"), (22, "orange"), (45, "yellow"), (75, "green"), (165, "teal"), (195, "blue"), (260, "purple"), (300, "pink"), (345, "red"))


def color(r, g, b):
    """The nearest word for a color."""
    high, low = max(r, g, b), min(r, g, b)
    if high < 50:
        return "black"
    if high - low < 40:
        return "white"
    hue = (0 if high == r and g >= b else 360 if high == r else 120 if high == g else 240) + 60 * ((g - b) if high == r else (b - r) if high == g else (r - g)) / (high - low)
    return [name for at, name in HUES if hue >= at][-1]


def nights(page):
    """[dict(date, title, why, colors)] in order. The page has it as JSON, inside a string, inside a script."""
    text = page.replace('\\\\"', "\x00").replace('\\"', '"').replace("\x00", '\\"').replace("\\\\", "\\")
    found = {}
    for m in NIGHT.finditer(text):
        try:
            d = json.loads(m[0])
        except ValueError:
            continue
        title = " ".join((d.get("title") or "").split())
        if not title:
            continue
        colors = [color(*(int(h[k:k + 2], 16) for k in (0, 2, 4))) for h in re.findall(r"#([0-9a-fA-F]{6})\b", d.get("colorBar") or "")] if "gradient" in (d.get("colorBar") or "") or (
            d.get("colorBar") or "").startswith("#") else ["white"]
        if colors == ["white"]:                             # they don't always fill that in, so what does the title say?
            colors = ["red", "yellow", "green", "blue"] if re.search(r"multi-?\s?colou?r|rainbow", title, re.I) else [
                w for w in re.findall(r"[a-z]+", title.lower()) if w in {name for _, name in HUES} | {"white"}] or colors
        plain = title.lower().startswith("signature white")
        found[m[1]] = dict(date=m[1], title=title, why="" if plain else " ".join((d.get("description") or "").split()), colors=["white"] if plain else colors or ["white"])
    return [found[k] for k in sorted(found)]


class Tower(Feed):
    name, title, source = "tower", "The Empire State Building's lights", "the Empire State Building"
    every, keep = 3 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        found = [n for n in nights(net.get(PAGE, 40).decode("utf-8", "replace")) if n["date"] >= str(today())][:14]
        if not found:
            raise ValueError("no calendar in the page")
        return dict(nights=found)


FEEDS = [Tower()]
