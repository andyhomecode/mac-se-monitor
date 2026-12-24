"""What's playing on the Sonos, asked of the speakers themselves. As in andysbullshitdisplay, src/feeds/sonos.cpp.

Set SONOS_IP to the address of any speaker; the search for one can't get out of a Docker network.
Only the speaker that leads a group knows what's playing, so this asks who leads each room."""
import hashlib
import html
import os
import re
import socket
import urllib.parse

import net
from feeds import Feed

ROOMS = "Living Room", "Dining Room"
SEARCH = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\n"
          "ST: urn:schemas-upnp-org:device:ZonePlayer:1\r\n\r\n")


def tag(xml, name):
    m = re.search(rf"<{name}(?: [^>]*)?>(.*?)</{name}>", xml, re.S)
    return html.unescape(m[1]).strip() if m else ""


def find():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(2)
        s.sendto(SEARCH.encode(), ("239.255.255.250", 1900))
        try:
            for _ in range(20):
                body, (ip, _) = s.recvfrom(2048)
                if b"Sonos" in body:                        # a Hue bridge answers every search
                    return ip
        except TimeoutError:
            pass
    raise OSError("no speaker found")


def ask(ip, path, service, action, args=""):
    urn = f"urn:schemas-upnp-org:service:{service}:1"
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            f's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:{action} xmlns:u="{urn}">{args}</u:{action}></s:Body></s:Envelope>')
    return net.get(f"http://{ip}:1400{path}", 3, body=body.encode(),
                   headers={"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": f'"{urn}#{action}"'}).decode()


def leaders(layout):
    """[(room, address of the speaker that leads its group)]"""
    out = []
    for group in re.findall(r"<ZoneGroup .*?</ZoneGroup>", layout, re.S):
        lead = re.search(r'Coordinator="([^"]+)"', group)[1]
        ips = dict(re.findall(r'UUID="([^"]+)" Location="http://([\d.]+):', group))
        out += [(room, ips[lead]) for room in ROOMS if f'ZoneName="{room}"' in group and lead in ips]
    return sorted(out, key=lambda r: ROOMS.index(r[0]))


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
        body = net.get(address, 8)
    except (OSError, ValueError) as e:
        print("sonos: no cover,", net.clean(e), flush=True)
        return None
    end = ".jpg" if body[:2] == b"\xff\xd8" else ".png" if body.startswith(b"\x89PNG") else None
    return end and store.picture(name + end, body)


class Sonos(Feed):
    name, title, source = "sonos", "On the stereo", "the Sonos at home"
    every, keep, gap = 20, 120, 5
    ip = None

    def fetch(self, store, when=None):
        self.ip = self.ip or os.environ.get("SONOS_IP") or find()
        try:
            layout = tag(ask(self.ip, "/ZoneGroupTopology/Control", "ZoneGroupTopology", "GetZoneGroupState"), "ZoneGroupState")
        except (OSError, ValueError):
            self.ip = None                                  # it moved; look again next time
            raise
        asked = set()
        for room, ip in leaders(layout):
            if ip in asked:
                continue
            asked.add(ip)
            ask_player = lambda action: ask(ip, "/MediaRenderer/AVTransport/Control", "AVTransport", action, "<InstanceID>0</InstanceID>")
            if tag(ask_player("GetTransportInfo"), "CurrentTransportState") != "PLAYING":
                continue
            position = ask_player("GetPositionInfo")
            artist, title = track(position)
            if artist or title:
                seconds = lambda s: sum(int(n) * m for n, m in zip(s.split(":"), (3600, 60, 1))) if re.fullmatch(r"\d+:\d\d:\d\d", s) else None
                return dict(playing=dict(room=room, artist=artist, title=title, album=html.unescape(tag(tag(position, "TrackMetaData"), "upnp:album")),
                                         at_s=seconds(tag(position, "RelTime")), of_s=seconds(tag(position, "TrackDuration")),
                                         cover=cover(store, ip, position)))
        return dict(playing=None)

    def empty(self, data):
        return not data["playing"]


FEEDS = [Sonos()]
