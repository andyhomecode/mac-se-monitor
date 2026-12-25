"""The real sky: where stars are, and drawing them in one bit.

Star positions are J2000 and ignore precession (under half a degree by now).
Planets: the approximate elements JPL publishes for 1800 to 2050 (ssd.jpl.nasa.gov/planets/approx_pos.html). The data service's zodiac
feed has the same ones, but the two services share no code. A test makes sure they agree."""
import math
import os
import numpy as np
from places import home
from screen import W, H, DATA

STARS = np.loadtxt(os.path.join(DATA, "stars.csv"), delimiter=",", skiprows=1)  # ra, dec, mag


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


def where_is(ra, dec, t, where=None):
    """(altitude, azimuth) in degrees, seen from home."""
    where = where or home()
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


# a, e, inclination, mean longitude, longitude of perihelion, of the node; then how much each changes in a century
ELEMENTS = {k: tuple(map(float, v.split())) for k, v in {
    "mercury": ".38709927 .20563593 7.00497902 252.25032350 77.45779628 48.33076593 .00000037 .00001906 -.00594749 149472.67411175 .16047689 -.12534081",
    "venus": ".72333566 .00677672 3.39467605 181.97909950 131.60246718 76.67984255 .00000390 -.00004107 -.00078890 58517.81538729 .00268329 -.27769418",
    "earth": "1.00000261 .01671123 -.00001531 100.46457166 102.93768193 0 .00000562 -.00004392 -.01294668 35999.37244981 .32327364 0",
    "mars": "1.52371034 .09339410 1.84969142 -4.55343205 -23.94362959 49.55953891 .00001847 .00007882 -.00813131 19140.30268499 .44441088 -.29257343",
    "jupiter": "5.20288700 .04838624 1.30439695 34.39644051 14.72847983 100.47390909 -.00011607 -.00013253 -.00183714 3034.74612775 .21252668 .20469106",
    "saturn": "9.53667594 .05386179 2.48599187 49.95424423 92.59887831 113.66242448 -.00125060 -.00050991 .00193609 1222.49362201 -.41897216 -.28867794",
    "uranus": "19.18916464 .04725744 .77263783 313.23810451 170.95427630 74.01692503 -.00196176 -.00004397 -.00242939 428.48202785 .40805281 .04240589",
    "neptune": "30.06992276 .00859048 1.77004347 -55.12002969 44.96476227 131.78422574 .00026291 .00005105 .00035372 218.45945325 -.32241464 -.00508664",
    "pluto": "39.48211675 .24882730 17.14001206 238.92903833 224.06891629 110.30393684 -.00031596 .00005170 .00004818 145.20780515 -.04062942 -.01183482",
}.items()}


def around_the_sun(name, T):
    """(x, y, z) in sun to Earth distances, T centuries (see above) after 2000. x and y are on the plane of the Earth's orbit."""
    v = ELEMENTS[name]
    a, e, i, L, peri, node = (p + q * T for p, q in zip(v[:6], v[6:]))
    M, w = math.radians((L - peri + 180) % 360 - 180), math.radians(peri - node)
    i, node, E = math.radians(i), math.radians(node), M
    for _ in range(12):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    x, y = a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E)
    cw, sw, cn, sn, ci, si = math.cos(w), math.sin(w), math.cos(node), math.sin(node), math.cos(i), math.sin(i)
    return ((cw * cn - sw * sn * ci) * x + (-sw * cn - cw * sn * ci) * y, (cw * sn + sw * cn * ci) * x + (-sw * sn + cw * cn * ci) * y, sw * si * x + cw * si * y)


def planets(t):
    """{name: (ra, dec) in degrees}, seen from the Earth, with the sun too."""
    T, e = centuries(t), math.radians(23.439)
    ex, ey, ez = around_the_sun("earth", T)
    out = {}
    for name in ("sun", *ELEMENTS):
        if name != "earth":
            x, y, z = around_the_sun(name, T) if name != "sun" else (0, 0, 0)
            x, y, z = x - ex, y - ey, z - ez
            y, z = y * math.cos(e) - z * math.sin(e), y * math.sin(e) + z * math.cos(e)
            out[name] = math.degrees(math.atan2(y, x)) % 360, math.degrees(math.atan2(z, math.hypot(x, y)))
    return out


def looking(ra, dec, t, toward, up, cx, cy, px_per_deg):
    """Where stars are on a picture of the sky from New York, looking toward an azimuth and that many degrees up, in the middle
    at cx, cy. (x, y, is it above the horizon and in front of us?)"""
    alt, az = where_is(np.asarray(ra, float), np.asarray(dec, float), t)
    a, z, u = np.radians(alt), np.radians(az - toward), math.radians(up)
    ahead, right, high = np.cos(a) * np.cos(z), np.cos(a) * np.sin(z), np.sin(a)
    c, high = ahead * math.cos(u) + high * math.sin(u), high * math.cos(u) - ahead * math.sin(u)
    k = 2 / (1 + np.maximum(c, -.5)) * np.degrees(1) * px_per_deg       # stereographic
    return cx + k * right, cy - k * high, (alt > 0) & (c > .1)
