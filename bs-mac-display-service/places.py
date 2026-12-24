"""Directions and distances, in words."""
import math

HOME = 40.7168, -73.9861


def compass(degrees):
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[round(degrees / 45) % 8]


def miles(a, b):
    """Between two (lat, lon)."""
    p, q = math.radians(a[0]), math.radians(b[0])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 3958.8 * math.asin(min(math.sqrt(h), 1))
