"""The latest message sent to our ntfy.sh topic. The same topic as andysbullshitdisplay, so one message shows on both.

Anyone who knows the topic can post to it, so never print it, save it, or put it in this repo. It comes from
$NTFY_TOPIC, which belongs in settings.env."""
import json
import os
import re
import time

import net
from feeds import Feed

NTFY = "https://ntfy.sh/{}/json?poll=1&since=12h"
SHOW, URGENT_SHOW = 12 * 3600, 3600                         # seconds a message stays up
URGENT = 5                                                  # ntfy's top priority


def topic():
    t = os.environ.get("NTFY_TOPIC", "")
    return t if re.fullmatch(r"[A-Za-z0-9_-]+", t) and t != "your-topic-name" else None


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
        return dict(title=title, text=text, priority=e.get("priority", 3), sent=e["time"], until=e["time"] + show) if text else None
    urgent = next((e for e in newest if is_urgent(e)), None)
    latest = newest[0] if newest and newest[0]["event"] == "message" and not is_urgent(newest[0]) else None
    return dict(urgent=urgent and tidy(urgent, URGENT_SHOW), latest=latest and tidy(latest, SHOW))


class Message(Feed):
    name, title, source = "message", "Latest message", "ntfy.sh"
    every, keep, gap = 20, 12 * 3600, 5

    def off(self):
        return "" if topic() else "no NTFY_TOPIC in settings.env"

    def fetch(self, store, when=None):
        now, found = time.time(), pick(net.get(NTFY.format(topic()), 8).decode())
        return {k: m if m and m["until"] > now else None for k, m in found.items()}

    def empty(self, data):
        return not (data["urgent"] or data["latest"])


FEEDS = [Message()]
