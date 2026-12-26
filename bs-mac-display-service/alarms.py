"""What's worth interrupting for, and how it's put. All the rules are here: the feeds only pass on what the weather service, the city and the rest
said, with their own words for how bad it is. scenes/alert.py draws it, and show.py decides when it comes up.

The rules come from andysbullshitdisplay, where these same things interrupt."""
import datetime as dt
import re
import time

import feeds
from paint import ago, plain
from places import compass

MOST = 4                                                    # alerts at once
NOT_NEWS = re.compile(r"restor|resum|reopen|delays|closure|parking|update|test\b|drill|exercise|ended|cancel|vulnerable", re.I)       # sent as emergencies all the same
SQUAWK = {"7500": "Hijack Code", "7600": "Lost Radio", "7700": "Emergency in the Air"}
JETS_FOR = 2 * 3600                                         # seconds that a warning about the jets is news
JAPAN = 24, 46, 122, 149                                    # south, north, west, east
# Magnitudes: worth a mention, and critical, within 300 km of Tokyo and then anywhere in Japan
QUAKES = (("tokyo_quakes", 4.5, 5.5), ("quakes", 6.5, 6.5))
LEVELS = dict(Minor=1, Moderate=2, Severe=4, Extreme=5)


def serious(alert):
    """By its official severity and urgency. Leaves out only what's known to be minor, so one with a blank still gets through."""
    severity, urgency = alert.get("severity"), alert.get("urgency")
    low = severity == "Minor" or (severity == "Moderate" and urgency != "Immediate")
    return not low and urgency not in ("Future", "Past")


def whole(text):
    """All of a message, for its details: only without the links, and with its headings as words, each on a line of its own."""
    text = re.sub(r"\*\s*([A-Z ]+)\.\.\.", lambda m: "\0" + m[1].capitalize() + ": ", plain(text).split(" To view this message")[0])
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+", " ", text)).replace(" \0", "\n").replace("\0", "").strip()
    return text if text[-1:] in ".!?)" or " " not in text else text.rsplit(" ", 1)[0].rstrip(",;:") + "..."      # it came cut short


def tidy(text):
    """A message without the parts for machines, translators and lawyers."""
    text = plain(text)
    text = re.sub(r"Notification issued [\d/-]+ at [\d:]+ [AP]M\.\s*", "", text).split(" To view this message")[0]
    text = re.sub(r"\*\s*(?:WHERE|WHEN)\.\.\..*?(?=\* [A-Z]+\.\.\.|$)", "", text)
    text = re.sub(r"\*\s*[A-Z ]+\.\.\.", "", text)
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+| - ", " ", text)).strip()
    short = text[:300]                                       # whole sentences, few enough for big type
    return short[:short.rfind(". ") + 1] or text if len(text) > 300 else text


def bulletins(sample=False):
    """[(id, headline, words, from whom, is it serious?, more)], the worst first.

    more: level, 1 to 5; critical, if it can't wait; and perhaps sent, until and kind, which picks the picture."""
    out, now = [], time.time()
    m = (feeds.maybe("message", sample) or {}).get("urgent")
    if m and now < m["until"]:
        out.append((f"message{m['sent']}", plain(m["title"]) or "Urgent", plain(m["text"])[:300] or "(Something a 1984 Mac can\u2019t say.)", "ntfy", True,
                    dict(level=5, critical=True, kind="message", sent=m.get("sent"), whole=plain(m["text"]), icon=m.get("icon"))))
    seen = set()
    for feed, enough, major in QUAKES:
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
                        + (" There may be a tsunami." if q["tsunami"] else ""), "USGS", big, dict(level=min(max(round(q["magnitude"]) - 3, 2), 5), critical=big and now - q["time"] < 6 * 3600)))
    w, ours = (feeds.maybe("early_warning", sample) or {}).get("latest"), feeds.maybe("flying", sample) or {}
    jets = ours.get("business") or {}
    if w and now - w["time"] < JETS_FOR:                    # what the jets are doing, and not that it's the end: it's been wrong before
        said = f"Business jets worldwide: {w['words']}." if w["words"] else "Far more business jets than usual are in the air."
        out.append((f"jets{dt.date.fromtimestamp(w['time'])}", "The Jets Are Up", f"{said} Kyle McDonald\u2019s early warning says 5 out of 5. It may only be a holiday.", "Air Traffic", True,
                    dict(level=5, critical=True, kind="jets", sent=w["time"])))
    elif jets.get("level") == 5:                            # our own count, which is what Early Warning shows. Once a day, however long it lasts
        more = f", {jets['over']:,.0f} more than usual" if jets.get("over") else ""
        out.append((f"jets{dt.date.today()}", "The Jets Are Up", f"{jets['now']:,} business jets are in the air worldwide{more}. That\u2019s 5 out of 5, the most in a year. It may only be a holiday.", "Air Traffic", True,
                    dict(level=5, critical=True, kind="jets")))
    for p in (feeds.maybe("squawks", sample) or {}).get("planes", ()):
        what = " ".join(p[k] for k in ("flight", "type") if p.get(k))
        out.append((f"{p['flight']}{p['squawk']}", SQUAWK.get(p["squawk"], "Emergency in the Air"),
                    f"{what or 'An airplane'} is squawking {p['squawk']}, {p['miles']:.0f} miles {compass(p['bearing_deg'])} of here"
                    + (f", at {p['altitude_ft']:,} feet." if p.get("altitude_ft") else "."), "Air Traffic", True, dict(level=5 if p["squawk"] == "7500" else 4, critical=True)))
    for a in (feeds.maybe("weather_alerts", sample) or {}).get("alerts", ()):
        out.append((f"{a['event']}{a['until']}", a["event"], tidy(a["words"]), "National Weather Service", serious(a),
                    dict(level=LEVELS.get(a.get("severity"), 3), sent=a.get("sent"), until=a.get("until"), whole=whole(a["words"]), critical=serious(a) and a.get("severity") != "Moderate")))
    for a in (feeds.maybe("city_alerts", sample) or {}).get("alerts", ()):
        if serious(a) and a.get("category") != "Health" and not NOT_NEWS.search(a["headline"]):
            out.append((f"{a['headline']}{a['sent']}", a["headline"], tidy(a["words"]), "Notify NYC", True, dict(level=LEVELS.get(a.get("severity"), 4), sent=a["sent"], whole=whole(a["words"]),
                                                                                                critical=a.get("severity") != "Moderate" and a.get("category") != "Transport")))
    sun = feeds.maybe("aurora", sample)
    if sun and sun["kp"] >= 7:
        out.append((f"kp{int(sun['kp'])}{dt.date.today()}", "Magnetic Storm", f"The storm on the sun has reached {sun['kp']:.0f} out of 9. Look north tonight: New York may see the aurora.", "Space Weather", True, dict(level=min(int(sun["kp"]) - 4, 5), critical=True)))
    return sorted(out, key=lambda b: (not b[5].get("critical"), not b[4]))[:MOST]


def critical():
    """The critical ones, the worst first."""
    return [b for b in bulletins() if b[5].get("critical")]
