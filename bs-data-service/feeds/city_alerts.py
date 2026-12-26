"""Notify NYC, the city's emergency messages. Same rules as andysbullshitdisplay, src/feeds/oem_alert.cpp and cap.cpp.

Each message comes about 14 times, once for each language, and each points to a second file with its severity. What's worth interrupting for is up to the display."""
import datetime as dt
import email.utils
import html
import re
import time
import xml.etree.ElementTree as ET

import net
from feeds import Feed
from places import ZONE, unix

LIST = "https://feeds.everbridge.net/feeds/453003085617722/rss/rss.xml"
SITE, SITE_EVERY = "https://a858-nycnotify.nyc.gov/notifynyc/", 900         # their front page has the last five, long after the list has dropped them
MOST = 6                                                    # messages to look into
KEEP = 24 * 3600                                            # seconds a message is worth showing
LOG, LOGGED = 30 * 86400, 30                                # seconds, and how many, for looking back


def english(rss):
    """[(address of the message, when it was sent)], newest first."""
    out = []
    for item in ET.fromstring(rss).iter("item"):
        title, author = item.findtext("title") or "", item.findtext("author") or ""
        if (author != "NYCEM [English]") if author else not (title.startswith("Notify NYC - ") and title.isascii()):
            continue
        link = item.find("enclosure")
        url = link.get("url") if link is not None else item.findtext("link")
        if url and url.startswith("https://feeds.everbridge.net/"):
            sent = item.findtext("pubDate")
            out.append((url, email.utils.parsedate_to_datetime(sent).timestamp() if sent else None))
    return out


def tidied(headline):
    return re.sub(r"^Notify NYC - | \(NYC\)$", "", headline).strip()


def spaced(text):
    """A message with only the spaces it needs, but on its own lines."""
    return "\n".join(re.sub(r"\s+", " ", line).strip() for line in text.strip().splitlines())


def posted(page):
    """The messages on the website, newest first. It doesn't say how bad they are, so they're only for looking back."""
    out = []
    for when, head, text in re.findall(r'id="pubDate">([^<]+)<.*?id="title">([^<]+)<.*?id="message">([^<]*)<', page, re.S):
        head, text = html.unescape(head).strip(), html.unescape(text)
        out.append(dict(headline=tidied(head), event="", category="", severity="", urgency="", words=re.sub(r"\s+", " ", text).strip(), text=spaced(text),
                        sent=round(dt.datetime.strptime(when.strip(), "%m/%d/%Y %H:%M:%S").replace(tzinfo=ZONE).timestamp())))
    return out


def read(cap):
    """One message, or None if it's not in English."""
    got = {e.tag.split("}")[-1]: (e.text or "").strip() for e in ET.fromstring(cap).iter()}
    if got.get("senderName") != "NYCEM [English]":
        return None
    head = tidied(got.get("headline", ""))
    return dict(headline=head or got.get("event", ""), event=got.get("event", ""), category=got.get("category", ""),
                severity=got.get("severity", ""), urgency=got.get("urgency", ""), words=re.sub(r"\s+", " ", got.get("description", "")),
                text=spaced(got.get("description", "")),
                sent=unix(got["sent"]) if got.get("sent") else None)


class CityAlerts(Feed):
    name, title, source = "city_alerts", "Notify NYC", "NYC Emergency Management"
    every, keep = 180, 900

    def fetch(self, store, when=None):
        known, found = store.cache("city_alerts") or {}, {}
        for url, sent in english(net.get(LIST))[:MOST]:
            if sent and time.time() - sent > KEEP:
                continue
            found[url] = known[url] if url in known else read(net.get(url, 8))              # they never change
            if found[url] and not found[url]["sent"]:
                found[url]["sent"] = round(sent or time.time())
        store.cache("city_alerts", found)
        now = time.time()
        log = []
        for a in (*filter(None, found.values()), *self._site(store, now), *(store.cache("city_alerts_log") or ())):
            if now - a["sent"] < LOG and not any(a["headline"] == b["headline"] and abs(a["sent"] - b["sent"]) < 300 for b in log):
                log.append(a)
        log = sorted(log, key=lambda a: -a["sent"])[:LOGGED]
        store.cache("city_alerts_log", log)
        return dict(alerts=[a for a in found.values() if a and now - a["sent"] < KEEP], recent=log)

    def _site(self, store, now):
        """What the website has, looked at now and then. It's a spare, so it may fail."""
        last = store.cache("city_alerts_site") or dict(at=0, posted=[])
        if now - last["at"] > SITE_EVERY:
            try:
                last["posted"] = posted(net.get(SITE).decode("utf8", "replace"))
            except (OSError, ValueError):
                pass
            store.cache("city_alerts_site", dict(last, at=now))
        return last["posted"]

    def empty(self, data):
        return not data["alerts"]


FEEDS = [CityAlerts()]
