"""What's playing on the Sonos, asked of the speakers themselves. As in andysbullshitdisplay, src/feeds/sonos.cpp.

Set SONOS_IP to the address of any speaker; the search for one can't get out of a Docker network.
Only the speaker that leads a group knows what's playing, so this asks who leads each room.

The speakers also know the household's favorites and its own playlists, and can be told to play one, see play(), to stop and go on, see toggle(), or to skip songs, see skip()."""
import hashlib
import html
import os
import re
import socket
import threading
import time
import unicodedata
import urllib.parse

import net
from feeds import Feed

SETUP = {"Living Room": 17, "Dining Room": 8, "Desk": 8}    # the rooms a playlist goes on in, all together, and how loud: as they were on December 25, 2026
ROOMS = tuple(SETUP)
ON = "PLAYING", "TRANSITIONING"                            # what a speaker says when there's music, or is about to be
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


def ask(ip, path, service, action, args="", timeout=3):
    urn = f"urn:schemas-upnp-org:service:{service}:1"
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            f's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:{action} xmlns:u="{urn}">{args}</u:{action}></s:Body></s:Envelope>')
    return net.get(f"http://{ip}:1400{path}", timeout, body=body.encode(),
                   headers={"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": f'"{urn}#{action}"'}).decode()


def leaders(layout):
    """[(room, address of the speaker that leads its group)]"""
    out = []
    for group in re.findall(r"<ZoneGroup .*?</ZoneGroup>", layout, re.S):
        lead = re.search(r'Coordinator="([^"]+)"', group)[1]
        ips = dict(re.findall(r'UUID="([^"]+)" Location="http://([\d.]+):', group))
        out += [(room, ips[lead]) for room in ROOMS if f'ZoneName="{room}"' in group and lead in ips]
    return sorted(out, key=lambda r: ROOMS.index(r[0]))


def deck(ip, action, timeout=3, **args):
    """Ask or tell the part of a speaker that plays things."""
    said = "".join(f"<{k}>{html.escape(str(v))}</{k}>" for k, v in dict(InstanceID=0, **args).items())
    return ask(ip, "/MediaRenderer/AVTransport/Control", "AVTransport", action, said, timeout)


def rooms(ip):
    return tag(ask(ip, "/ZoneGroupTopology/Control", "ZoneGroupTopology", "GetZoneGroupState"), "ZoneGroupState")


def shelf(ip):
    """What there is to play, from A to Z: the playlists, albums and stations among the favorites, and the playlists made in the Sonos app.

    [dict(id, name, kind, address, about)]. address and about are for the speaker, and stay here: there's an account number in them."""
    found = []
    for where in ("FV:2", "SQ:"):
        at, total = 0, 1
        while at < total:
            page = ask(ip, "/MediaServer/ContentDirectory/Control", "ContentDirectory", "Browse",
                       f"<ObjectID>{where}</ObjectID><BrowseFlag>BrowseDirectChildren</BrowseFlag><Filter>*</Filter><StartingIndex>{at}</StartingIndex>"
                       "<RequestedCount>100</RequestedCount><SortCriteria></SortCriteria>", 8)
            got, total = int(tag(page, "NumberReturned") or 0), int(tag(page, "TotalMatches") or 0)
            for _, item in re.findall(r"<(item|container)\b(.*?)</\1>", tag(page, "Result"), re.S):
                number = re.search(r' id="(?:FV:2/|SQ:)(\d+)"', item)
                about = tag(item, "r:resMD")
                what = tag(about or item, "upnp:class")
                kind = next((k for k, sign in (("playlist", "playlistContainer"), ("album", "musicAlbum"), ("station", "audioBroadcast")) if sign in what), None)
                if number and kind and tag(item, "res"):
                    found.append(dict(id=("fv" if where == "FV:2" else "sq") + number[1], name=html.unescape(tag(item, "dc:title")), kind=kind,
                                      address=tag(item, "res"), about=about))
            if not got:
                break
            at += got
    letters = lambda name: "".join(c for c in unicodedata.normalize("NFKD", name).casefold() if c.isalnum() or c == " ").strip()
    return sorted(found, key=lambda p: (letters(p["name"]), p["id"]))


_playing = threading.Lock()


def speakers(layout):
    """{room: (its id, its address, the id of the one that leads its group)}, without the ones that only help another, such as a subwoofer."""
    out = {}
    for group in re.findall(r"<ZoneGroup .*?</ZoneGroup>", layout, re.S):
        lead = re.search(r'Coordinator="([^"]+)"', group)[1]
        for member in re.findall(r"<ZoneGroupMember [^>]*", group):
            a = dict(re.findall(r'(\w+)="([^"]*)"', member))
            ip = re.match(r"http://([\d.]+):", a.get("Location", ""))
            if ip and a.get("Invisible") != "1":
                out[html.unescape(a["ZoneName"])] = a["UUID"], ip[1], lead
    return out


def loud(ip, volume):
    for action, said in (("SetVolume", f"<DesiredVolume>{volume}</DesiredVolume>"), ("SetMute", "<DesiredMute>0</DesiredMute>")):
        ask(ip, "/MediaRenderer/RenderingControl/Control", "RenderingControl", action, f"<InstanceID>0</InstanceID><Channel>Master</Channel>{said}")


def gather(layout):
    """Put the rooms of SETUP in one group, with nobody else in it, each as loud as it says there. (the leader's room, its id, its address, all the rooms)

    One that doesn't answer is left out. The one that leads the most of them already goes on leading, so what's right is left alone."""
    all_ = speakers(layout)
    here = [r for r in SETUP if r in all_]
    if not here:
        raise OSError("no speaker to play it on")
    size = lambda r: sum(all_[q][2] == all_[r][0] for q in here)
    lead = max((r for r in here if all_[r][2] == all_[r][0]), key=size, default=None)
    alone = lambda ip: deck(ip, "BecomeCoordinatorOfStandaloneGroup", 10)
    if not lead:                                            # they're all in somebody else's group
        lead = here[0]
        alone(all_[lead][1])
    me, ip, _ = all_[lead]
    together = [lead]
    for room, (who, at, leader) in all_.items():
        if room == lead:
            continue
        try:
            if room not in here:
                if leader == me:
                    alone(at)
                continue
            if leader != me:
                if leader == who and any(q[2] == who and q[0] != who for q in all_.values()):
                    alone(at)                               # or it would take its group along
                deck(at, "SetAVTransportURI", 10, CurrentURI=f"x-rincon:{me}", CurrentURIMetaData="")
            together.append(room)
        except (OSError, ValueError) as e:
            print(f"sonos: the group is without {room},", net.clean(e), flush=True)
    for room in together:
        try:
            loud(all_[room][1], SETUP[room])
        except (OSError, ValueError) as e:
            print(f"sonos: can't set how loud {room} is,", net.clean(e), flush=True)
    return lead, me, ip, sorted(together, key=ROOMS.index)


def going(ip):
    return tag(deck(ip, "GetTransportInfo"), "CurrentTransportState")


def begun(ip, tries=16):
    """Wait for the music. It takes a moment to begin."""
    for _ in range(tries):
        if going(ip) == "PLAYING":
            return True
        time.sleep(.5)
    return False


def play(which):
    """Put something from the shelf on, in the rooms of SETUP together. dict(room, rooms, name), or KeyError if it's not there.

    Like Replace Queue in the Sonos app. The new songs go in first and the old ones out last, so if it fails, nothing's lost."""
    with _playing:
        ip = os.environ.get("SONOS_IP") or find()
        it = next((p for p in shelf(ip) if p["id"] == which), None)
        if not it:
            raise KeyError(which)
        room, me, ip, together = gather(rooms(ip))
        if it["kind"] == "station":
            deck(ip, "SetAVTransportURI", 10, CurrentURI=it["address"], CurrentURIMetaData=it["about"])
            deck(ip, "Play", 10, Speed=1)
        else:
            first = int(tag(deck(ip, "AddURIToQueue", 20, EnqueuedURI=it["address"], EnqueuedURIMetaData=it["about"],
                                 DesiredFirstTrackNumberEnqueued=0, EnqueueAsNext=0), "FirstTrackNumberEnqueued"))
            deck(ip, "SetAVTransportURI", 10, CurrentURI=f"x-rincon-queue:{me}#0", CurrentURIMetaData="")
            deck(ip, "Seek", 10, Unit="TRACK_NR", Target=first)
            deck(ip, "Play", 10, Speed=1)
            if first > 1:
                try:
                    deck(ip, "RemoveTrackRangeFromQueue", 10, UpdateID=0, StartingIndex=1, NumberOfTracks=first - 1)
                except (OSError, ValueError) as e:          # it's playing, which is what matters
                    print("sonos: the old songs are still in the queue,", net.clean(e), flush=True)
        begun(ip)
        return dict(room=room, rooms=together, name=it["name"])


def _places():
    """{address of the speaker that leads a group: (one of its ROOMS, what it's doing)}"""
    out = {}
    for room, ip in leaders(rooms(os.environ.get("SONOS_IP") or find())):
        if ip not in out:
            out[ip] = room, going(ip)
    if not out:
        raise OSError("no speaker answers")
    return out


def _main(places):
    """The one that's playing, or else was, or else the first."""
    return next((ip for state in (ON, ("PAUSED_PLAYBACK",)) for ip, (_, now) in places.items() if now in state), next(iter(places)))


def toggle():
    """Pause the music in ROOMS, or let it go on from where it was. dict(playing, room). The groups and how loud they are stay as they are."""
    with _playing:
        places = _places()
        on = [ip for ip, (_, now) in places.items() if now in ON]
        for ip in on:
            try:
                deck(ip, "Pause", 10)
            except net.Refused:                             # some radio can only stop
                deck(ip, "Stop", 10)
        if on:
            return dict(playing=False, room=places[on[0]][0])
        ip = _main(places)
        deck(ip, "Play", 10, Speed=1)
        return dict(playing=begun(ip), room=places[ip][0])


def skip(songs):
    """That many songs on, or back if it's negative. dict(room). Back from the first one is its beginning."""
    with _playing:
        places = _places()
        ip = _main(places)
        which = lambda: [tag(position, t) for position in [deck(ip, "GetPositionInfo")] for t in ("Track", "TrackURI")]
        before, moved = which(), 0
        for _ in range(abs(songs)):
            try:
                deck(ip, "Next" if songs > 0 else "Previous", 10)
                moved += 1
            except net.Refused:
                if songs < 0:
                    deck(ip, "Seek", 10, Unit="REL_TIME", Target="0:00:00")
                elif not moved:                             # the last one, or the radio
                    raise
                break
        for _ in range(8):                                  # until it knows what's on now
            if not moved or which() != before:
                break
            time.sleep(.3)
        return dict(room=places[ip][0])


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
    every, keep, gap = 3600, 7 * 86400, 30

    def fetch(self, store, when=None):
        return dict(playlists=[{k: p[k] for k in ("id", "name", "kind")} for p in shelf(os.environ.get("SONOS_IP") or find())])

    def empty(self, data):
        return not data["playlists"]


FEEDS = [Sonos(), Playlists()]
