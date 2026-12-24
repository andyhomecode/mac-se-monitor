"""The feeds: one file per source. A new file here, with FEEDS = [...] in it, is all a new source takes.

They hand over plain facts, with units in the names. How it looks or reads is up to each display."""
import importlib
import pkgutil


class Feed:
    name = ""                                               # also its file name and web address
    title, source = "", ""                                  # for people
    every = 300                                             # seconds between looks
    keep = 3600                                             # seconds until its answer is too old to show
    gap = 60                                                # least seconds between looks, even if a display asks
    replay = False                                          # can it look at another time than now?

    def fetch(self, store, when=None):
        """The facts, as a dict that can go into JSON. No good answer? Raise something, and the last one stays.

        when: a time to look back to, for feeds with replay. "as_of", if it's in there, is moved up to the envelope."""
        raise NotImplementedError

    def off(self):
        """Why this feed can't run at all, such as a missing key. Empty if it can."""
        return ""

    def empty(self, data):
        """True if it worked, but there's nothing to report: no plane, no message."""
        return False

    def next(self, fetched):
        """When to look again after a good answer."""
        return fetched + self.every

    def expires(self, fetched):
        return fetched + self.keep


def all_feeds():
    found = []
    for module in pkgutil.iter_modules(__path__):
        found += getattr(importlib.import_module(f"{__name__}.{module.name}"), "FEEDS", [])
    return {f.name: f for f in sorted(found, key=lambda f: f.name)}
