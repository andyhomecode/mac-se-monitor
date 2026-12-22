"""The real sky: where stars are, and drawing them in one bit.

Star positions are J2000 and ignore precession (under half a degree by now)."""
import os
import numpy as np
from screen import W, H, DATA

STARS = np.loadtxt(os.path.join(DATA, "stars.csv"), delimiter=",", skiprows=1)  # ra, dec, mag
NYC = (40.7168, -73.9861)


def centuries(t):
    return (t.timestamp() / 86400 + 2440587.5 - 2451545.0) / 36525


def draw(f, x, y, mag):
    """Brighter stars get bigger sparkles."""
    for x, y, m in zip(np.rint(x).astype(int), np.rint(y).astype(int), mag):
        if not (3 <= x < W - 3 and 3 <= y < H - 3):
            continue
        f[y, x] = True
        if m < 3:
            f[y, x - 1:x + 2] = f[y - 1:y + 2, x] = True
        if m < 1.6:
            f[y, x - 2:x + 3] = f[y - 2:y + 3, x] = True
        if m < 0.6:
            f[y, x - 3:x + 4] = f[y - 3:y + 4, x] = True
            f[y - 1:y + 2, x - 1:x + 2] = True


def moon_place(t):
    """Moon's (ra, dec) in degrees, good to about 0.3 (Astronomical Almanac, low precision)."""
    T, s = centuries(t), lambda a: np.sin(np.radians(a))
    lon = (218.32 + 481267.881 * T + 6.29 * s(135.0 + 477198.87 * T) - 1.27 * s(259.3 - 413335.36 * T)
           + 0.66 * s(235.7 + 890534.22 * T) + 0.21 * s(269.9 + 954397.74 * T)
           - 0.19 * s(357.5 + 35999.05 * T) - 0.11 * s(186.5 + 966404.03 * T))
    lat = (5.13 * s(93.3 + 483202.02 * T) + 0.28 * s(228.2 + 960400.89 * T)
           - 0.28 * s(318.3 + 6003.15 * T) - 0.17 * s(217.6 - 407332.21 * T))
    l, b, e = np.radians((lon, lat, 23.439))
    ra = np.arctan2(np.sin(l) * np.cos(e) - np.tan(b) * np.sin(e), np.cos(l))
    dec = np.arcsin(np.sin(b) * np.cos(e) + np.cos(b) * np.sin(e) * np.sin(l))
    return np.degrees(ra) % 360, np.degrees(dec)


def around(ra0, dec0, cx, cy, px_per_deg, faintest):
    """Stars round a point, north up and east left, as (x, y, mag)."""
    ra, dec, mag = STARS[STARS[:, 2] <= faintest].T
    a, d, d0 = np.radians(ra - ra0), np.radians(dec), np.radians(dec0)
    c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a)
    k = 2 / (1 + np.maximum(c, -.5)) * np.degrees(1) * px_per_deg       # stereographic
    x = cx - k * np.cos(d) * np.sin(a)
    y = cy - k * (np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a))
    near = c > 0
    return x[near], y[near], mag[near]


def where_is(ra, dec, t, where=NYC):
    """(altitude, azimuth) in degrees, seen from New York."""
    sidereal = 280.46062 + 360.98564737 * (t.timestamp() / 86400 + 2440587.5 - 2451545.0) + where[1]
    h, d, lat = np.radians(sidereal - ra), np.radians(dec), np.radians(where[0])
    alt = np.arcsin(np.sin(lat) * np.sin(d) + np.cos(lat) * np.cos(d) * np.cos(h))
    az = np.arctan2(-np.cos(d) * np.sin(h), np.sin(d) * np.cos(lat) - np.cos(d) * np.cos(h) * np.sin(lat))
    return np.degrees(alt), np.degrees(az) % 360


def looking_north(t, horizon, px_per_deg, faintest):
    """The view north from New York. The Big Dipper and Cassiopeia never set."""
    ra, dec, mag = STARS.T
    alt, az = where_is(ra, dec, t)
    a, z = np.radians(alt), np.radians(az)
    c = np.cos(a) * np.cos(z)
    k = 2 / (1 + np.maximum(c, -.5)) * np.degrees(1) * px_per_deg
    ok = (alt > 0) & (c > 0) & (mag <= faintest)
    return ((W / 2 + k * np.cos(a) * np.sin(z))[ok], (horizon - k * np.sin(a))[ok], mag[ok])
