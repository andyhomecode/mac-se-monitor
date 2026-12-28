"""Lottery tickets somebody has, and whether they've won. Each is a message to an ntfy.sh topic of its own: a block of JSON from the posting page,
or words, such as "powerball 12/30 4 8 15 16 23 42". The numbers that were drawn come from New York State, for every drawing a ticket's good for.

A prize is only given in dollars when New York pays a fixed amount. The rest are shares of a pool, so those only say what matched.

Anyone who knows the topic can post to it, so never print it, save it, or put it in this repo. It comes from $NTFY_LOTTERY, in settings.env."""
import collections
import datetime as dt
import json
import os
import re
import threading
import time
import urllib.parse

import net
from feeds import Feed
from places import ZONE

NTFY = "https://ntfy.sh/{}/json?poll=1&since=24h"
GONE = "https://ntfy.sh/{}/{}/delete"
URL = "https://data.ny.gov/resource/{}.json?"
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
DAY = 86400
AGAIN = 900                                                 # seconds between looks for a drawing that isn't there yet
OVER, WON = 3 * DAY, 30 * DAY                               # how long a ticket stays after its last drawing, and one that has won
MOST, PLAYS, DRAWS = 24, 20, 60                             # tickets, plays on one, and drawings it can be good for
MON, TUE, WED, THU, FRI, SAT, SUN = range(7)
EVERY = tuple(range(7))

# name; how many numbers, from what to what; the last number, or 0; which days; is it twice a day?; whose table, and its column
Game = collections.namedtuple("Game", "name many low high bonus called days twice table")
GAMES = {
    "powerball": Game("Powerball", 5, 1, 69, 26, "Powerball", (MON, WED, SAT), False, "d6yy-54nr"),
    "mega_millions": Game("Mega Millions", 5, 1, 70, 24, "Mega Ball", (TUE, FRI), False, "5xaw-6ayf"),
    "millionaire": Game("Millionaire for Life", 5, 1, 58, 5, "Millionaire Ball", EVERY, False, "a4w9-a3tp"),
    "lotto": Game("New York Lotto", 6, 1, 59, 0, "", (WED, SAT), False, "6nbc-h7bj"),
    "take_5": Game("Take 5", 5, 1, 39, 0, "", EVERY, True, "dg63-4siq"),
    "numbers": Game("Numbers", 3, 0, 9, 0, "", EVERY, True, "hsys-3def"),
    "win_4": Game("Win 4", 4, 0, 9, 0, "", EVERY, True, "hsys-3def")}
CALLED = {k.replace("_", ""): k for k in GAMES} | dict(pb="powerball", mega="mega_millions", mm="mega_millions", millionaireforlife="millionaire", nylotto="lotto", newyorklotto="lotto",
                                                       dailynumbers="numbers", number="numbers", pick3="numbers", pick4="win_4")
HOURS = dict(powerball=(22, 59), mega_millions=(23, 0), millionaire=(23, 15), lotto=(20, 15), midday=(14, 30), evening=(22, 30))      # when it's drawn, near enough
TIMES = "midday", "evening", "both"
KINDS = "straight", "box", "straight/box"
MULTIPLIED = (2, 3, 4, 5, 10)
# What it pays: {(numbers matched, and the last one?): dollars, or words}
PAYS = {
    "powerball": {(5, 1): "The jackpot", (5, 0): 1_000_000, (4, 1): 50_000, (4, 0): 100, (3, 1): 100, (3, 0): 7, (2, 1): 7, (1, 1): 4, (0, 1): 4},
    "mega_millions": {(5, 1): "The jackpot", (5, 0): 1_000_000, (4, 1): 10_000, (4, 0): 500, (3, 1): 200, (3, 0): 10, (2, 1): 10, (1, 1): 7, (0, 1): 5},        # before it's multiplied, which it always is
    "millionaire": {(5, 1): "$1,000,000 a year for life", (5, 0): "$100,000 a year for life", (4, 1): 7_500, (4, 0): 500, (3, 1): 250, (3, 0): 50, (2, 1): 25, (2, 0): 8, (1, 1): 8},
    "lotto": {(6, 0): "The jackpot", (5, 0): "A share of the pool", (4, 0): "A share of the pool", (3, 0): 1},
    "take_5": {(5, 0): "The top prize", (4, 0): "A share of the pool", (3, 0): "A share of the pool", (2, 0): "A free play"}}
WIN_4 = {4: 1200, 6: 800, 12: 400, 24: 200}                 # for a dollar on it in any order, by how many orders there are
_mine = threading.Lock()


class Unread(ValueError):
    """What's wrong with a ticket, in words for whoever posted it."""


def topic():
    t = os.environ.get("NTFY_LOTTERY", "")
    return t if re.fullmatch(r"[A-Za-z0-9_-]+", t) else None


# ---- what's on a ticket --------------------------------------------------------------------

def game(word):
    """"Mega Millions" -> "mega_millions", or None."""
    return CALLED.get(re.sub(r"[^a-z0-9]", "", str(word or "").lower()))


def day(word, today):
    """2026-12-30, 12/30/2026, 12/30, or the word today. None if it isn't one."""
    word = str(word).strip().lower()
    if word in ("today", "tonight"):
        return today
    m = re.fullmatch(r"(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})(?:t.*)?", word) or re.fullmatch(r"()(\d{1,2})[/.-](\d{1,2})", word)
    us = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d\d)", word)
    try:
        if us:
            return dt.date(int(us[3]) + 2000 * (len(us[3]) == 2), int(us[1]), int(us[2]))
        if not m:
            return None
        if m[1]:
            return dt.date(int(m[1]), int(m[2]), int(m[3]))
        return min((dt.date(y, int(m[2]), int(m[3])) for y in (today.year - 1, today.year, today.year + 1)), key=lambda d: abs(d - today))
    except ValueError:
        return None


def drawings(g, first, last):
    """The days of its drawings, from one day to another."""
    return [d for d in (first + dt.timedelta(n) for n in range((last - first).days + 1)) if d.weekday() in GAMES[g].days]


def whole(v, what):
    if isinstance(v, bool) or not re.fullmatch(r"\d{1,3}", str(v).strip()):
        raise Unread(f"{what} should be a number, not {str(v)[:20]!r}.")
    return int(v)


def _play(g, p, k):
    """One line of it, as we keep them."""
    rules, where = GAMES[g], f"{GAMES[g].name}, play {k}"
    p = dict(numbers=p) if isinstance(p, list) else p
    if not isinstance(p, dict) or not isinstance(p.get("numbers"), list):
        raise Unread(f"{where} has no list of numbers.")
    numbers, bonus = [whole(n, where) for n in p["numbers"]], p.get("bonus")
    if rules.bonus and bonus is None and len(numbers) == rules.many + 1:                   # it was in with the others
        *numbers, bonus = numbers
    if len(numbers) != rules.many:
        raise Unread(f"{where} has {len(numbers)} numbers. It should have {rules.many}" + (f", and the {rules.called}." if rules.bonus else "."))
    if not all(rules.low <= n <= rules.high for n in numbers):
        raise Unread(f"{where}: they go from {rules.low} to {rules.high}.")
    out = dict(numbers=numbers)
    if rules.high > 9:
        if len(set(numbers)) < len(numbers):
            raise Unread(f"{where} has the same number twice.")
        out["numbers"] = sorted(numbers)
    else:
        kind = re.sub(r"[^a-z]+", "/", str(p.get("type") or "straight").lower()).strip("/")
        if kind not in KINDS:
            raise Unread(f"{where}: we only know straight, box and straight/box.")
        out["type"] = kind
        if p.get("bet"):
            try:
                out["bet"] = float(str(p["bet"]).strip("$ "))
            except ValueError:
                raise Unread(f"{where}: the bet should be in dollars, such as 0.50.") from None
            if not .25 <= out["bet"] <= 100:
                raise Unread(f"{where}: that\u2019s a strange bet.")
    if rules.bonus:
        if bonus is None:
            raise Unread(f"{where} needs its {rules.called}.")
        out["bonus"] = whole(bonus, where)
        if not 1 <= out["bonus"] <= rules.bonus:
            raise Unread(f"{where}: the {rules.called} goes from 1 to {rules.bonus}.")
    if g == "mega_millions" and p.get("multiplier"):
        out["multiplier"] = whole(str(p["multiplier"]).lower().strip("x "), where)
        if out["multiplier"] not in MULTIPLIED:
            raise Unread(f"{where}: the multiplier is 2, 3, 4, 5 or 10.")
    return out


def ticket(t, today):
    """One as we keep it, from what somebody or some program made of it: dict(game, first, last, time, plays, note, power_play). Raises Unread."""
    if not isinstance(t, dict):
        raise Unread("A ticket should be an object, with a game and plays.")
    g = game(t.get("game"))
    if not g:
        raise Unread(f"There\u2019s no game called {str(t.get('game'))[:30]!r} here.")
    rules, plays = GAMES[g], t.get("plays")
    if not isinstance(plays, list) or not plays:
        raise Unread(f"{rules.name}: there are no plays on it.")
    if len(plays) > PLAYS:
        raise Unread(f"{rules.name}: that\u2019s more than {PLAYS} plays.")
    ends = {}
    for k in ("first_draw", "last_draw"):
        ends[k] = day(t[k], today) if t.get(k) else None
        if t.get(k) and not ends[k]:
            raise Unread(f"{rules.name}: {str(t[k])[:20]!r} isn\u2019t a day.")
    first = ends["first_draw"] or drawings(g, today, today + dt.timedelta(7))[0]
    many = whole(t.get("draws") or 1, "How many drawings")
    last = ends["last_draw"] or (drawings(g, first, first + dt.timedelta(7 * DRAWS)) or [first])[:min(max(many, 1), DRAWS)][-1]
    some = drawings(g, first, last) if first <= last else []
    if not some or ends["first_draw"] and some[0] != first:
        raise Unread(f"{rules.name} isn\u2019t drawn on {first:%A, %B} {first.day}.")
    if len(some) > DRAWS or abs((first - today).days) > 200:
        raise Unread(f"{rules.name}: that\u2019s too many drawings, or too long ago.")
    out = dict(game=g, first=some[0].isoformat(), last=some[-1].isoformat(), plays=[_play(g, p, k) for k, p in enumerate(plays, 1)], note=" ".join(str(t.get("note") or "").split())[:40])
    if rules.twice:
        out["time"] = str(t.get("time") or "evening").lower()
        if out["time"] not in TIMES:
            raise Unread(f"{rules.name}: the time is midday, evening or both.")
    if g == "powerball":
        out["power_play"] = t.get("power_play") in (True, "true", "yes", 1)
    return out


def block(text):
    """The tickets in a block of JSON, however it was wrapped."""
    text = text.translate({0x201c: '"', 0x201d: '"', 0xa0: " "})
    a = min((i for i in (text.find("["), text.find("{")) if i >= 0), default=-1)
    if a < 0:
        raise Unread("There\u2019s no JSON in that.")
    try:
        found, _ = json.JSONDecoder().raw_decode(text, a)   # there may be more talk after it
    except ValueError:
        raise Unread("That isn\u2019t quite JSON. Copy all of it, from the first bracket to the last.") from None
    if isinstance(found, dict):
        found = found["tickets"] if isinstance(found.get("tickets"), list) else [found]
    return found


def words(text):
    """ "powerball 12/30 x2 4 8 15 16 23 42; 1 2 3 4 5 6" as a ticket, or None. """
    m = re.match(r"\s*([a-z][a-z_ -]*?(?:\s?[45](?=\s))?)\s+(?=\d|today|tonight|midday|evening|both|straight|box|x\s?\d)(.*)", text.replace("\n", ";"), re.I | re.S)
    if not m or not game(m[1]):
        return None
    out, rest = dict(game=m[1], plays=[]), m[2]
    for key, pattern in (("first_draw", r"\b(?:\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?|today|tonight)\b"), ("time", r"\b(?:midday|evening|both)\b"), ("draws", r"\bx\s?\d+\b"),
                         ("type", r"\b(?:straight/box|straight|box)\b")):
        found = re.search(pattern, rest, re.I)
        if found:
            out[key], rest = found[0].lower().lstrip("x "), rest.replace(found[0], " ", 1)
    for line in filter(str.strip, rest.split(";")):
        numbers = re.findall(r"\d+", line)
        if GAMES[game(m[1])].high == 9 and len(numbers) == 1:                             # 123
            numbers = list(numbers[0])
        out["plays"].append(dict(numbers=numbers, type=out.get("type")))
    return out


def same(t):
    """What makes it that ticket, and not another."""
    return json.dumps({k: t.get(k) for k in ("game", "first", "last", "time", "plays", "power_play")}, sort_keys=True)


def read(text, today):
    """The tickets in a message. Raises Unread."""
    text = (text or "").strip()
    if "{" in text or text.startswith("["):
        return [ticket(t, today) for t in block(text)]
    t = words(text)
    if not t:
        raise Unread("That should start with a game, such as Powerball, and then its numbers.")
    return [ticket(t, today)]


def message(name):
    """Which message a ticket came in. One that brings a few has abc__1, abc__2 and so on."""
    return re.sub(r"__\d+$", "", name)


def here(t, gone):
    return max(gone.get(t["id"], 0), gone.get(message(t["id"]), 0)) < t["sent"]


def wanted(reply, kept, gone):
    """[ticket], what ntfy says and what it has forgotten since. Adds to gone, the ones that were dropped."""
    found = {t["id"]: t for t in kept}
    for e in (json.loads(line) for line in reply.splitlines() if line.strip()):
        name = str(e.get("sequence_id") or e.get("id"))
        if e.get("event") == "message_delete":
            gone[name] = e["time"]
        elif e.get("event") == "message" and ID.fullmatch(name) and name not in found:
            try:
                some = read(e.get("message"), dt.datetime.fromtimestamp(e["time"], ZONE).date())
            except Unread:                                  # the page would have said so. Anyone can post anything
                continue
            for k, t in enumerate(some[:MOST], 1):
                own = f"{name}__{k}" if len(some) > 1 else name
                found.setdefault(own, dict(t, id=own, sent=e["time"]))
    return sorted((t for t in found.values() if here(t, gone)), key=lambda t: (t["last"], t["id"]))


# ---- what was drawn --------------------------------------------------------------------------

def drawn(g, row):
    """{time: dict(numbers, bonus, multiplier)} from a line of New York's table. The time's "" for a game that's drawn once a day."""
    split = lambda k: [int(n) for n in (row.get(k) or "").split()]
    out = {}
    if g == "powerball":
        numbers = split("winning_numbers")
        out[""] = dict(numbers=numbers[:5], bonus=numbers[5], multiplier=int(row.get("multiplier") or 0) or None)
    elif g == "mega_millions":
        out[""] = dict(numbers=split("winning_numbers"), bonus=int(row["mega_ball"]))
    elif g == "millionaire":
        out[""] = dict(numbers=split("winning_numbers"), bonus=int(row["mill_ball"]))
    elif g == "lotto":
        out[""] = dict(numbers=split("winning_numbers"), extra=int(row["bonus"]) if row.get("bonus") else None)
    else:
        for time_ in ("midday", "evening"):
            if g == "take_5" and row.get(f"{time_}_winning_numbers"):
                out[time_] = dict(numbers=split(f"{time_}_winning_numbers"))
            elif g != "take_5" and row.get(f"{time_}_{'daily' if g == 'numbers' else 'win_4'}"):                              # the zeros in front get lost
                out[time_] = dict(numbers=[int(n) for n in row[f"{time_}_{'daily' if g == 'numbers' else 'win_4'}"].zfill(GAMES[g].many)])
    good = {t: d for t, d in out.items() if len(d["numbers"]) == GAMES[g].many}
    if not good:
        raise ValueError(f"no numbers for {g}")
    return good


def orders(numbers):
    """How many ways there are to put them."""
    many = 1
    for n in range(2, len(numbers) + 1):
        many *= n
    for n in collections.Counter(numbers).values():
        for k in range(2, n + 1):
            many //= k
    return many


def score(t, p, d):
    """How one play did: dict(hits, bonus, prize). hits: which of its numbers were drawn. prize: None, or dict(words, amount, say)."""
    g, rules = t["game"], GAMES[t["game"]]
    if rules.high == 9:
        exact, any_ = p["numbers"] == d["numbers"], sorted(p["numbers"]) == sorted(d["numbers"])
        hits = [a == b for a, b in zip(p["numbers"], d["numbers"])] if p["type"] == "straight" else [any_] * rules.many
        kind, many = p["type"], orders(p["numbers"])
        won = exact and kind != "box" or any_ and kind != "straight" and many > 1
        if not won:
            return dict(hits=hits, bonus=False, prize=None)
        amount, bet = None, p.get("bet")
        if bet and g == "win_4":                            # New York's own page has these. A straight/box is half on each
            each = bet / 2 if kind == "straight/box" else bet
            amount = (5000 * each if exact and kind != "box" else 0) + (WIN_4.get(many, 0) * each if kind != "straight" else 0)
        return dict(hits=[True] * rules.many, bonus=False, prize=prize("Exact order" if exact and kind != "box" else "Any order", amount or "A winner"))
    hits = [n in d["numbers"] for n in p["numbers"]]
    many, bonus = sum(hits), bool(rules.bonus and p["bonus"] == d["bonus"])
    pays = PAYS[g].get((many, int(bonus)))
    if pays is None:
        return dict(hits=hits, bonus=bonus, prize=None)
    if g == "powerball" and t.get("power_play") and d.get("multiplier") and not isinstance(pays, str):
        pays = 2_000_000 if pays == 1_000_000 else pays * d["multiplier"]
    least = False
    if g == "mega_millions" and not isinstance(pays, str):
        least, pays = not p.get("multiplier"), pays * (p.get("multiplier") or 2)
    said = f"{many} of {rules.many}" if many else ""
    if rules.bonus and bonus:
        said = f"{said} and the {rules.called}" if said else f"The {rules.called}"
    elif g == "lotto" and many == 5 and d.get("extra") in p["numbers"]:
        said += " and the bonus"
    return dict(hits=hits, bonus=bonus, prize=prize(said, pays, least))


def prize(words_, pays, least=False):
    amount = None if isinstance(pays, str) else pays
    say = pays if isinstance(pays, str) else f"${pays:,.0f}" if pays == int(pays) else f"${pays:,.2f}"
    big = amount is None and pays not in ("A free play", "A winner", "A share of the pool") or (amount or 0) >= 10_000
    return dict(words=words_, amount=amount, say=("At least " if least else "") + say, level=3 if big else 2 if (amount or 0) >= 100 or pays == "A share of the pool" else 1)


def at(g, date, time_):
    """When that drawing is, as Unix time."""
    return dt.datetime.combine(date, dt.time(*HOURS.get(time_) or HOURS[g]), ZONE).timestamp()


def slots(t):
    """Every drawing it's good for: [(date, time)]."""
    times = [""] if not GAMES[t["game"]].twice else ["midday", "evening"] if t["time"] == "both" else [t["time"]]
    return [(d, w) for d in drawings(t["game"], dt.date.fromisoformat(t["first"]), dt.date.fromisoformat(t["last"])) for w in times]


def tell(t, results, now, found=None):
    """A ticket as the display gets it. results: {date: {time: what was drawn}} for its game. found: {drawing: when we first knew how this ticket did}, which it adds to."""
    found = {} if found is None else found
    done, ahead = [], []
    for d, w in slots(t):
        got = results.get(d.isoformat(), {}).get(w)
        if got:
            plays = [score(t, p, got) for p in t["plays"]]
            done.append(dict(date=d.isoformat(), time=w, numbers=got["numbers"], bonus=got.get("bonus"), plays=plays, won=any(p["prize"] for p in plays),
                             found=found.setdefault(f"{t['id']} {d} {w}", round(now))))
        else:
            ahead.append(dict(date=d.isoformat(), time=w, at=round(at(t["game"], d, w))))
    rules = GAMES[t["game"]]
    return dict({k: t.get(k) for k in ("id", "game", "first", "last", "time", "note", "power_play", "plays", "sent")}, name=rules.name, called=rules.called, results=done, left=len(ahead),
                next=next((a for a in ahead if a["at"] > now - DAY), None), won=any(r["won"] for r in done))


def over(told, now):
    """Can it come off the list?"""
    end = max(told["sent"], dt.datetime.combine(dt.date.fromisoformat(told["last"]) + dt.timedelta(1), dt.time(), ZONE).timestamp())         # somebody may want to know about an old one
    return now > end + (WON if told["won"] else OVER)


def hold(store, reply):
    """Keep one that ntfy has only just taken, from its answer."""
    with _mine:
        ours = store.cache("tickets") or {}
        gone = dict(ours.get("gone", {}))
        store.cache("tickets", dict(ours, tickets=wanted(reply, ours.get("tickets", ()), gone), gone=gone))


def drop(store, name):
    """Throw one away, and delete its message at ntfy, once there's nothing else in it."""
    if not topic() or not ID.fullmatch(name):
        raise KeyError(name)
    with _mine:
        ours = store.cache("tickets") or {}
        left = [t for t in ours.get("tickets", ()) if t["id"] != name]
        away = {name: int(time.time())}
        if not any(message(t["id"]) == message(name) for t in left):
            net.get(GONE.format(topic(), message(name)), 8)
            away[message(name)] = away[name]
        store.cache("tickets", dict(ours, tickets=left, gone=dict(ours.get("gone", {}), **away)))
    return dict(gone=name)


class Tickets(Feed):
    name, title, source = "tickets", "Lottery tickets", "ntfy.sh and the New York Lottery"
    every, keep, gap = 30, 6 * 3600, 5

    def off(self):
        return "" if topic() else "no NTFY_LOTTERY in settings.env"

    def fetch(self, store, when=None):
        reply, now = net.get(NTFY.format(topic()), 8).decode(), time.time()
        with _mine:
            ours = store.cache("tickets") or {}
            gone = {name: t for name, t in ours.get("gone", {}).items() if now - t < 2 * DAY}
            some = wanted(reply, ours.get("tickets", ()), gone)[:MOST]
        results, looked, found = dict(ours.get("results", {})), dict(ours.get("looked", {})), dict(ours.get("found", {}))
        for g in {t["game"] for t in some}:
            self.look(g, [t for t in some if t["game"] == g], results, looked, now)
        out = []
        for t in some:
            told = tell(t, results.get(t["game"], {}), now, found)
            if over(told, now):
                gone[t["id"]] = now
            else:
                out.append(told)
        with _mine:                                         # somebody may have dropped one meanwhile, or posted one
            late = store.cache("tickets") or {}
            gone = dict(gone, **late.get("gone", {}))
            left = [t for t in {t["id"]: t for t in [*late.get("tickets", ()), *some]}.values() if here(t, gone)]
            games = {t["game"] for t in left}
            names = {t["id"] for t in left}
            store.cache("tickets", dict(tickets=left, gone=gone, found={k: at_ for k, at_ in found.items() if k.split()[0] in names}, results={g: r for g, r in results.items() if g in games}, looked={k: t for k, t in looked.items() if k.split()[0] in games}))
        out = [t for t in out if here(t, gone)]
        return dict(tickets=sorted(out, key=lambda t: (not t["won"], t["next"]["at"] if t["next"] else 9e9, t["id"])))

    @staticmethod
    def look(g, some, results, looked, now):
        """Get the drawings we haven't got, if they've been."""
        got = results.get(g, {})
        due = [(d, w) for t in some for d, w in slots(t) if at(g, d, w) < now and w not in got.get(d.isoformat(), {})]
        if not due or now - looked.get(g, 0) < AGAIN and all(at(g, d, w) < now - DAY or d.isoformat() in looked.get(g + " days", ()) for d, w in due):
            return
        days = sorted({d.isoformat() for d, _ in due})
        looked[g], looked[g + " days"] = now, days
        ask = urllib.parse.urlencode({"$where": f"draw_date between '{days[0]}' and '{days[-1]}'", "$order": "draw_date DESC", "$limit": 250})
        try:
            rows = net.get_json(URL.format(GAMES[g].table) + ask)
        except (OSError, ValueError) as e:
            print("tickets: no drawings,", net.clean(e), flush=True)
            return
        new = dict(got)
        for row in rows:
            try:
                new[row["draw_date"][:10]] = drawn(g, row)
            except (KeyError, ValueError, IndexError, TypeError) as e:
                print(f"tickets: a strange drawing of {g},", net.clean(e), flush=True)
        results[g] = new


FEEDS = [Tickets()]
