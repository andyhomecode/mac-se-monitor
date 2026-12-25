"""Where home is, for a display that draws the sky or says how far away something is."""
from feeds import Feed
from places import HOME


class Here(Feed):
    name, title, source = "here", "Where we are", "places.py"
    every, keep, gap = 86400, 365 * 86400, 0

    def fetch(self, store, when=None):
        return dict(lat=HOME[0], lon=HOME[1])


FEEDS = [Here()]
