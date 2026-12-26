"""The Supreme Court: what it will hear next, what it's just decided, and what it's just agreed to hear. The dates and the decisions are the court's own.
Oyez has each case's question in plain English, and SCOTUSblog has what else happened this week."""
import datetime as dt
import html
import re
import time
import xml.etree.ElementTree as ET
import zlib
from email.utils import parsedate_to_datetime

import net
from feeds import Feed
from feeds.reading import text
from places import ZONE, today

COURT = "https://www.supremecourt.gov/"                     # its robots.txt asks for a second between pages, and to leave its RSS alone
CALENDAR = COURT + "oral_arguments/argument_calendars/MonthlyArgumentCal{:%B%Y}.pdf"
OPINIONS = COURT + "opinions/slipopinion/{}"
CASES = "https://api.oyez.org/cases?per_page=200&filter=term:{}"
NEWS = "https://www.scotusblog.com/feed/"
JUSTICES = {"R": "Roberts", "T": "Thomas", "A": "Alito", "SS": "Sotomayor", "EK": "Kagan", "NG": "Gorsuch", "BK": "Kavanaugh", "AB": "Barrett", "KJ": "Jackson"}      # and PC is all of them
NAMED = {"Jackson": "Joe Biden"}                            # Oyez doesn't say
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
AHEAD, RECENT, DAYS = 8, 5, 10                              # cases to come, decisions and new cases, and how old news can be
DETAILS = 2                                                 # cases to look up in full each time, ten seconds apart, as Oyez asks. They're kept
DID = re.compile(r"^(the )?(u\.?s\.? )?(supreme court|court|justices|scotus) (unanimously |again |partly |narrowly |temporarily )?(to (hear|decide|consider|review|take)|agree|add|allow|approve|back|block|bar|clear|declin|den[iy]|den|divid|dismiss|halt|hear|issue|lets?\b|limit|"
                 r"order|overrul|overturn|paus|reject|refus|releas|revers|reviv|rul|seek|send|sid|split|strik|strip|take|throw|toss|turn|uph|vacat|weigh)", re.I)
WAFFLE = re.compile(r"\?|^(why|how|what|when|who|a |an )|history|podcast|\bsays\b|opinion", re.I)


# -- the court's calendar, which only comes as a PDF ------------------------------

def pieces(pdf):
    """[(page, x, y, text)] of a PDF made by a word processor, as these are."""
    out, page = [], 0
    for m in re.finditer(rb"stream\r?\n", pdf):
        try:
            s = zlib.decompressobj().decompress(pdf[m.end():pdf.find(b"endstream", m.end())], 4_000_000)
        except zlib.error:
            continue
        if b" Tf" not in s:
            continue
        for x, y, shown in re.findall(rb"([\d.]+) ([\d.]+) Td (\[.*?\]TJ|\((?:\\.|[^\\)])*\) ?Tj)", s, re.S):
            words = b"".join(re.findall(rb"\(((?:\\.|[^\\)])*)\)", shown))
            words = re.sub(rb"\\([0-7]{3})", lambda q: bytes([int(q[1], 8) & 255]), words)
            out.append((page, float(x), float(y), re.sub(rb"\\(.)", rb"\1", words).decode("cp1252", "replace")))
    return out


def hearings(pdf, year):
    """[(date, docket)] in order, from a month's calendar. It has two columns, and each day's cases are under its heading."""
    lines = {}
    for _, x, y, words in pieces(pdf):
        lines.setdefault((x > 300, round(y)), []).append((x, words))
    out = []
    for column in (False, True):
        day = None
        for (_, y), parts in sorted(((k, v) for k, v in lines.items() if k[0] == column), key=lambda q: -q[0][1]):
            line = re.sub(r"\s+", " ", "".join(w for _, w in sorted(parts, key=lambda p: p[0]))).strip()
            if m := re.search(rf"day, ({MONTHS}) (\d+)", line):
                day = dt.datetime.strptime(f"{m[1]} {m[2]} {year}", "%B %d %Y").date()
            elif day and (m := re.match(r"(\d\d-\d+|\d\dA\d+)\b", line)):
                out.append((day, m[1]))
    return sorted(out, key=lambda q: q[0])


# -- the rest ----------------------------------------------------------------------

def decisions(page):
    """[(date, docket, name, who wrote it, what was held)], newest first."""
    out = []
    for row in re.findall(r"<tr.*?</tr>", page, re.S):
        cells = re.findall(r"<td.*?</td>", row, re.S)
        if len(cells) < 5:
            continue
        plain = [text(re.sub(r"<br ?/?>|</?div[^>]*>", " ", c)) for c in cells]
        held, name = re.search(r'title=["\'](.{30,}?)["\'](?=[\s>])', cells[3], re.S), re.search(r"<a[^>]*>(.*?)</a>", cells[3], re.S)
        if not re.fullmatch(r"\d+/\d+/\d+", plain[1]) or not name:
            continue
        who = plain[4]
        out.append(dict(date=str(dt.datetime.strptime(plain[1], "%m/%d/%y").date()), docket=plain[2], name=text(name[1]), by=JUSTICES.get(who), all=who == "PC", held=html.unescape(held[1]).strip() if held else ""))
    return out


def question(words):
    """Oyez starts all of them the same way."""
    words = re.sub(r"^A case in which the (Supreme )?Court (will (decide|determine|consider)|held|decided|ruled)\s*(that )?", "", text(words or "")).strip()
    return words[:1].upper() + words[1:] + "." * (words[-1:].isalnum())


def bench(case):
    """[(name, since what year, who appointed them)] of the justices who heard it, the longest there first after the chief."""
    out = []
    for m in ((case.get("heard_by") or [{}])[0] or {}).get("members") or ():
        role = next((r for r in reversed(m.get("roles") or []) if r and r.get("type") == "scotus_justice"), None)
        if role and not role.get("date_end"):
            out.append(dict(name=m["last_name"], since=dt.datetime.fromtimestamp(role["date_start"], ZONE).year, by=role.get("appointing_president") or NAMED.get(m["last_name"]), chief="Chief" in (role.get("role_title") or "")))
    return sorted(out, key=lambda j: (not j["chief"], j["since"])) if len(out) > 5 else []


def when(case, event):
    dates = next((t["dates"] for t in case.get("timeline") or [] if t and t["event"] == event and t.get("dates")), None)
    return dt.datetime.fromtimestamp(dates[0], ZONE).date() if dates else None


def happened(rss, now):
    """What the court did lately, in headlines."""
    out = []
    for item in ET.fromstring(rss).iter("item"):
        title, at = text(item.findtext("title") or ""), parsedate_to_datetime(item.findtext("pubDate")).timestamp()
        if now - at < DAYS * 86400 and DID.search(title) and not WAFFLE.search(title):
            out.append(dict(title=title, words=text(item.findtext("description") or "")[:400], time=round(at)))
    return out[:RECENT]


class Scotus(Feed):
    name, title, source = "scotus", "The Supreme Court", "supremecourt.gov, Oyez, SCOTUSblog"
    every, keep = 4 * 3600, 3 * 86400

    def _facts(self, store, cases):
        """What happened in each case, a couple of them at a time."""
        known, asked = store.cache("scotus") or {}, 0
        for c in cases:
            if c["docket"] not in known and asked < DETAILS and c.get("term"):
                time.sleep(10 if asked else 1)
                asked += 1
                try:
                    more = net.get_json(f"https://api.oyez.org/cases/{c['term']}/{c['docket']}")
                    known[c["docket"]] = text(more.get("facts_of_the_case") or "")[:2500]
                    if sitting := bench(more):
                        known["bench"] = sitting
                except (OSError, ValueError) as e:
                    print("scotus:", net.clean(e), flush=True)
            c["facts"] = known.get(c["docket"], "")
            c.pop("term", None)
        if asked:
            store.cache("scotus", known)
        return known.get("bench") or []

    def fetch(self, store, when_=None):
        day = today(when_)
        term = day.year - (day.month < 10)
        listed = [c for c in net.get_json(CASES.format(term), 40) if c.get("docket_number")]
        cases = {c["docket_number"].strip(): c for c in listed}
        case = lambda docket: dict(docket=docket, name=text(cases[docket]["name"]), question=question(cases[docket].get("description")), term=cases[docket]["term"])
        coming = []
        for k in range(4):                                  # this month and on: the calendars come out one at a time
            first = (day.replace(day=1) + dt.timedelta(31 * k)).replace(day=1)
            if first.month in (7, 8, 9) or len(coming) >= AHEAD:
                continue
            try:
                coming += [dict(case(d), date=str(on)) for on, d in hearings(net.get(CALENDAR.format(first), 30), first.year) if on >= day and d in cases]
            except net.Refused as e:
                if e.code != 404:
                    raise
            time.sleep(1)
        out = decisions(net.get(OPINIONS.format(term % 100), 30).decode("utf-8", "replace"))
        for d in out[:RECENT]:
            if d["docket"] in cases:
                d.update(question=question(cases[d["docket"]].get("description")), term=cases[d["docket"]]["term"], name=text(cases[d["docket"]]["name"]))
        new = sorted(((when(c, "Granted"), k) for k, c in cases.items() if when(c, "Granted") and not when(c, "Argued")), reverse=True)
        new = [dict(case(k), date=str(on)) for on, k in new if (day - on).days < 45][:RECENT]
        try:
            news = happened(net.get(NEWS, 30), when_ or time.time())
        except (OSError, ValueError, SyntaxError) as e:     # nice to have
            print("scotus: no news,", net.clean(e), flush=True)
            news = []
        coming, out = coming[:AHEAD], out[:RECENT]
        sitting = self._facts(store, out[:1] + coming + out[1:] + new)      # one that's been argued says who sat
        waiting = sum(1 for c in cases.values() if when(c, "Argued") and when(c, "Argued") <= day and not when(c, "Decided"))
        return dict(term=term, coming=coming, decided=out, granted=new, news=news, waiting=waiting, bench=sitting)

    def empty(self, data):
        return not (data["coming"] or data["decided"])


FEEDS = [Scotus()]
