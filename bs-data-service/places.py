"""Where home is, and sums about places and times. Shared by the feeds."""
import datetime as dt
import math
from zoneinfo import ZoneInfo

HOME = 40.7168, -73.9861                                    # Lower East Side
ZONE = ZoneInfo("America/New_York")


def miles(a, b):
    """Statute miles between two (lat, lon)."""
    p, q = math.radians(a[0]), math.radians(b[0])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(min(math.sqrt(h), 1))


def bearing(a, b):
    """Degrees true, looking from a to b."""
    p, q, w = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1])
    return math.degrees(math.atan2(math.sin(w) * math.cos(q), math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(w))) % 360


def unix(words, zone=dt.timezone.utc):
    """An ISO time as Unix seconds. One that doesn't say its zone is in zone."""
    t = dt.datetime.fromisoformat(words)
    return round((t if t.tzinfo else t.replace(tzinfo=zone)).timestamp())


def today(t=None):
    """The date at home."""
    return dt.datetime.fromtimestamp(t, ZONE).date() if t else dt.datetime.now(ZONE).date()
