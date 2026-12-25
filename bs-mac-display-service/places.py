"""Where home is, and directions and distances."""
import math

import feeds

_home = []


def home():
    """(lat, lon) of where we are, which the data service knows. Asked once. With nobody to ask, the made-up one, which is New York."""
    if not _home:
        found = feeds.maybe("here")
        if not found:
            return tuple(feeds.data("here", sample=True)[0]["data"][k] for k in ("lat", "lon"))
        _home.append((found["lat"], found["lon"]))
    return _home[0]


def compass(degrees):
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[round(degrees / 45) % 8]


def miles(a, b):
    """Between two (lat, lon)."""
    p, q = math.radians(a[0]), math.radians(b[0])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(min(math.sqrt(h), 1))
