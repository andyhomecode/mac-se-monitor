"""Clinton & Grand: who turns where they mustn't, from a neighbor's camera over the corner, and what it sees.

Traffi, by SKC Future Industries (https://traffi.skcfi.dev), says its figures may be used if it's credited, so say so wherever they're shown.
The counts are a feed. The video isn't: it's only fetched when a display asks for it, a few seconds at a time, so nobody's machine works for nothing."""
import collections
import datetime as dt
import io
import re
import threading
import time
import urllib.parse

from PIL import Image

import net
from feeds import Feed

SITE = "https://traffi.skcfi.dev"
COUNTS, LIST = SITE + "/stats/summary.json", SITE + "/hls/playlist.m3u8"
PIECE = re.compile(r"/hls/(\w{1,80})\.ts")
WIDE, TALL, FPS = 432, 240, 12                              # the camera's own size, and half its speed
LAST, KEPT = 8, 6                                           # pieces we tell of, and pieces we keep. One is about 3 seconds
FRESH = 1.5                                                 # seconds that the list is good for
HEAVY, LONG = 6 << 20, 40                                   # most bytes in a piece, and seconds


def unix(words):
    return int(dt.datetime.fromisoformat(words).timestamp())


def counts(d):
    """The site's summary, as we hand it out."""
    day, month = d["ranges"]["24h"], d["ranges"]["30d"]
    turned = {m["code"]: ("u" if m["from"] == m["to"] else "right" if m["from"] == "east" else "left") for m in d["movements"] if m["illegal"]}
    turns = collections.Counter(right=0, left=0, u=0)
    for code, n in month["movements"].items():
        if code in turned:
            turns[turned[code]] += int(n)
        elif code[0] == code[-1]:                           # a U-turn it hadn't listed
            turns["u"] += int(n)
    by = d["illegal_by_hour"]
    cells = [[int(n or 0) for n in row] for row in by["cells"]]
    if len(cells) != 7 or any(len(row) != 24 for row in cells):
        raise ValueError("a week isn't 7 days of 24 hours")
    return dict(as_of=unix(d["generated_at"]), vehicles=int(day["total"]), illegal=int(day["illegal"]),
                hours=[dict(time=unix(b["t"]), vehicles=int(b["total"] or 0), illegal=int(b["illegal"] or 0)) for b in day["buckets"]][-24:],
                month=dict(vehicles=int(month["total"]), illegal=int(month["illegal"]), turns=dict(turns)), week=cells, week_days=int(by["window_days"]))


class Corner(Feed):
    name, title, source = "corner", "Clinton & Grand", "Traffi by SKC Future Industries"
    every, keep = 300, 2 * 3600

    def fetch(self, store, when=None):
        return counts(net.get_json(COUNTS))


FEEDS = [Corner()]


# ---- the video ------------------------------------------------------------------

def pieces(playlist):
    """[(name, web address)], oldest first. Only the site's own."""
    out = []
    for line in playlist.splitlines():
        url = urllib.parse.urljoin(LIST, line.strip())
        m = line.strip() and not line.startswith("#") and url.startswith(SITE + "/") and PIECE.fullmatch(url[len(SITE):])
        if m:
            out.append((m[1], url))
    return out


def strip(body):
    """A piece of video as one tall JPEG: its pictures, one under the other."""
    import av                                               # it's large, and only needed for this
    out, due = [], 0
    with av.open(io.BytesIO(body), format="mpegts") as film:
        video = film.streams.video[0]
        how = video.codec_context
        if how.name != "h264" or not 0 < how.width * how.height <= 1920 * 1080:
            raise ValueError(f"not the kind of video we know: {how.name}, {how.width} x {how.height}")
        how.thread_count = 1
        start = None
        for f in film.decode(video):
            start = f.time if start is None else start
            t = f.time - start
            if t > LONG or len(out) >= LONG * FPS:
                break
            if t >= due - .005:
                out.append(f.to_image(width=WIDE, height=TALL))
                due += 1 / FPS
    if not out:
        raise ValueError("no pictures in it")
    im = Image.new("RGB", (WIDE, TALL * len(out)))
    for k, p in enumerate(out):
        im.paste(p, (0, k * TALL))
    to = io.BytesIO()
    im.save(to, "JPEG", quality=88, subsampling=0)          # the boxes round the cars are thin, and colored
    return to.getvalue()


class Camera:
    """The last little while of the video, for whoever's watching. Everyone shares it."""

    def __init__(self):
        self.lock, self.found, self.at, self.kept = threading.Lock(), {}, 0, collections.OrderedDict()

    def _look(self):
        if time.monotonic() - self.at > FRESH:
            self.found = dict(pieces(net.get(LIST, 10).decode("utf-8", "replace"))[-LAST:])
            self.at = time.monotonic()

    def live(self):
        with self.lock:
            self._look()
            return dict(pieces=list(self.found), fps=FPS, width=WIDE, height=TALL, source=Corner.source)

    def piece(self, name):
        """One as a JPEG, or None if there's no such piece (any more)."""
        with self.lock:                                     # one at a time, so two displays don't fetch the same one twice
            if name not in self.kept:
                if name not in self.found:
                    return None
                body = net.get(self.found[name], 10)
                if len(body) > HEAVY:
                    raise ValueError("a very heavy piece of video")
                try:
                    self.kept[name] = strip(body)
                except Exception as e:                      # the video library has 40 kinds of its own
                    raise ValueError(f"can't read it: {type(e).__name__}: {e}") from None
                while len(self.kept) > KEPT:
                    self.kept.popitem(last=False)
            return self.kept[name]


camera = Camera()
