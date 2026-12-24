"""Something to read: headlines, what everyone's looking up, a word, and a few horoscopes."""
import datetime as dt
import html
import re
import xml.etree.ElementTree as ET

import net
from feeds import Feed
from places import today

NEWS = "https://text.npr.org/"
VIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{:%Y/%m/%d}"
WORD = "https://www.merriam-webster.com/wotd/feed/rss2"
STARS = "https://freehoroscopeapi.com/api/v1/get-horoscope/daily?day=TODAY&sign="
SIGNS = "virgo", "capricorn", "aquarius"
NOT_PAGES = re.compile(r"Main_Page|(Special|Wikipedia|Portal|File|Help|Category|Template|Talk|User):|Deaths_in_|\.|-$")
PLAIN = {"User-Agent": "Python-urllib"}                     # NPR turns away anything that says it's Mozilla but isn't


def text(markup):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", markup))).strip()


class News(Feed):
    name, title, source = "news", "Headlines", "NPR"
    every, keep = 900, 6 * 3600

    def fetch(self, store, when=None):
        found = re.findall(r'class="topic-title"[^>]*>(.*?)</a>', net.get(NEWS, headers=PLAIN).decode(), re.S)
        if not found:
            raise ValueError("no headlines")
        return dict(headlines=[text(h) for h in found[:12]])


class Wikipedia(Feed):
    name, title, source = "wikipedia", "Most read on Wikipedia yesterday", "Wikimedia"
    every, keep = 3 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        for ago in (1, 2):                                  # yesterday's comes out some time in the morning
            day = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=ago)
            try:
                found = net.get_json(VIEWS.format(day))["items"][0]["articles"]
                break
            except net.Refused as e:
                if e.code != 404 or ago == 2:
                    raise
        pages = [a for a in found if not NOT_PAGES.match(a["article"])]
        return dict(date=str(day), pages=[dict(title=a["article"].replace("_", " "), views=a["views"]) for a in pages[:10]])


def word(rss):
    item = ET.fromstring(rss).find("channel/item")
    body = item.findtext("description")
    plain = [text(p) for p in re.split(r"</?p>|<br ?/?>", body)]
    plain = [p for p in plain if p and "Word of the Day for" not in p]
    head = next(p for p in plain if "\u2022" in p)          # advent • \AD-vent\ • noun
    parts = [p.strip() for p in head.split("\u2022")]
    after = plain[plain.index(head) + 1:]
    example = next((p.lstrip("/ ") for p in after if p.startswith("//")), "")
    know = after.index("Did you know?") + 1 if "Did you know?" in after else 0
    return dict(word=item.findtext("title").strip(), says=parts[1].strip("\\ ") if len(parts) > 1 else "", kind=parts[-1], means=after[0],
                example=example, did_you_know=" ".join(after[know:know + 1]) if know else "")


class Word(Feed):
    name, title, source = "word", "Word of the day", "Merriam-Webster"
    every, keep = 3 * 3600, 36 * 3600

    def fetch(self, store, when=None):
        return word(net.get(WORD))


class Horoscope(Feed):
    name, title, source = "horoscope", "Horoscopes", "freehoroscopeapi.com"
    every, keep = 6 * 3600, 30 * 3600

    def fetch(self, store, when=None):
        out = [dict(sign=s, words=net.get_json(STARS + s)["data"]["horoscope"].strip()) for s in SIGNS]
        return dict(date=str(today()), signs=out)


FEEDS = [News(), Wikipedia(), Word(), Horoscope()]
