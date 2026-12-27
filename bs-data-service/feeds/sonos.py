"""What's playing on the Sonos, asked of the speakers themselves, and what there is to play. As in andysbullshitdisplay, src/feeds/sonos.cpp.

stereo.py does the talking, and can also play something, pause it, or skip songs."""
import hashlib
import html
import os
import re
import urllib.parse

import net
from feeds import Feed
from stereo import ON, deck, find, going, leaders, rooms, setup, shelf, tag


def clean(title):
    """Without "- 1996 Remastered", "(Mono Version)" and the like."""
    return re.sub(r"\s+(?:- |\(|\[)[^-(\[]*(remaster|version|mono|stereo)[^-(\[]*$", "", title, flags=re.I) or title


def track(position):
    """(artist, title). Some radio stations put both in one line."""
    meta = tag(position, "TrackMetaData")
    title, artist, radio = (html.unescape(tag(meta, t)) for t in ("dc:title", "dc:creator", "r:streamContent"))
    title = "" if title.startswith("x-") else title
    if not (title and artist) and radio and not radio.startswith("ZPSTR_"):
        artist, _, title = radio.rpartition(" - ")
    if not title and "NPROne=true" in tag(position, "TrackURI"):
        artist, title = "NPR", "Newscast"
    return artist, clean(title)


def cover(store, ip, position):
    """The album's cover, by way of the speaker, or None."""
    address = html.unescape(tag(tag(position, "TrackMetaData"), "upnp:albumArtURI"))
    if not address:
        return None
    name = f"pictures/sonos/{hashlib.sha1(address.encode()).hexdigest()[:12]}"
    for end in (".jpg", ".png"):
        if store.has_picture(name + end):
            return name + end
    try:
        address = urllib.parse.urljoin(f"http://{ip}:1400/", address)
        if not address.startswith(("http://", "https://")):
            return None
        body = net.get(address, 8, home=address.startswith(f"http://{ip}:1400/"))
    except (OSError, ValueError) as e:
        print("sonos: no cover,", net.clean(e), flush=True)
        return None
    end = ".jpg" if body[:2] == b"\xff\xd8" else ".png" if body.startswith(b"\x89PNG") else None
    return end and store.picture(name + end, body)


class Sonos(Feed):
    name, title, source = "sonos", "On the stereo", "the Sonos at home"
    every, keep, gap = 20, 120, 5
    ip = None

    def off(self):
        return "" if setup() else "no SONOS_ROOMS in settings.env"

    def fetch(self, store, when=None):
        self.ip = self.ip or os.environ.get("SONOS_IP") or find()
        try:
            layout = rooms(self.ip)
        except (OSError, ValueError):
            self.ip = None                                  # it moved; look again next time
            raise
        asked, paused = set(), None
        for room, ip in leaders(layout):
            if ip in asked:
                continue
            asked.add(ip)
            state = going(ip)
            if state in ON:
                song = self._song(store, room, ip)
                if song:
                    return dict(playing=song, paused=None)
            elif state == "PAUSED_PLAYBACK" and not paused:
                paused = self._song(store, room, ip)
        return dict(playing=None, paused=paused)

    @staticmethod
    def _song(store, room, ip):
        position = deck(ip, "GetPositionInfo")
        artist, title = track(position)
        if not (artist or title):
            return None
        seconds = lambda s: sum(int(n) * m for n, m in zip(s.split(":"), (3600, 60, 1))) if re.fullmatch(r"\d+:\d\d:\d\d", s) else None
        return dict(room=room, artist=artist, title=title, album=html.unescape(tag(tag(position, "TrackMetaData"), "upnp:album")),
                    at_s=seconds(tag(position, "RelTime")), of_s=seconds(tag(position, "TrackDuration")), cover=cover(store, ip, position))

    def empty(self, data):
        return not data["playing"]


class Playlists(Feed):
    name, title, source = "sonos_playlists", "What there is to play", "the Sonos at home"
    every, keep, gap = 900, 7 * 86400, 5                    # and whenever somebody opens the catalog

    def off(self):
        return "" if setup() else "no SONOS_ROOMS in settings.env"

    def fetch(self, store, when=None):
        return dict(playlists=[{k: p[k] for k in ("id", "name", "kind")} for p in shelf(os.environ.get("SONOS_IP") or find())])

    def empty(self, data):
        return not data["playlists"]


FEEDS = [Sonos(), Playlists()]
