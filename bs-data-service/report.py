"""Tells us when something's broken, and when it works again, on an ntfy.sh topic of its own. Not every hiccup: websites are down for a minute all day long.

What counts: a feed that has nothing left to show, or that's failed for hours; an app on the display that crashed; the display not answering; and this service having stopped
without being asked to. Each is told once, and not again for a day, and whatever comes up within ten minutes is one message.

Anyone who knows the topic can read it, so nothing private goes in. It comes from $NTFY_LOG, in settings.env. Without one, none of this happens."""
import datetime as dt
import json
import os
import re
import threading
import time

import net
from places import ZONE

NTFY = "https://ntfy.sh/"                                   # with the topic in the message, and not in the address
LOOK, GAP = 60, 600                                         # seconds between looks, and between messages, at least
EMPTY, LONG = 3600, 6 * 3600                                # how long a feed fails before we say so: with nothing left to show, and with its last answer still good
AWAY = 600                                                  # how long the display doesn't answer. An update takes less than a minute
DAY = 86400                                                 # the same thing isn't told twice in one, and an app that hasn't crashed for that long is forgotten
MOST, LINES = 50, 8                                         # apps in trouble that we keep track of, and lines in one message
APP = re.compile(r"[a-z0-9_]{1,40}")


def topic():
    t = os.environ.get("NTFY_LOG", "")
    return t if re.fullmatch(r"[A-Za-z0-9_-]+", t) else None


def clock(t):
    return f"{dt.datetime.fromtimestamp(t, ZONE):%a %-I:%M %p}"


def lasted(s):
    """Seconds, as somebody would say it."""
    n, unit = next((round(s / size), unit) for size, unit in ((DAY, "day"), (3600, "hour"), (60, "minute"), (0.001, "")) if s >= size * .95 or not unit)
    return f"{n} {unit}{'s' * (n != 1)}" if unit else "less than a minute"


class Reporter:
    def __init__(self, runner, display=""):
        self.runner, self.display = runner, display.rstrip("/")
        self.lock = threading.Lock()
        kept = runner.store.cache("report") or {}
        self.open = kept.get("open", {})                    # what's wrong: {key: dict(name, title, words, since, seen, said)}
        self.news = kept.get("news", {})                    # what only happened, or is over, and hasn't been told yet: {key: [title, words]}
        self.told = kept.get("told", {})                    # {key: when we last told it}
        self.tried = kept.get("tried", 0)                   # when we last sent something, or meant to
        self.away = None                                    # since when the display hasn't answered
        self.thread = None
        if not kept:
            self.news["hello"] = ["The log starts here", "Anything that breaks on the Macintosh will be in here, once, and again when it works."]
        elif kept.get("alive"):                             # nobody stopped it, and yet it stopped
            self._news("stopped", "The data service stopped by itself", f"It was last alive {clock(kept['alive'])}, and it's back now. A power cut, or it ran out of memory.")
        self.alive = time.time()

    # -- what's wrong ----------------------------------------------------------

    def _news(self, key, title, words):
        if time.time() - self.told.get(key, 0) >= DAY:
            self.news[key] = [title, words]

    def _wrong(self, key, name, what, words, since):
        was = self.open.get(key) or dict(since=since, said=False)
        self.open[key] = dict(was, name=name, title=f"{name}: {what}", words=words, seen=time.time())

    def _well(self, key):
        """It works again. That's only news to somebody who heard that it didn't."""
        was = self.open.pop(key, None)
        if was and was["said"]:
            self.news[key] = [f"{was['name']}: working again", f"After {lasted(time.time() - was['since'])}."]

    def crashed(self, app, name, where, words):
        """An app on the display did. where: the line that it happened in, so that another one's another trouble."""
        if not APP.fullmatch(app):
            raise ValueError("that's not an app")
        name, where, words = (net.clean(w)[:most] for w, most in ((name or app, 40), (where, 60), (words, 200)))
        with self.lock:
            key = f"app {app} {where}"
            if key in self.open or sum(k.startswith("app ") for k in self.open) < MOST:
                self._wrong(key, name, "crashed", f"{words} ({where})" if where else words, time.time())

    def works(self, app):
        with self.lock:
            for key in [k for k in self.open if k.startswith(f"app {app} ")]:
                self._well(key)

    def _feeds(self, now):
        for name, job in self.runner.jobs.items():
            key, last, since = f"feed {name}", job.last, job.since
            if job.feed.off():
                self.open.pop(key, None)
            elif not since:
                if key in self.open and last and last["fetched"] > self.open[key]["since"]:                    # after a restart we don't know until it has looked
                    self._well(key)
            else:
                gone = not last or now > last["expires"]
                if now - since > (EMPTY if gone else LONG):
                    self._wrong(key, job.feed.title, f"nothing since {clock(last['fetched'] if last else since)}",
                                f"{job.feed.source}. {job.error}. " + ("There's nothing to show until it's back." if gone else f"What we have is good until {clock(last['expires'])}."), since)
        for key in [k for k in self.open if k.startswith("feed ") and k[5:] not in self.runner.jobs]:
            del self.open[key]

    def _ask_display(self, now):
        """Is the show still going?"""
        try:
            net.get(self.display + "/healthz", 5, home=True)
            self.away = None
        except (OSError, ValueError) as e:
            self.away = self.away or now
            return net.clean(e)

    # -- telling ---------------------------------------------------------------

    def look(self):
        """See how everything is, and send a message if there's something to say."""
        now = time.time()
        wrong = self._ask_display(now) if self.display else None
        with self.lock:
            self._feeds(now)
            if self.display and not self.away:
                self._well("display")
            elif self.away and now - self.away > AWAY:
                self._wrong("display", "The display service", "not answering", f"Not since {clock(self.away)}. {wrong}.", self.away)
            for key in [k for k, o in self.open.items() if k.startswith("app ") and now - o["seen"] > DAY]:
                del self.open[key]
            self.told = {k: t for k, t in self.told.items() if now - t < DAY}
            self.alive = now
            bad = {k: [o["title"], o["words"]] for k, o in self.open.items() if not o["said"] and k not in self.told}
            news = dict(self.news)
            say = bool(bad or news) and topic() and now - self.tried >= GAP
            if say:
                self.tried = now
            self.save()
        if not say:
            return
        some = [*bad.values(), *news.values()]
        try:
            self.send(some, bool(bad) or "stopped" in news)
        except (OSError, ValueError) as e:                  # it's all still there for the next one
            print("report: can't send,", net.clean(e), flush=True)
            return
        with self.lock:
            for key in bad:
                self.told[key] = now
                if key in self.open:
                    self.open[key]["said"] = True
                else:                                       # it was over just as we told it
                    self.news.setdefault(key, [f"{bad[key][0].split(':')[0]}: working again", "It didn't take long."])
            for key, was in news.items():
                if key == "stopped":
                    self.told[key] = now
                if self.news.get(key) == was:
                    del self.news[key]
            self.save()

    @staticmethod
    def send(some, bad):
        title, words = some[0] if len(some) == 1 else (f"{len(some)} things on the Macintosh", "\n".join(f"\u2022 {t}. {w}" for t, w in some[:LINES]) + (f"\nAnd {len(some) - LINES} more." if len(some) > LINES else ""))
        net.get(NTFY, 15, headers={"Content-Type": "application/json"}, body=json.dumps(dict(topic=topic(), title=title, message=words, priority=3 if bad else 2)).encode())

    def save(self):
        self.runner.store.cache("report", dict(open=self.open, news=self.news, told=self.told, tried=self.tried, alive=self.alive))

    # -- by itself -------------------------------------------------------------

    def _run(self):
        while not self.runner.stopping.wait(LOOK):
            try:
                self.look()
            except Exception as e:                          # a full disk, for one. It's not worth stopping for
                print(f"report: {type(e).__name__}: {net.clean(e)}", flush=True)

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True, name="report")
        self.thread.start()

    def stop(self):
        """We were asked to stop, so there's nothing strange about it."""
        with self.lock:
            self.alive = None
            self.save()
