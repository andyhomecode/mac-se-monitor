"""The Sonos: who's in which group, what there is to play, and telling it to. feeds/sonos.py says what's playing.

Set SONOS_IP to the address of any speaker; the search for one can't get out of a Docker network. SONOS_ROOMS says which rooms count, and
how loud each is when a playlist goes on in all of them together. Only the speaker that leads a group knows what's playing, so this asks who leads each room."""
import html
import os
import re
import socket
import threading
import time
import unicodedata

import net

ON = "PLAYING", "TRANSITIONING"                            # what a speaker says when there's music, or is about to be
SEARCH = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\n"
          "ST: urn:schemas-upnp-org:device:ZonePlayer:1\r\n\r\n")


def setup():
    """{room: how loud}, from SONOS_ROOMS, such as "Living Room=17, Desk=8". The first one is asked first."""
    return {room.strip(): min(int(loud), 100) for room, loud in re.findall(r"([^,=]+)=\s*(\d+)", os.environ.get("SONOS_ROOMS", ""))}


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
    return net.get(f"http://{ip}:1400{path}", timeout, home=True, body=body.encode(),
                   headers={"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": f'"{urn}#{action}"'}).decode()


def leaders(layout):
    """[(room, address of the speaker that leads its group)]"""
    out, ours = [], list(setup())
    for group in re.findall(r"<ZoneGroup .*?</ZoneGroup>", layout, re.S):
        lead = re.search(r'Coordinator="([^"]+)"', group)[1]
        ips = dict(re.findall(r'UUID="([^"]+)" Location="http://([\d.]+):', group))
        out += [(room, ips[lead]) for room in ours if f'ZoneName="{room}"' in group and lead in ips]
    return sorted(out, key=lambda r: ours.index(r[0]))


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
    """Put the rooms of SONOS_ROOMS in one group, with nobody else in it, each as loud as it says there. (the leader's room, its id, its address, all the rooms)

    One that doesn't answer is left out. The one that leads the most of them already goes on leading, so what's right is left alone."""
    all_, wanted = speakers(layout), setup()
    here = [r for r in wanted if r in all_]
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
            loud(all_[room][1], wanted[room])
        except (OSError, ValueError) as e:
            print(f"sonos: can't set how loud {room} is,", net.clean(e), flush=True)
    return lead, me, ip, sorted(together, key=list(wanted).index)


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
    """Put something from the shelf on, in the rooms of SONOS_ROOMS together. dict(room, rooms, name), or KeyError if it's not there.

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


def _places(layout=None):
    """{address of the speaker that leads a group: (one of our rooms, what it's doing)}"""
    out = {}
    for room, ip in leaders(layout or rooms(os.environ.get("SONOS_IP") or find())):
        if ip not in out:
            out[ip] = room, going(ip)
    if not out:
        raise OSError("no speaker answers")
    return out


def _main(places):
    """The one that's playing, or else was, or else the first."""
    return next((ip for state in (ON, ("PAUSED_PLAYBACK",)) for ip, (_, now) in places.items() if now in state), next(iter(places)))


def toggle():
    """Pause the music in our rooms, or let it go on from where it was. dict(playing, room). The groups and how loud they are stay as they are."""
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


_turning = threading.Lock()
LOUDEST = 60                                                # as far as the knob goes, for the loudest room. A phone can go further


def volume(steps):
    """That much louder, or softer if it's negative, in the rooms that play together. dict(volume, usual: what SONOS_ROOMS says, rooms={room: how loud}).

    The room that's the loudest in SONOS_ROOMS is the one that's counted. The others always follow from it, in the proportion they have there, so rounding never adds up."""
    with _turning:
        layout = rooms(os.environ.get("SONOS_IP") or find())
        all_, wanted = speakers(layout), setup()
        main = _main(_places(layout))
        lead = next(who for who, ip, _ in all_.values() if ip == main)
        here = [room for room in wanted if room in all_ and all_[room][2] == lead]
        first = max(here, key=wanted.get)
        control = lambda room, action, said="": ask(all_[room][1], "/MediaRenderer/RenderingControl/Control", "RenderingControl", action, f"<InstanceID>0</InstanceID><Channel>Master</Channel>{said}")
        was = int(tag(control(first, "GetVolume"), "CurrentVolume"))
        now = min(max(was + steps, 0), max(LOUDEST, was))
        out = {}
        for room in here:
            out[room] = round(now * wanted[room] / (wanted[first] or 1)) if room != first else now
            if now and wanted[room]:
                out[room] = min(max(out[room], 1), 100)     # none of them drops out before the rest
            try:
                control(room, "SetVolume", f"<DesiredVolume>{out[room]}</DesiredVolume>")
                if steps > 0:
                    control(room, "SetMute", "<DesiredMute>0</DesiredMute>")
            except (OSError, ValueError) as e:
                if room == first:
                    raise
                print(f"sonos: can't set {room},", net.clean(e), flush=True)
        return dict(volume=now, usual=wanted[first], rooms=out)
