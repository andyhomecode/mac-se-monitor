"""How many business jets, military planes and unlisted planes are in the air, worldwide, and whether that's more than usual.

It's after Kyle McDonald's Apocalypse Early Warning System, https://ews.kylemcdonald.net/: the people with jets may hear first.
The counts are our own, from adsb.fi's half-hourly files of everything in the air. One of those is 60 snapshots, 30 seconds apart.

- Now: once an hour, all of the newest file. It counts everyone seen in the half hour.
- History: only the first snapshot of a file, for each hour of the past 60 weeks, a few a minute until it's done. They're kept
  compressed, so the start is the only part that can be had alone. It has about 60% of the planes, and more when it's busy, so
  first snapshots are only compared with first snapshots, at the same hour of the week.

Nothing's kept but the counts."""
import datetime as dt
import gzip
import threading
import time
import xml.etree.ElementTree as ET
import zlib
from email.utils import parsedate_to_datetime

import numpy as np

import net
from feeds import Feed
from places import ZONE

FILES = "https://globe.adsb.fi/globe_history/"
AIRCRAFT = "https://raw.githubusercontent.com/wiedehopf/tar1090-db/csv/aircraft.csv.gz"
WARNINGS = "https://ews.kylemcdonald.net/rss.xml"
FEW = "command", "tankers", "watchers"                      # military, and so few that they're compared another way
KINDS = "business", "military", "unlisted", *FEW            # unlisted: the FAA's LADD list, whose owners asked not to be shown. They overlap
NAMES = dict(E6="E-6B", B742="E-4B", K35R="KC-135", K35E="KC-135", B762="KC-46", DC10="KC-10", A332="MRTT", R135="RC-135", W135="WC-135", C135="OC-135",
             Q4="RQ-4", U2="U-2", E3TF="E-3", E3CF="E-3", E737="E-7", E767="E-767", P8="P-8")
COMMAND, TANKERS = ("E6", "B742"), ("K35R", "K35E", "B762", "DC10", "A332")            # the planes a war would be run from, and the ones that go along to refuel
JETS = set("""ASTR BE40 C25A C25B C25C C25M C500 C501 C510 C525 C526 C550 C551 C55B C560 C56X C650 C680 C68A C700 C750 CL30 CL35 CL60 E35L
    E50P E545 E550 E55P EA50 F2TH F900 FA10 FA20 FA50 FA6X FA7X FA8X G150 G280 GA4C GA5C GA6C GA7C GA8C GALX GL5T GL6T GL7T GL8T GLEX GLF2 GLF3
    GLF4 GLF5 GLF6 H25A H25B H25C HA4T HDJT LJ23 LJ24 LJ25 LJ31 LJ35 LJ40 LJ45 LJ55 LJ60 LJ70 LJ75 PC24 PRM1 SBR1 SJ30 WW24""".split())
RECORD = np.dtype([("id", "<u4"), ("lat", "<i4"), ("lon", "<i4"), ("alt", "<i2"), ("speed", "<i2")])
SNAPSHOTS, GROUND = 60, -123                                # in a file, and the altitude that means it's not flying
START = 300_000                                             # bytes, enough for the first snapshot when it's busiest
WEEKS = 60                                                  # of history: a year, and enough before it to say what was usual then
READY, WORK, PAUSE = 37 * 60, 45, 3                         # seconds past the hour that a file's there; seconds of history at a time, and between files
SAME = 6                                                    # weeks to compare an hour with
SHARE = dict(dict.fromkeys(KINDS, .53), business=.65, unlisted=.62)      # of the planes in a file, how many are in its first snapshot. Until we know better


# ---- counting ---------------------------------------------------------------------

def kinds_of_aircraft(body):
    """{kind: [aircraft addresses]} from the public list of aircraft: address;registration;type;flags;name;... And "names" of the few."""
    out = {k: [] for k in KINDS}
    out["names"] = {}
    for line in gzip.decompress(body).decode(errors="replace").splitlines():
        p = line.split(";")
        try:
            at = int(p[0], 16)
        except ValueError:
            continue
        flags = (p[3] if len(p) > 3 else "").ljust(4, "0")  # military, interesting, temporary address, LADD
        type, ours = p[2] if len(p) > 2 else "", flags[0] == "1"
        for kind, yes in zip(KINDS, (type in JETS, ours, flags[3] == "1")):
            if yes:
                out[kind].append(at)
        if ours and type in NAMES and not (len(p) > 4 and "VC-25" in p[4]):     # that's the president's
            out["command" if type in COMMAND else "tankers" if type in TANKERS else "watchers"].append(at)
            out["names"][str(at)] = NAMES[type]
    return out


def snapshots(body):
    """A file, or the start of one, as (every record, where each snapshot starts). A file starts with that list."""
    part = zlib.decompressobj(31).decompress(body) if body[:2] == b"\x1f\x8b" else body
    r = np.frombuffer(part[:len(part) // RECORD.itemsize * RECORD.itemsize], RECORD)
    starts = r["id"][:SNAPSHOTS].astype(int)
    if len(r) <= SNAPSHOTS or starts[0] != SNAPSHOTS or (np.diff(starts) < 1).any():
        raise ValueError("not a file of planes")
    return r, starts


def flying(r):
    """The records of planes in the air, with real addresses."""
    ok = (np.abs(r["lat"].astype(int)) <= 90_000_000) & (r["alt"] != GROUND) & (r["alt"] > 0) & (r["id"] >> 24 & 1 == 0)
    out = r[ok].copy()
    out["id"] &= 0xffffff                                   # the rest is how it was heard
    return out


def count(r, kinds):
    ids = np.unique(flying(r)["id"])
    return [len(ids), *(int(np.isin(ids, kinds[k]).sum()) for k in KINDS)]


def last_seen(r, some):
    """Where each of those planes was last."""
    r = flying(r)
    r = r[np.isin(r["id"], some)][::-1]
    return r[np.unique(r["id"], return_index=True)[1]]


def whereabouts(r, some):
    """[[lat, lon, how many]] in squares 5 degrees wide, by their middles."""
    r = last_seen(r, some)
    at = np.stack([np.floor(r[k] / 5e6) * 5 + 2.5 for k in ("lat", "lon")], 1)
    return [[float(a), float(b), int(n)] for (a, b), n in zip(*np.unique(at, axis=0, return_counts=True))] if len(at) else []


# ---- what's usual -----------------------------------------------------------------

def thanksgiving(year):
    first = dt.date(year, 11, 1)
    return first + dt.timedelta((3 - first.weekday()) % 7 + 21)


def third(year, month):
    """The third Monday."""
    first = dt.date(year, month, 1)
    return first + dt.timedelta(-first.weekday() % 7 + 14)


def easter(year):
    """By the usual sum (Meeus, Jones and Butcher)."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    return dt.date(year, m // 31, m % 31 + 1)


def holiday(day):
    """(which one, days from it) if people fly differently that day, or None."""
    may, sep = dt.date(day.year, 5, 31), dt.date(day.year, 9, 1)
    for name, at, before, after in (("christmas", dt.date(day.year - (day.month == 1), 12, 25), 7, 10), ("thanksgiving", thanksgiving(day.year), 5, 4),
                                    ("july 4", dt.date(day.year, 7, 4), 4, 4), ("easter", easter(day.year), 9, 2), ("king", third(day.year, 1), 4, 1), ("presidents", third(day.year, 2), 5, 7), ("memorial", may - dt.timedelta(may.weekday()), 4, 1),
                                    ("labor", sep + dt.timedelta(-sep.weekday() % 7), 4, 1)):
        off = (day - at).days
        if -before <= off <= after:
            return name, off
    return None


def usual(hours, counts):
    """What to expect in each of a run of hours, from the ones before it. Not known: nan.

    It's the middle one of the same hour of the week in the last SAME ordinary weeks, times
    how the last ten days went compared with that, since traffic climbs and falls with the seasons. Around a holiday it's that, times how
    different the same day was a year before. Also returns which hours are near a holiday with no year before to go by."""
    local = [dt.datetime.fromtimestamp(h * 3600, ZONE) for h in hours]
    at = np.array([t.date().toordinal() * 24 + t.hour for t in local])          # by the clock on the wall, so summer time doesn't matter
    first = at[0]
    y = np.full(at[-1] - first + 1, np.nan)
    y[at - first] = counts
    days = [dt.date.fromordinal(int(d)) for d in range(first // 24, at[-1] // 24 + 1)]
    names = {d: holiday(d) for d in days}
    special = np.array([names[dt.date.fromordinal(int(n // 24))] is not None for n in range(first, at[-1] + 1)])
    plain = np.where(special, np.nan, y)
    before = np.full((10, len(y)), np.nan)
    for k in range(1, 11):
        before[k - 1, 168 * k:] = plain[:-168 * k] if 168 * k < len(y) else []
    known = np.cumsum(~np.isnan(before), 0)
    before[known > SAME] = np.nan
    enough = known[-1] >= 3
    want = np.full(len(y), np.nan)
    if enough.any():
        want[enough] = np.nanmedian(before[:, enough], 0)
    want *= drift(plain, want)
    ratio, unsure = {}, np.zeros(len(y), bool)
    for d in days:                                          # in order, so a year before is done already
        if not names[d]:
            continue
        a = max(d.toordinal() * 24 - first, 0)
        b = max(d.toordinal() * 24 + 24 - first, 0)
        both = ~np.isnan(y[a:b]) & ~np.isnan(want[a:b])
        if both.sum() >= 12 and want[a:b][both].sum() > 0:
            ratio[d.year - (d.month == 1), names[d]] = float(np.clip(y[a:b][both].sum() / want[a:b][both].sum(), .3, 2))
        last = ratio.get((d.year - (d.month == 1) - 1, names[d]))
        if last:
            want[a:b] *= last
        else:
            unsure[a:b] = True
    return want[at - first], unsure[at - first]


def usual_few(counts):
    """The same for planes there are only a handful of: the average for about this time of day, over six weeks up to two days ago."""
    total, n = np.zeros(len(counts)), np.zeros(len(counts))
    for back in (24 * k + off for k in range(2, 44) for off in (-1, 0, 1)):
        v = np.concatenate([np.full(back, np.nan), counts])[:len(counts)]
        total += np.nan_to_num(v)
        n += ~np.isnan(v)
    return np.where(n >= 40, total / np.maximum(n, 1), np.nan)


def drift(y, want):
    """How the ten days up to two days ago went compared with what was expected, for each hour. Most of it, as it may not last.

    Not the last two, or a day when everyone leaves would soon look normal."""
    both = ~np.isnan(y) & ~np.isnan(want)
    sums = [np.concatenate([[0], np.cumsum(np.where(both, v, 0))]) for v in (y, want, 1)]
    i = np.arange(len(y))
    a, b = np.maximum(i - 288, 0), np.maximum(i - 48, 0)
    got, hoped, n = (s[b] - s[a] for s in sums)
    return np.where((n > 72) & (hoped > 0), 1 + (np.clip(got / np.maximum(hoped, 1e-9), .6, 1.6) - 1) * .8, 1)


def smooth(v):
    """Each hour with the two before it, because one hour can be a fluke."""
    rows = np.stack([np.concatenate([np.full(k, np.nan), v])[:len(v)] for k in range(3)])
    n = (~np.isnan(rows)).sum(0)
    return np.where(n > 1, np.nansum(rows, 0) / np.maximum(n, 1), np.nan)


def level(over, unsure):
    """(1 to 5, the most it's been over in the past year). 5 is a new record. None without three months to go by, or around a holiday we haven't seen before."""
    past = np.where(unsure, np.nan, over)[-365 * 24:-48]    # without the last two days, so it isn't compared with itself
    if (~np.isnan(past)).sum() < 90 * 24 * .8:
        return None, None
    most = float(np.nanmax(past))
    if most <= 0 or np.isnan(over[-1]) or unsure[-1]:
        return None, most
    return 1 + int(np.searchsorted((.25, .5, .75, 1), over[-1] / most, "right")), most


# ---- the feeds --------------------------------------------------------------------

def address(hour):
    t = dt.datetime.fromtimestamp(hour * 3600, dt.timezone.utc)
    return f"{FILES}{t:%Y/%m/%d}/heatmap/{t.hour * 2:02}.bin.ttf"


def newest(now):
    """The last hour whose first half is in a file by now."""
    return int((now - READY) // 3600)


class Flying(Feed):
    """Counts are of everyone seen in half an hour. "hours" and "days" are for a graph."""
    name, title, source = "flying", "Business jets, military and unlisted planes in the air", "adsb.fi"
    every, keep = 3600, 3 * 3600
    lock = threading.Lock()

    def __init__(self):
        self.more = True                                    # is there history left to get?

    def next(self, fetched):
        return fetched + 50 if self.more else (newest(fetched) + 1) * 3600 + READY

    def _kinds(self, store):
        found, now = store.cache("aircraft_kinds"), time.time()
        if not found or now - found["asked"] > 7 * 86400:
            try:
                found = dict(kinds_of_aircraft(net.get(AIRCRAFT, 60)), asked=round(now))
                if min(len(found[k]) for k in KINDS if k not in FEW) < 5000:
                    raise ValueError("the list of aircraft is too short")
                store.cache("aircraft_kinds", found)
            except (OSError, ValueError, EOFError):
                found = store.cache("aircraft_kinds")       # last week's will do
                if not found:
                    raise
        return {k: np.array(found[k], np.uint32) for k in KINDS}, found["names"]

    def fetch(self, store, when=None):
        with self.lock:
            kept = store.cache("flying") or dict(hours={}, latest=None)
            hours, (kinds, names), last = kept["hours"], self._kinds(store), newest(time.time())
            if not kept["latest"] or kept["latest"]["hour"] < last:
                try:
                    r, starts = snapshots(net.get(address(last), 60))
                    hours[str(last)] = count(r[starts[0]:starts[1]], kinds) + count(r[starts[0]:], kinds)
                    few = [dict(kind=k, type=names[str(p["id"])], lat=round(float(p["lat"]) / 1e6, 2), lon=round(float(p["lon"]) / 1e6, 2)) for k in FEW for p in last_seen(r[starts[0]:], kinds[k])]
                    kept["latest"] = dict(hour=last, places=whereabouts(r[starts[0]:], kinds["business"]), few=few)
                except (OSError, ValueError):
                    if not kept["latest"] or last - kept["latest"]["hour"] > 1:
                        raise
            self._history(hours, kinds, last)
            for h in [h for h in hours if int(h) <= last - WEEKS * 168]:
                del hours[h]
            store.cache("flying", kept)
        return report(hours, kept["latest"])

    def _history(self, hours, kinds, last):
        """A few more of the hours we don't have, newest first."""
        until = time.monotonic() + WORK
        missing = [h for h in range(last - 1, last - WEEKS * 168, -1) if str(h) not in hours]
        for h in missing:
            if time.monotonic() > until:
                break
            try:
                size = START
                while True:
                    r, starts = snapshots(net.get(address(h), 30, {"Range": f"bytes=0-{size - 1}"}))
                    if len(r) >= starts[1] or size > 8 * START:
                        break
                    size *= 2
                hours[str(h)] = count(r[starts[0]:starts[1]], kinds) if len(r) >= starts[1] else None
            except net.Refused as e:
                if e.code != 404:
                    print(f"flying: no history for now: {e}", flush=True)
                    self.more = False                       # leave them alone until the next hour
                    return
                hours[str(h)] = None                        # they haven't got it
            except (ValueError, zlib.error):
                hours[str(h)] = None                        # it's damaged
            except OSError as e:
                print(f"flying: no history for now: {net.clean(e)}", flush=True)
                self.more = False
                return
            time.sleep(PAUSE)
        self.more = any(str(h) not in hours for h in missing)


def report(hours, latest):
    last, many = latest["hour"], 1 + len(KINDS)
    run = list(range(min(map(int, hours)), last + 1))
    rows = [hours.get(str(h)) for h in run]
    first = np.array([r[:many] if r else [np.nan] * many for r in rows], float)
    whole = np.array([r[many:] if r and len(r) > many else [np.nan] * many for r in rows], float)
    clock = np.abs((np.array(run) - last + 12) % 24 - 12) <= 1                                       # about this time of day
    out, now = {}, whole[-1]
    graph = dict(start=run[-1] * 3600 - (len(run[-14 * 24:]) - 1) * 3600, step=3600)
    daily = dict(start=0, step=86400)
    whole_n = len(run) // 24 * 24
    daily["start"] = run[-whole_n] * 3600 if whole_n else run[-1] * 3600
    for n, kind in enumerate(KINDS, 1):
        share = first[:, n] / np.where(whole[:, n] > 0, whole[:, n], np.nan)
        near = share[clock][-3 * 14:]
        near, every = near[~np.isnan(near)], share[~np.isnan(share)]
        here = float(np.median(near)) if len(near) and np.median(near) > 0 else SHARE[kind]
        few = kind in FEW
        want, unsure = (usual_few(first[:, n]), np.zeros(len(run), bool)) if few else usual(run, first[:, n])
        over = smooth(first[:, n] - want)
        n_level, most = level(over, unsure)
        quiet, _ = level(-over, unsure)
        full = np.where(np.isnan(whole[:, n]), first[:, n] / (float(np.median(every)) if len(every) > 48 else here), whole[:, n])
        expected = None if np.isnan(want[-1]) else round(float(want[-1] / here), 1) if few else round(want[-1] / here)
        out[kind] = dict(now=int(now[n]), usual=expected, over=None if expected is None else round(int(now[n]) - expected, 1), level=n_level, quiet=quiet,
                         record=None if most is None else round(most / here))
        whole_number = lambda v: [None if np.isnan(x) else round(float(x), 1) if few else round(float(x)) for x in v]
        graph[kind] = whole_number(full[-14 * 24:])
        graph[kind + "_usual"] = whole_number((want / (float(np.median(every)) if len(every) > 48 else here))[-14 * 24:])
        if whole_n:
            by_day = full[-whole_n:].reshape(-1, 24)
            seen = (~np.isnan(by_day)).sum(1)
            daily[kind] = whole_number(np.where(seen > 11, np.nansum(by_day, 1) / np.maximum(seen, 1), np.nan)[-365:])
    if whole_n:
        daily["start"] += max(whole_n // 24 - 365, 0) * 86400
    return dict(as_of=last * 3600 + 1800, everyone=int(now[0]), **out, places=latest["places"], few=latest["few"], hours=graph, days=daily,
                history_days=round(sum(r is not None for r in rows) / 24, 1), history_wanted=WEEKS * 7)


class EarlyWarning(Feed):
    """Only his alerts of the highest level, 5, are in there. It can't say what the level is now."""
    name, title, source = "early_warning", "Apocalypse Early Warning System", "Kyle McDonald"
    every, keep = 3600, 6 * 3600

    def fetch(self, store, when=None):
        return dict(latest=warning(net.get(WARNINGS)))

    def empty(self, data):
        return not data["latest"]


def warning(body):
    """The newest one: when, and what it says."""
    found = [dict(time=round(parsedate_to_datetime(i.findtext("pubDate")).timestamp()), title=(i.findtext("title") or "").strip(),
                  words=" ".join(line.strip() for line in (i.findtext("description") or "").splitlines()[1:] if line.strip() and "://" not in line), link=(i.findtext("link") or "").strip())
             for i in ET.fromstring(body).iter("item")]
    return max(found, key=lambda w: w["time"], default=None)


FEEDS = [Flying(), EarlyWarning()]
