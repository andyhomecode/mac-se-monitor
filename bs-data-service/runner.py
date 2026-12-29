"""Keeps every feed fresh, each in a thread of its own, so one slow website can't hold up the rest."""
import hashlib
import inspect
import threading
import time
import traceback

import net

FORMAT = 1                                                  # only goes up if something old changes meaning, never for additions
BEAT = 30                                                   # seconds between status files when nothing's happening
REST = 10                                                   # seconds between looks back, for a feed that asks a website
STUCK = 900                                                 # seconds overdue before we call a thread stuck


def code(feed):
    """A fingerprint of the file a feed is written in, so we can tell when an old answer came from an older version."""
    with open(inspect.getfile(type(feed)), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


class Busy(Exception):
    """It's looking back already, or only just did."""


class Job:
    """One feed, and how it's doing."""

    def __init__(self, feed, last):
        self.feed, self.last = feed, last                   # last: the envelope of its latest good answer
        self.tried = self.took = self.error = self.error_time = None
        self.failures, self.busy = 0, False
        self.since = None                                   # when it began to fail, if it does
        self.code = code(feed)
        same = last and last.get("code") == self.code       # so a restart doesn't ask everyone again, but an update does
        self.due = feed.next(last["fetched"]) if same else 0
        self.back = threading.Lock()                        # for looking back, so that never holds up what's new
        self.replayed, self.replayed_at = None, 0
        self.lock, self.kick, self.thread = threading.Lock(), threading.Event(), None

    def again(self):
        """Seconds to wait after a failure: a minute, then twice that, and so on, up to half an hour."""
        most = min(max(self.feed.every, 300), 1800)
        return min(60 * 2 ** (min(self.failures, 10) - 1), most)

    def state(self, now):
        if self.feed.off():
            return "off"
        if self.failures:
            return "failing"
        if not self.last:
            return "waiting"
        return "ok" if now < self.last["expires"] else "stale"


class Runner:
    def __init__(self, feeds, store):
        self.store, self.started, self.stopping = store, time.time(), threading.Event()
        self.jobs = {name: Job(f, self._saved(name)) for name, f in feeds.items()}
        self.writing = threading.Lock()
        self.report = None                                  # who tells us about trouble (report.py), if anyone does

    def _saved(self, name):
        last = self.store.read(f"feeds/{name}.json")
        return last if last and last.get("format") == FORMAT and {"fetched", "expires", "data"} <= last.keys() else None

    def envelope(self, feed, data, now):
        data = dict(data)
        return dict(format=FORMAT, feed=feed.name, title=feed.title, source=feed.source, fetched=int(now),
                    as_of=int(data.pop("as_of", now)), expires=int(feed.expires(now)), empty=feed.empty(data), code=self.jobs[feed.name].code, data=data)

    def run(self, name):
        """Look once, now. True if it worked."""
        job = self.jobs[name]
        feed = job.feed
        with job.lock:
            if feed.off():
                job.due = time.time() + 3600
                return False
            job.busy, job.tried, start = True, time.time(), time.monotonic()
            try:
                answer = self.envelope(feed, feed.fetch(self.store), job.tried)
                self.store.write(f"feeds/{name}.json", answer)
                if job.failures:
                    print(f"{name}: working again", flush=True)
                job.last, job.failures, job.error, job.since = answer, 0, None, None
                job.due = feed.next(job.tried)
                self.store.tidy(name, answer)
            except Exception as e:                          # whatever it is, the other feeds carry on
                job.failures += 1
                job.since = job.since or job.tried
                job.error, job.error_time = net.clean(f"{type(e).__name__}: {e}"), time.time()
                wait = max(job.again(), getattr(e, "wait", 0))
                job.due = time.time() + wait
                print(f"{name}: {job.error}. Trying again in {wait} s", flush=True)
                if not isinstance(e, (OSError, ValueError)):                    # more likely our bug than their outage
                    print("\n".join(net.clean(line) for line in traceback.format_exc().splitlines()), flush=True)
            finally:
                job.busy, job.took = False, time.monotonic() - start
        self.save_status()
        return not job.failures

    def _loop(self, job):
        while not self.stopping.is_set():
            wait = job.due - time.time()
            if wait > 0:
                job.kick.wait(min(wait, BEAT))              # in short steps, in case the computer slept
                job.kick.clear()
                continue
            self.run(job.feed.name)

    def start(self):
        for job in self.jobs.values():
            job.thread = threading.Thread(target=self._loop, args=(job,), name=job.feed.name, daemon=True)
            job.thread.start()
        while not self.stopping.wait(BEAT):
            self.save_status()

    def stop(self, *_):
        self.stopping.set()
        for job in self.jobs.values():
            job.kick.set()

    def refresh(self, name):
        """Someone wants this one right now. Does it, unless it was only just done, or it's failing."""
        job = self.jobs[name]
        since = time.time() - (job.tried or (job.last or {}).get("fetched", 0))
        if not job.failures and since >= job.feed.gap:
            self.run(name)

    def replay(self, name, when):
        """An envelope for another time. Only the last one is remembered, and only its pictures are kept. Busy if it's too soon for another."""
        job, when = self.jobs[name], int(when)
        if not job.back.acquire(blocking=False):
            raise Busy
        try:
            old = job.replayed
            if old and old["when"] == when and self.store.has_all(old):
                return old
            if time.time() - job.replayed_at < min(job.feed.gap, REST):
                raise Busy
            job.replayed_at = time.time()
            new = dict(self.envelope(job.feed, job.feed.fetch(self.store, when), time.time()), when=when)
            if old:
                self.store.forget(old, new, job.last)
            job.replayed, job.replayed_at = new, time.time()
            return new
        finally:
            job.back.release()

    # -- how it's going -------------------------------------------------------

    def status(self):
        now, feeds = time.time(), {}
        whole = lambda t: None if t is None else int(t)
        for name, job in self.jobs.items():
            last, f = job.last or {}, job.feed
            feeds[name] = dict(
                title=f.title, source=f.source, state=job.state(now), usable=bool(last) and now < last["expires"],
                empty=last.get("empty"), fetched=last.get("fetched"), as_of=last.get("as_of"), expires=last.get("expires"),
                every=f.every, busy=job.busy, tried=whole(job.tried), next=None if f.off() else whole(job.due),
                took_ms=None if job.took is None else round(job.took * 1000), failures=job.failures,
                error=f.off() or job.error, error_time=whole(job.error_time), path=f"feeds/{name}.json")
        return dict(format=FORMAT, now=int(now), started=int(self.started),
                    ok=all(f["state"] in ("ok", "off") for f in feeds.values()), feeds=feeds)

    def save_status(self):
        try:
            with self.writing:
                self.store.write("status.json", self.status())
        except OSError as e:                                # a full disk, say. Don't take the threads down with it
            print("status:", e, flush=True)

    def healthy(self):
        """Is the service itself all right? A website being down doesn't count."""
        now = time.time()
        return all(j.thread and j.thread.is_alive() and (j.feed.off() or j.due > now - STUCK) for j in self.jobs.values())
