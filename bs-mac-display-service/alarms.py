"""What's worth interrupting for, how much, and how it's put. All the rules are here: the feeds only pass on what the weather service, the city and the rest
said, with their own words for how bad it is. scenes/alert.py draws it, and show.py decides when it comes up.

Everything has a rank. Holding the right knob in Alerts picks which ranks pop up over whatever's on, and for how long (scenes/alert.py).

  Emergency  somebody may have to do something now. The screen blinks, the box stays up for 20 seconds whatever's been picked, and it comes back every two minutes for an hour
             an urgent message; a big earthquake near Tokyo, or a tsunami; weather or a city alert that's extreme, or severe and happening; a hijacking nearby; the jets are up;
             a flight we're waiting for that says something's wrong; a lottery ticket that won the top prize, or five figures
  Notice     worth looking up for, once
             other severe weather and city alerts; an earthquake of 5 or more near Tokyo; another airplane emergency nearby; an aurora; a message with high priority;
             something in the world that a few papers agree is bad, such as a missile shot down over Finland: once a day for each place;
             a flight we're waiting for: the day before, before it leaves, if it's late, and when it's up, almost there and down; a lottery ticket that won anything at all;
             a stock that's moved as much today as somebody said to watch for, in the settings of Stocks, and each time it's moved that much again
  Info       nice to know, once
             lesser weather advisories; smaller earthquakes near Tokyo; an airplane that's lost its radio; any other message;
             the space station going over New York or New Paltz where it can be seen, from the day before"""
import datetime as dt
import re
import time

import feeds
import prefs
import slip
from paint import ago, plain
from places import compass

INFO, NOTICE, EMERGENCY = RANKS = 1, 2, 3
CALLED = "Info", "Notice", "Emergency"
EVERY = {INFO: "Info and up", NOTICE: "Notice and up", EMERGENCY: "Emergency only"}
STAYS = 4, 8, 20                                            # seconds a box stays up: Short, Medium, Long
FRESH = 3600                                                # seconds that a message to the Notice Board can still pop up
MOST = 4                                                    # alerts at once
NOT_NEWS = re.compile(r"restor|resum|reopen|delays|closure|parking|update|test\b|drill|exercise|ended|cancel|vulnerable", re.I)       # sent as emergencies all the same
SQUAWK = {"7500": "Hijack Code", "7600": "Lost Radio", "7700": "Emergency in the Air"}
NERVOUS, AGREE = 9, 3                                       # what a story has to be worth (feeds/flashpoints.py), and how many papers have to have it
WON_FOR = 36 * 3600                                         # seconds that a winning ticket is, from when we heard: long enough for a quiet night to be over
JETS_FOR = 2 * 3600                                         # seconds that a warning about the jets is news
JAPAN = 24, 46, 122, 149                                    # south, north, west, east
# Magnitudes: worth a mention, a notice, and an emergency, within 300 km of Tokyo and then anywhere in Japan
QUAKES = (("tokyo_quakes", 4.5, 5., 5.5), ("quakes", 6.5, 6.5, 6.5))
LINK = re.compile(r"https?://[^\s<>\"]+|(?<![\w@.-])(?:[a-z0-9-]+\.)+(?:gov|com|org|net|edu|nyc)\b(?![\w@-])(?:/[^\s<>\"]*)?", re.I)
MARKS = ".,;:!?'*-"                                         # what can come after an address, and isn't part of it
WAYS = "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"
LEVELS = dict(Minor=1, Moderate=2, Severe=4, Extreme=5)


def serious(alert):
    """By its official severity and urgency. Leaves out only what's known to be minor, so one with a blank still gets through."""
    severity, urgency = alert.get("severity"), alert.get("urgency")
    low = severity == "Minor" or (severity == "Moderate" and urgency != "Immediate")
    return not low and urgency not in ("Future", "Past")


def official(alert):
    """The rank of an alert from the weather service or the city."""
    severity, urgency = alert.get("severity"), alert.get("urgency")
    if not serious(alert) or severity == "Moderate":
        return INFO
    return EMERGENCY if severity == "Extreme" or severity == "Severe" and urgency == "Immediate" else NOTICE


def whole(text):
    """All of a message, for its details: only without the links, and with its headings as words, each on a line of its own."""
    text = re.sub(r"\*\s*([A-Z ]+)\.\.\.", lambda m: "\0" + m[1].capitalize() + ": ", plain(text).split(" To view this message")[0])
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+", " ", text)).replace(" \0", "\n").replace("\0", "").strip().removesuffix(" -")            # that was for the link
    return text if text[-1:] in ".!?)" or " " not in text else text.rsplit(" ", 1)[0].rstrip(",;:") + "..."      # it came cut short


def address(text):
    """The first web address in a message, or None. Many leave out the http, and the city ends all of its messages with one that's for other languages."""
    found = LINK.search(text.split("To view this message")[0])
    if not found:
        return None
    there = found[0].rstrip(MARKS)
    while there.endswith(")") and there.count(")") > there.count("("):              # that one was around it
        there = there[:-1].rstrip(MARKS)
    return there if "://" in there else "http://" + there


def tidy(text):
    """A message without the parts for machines, translators and lawyers."""
    text = plain(text)
    text = re.sub(r"Notification issued [\d/-]+ at [\d:]+ [AP]M\.\s*", "", text).split(" To view this message")[0]
    text = re.sub(r"\*\s*(?:WHERE|WHEN)\.\.\..*?(?=\* [A-Z]+\.\.\.|$)", "", text)
    text = re.sub(r"\*\s*[A-Z ]+\.\.\.", "", text)
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+| - ", " ", text)).strip()
    short = text[:300]                                       # whole sentences, few enough for big type
    return short[:short.rfind(". ") + 1] or text if len(text) > 300 else text


def flyovers(places, now):
    """The next time the space station can be seen from here: once from the day before, and again from a quarter of an hour before."""
    every = sorted(({**p, "place": place["name"]} for place in places for p in place["passes"] if p["ends"] > now), key=lambda p: p["starts"])
    if not every or every[0]["starts"] - now > 86400:
        return []
    first = every[0]
    same = [p for p in every if abs(p["starts"] - first["starts"]) < 600]                 # from both places at once, mostly
    best, soon = max(same, key=lambda p: p["degrees"]), first["starts"] - now < 900
    at, day = dt.datetime.fromtimestamp(best["starts"]), (dt.date.fromtimestamp(best["starts"]) - dt.date.fromtimestamp(now)).days
    when = "Now" if now > first["starts"] else "Soon" if soon else ("Tonight" if at.hour > 15 else "This Morning") if not day else "Tomorrow"
    high = "straight up" if best["degrees"] > 75 else "more than halfway up" if best["degrees"] > 50 else "halfway up" if best["degrees"] > 40 else "a third of the way up"
    long = max(round((best["ends"] - best["starts"]) / 60), 1)
    words = (f"Look {WAYS[round(best['from_deg'] / 45) % 8]} at {at:%-I:%M %p}{' tomorrow' if when == 'Tomorrow' else ''}, from {' or '.join(dict.fromkeys(p['place'] for p in same))}. "
             f"It\u2019s the brightest thing up there, and it doesn\u2019t blink. It gets {high}, and it\u2019s gone in the {WAYS[round(best['to_deg'] / 45) % 8]} after {long} minute{'s' * (long != 1)}.")
    return [(f"station{round(first['starts'] / 1800)}{'soon' * soon}", f"Space Station, {when}", words, "wheretheiss.at", soon, dict(level=1, rank=INFO, kind="station", about=f"station{round(first['starts'] / 1800)}", until=best["ends"]))]


def flights(some, now, late=()):
    """What's new with the flights somebody's waiting for (feeds/tracker.py): one thing about each. late: {airport: what's wrong there}."""
    from scenes.tracker import SQUAWKS, called, local, whereabouts
    out = []
    for f in some:
        a, b, p, leaves, lands = f["from"], f["to"], f["plane"], f["departs"], f["arrives"]
        whose, number, day = called(f), f"{f['airline']} {f['flight']}".strip(), dt.date.fromisoformat(f["date"])
        there = f" to {b['city']}" if b else ""
        off = f"{local(leaves, a['utc_offset_s'])} in {a['city']}" if leaves and a else ""
        on = f"{local(lands, b['utc_offset_s'])} in {b['city']}" if lands and b else ""
        away = (day - dt.date.fromtimestamp(now)).days

        def say(stage, head, words, until=None, rank=NOTICE, level=2):
            at = whereabouts(f, now)
            way = (a["code"] if a else "", b["code"] if b else "", 1. if f["state"] == "landed" else at[2] if at else 0., f["state"])
            out.append((f"flight{f['id']}{stage}", head, words, "Flight Tracker", rank == EMERGENCY, dict(level=level, rank=rank, kind="flight", about=f"flight{f['id']}", at=way, until=until)))
        if f["trouble"] and f["state"] != "landed":
            squawk = f", and it\u2019s squawking {p['squawk']}" if p and p["squawk"] in SQUAWK else ""
            say(f["trouble"], f"{whose}: {SQUAWKS.get(f['trouble'], 'Trouble')}", f"{number}{there} says that something\u2019s wrong{squawk}." + (f" It\u2019s at {p['altitude_ft']:,} feet." if p and p["altitude_ft"] else ""), rank=EMERGENCY, level=5)
        elif f["elsewhere"] and now - (lands or now) < 3 * 3600:
            say("elsewhere", f"{whose} Is Elsewhere", f"{number} came down, but not in {b['city'] if b else 'the right place'}.", level=4)
        elif f.get("diverted") and f["state"] == "air":
            say("diverted", f"{whose} Turned Away", f"{number} says it isn\u2019t going to {b['city'] if b else 'the same place'} after all.", level=4)
        elif f["state"] == "landed":
            if lands and now - lands < 3600:
                say("down", f"{whose} Has Landed", f"{number} is down{f', at {on}' if on else ''}." + (f" Gate {f['gate']}." if f["gate"] else ""))
        elif f["state"] == "air":
            if lands and lands - now < 2700:
                say("soon", f"{whose} Lands Soon", f"{number} should be down at {on}." + (f" Gate {f['gate']}." if f["gate"] else ""), max(lands, now + 600))
            elif leaves and now - leaves < 3600:
                say("up", f"{whose} Is Up", f"{number} left at {off}." + (f" It should land at {on}." if on else ""))
        elif leaves and leaves < now - 1500:
            why = late and a and late.get(a["code"])
            if now - leaves < 6 * 3600 and f["departs_how"] == "given":                       # what it usually does isn't a promise
                say("late", f"{whose} Is Late", f"{number} was to leave at {off}, and nobody\u2019s seen it go." + (f" The airport: {why.lower()}." if why else ""), level=3)
        elif leaves and leaves - now < 3 * 3600:
            say("today", f"{whose} Leaves Soon", f"{number}{there} leaves at {off}." + (f" The airport: {late[a['code']].lower()}." if late and a and a["code"] in late else ""), leaves)
        elif away == 1 and dt.datetime.fromtimestamp(now).hour >= 9:
            say("tomorrow", f"{whose} Is Tomorrow", f"{number}{there} leaves tomorrow" + (f", at {off}." if off else "."), leaves)
        elif away == 0 and dt.datetime.fromtimestamp(now).hour >= 7 and f["state"] == "waiting" and not leaves:
            say("day", f"{whose} Is Today", f"{number}{there} leaves today. Nobody\u2019s told us when.")
    return out


def wins(tickets, now):
    """Somebody's lottery ticket that won (feeds/tickets.py), for as long as it's news. scenes/winner.py makes the fuss."""
    out = []
    for t in tickets:
        for r in t["results"]:
            if r["won"] and now - r["found"] < WON_FOR:
                most = max(p["prize"]["level"] for p in r["plays"] if p["prize"])
                out.append((f"win{t['id']}{r['date']}{r['time']}", "A Winner!", f"{t['name']}: {slip.total(r)[1]}", "New York Lottery", most > 2,
                            dict(level=2 + most, rank=EMERGENCY if most > 2 else NOTICE, kind="win", ticket=t, result=r)))
    return out


def moves(now):
    """Stocks and the like that have gone up or down today by as much as somebody wants to hear about. Which, and how much, is in the settings of Stocks."""
    from scenes import stocks
    out = []
    for key, name, d, as_of, money in stocks.alerted():
        most, change = stocks.limit(key), (d["price"] / d["previous_close"] - 1) * 100
        times = int(abs(change) / most + 1e-6)
        if not times or dt.date.fromtimestamp(as_of) != dt.date.fromtimestamp(now):
            continue
        way, today = "up" if change > 0 else "down", dt.date.fromtimestamp(now)
        out.append((f"move{key}{today}{way}{times}", f"{plain(name)} is {way} {abs(change):.1f}%", f"It\u2019s at {stocks.priced(money, d['price'])}. It was {stocks.priced(money, d['previous_close'])} when the last day closed.",
                    "Yahoo Finance", False, dict(level=2, rank=NOTICE, kind="money", about=f"move{key}", at=change, until=int(now) + 3600)))
    return out


def standing(sample=False):
    """What's in the Alarm Center: those, without good news, or the everyday news about flights and stocks. That pops up, and that's all."""
    return bulletins(sample, lambda b: b[5].get("kind") not in ("win", "money") and (b[5].get("kind") != "flight" or b[5]["level"] > 2))


def bulletins(sample=False, fits=lambda b: True):
    """[(id, headline, words, from whom, is it serious?, more)], the worst first.

    more: rank; level, how bad it is, 1 to 5; and perhaps sent, until, link, kind, which picks the picture, and about: what the next one about the same thing has too, though its id is another."""
    out, now = [], time.time()
    m = (feeds.maybe("message", sample) or {}).get("urgent")
    if m and now < m["until"]:
        out.append((f"message{m['sent']}", plain(m["title"]) or "Urgent", plain(m["text"])[:300] or "(Something a 1984 Mac can\u2019t say.)", "ntfy", True,
                    dict(level=5, rank=EMERGENCY, kind="message", sent=m.get("sent"), whole=plain(m["text"]), icon=m.get("icon"), click=m.get("click"))))
    seen = set()
    for feed, enough, some, major in QUAKES:
        for q in (feeds.maybe(feed, sample) or {}).get("quakes", ()):
            south, north, west, east = JAPAN
            name = f"quake{round(q['time'] / 900)}{q['lat']:.0f}"                         # its magnitude gets revised, and so does its time, a little
            here = south < q["lat"] < north and west < q["lon"] < east
            if now - q["time"] > 86400 or name in seen or not here or q["magnitude"] < enough and not q["tsunami"]:
                continue
            seen.add(name)
            big = bool(q["magnitude"] >= major or q["tsunami"])
            miles_ = f", {q['miles']} miles from Tokyo" if q.get("miles") else ""
            out.append((name, "Tsunami, Japan" if q["tsunami"] else "Earthquake in Japan", f"Magnitude {q['magnitude']:.1f}, {q['place']}{miles_}. {ago(q['time'], now).capitalize()}, {q['depth_mi']} miles down."
                        + (" There may be a tsunami." if q["tsunami"] else ""), "USGS", big, dict(level=min(max(round(q["magnitude"]) - 3, 2), 5),
                                                                                                                     rank=INFO if now - q["time"] > 6 * 3600 else EMERGENCY if big else NOTICE if q["magnitude"] >= some else INFO)))
    w, ours = (feeds.maybe("early_warning", sample) or {}).get("latest"), feeds.maybe("flying", sample) or {}
    jets = ours.get("business") or {}
    if w and now - w["time"] < JETS_FOR:                    # what the jets are doing, and not that it's the end: it's been wrong before
        said = f"Business jets worldwide: {w['words']}." if w["words"] else "Far more business jets than usual are in the air."
        out.append((f"jets{dt.date.fromtimestamp(w['time'])}", "The Jets Are Up", f"{said} Kyle McDonald\u2019s early warning says 5 out of 5. It may only be a holiday.", "Air Traffic", True,
                    dict(level=5, rank=EMERGENCY, kind="jets", sent=w["time"], link=w.get("link"))))
    elif jets.get("level") == 5:                            # our own count, which is what Early Warning shows. Once a day, however long it lasts
        more = f", {jets['over']:,.0f} more than usual" if jets.get("over") else ""
        out.append((f"jets{dt.date.today()}", "The Jets Are Up", f"{jets['now']:,} business jets are in the air worldwide{more}. That\u2019s 5 out of 5, the most in a year. It may only be a holiday.", "Air Traffic", True,
                    dict(level=5, rank=EMERGENCY, kind="jets")))
    waited = {f["callsign"] for f in (feeds.maybe("tracker", sample) or {}).get("flights", ())}
    for p in (feeds.maybe("squawks", sample) or {}).get("planes", ()):
        if p["flight"] in waited:                           # it has an alert of its own
            continue
        what = " ".join(p[k] for k in ("flight", "type") if p.get(k))
        out.append((f"{p['flight']}{p['squawk']}", SQUAWK.get(p["squawk"], "Emergency in the Air"),
                    f"{what or 'An airplane'} is squawking {p['squawk']}, {p['miles']:.0f} miles {compass(p['bearing_deg'])} of here"
                    + (f", at {p['altitude_ft']:,} feet." if p.get("altitude_ft") else "."), "Air Traffic", True, *{"7500": (dict(level=5, rank=EMERGENCY),), "7600": (dict(level=2, rank=INFO),)}.get(p["squawk"], (dict(level=4, rank=NOTICE),))))
    for a in (feeds.maybe("weather_alerts", sample) or {}).get("alerts", ()):
        out.append((f"{a['event']}{a['until']}", a["event"], tidy(a["words"]), "National Weather Service", serious(a),
                    dict(level=LEVELS.get(a.get("severity"), 3), sent=a.get("sent"), until=a.get("until"), whole=whole(a["words"]), link=address(a["words"]), rank=official(a), about=a["event"])))
    for a in (feeds.maybe("city_alerts", sample) or {}).get("alerts", ()):
        if serious(a) and a.get("category") != "Health" and not NOT_NEWS.search(a["headline"]):
            out.append((f"{a['headline']}{a['sent']}", a["headline"], tidy(a["words"]), "Notify NYC", True, dict(level=LEVELS.get(a.get("severity"), 4), about=a["headline"], sent=a["sent"], whole=whole(a["words"]), link=address(a["words"]),
                                                                                                rank=min(official(a), NOTICE if a.get("category") == "Transport" else EMERGENCY))))
    out += wins((feeds.maybe("tickets") or {}).get("tickets", ()) if not sample else (), now)
    ours = (feeds.maybe("tracker", sample) or {}).get("flights", ()) if not sample else ()                      # nobody's waiting for a made-up one
    if ours:
        ports = [s["code"] for f in ours for s in (f["from"], f["to"]) if s]
        out += flights(ours, now, {e["code"]: e["what"] for e in feeds.airport_delays(ports)})
    sun = feeds.maybe("aurora", sample)
    if sun and sun["kp"] >= 7:
        out.append((f"kp{int(sun['kp'])}{dt.date.today()}", "Magnetic Storm", f"The storm on the sun has reached {sun['kp']:.0f} out of 9. Look north tonight: New York may see the aurora.", "Space Weather", True, dict(level=min(int(sun["kp"]) - 4, 5), rank=NOTICE)))
    for s in (feeds.maybe("flashpoints", sample) or {}).get("spots", ()):
        if s.get("worth", 0) >= NERVOUS and s.get("papers", 0) >= AGREE and now - s["time"] < 86400:
            out.append((f"trouble{s['place']}{dt.date.fromtimestamp(s['time'])}", f"Trouble: {s['place']}", f"{s['title']}. {s['papers']} papers have it.", s["paper"], False,
                        dict(level=min(round(s["worth"] / 2.5), 5), rank=NOTICE, kind="trouble", about=f"trouble{s['place']}", sent=s["time"], at=(s["lat"], s["lon"]))))
    out += moves(now) if not sample else ()
    out += flyovers((feeds.maybe("iss_passes", sample) or {}).get("places", ()), now)
    return sorted(filter(fits, out), key=lambda b: (-b[5]["rank"], not b[4]))[:MOST]


def posted():
    """What's just been put on the Notice Board, in the same form. The urgent one is in bulletins()."""
    now = time.time()
    return [(f"notice{n['id']}", plain(n["title"]) or "Notice", plain(n["text"])[:300] or "It\u2019s on the Notice Board.", "ntfy", False,
             dict(level=2, rank=NOTICE if n["priority"] == 4 else INFO, kind="message", sent=n["sent"], icon=n.get("icon"), click=n.get("click"))) for n in feeds.notices() if n["priority"] < 5 and now - n["sent"] < FRESH]


def settings():
    """What can be chosen for all of it, with the right knob held down in Alerts."""
    return [prefs.Menu("rank", "Pop up", [EVERY[r] for r in RANKS], EVERY[NOTICE]),
            prefs.Slide("time", "", ("Short", "Medium", "Long"), "Medium", [f"{n} seconds" for n in STAYS])]


def popping():
    """The ones that are to pop up, the worst first."""
    least = next(r for r in RANKS if EVERY[r] == settings()[0].now("alert"))
    return sorted((b for b in bulletins() + posted() if b[5]["rank"] >= least), key=lambda b: -b[5]["rank"])


def hush(bulletin, hushed, now):
    """Somebody clicked Don't Show This Again. That one never pops up again, and for a day nothing else about the same thing does, unless it's worse. hushed: {id or subject: (until when, up to which rank)}"""
    more = bulletin[-1]
    return {k: v for k, v in hushed.items() if v[0] > now} | {bulletin[0]: (now + 30 * 86400, EMERGENCY)} | ({more["about"]: (now + 86400, more["rank"])} if more.get("about") else {})


def is_hushed(bulletin, hushed, now):
    more = bulletin[-1]
    return any(now < until and more["rank"] <= rank for until, rank in (hushed.get(k, (0, 0)) for k in (bulletin[0], more.get("about"))))


def stays(rank=INFO):
    """Seconds that one stays up. An emergency isn't to be missed, so it's always the longest."""
    if rank >= EMERGENCY:
        return STAYS[-1]
    slide = settings()[1]
    return STAYS[slide.choices.index(slide.now("alert"))]
