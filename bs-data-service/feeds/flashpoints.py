"""Trouble spots: the newest thing that armed forces did in each part of the world, from the headlines of papers that follow that.

A headline counts if it names one of the places below and something military. Opinions, lists, and what somebody's buying don't."""
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import net
from feeds import Feed
from feeds.reading import text

PAPERS = (("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"), ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
          ("Kyiv Independent", "https://kyivindependent.com/news-archive/rss/"), ("The War Zone", "https://www.twz.com/feed"),
          ("USNI News", "https://news.usni.org/feed"), ("Defense News", "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml"))
# The first that fits, so the particular ones are above the ones they'd be mistaken for: a missile over Finland is Russia's, too.
PLACES = (("Finland", 61.5, 27.5, r"finland|finnish|helsinki"),
          ("Baltic Sea", 57.5, 20, r"\bbaltic|estonia|latvia|lithuania|kaliningrad|gotland"),
          ("Poland", 52, 20, r"\bpoland|\bpolish"),
          ("Romania", 45, 28, r"romania|moldova"),
          ("Black Sea", 44, 34, r"black sea|crimea|kerch|sevastopol"),
          ("Ukraine", 49, 32, r"ukrain|kyiv|kharkiv|odesa|kherson|zaporizhzhia|donetsk|zelensk"),
          ("Taiwan", 24, 121, r"taiwan"),
          ("South China Sea", 13, 115, r"south china sea|scarborough|spratly|paracel|second thomas"),
          ("East China Sea", 28, 125, r"east china sea|senkaku|liaoning|\b(chinese|china.s) (navy|fleet|carrier|warship|destroyer|coast guard|jet|bomber)|\bPLA\b"),
          ("North Korea", 40, 127, r"north korea|pyongyang|kim jong"),
          ("Kashmir", 34, 75, r"kashmir|line of control|\bindian?\b.*\bpakistan|\bpakistani?\b.*\bindia\b"),
          ("Red Sea", 16, 41, r"red sea|houthi|yemen|bab el.mandeb|gulf of aden"),
          ("Persian Gulf", 27, 52, r"\biran|hormuz|persian gulf|tehran"),
          ("Lebanon", 33.8, 35.8, r"leban|hezbollah|beirut"),
          ("Gaza", 31.4, 34.4, r"\bgaza|hamas\b"),
          ("Israel", 31.8, 35, r"israel|west bank"),
          ("Syria", 35, 38, r"\bsyria|damascus"),
          ("Cuba", 21.8, -79, r"\bcuban?\b|havana|guantanamo"),
          ("Venezuela", 10.5, -66, r"venezuela|caracas"),
          ("Caribbean", 15, -73, r"caribbean|drug boat"),
          ("The Arctic", 75, 40, r"\barctic|barents|greenland|svalbard"))
PLACES = [(name, lat, lon, re.compile(what, re.I)) for name, lat, lon, what in PLACES]
# What counts, and how much it's worth. The top line for a place is the hottest, not only the newest.
HOT = re.compile(r"shot down|shoots? down|shooting down|cruise missile|ballistic missile|nuclear test|airspace|invad|invasion|blockade|intercept|warships? |carrier|fleet|seiz|sinks?\b|sunk|retaliat", re.I)
WARM = re.compile(r"strikes?\b|struck|missile|drones?\b|navy|naval|destroyer|frigate|submarine|fighter jet|troops|soldiers|attack|bomb|shell|incursion|violat|mobili[sz]|cease.?fire|military drill|"
                  r"war games|exercises?\b|deploy|patrol|clash|airstrike|air raid|coast guard|threat", re.I)
NOT = re.compile(r"\?|in review|most-clicked|report to congress|\btracker\b|\bpulse\b|has lost [\d,]+ troops|\bcontract\b|\bbudget|\bbooks?\b|\bsays? sorry|opinion|analysis|podcast|\bvideo|\bwatch\b|\blive\b|"
                 r"what to (know|expect)|\bhow\b|\bwhy\b|here (are|is)|\bski\b|crypto|\bfilm|\bmovie|sworn in|\bkeel\b|\bmou\b|glimpse|bunker talk|^\d+ (of|things|ways)|vote of confidence|widow|"
                 r"would be|designed|getting|displays?\b|eyes\b|unveils?|starlink|satellite|\bcartel|sport|football|cricket|tourism", re.I)
OLDEST, MOST, COOLS = 6 * 86400, 7, 1.5                      # seconds, how many places, and how much a day takes off what it's worth


def place(title):
    """The place a headline is about, if armed forces did something there: (name, lat, lon). Otherwise None."""
    if NOT.search(title) or not (HOT.search(title) or WARM.search(title)):
        return None
    return next(((name, lat, lon) for name, lat, lon, what in PLACES if what.search(title)), None)


def worth(title, age):
    return 2 * bool(HOT.search(title)) + bool(WARM.search(title)) - COOLS * age / 86400


def pick(stories, now):
    """The best story for each place, the best of those first."""
    best = {}
    for s in stories:
        if now - s["time"] > OLDEST or not (spot := place(s["title"])):
            continue
        s = dict(s, place=spot[0], lat=spot[1], lon=spot[2])
        old = best.get(spot[0])
        if not old or worth(s["title"], now - s["time"]) > worth(old["title"], now - old["time"]):
            best[spot[0]] = s
    return sorted(best.values(), key=lambda s: -worth(s["title"], now - s["time"]))[:MOST]


def read(rss, paper):
    out = []
    for item in ET.fromstring(rss).iter("item"):
        when, title = item.findtext("pubDate"), text(item.findtext("title") or "")
        if when and title:
            out.append(dict(title=re.sub(r" \(updated\)$|: what we know( so far)?$", "", title, flags=re.I), words=text(item.findtext("description") or "")[:300], paper=paper,
                            time=round(parsedate_to_datetime(when).timestamp())))
    return out


class Flashpoints(Feed):
    name, title, source = "flashpoints", "Trouble spots", "BBC, Al Jazeera, Kyiv Independent, The War Zone, USNI News, Defense News"
    every, keep, gap = 1800, 12 * 3600, 300

    def fetch(self, store, when=None):
        found, wrong = [], None
        for paper, address in PAPERS:                       # one that's down doesn't take the rest with it
            try:
                found += read(net.get(address, 30), paper)
            except (OSError, ValueError, SyntaxError) as e:  # a ParseError is a SyntaxError
                wrong = e
        if not found:
            raise wrong or ValueError("no headlines")
        return dict(spots=pick(found, time.time()))

    def empty(self, data):
        return not data["spots"]


FEEDS = [Flashpoints()]
