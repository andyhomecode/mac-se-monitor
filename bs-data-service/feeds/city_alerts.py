"""Notify NYC, the city's emergency messages. Same rules as andysbullshitdisplay, src/feeds/oem_alert.cpp and cap.cpp.

Each message comes about 14 times, once for each language, and each points to a second file with how serious it is."""
import email.utils
import re
import time
import xml.etree.ElementTree as ET

import net
from feeds import Feed
from feeds.weather import serious
from places import unix

LIST = "https://feeds.everbridge.net/feeds/453003085617722/rss/rss.xml"
MOST = 6                                                    # messages to look into
KEEP = 24 * 3600                                            # seconds a message is worth showing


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


def read(cap):
    """One message, or None if it's not in English."""
    got = {e.tag.split("}")[-1]: (e.text or "").strip() for e in ET.fromstring(cap).iter()}
    if got.get("senderName") != "NYCEM [English]":
        return None
    head = re.sub(r"^Notify NYC - | \(NYC\)$", "", got.get("headline", "")).strip()
    fine = got.get("category") != "Health" and "vulnerable" not in head.lower()
    return dict(headline=head or got.get("event", ""), event=got.get("event", ""), category=got.get("category", ""),
                severity=got.get("severity", ""), urgency=got.get("urgency", ""), words=re.sub(r"\s+", " ", got.get("description", "")),
                serious=fine and serious(got.get("severity"), got.get("urgency")), sent=unix(got["sent"]) if got.get("sent") else None)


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
        return dict(alerts=[a for a in found.values() if a and time.time() - a["sent"] < KEEP])

    def empty(self, data):
        return not data["alerts"]


FEEDS = [CityAlerts()]
