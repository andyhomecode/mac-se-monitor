"""The lights and shades at home. See house.py, which can also change them."""
import os

from feeds import Feed
from house import House


class Home(Feed):
    name, title, source = "home", "The house", "the bridges at home"
    every, keep, gap = 30, 300, 1
    house = None

    def at(self, store):
        self.house = self.house or House(store.folder)
        return self.house

    def off(self):
        return "" if os.environ.get("HUE_IP") or os.environ.get("LUTRON_IP") else "no HUE_IP or LUTRON_IP"

    def fetch(self, store, when=None):
        return self.at(store).look()

    def empty(self, data):
        return "ok" not in (data["lights"], data["shades"])


FEEDS = [Home()]
