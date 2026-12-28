"""Something to read: headlines, what everyone's looking up, a word, and the horoscopes."""
import datetime as dt
import email.utils
import hashlib
import html
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

import net
from feeds import Feed
from feeds.zodiac import SIGNS
from places import today

NEWS = "https://text.npr.org/"
STORIES = "https://feeds.npr.org/1001/rss.xml"
VIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{:%Y/%m/%d}"
PAGE = "https://en.wikipedia.org/api/rest_v1/page/summary/"
BOT = {"User-Agent": "WallDisplayBot/1.0 (a personal wall display; Python-urllib)"}         # Wikimedia insists on something like this
WORD = "https://www.merriam-webster.com/wotd/feed/rss2"
ODD = "https://rss.upi.com/news/odd_news.rss"
STARS = "https://freehoroscopeapi.com/api/v1/get-horoscope/daily?day=TODAY&sign="
NOT_PAGES = re.compile(r"Main_Page|(Special|Wikipedia|Portal|File|Help|Category|Template|Talk|User):|Deaths_in_|\.|-$")
WHOLE, AGAIN = 6, 3600                                     # how many stories we get all of, and seconds until we look whether one's been rewritten
PLAIN = {"User-Agent": "Python-urllib"}                     # NPR turns away anything that says it's Mozilla but isn't


def article(page):
    """The paragraphs of a story, from NPR's own pages of only words."""
    body = re.search(r'<div class="paragraphs-container">(.*?)</div>', page, re.S)
    return [p for p in (text(p) for p in re.findall(r"<p>(.*?)</p>", body[1], re.S)) if p] if body else []


def text(markup):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", markup))).strip()


def stories(rss, most=8):
    """[(story, its picture's web address or None)] from NPR's feed, which has a photo and a sentence or two for each."""
    out = []
    for item in ET.fromstring(rss).iter("item"):
        body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or ""
        got = re.search(r"<img src='(https://npr\.brightspotcdn\.com/[^']+)' alt='([^']*)'", body)
        shows = text(got[2]) if got and got[2] != "undefined" else ""
        credit = re.search(r"\(Image credit: ([^)]+)\)", body)
        address = None
        if got and not re.search(r"graphic", shows, re.I):  # nobody wants those on the wall
            size = re.search(r"/resize/(\d+)x(\d+)!/", got[1])
            if size:                                        # ask for a small one
                w, h = int(size[1]), int(size[2])
                address = html.unescape(got[1]).replace(size[0], f"/resize/480x{round(480 * h / w)}!/").replace("/format/webp/", "/format/jpeg/")
        out.append((dict(title=text(item.findtext("title")), words=text(item.findtext("description") or ""), picture=None,
                         shows=shows, credit=text(credit[1]) if credit else "", by=item.findtext("{http://purl.org/dc/elements/1.1/}creator") or "",
                         sent=round(email.utils.parsedate_to_datetime(item.findtext("pubDate")).timestamp()), link=item.findtext("link") or "", whole=[]), address))
    return out[:most]


class News(Feed):
    name, title, source = "news", "Headlines", "NPR"
    every, keep = 900, 6 * 3600

    def fetch(self, store, when=None):
        found = re.findall(r'class="topic-title"[^>]*>(.*?)</a>', net.get(NEWS, headers=PLAIN).decode(), re.S)
        if not found:
            raise ValueError("no headlines")
        return dict(headlines=[text(h) for h in found[:12]], stories=self._stories(store))

    def __init__(self):
        self.read = {}                                      # {a story's number: (when, its paragraphs)}

    def _whole(self, story):
        """All of a story. Nice to have, so it may be empty."""
        number = re.search(r"/((?:nx|g)-s\d+-\d+|\d{6,})(?:/|$)", story["link"])
        if not number:
            return []
        when, was = self.read.get(number[1], (0, []))
        if time.time() - when > AGAIN:
            try:
                was = article(net.get(NEWS + number[1], headers=PLAIN).decode()) or was
            except (OSError, ValueError) as e:
                print("news: not all of a story,", net.clean(e), flush=True)
            self.read[number[1]] = time.time(), was
        return was

    def _stories(self, store):
        """Nice to have, so the headlines don't depend on them."""
        try:
            out = stories(net.get(STORIES, headers=PLAIN))
        except (OSError, ValueError, AttributeError, ET.ParseError) as e:
            print("news: no stories,", net.clean(e), flush=True)
            return []
        for story, address in out:
            if address:
                name = f"pictures/news/{hashlib.sha1(address.encode()).hexdigest()[:12]}.jpg"
                try:
                    if not store.has_picture(name):
                        body = net.get(address, headers=PLAIN)
                        if body[:2] != b"\xff\xd8":
                            continue
                        store.picture(name, body)
                    story["picture"] = name
                except OSError as e:
                    print("news: no picture,", net.clean(e), flush=True)
        self.read = {n: r for n, r in self.read.items() if time.time() - r[0] < 86400}
        for story, _ in out[:WHOLE]:
            story["whole"] = self._whole(story)
        return [s for s, _ in out]


def about(store, article, feed):
    """What a Wikipedia page is about, in a few words and then a paragraph, and its picture, kept as that feed's. Nice to have, so they may be empty."""
    out = dict(about="", words="", picture=None)
    try:
        d = net.get_json(PAGE + urllib.parse.quote(article, safe=""), headers=BOT)
        out.update(about=d.get("description") or "", words=d.get("extract") or "")
        address = (d.get("thumbnail") or {}).get("source")
        if address:
            name = f"pictures/{feed}/{hashlib.sha1(address.encode()).hexdigest()[:12]}"
            kept = next((name + end for end in (".jpg", ".png") if store.has_picture(name + end)), None)
            if not kept:
                body = net.get(address, headers=BOT)
                end = ".jpg" if body[:2] == b"\xff\xd8" else ".png" if body.startswith(b"\x89PNG") else None
                kept = end and store.picture(name + end, body)
            out["picture"] = kept
        time.sleep(.3)
    except (OSError, ValueError, AttributeError) as e:
        print(f"{feed}: nothing about a page,", net.clean(e), flush=True)
    return out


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
        return dict(date=str(day), pages=[dict(title=a["article"].replace("_", " "), views=a["views"], **about(store, a["article"], self.name)) for a in pages[:10]])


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
        out = []
        for s in SIGNS:
            out.append(dict(sign=s, words=net.get_json(STARS + s)["data"]["horoscope"].strip()))
            time.sleep(.5)
        return dict(date=str(today()), signs=out)


def odd(rss):
    """[dict(title, words, sent)], newest first. "Watch:" and "Look:" are about a video we haven't got."""
    out = []
    for item in ET.fromstring(rss).iter("item"):
        title = re.sub(r"^(Watch|Look|Video|Listen): *", "", text(item.findtext("title") or ""))
        if title:
            out.append(dict(title=title, words=text(item.findtext("description") or ""), sent=round(email.utils.parsedate_to_datetime(item.findtext("pubDate")).timestamp())))
    return out


class OddNews(Feed):
    name, title, source = "odd_news", "Odd news", "UPI"
    every, keep = 3600, 3 * 86400

    def fetch(self, store, when=None):
        found = odd(net.get(ODD, headers=BOT))
        if not found:
            raise ValueError("no stories")
        return dict(stories=found[:20])


FEEDS = [News(), Wikipedia(), Word(), Horoscope(), OddNews()]
