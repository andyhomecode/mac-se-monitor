"""What's been sent to our ntfy.sh topic in the last day. The same topic as andysbullshitdisplay, so one message shows on both.

ntfy only remembers half of that, so we keep our own. A picture that came with one is opened here, made small and gray, and only that is
saved, until its message goes. What came from the internet is never written down. docs/noticeboard.md is about sending them.

Anyone who knows the topic can post to it, so never print it, save it, or put it in this repo. It comes from
$NTFY_TOPIC, which belongs in settings.env."""
import hashlib
import io
import json
import os
import re
import threading
import time

from PIL import Image, ImageOps, UnidentifiedImageError

import net
import pictures
from feeds import Feed

NTFY = "https://ntfy.sh/{}/json?poll=1&since=24h"
GONE = "https://ntfy.sh/{}/{}/delete"
SHOW, URGENT_SHOW = 12 * 3600, 3600                         # seconds a message stays up
URGENT = 5                                                  # ntfy's top priority
DAY, MOST = 24 * 3600, 40                                   # seconds a notice stays on the board, and how many there's room for
PICTURE, HEAVY, TRIES = (480, 320), 15 << 20, 3              # how large a picture is kept, how many bytes it may have come in, and how often we ask for one
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_mine = threading.Lock()                                    # our own notes change when we look, and when somebody throws one away


def topic():
    t = os.environ.get("NTFY_TOPIC", "")
    return t if re.fullmatch(r"[A-Za-z0-9_-]+", t) and t != "your-topic-name" else None


def link(e):
    """The web address that came with one, if it's one that we can show."""
    click = e.get("click") or ""
    return click if re.match(r"https?://", click, re.I) and len(click) <= 270 else None


def pick(reply):
    """dict(urgent, latest) from ntfy's reply: a line of JSON per event, oldest first. Either can be None.

    latest is the very last message, or None if that's been deleted or is an urgent one."""
    last = {}
    for e in (json.loads(line) for line in reply.splitlines() if line.strip()):
        if e.get("event") in ("message", "message_delete"):
            last[e.get("sequence_id") or e.get("id")] = e   # a deletion has its message's, and takes its place in line
    newest = list(last.values())[::-1]
    is_urgent = lambda e: e["event"] == "message" and e.get("priority", 3) >= URGENT

    def tidy(e, show):
        title, text = (" ".join((e.get(k) or "").split()) for k in ("title", "message"))
        return dict(title=title, text=text, priority=e.get("priority", 3), sent=e["time"], until=e["time"] + show, click=link(e)) if text else None
    urgent = next((e for e in newest if is_urgent(e)), None)
    latest = newest[0] if newest and newest[0]["event"] == "message" and not is_urgent(newest[0]) else None
    return dict(urgent=urgent and tidy(urgent, URGENT_SHOW), latest=latest and tidy(latest, SHOW))


def tags(some):
    """{"icon": "moof"} from ntfy's tags, for those with something to say to us."""
    found = {}
    for t in some or ():
        key, _, value = str(t).partition("=")
        if key.strip().lower() in ("icon", "font") and value.strip():
            found[key.strip().lower()] = value.strip()[:40]
    return found


def notice(e):
    """One of ntfy's messages, as it goes on the board, or None if there's nothing to it."""
    title, text = (" ".join((e.get(k) or "").split()) for k in ("title", "message"))
    file = e.get("attachment") or {}
    if file and text == f"You received a file: {file.get('name')}":           # ntfy's words, not anybody's
        text = ""
    name = str(e.get("sequence_id") or e.get("id"))
    if not (title or text or file) or not ID.fullmatch(name):
        return None
    said = tags(e.get("tags"))
    return dict(id=name, title=title, text=text, priority=e.get("priority", 3), sent=e["time"], until=e["time"] + DAY, icon=said.get("icon"), font=said.get("font"),
                click=link(e), picture=None, file=file.get("url"), size=file.get("size") or 0)


def board(reply, kept, gone, now):
    """[notice], the newest first: what ntfy says, and what it has forgotten since. Adds to gone, the ones that were thrown away."""
    found = {n["id"]: n for n in kept}
    for e in (json.loads(line) for line in reply.splitlines() if line.strip()):
        name = str(e.get("sequence_id") or e.get("id"))
        if e.get("event") == "message_delete":
            gone[name] = e["time"]
        elif e.get("event") == "message" and gone.get(name, 0) < e["time"]:
            n, was = notice(e), found.get(name)
            if n and was and was["file"] == n["file"]:      # we have its picture, or we know it hasn't got one
                n.update(picture=was["picture"], tries=was.get("tries", 0))
            found[name] = n
    left = [n for n in found.values() if n and n["until"] > now and gone.get(n["id"], 0) < n["sent"]]
    return sorted(left, key=lambda n: -n["sent"])[:MOST]


def small(body):
    """A picture as a small gray PNG: nothing's left of the file that came."""
    im = pictures.look(body)
    im.draft("L", PICTURE)
    im = ImageOps.exif_transpose(im).convert("RGBA")
    out = Image.new("RGBA", im.size, "white")
    out.alpha_composite(im)
    out = out.convert("L")
    out.thumbnail(PICTURE)
    keep = io.BytesIO()
    out.save(keep, "PNG")
    return keep.getvalue()


def hang(store, n):
    """Get a notice's picture, if it has one that we can show."""
    n["tries"] = n.get("tries", 0) + 1
    if n["size"] > HEAVY:
        n["tries"] = TRIES
        return
    try:
        body = small(net.get(n["file"], 15))
        n["picture"] = store.picture(f"pictures/message/{hashlib.sha256(body).hexdigest()[:20]}.png", body)
    except (ValueError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError) as e:     # it's gone, or it's not a picture
        n["tries"] = TRIES
        print("message: no picture,", net.clean(e), flush=True)
    except OSError as e:                                    # that may have been the network
        print("message: no picture yet,", net.clean(e), flush=True)


def hold(store, reply):
    """Put one on the board that ntfy has only just taken, from its answer."""
    with _mine:
        ours = store.cache("message") or {}
        gone = dict(ours.get("gone", {}))
        store.cache("message", dict(notices=board(reply, ours.get("notices", ()), gone, time.time()), gone=gone))


def throw_away(store, name):
    """Delete a message, from ntfy and from here."""
    if not topic() or not ID.fullmatch(name):
        raise KeyError(name)
    net.get(GONE.format(topic(), name), 8)
    with _mine:
        ours = store.cache("message") or {}
        left = [n for n in ours.get("notices", ()) if n["id"] != name]
        store.forget(ours.get("notices", ()), left)
        store.cache("message", dict(notices=left, gone=dict(ours.get("gone", {}), **{name: int(time.time())})))
    return dict(gone=name)


class Message(Feed):
    name, title, source = "message", "Messages", "ntfy.sh"
    every, keep, gap = 20, DAY, 5

    def off(self):
        return "" if topic() else "no NTFY_TOPIC in settings.env"

    def fetch(self, store, when=None):
        reply, now = net.get(NTFY.format(topic()), 8).decode(), time.time()
        found = {k: m if m and m["until"] > now else None for k, m in pick(reply).items()}
        with _mine:
            ours = store.cache("message") or {}
            gone = {name: t for name, t in ours.get("gone", {}).items() if now - t < 2 * DAY}
            notices = board(reply, ours.get("notices", ()), gone, now)
        for n in notices:
            if n["file"] and not (n["picture"] and store.has_picture(n["picture"])) and n.get("tries", 0) < TRIES:
                hang(store, n)
        with _mine:                                         # somebody may have thrown one away meanwhile
            gone = dict(gone, **(store.cache("message") or {}).get("gone", {}))
            notices = [n for n in notices if gone.get(n["id"], 0) < n["sent"]]
            store.cache("message", dict(notices=notices, gone=gone))
        store.forget(ours.get("notices", ()), notices)      # their pictures go with them
        return dict(found, notices=[{k: v for k, v in n.items() if k not in ("file", "size", "tries")} for n in notices])

    def empty(self, data):
        return not (data["urgent"] or data["latest"] or data["notices"])


FEEDS = [Message()]
