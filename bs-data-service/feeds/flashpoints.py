"""Trouble spots: what happened in the last few days that should make somebody nervous, from the headlines of papers all over the world.

A headline counts if it names one of the places below and something that armed forces, or people with guns, did or are about to do. What it's worth is
  what was done (ACTS): a nuclear test is worth more than an exercise,
  who's in it: more if it's a country with nuclear weapons, and much more if it's two of them,
  how many were killed,
  how many papers have it, since one can be wrong,
  whether that's unusual. Forty headlines about Ukraine are a day like any other. Four about Chad aren't,
and less with every day that goes by. Opinions, lists, history, crime, sport, weather, and what somebody's buying don't count."""
import datetime as dt
import math
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime

import net
from feeds import Feed
from feeds.reading import text

# Not here, though they were tried: The Diplomat and Asia Times (essays, not events), Nikkei Asia (no dates, and it's business), and Yonhap, Kyodo, The Guardian and the Sudan Tribune, which don't let us.
PAPERS = (("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"), ("BBC", "https://feeds.bbci.co.uk/news/world/asia/rss.xml"), ("BBC", "https://feeds.bbci.co.uk/news/world/latin_america/rss.xml"),
          ("BBC", "https://feeds.bbci.co.uk/news/world/africa/rss.xml"), ("BBC", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml"),
          ("France 24", "https://www.france24.com/en/africa/rss"), ("France 24", "https://www.france24.com/en/americas/rss"), ("France 24", "https://www.france24.com/en/asia-pacific/rss"),
          ("France 24", "https://www.france24.com/en/middle-east/rss"), ("France 24", "https://www.france24.com/en/europe/rss"),
          ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"), ("Deutsche Welle", "https://rss.dw.com/rdf/rss-en-world"),
          ("Kyiv Independent", "https://kyivindependent.com/news-archive/rss/"), ("Africanews", "https://www.africanews.com/feed/rss"), ("Dawn", "https://www.dawn.com/feeds/world"),
          ("S. China Morning Post", "https://www.scmp.com/rss/91/feed"), ("Channel NewsAsia", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511"),
          ("Straits Times", "https://www.straitstimes.com/news/asia/rss.xml"), ("Focus Taiwan", "https://feeds.feedburner.com/rsscna/engnews"), ("NK News", "https://www.nknews.org/feed/"),
          ("The Irrawaddy", "https://www.irrawaddy.com/feed"), ("MercoPress", "https://en.mercopress.com/rss/"),
          ("The War Zone", "https://www.twz.com/feed"), ("USNI News", "https://news.usni.org/feed"), ("Defense News", "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml"),
          ("Defence Blog", "https://defence-blog.com/feed/"))

# The first that fits, so the particular ones are above the ones they'd be mistaken for: a missile over Finland is Russia's, too.
PLACES = (
    # Two countries at once, wherever it's likeliest
    ("Kashmir", 34, 75, "South Asia", r"kashmir.*(pakistan|line of control|india)|line of control|\bindian?\b.*\bpakistan|\bpakistani?\b.*\bindia\b"),
    ("Afghan Border", 33, 70, "South Asia", r"(afghan|taliban|kabul).*pakistan|pakistan.*(afghan|taliban|kabul)|khyber|\bkp\b"),
    ("Indo-China Border", 31, 79, "South Asia", r"\bindian?\b.*\b(china|chinese)\b.*(border|troops|ladakh)|ladakh|arunachal"),
    ("Thailand-Cambodia", 14, 103, "East Asia", r"(thai|bangkok).*cambodia|cambodia.*(thai|bangkok)"),
    ("Sudan-Ethiopia", 12.5, 36, "Africa", r"sudan.*ethiopia|ethiopia.*sudan"),
    ("Ethiopia-Eritrea", 14, 39, "Africa", r"eritrea|tigray|\bassab\b"),
    ("Eastern Congo", -2, 29, "Africa", r"\bm23\b|(rwanda|burundi).*congo|congo.*(rwanda|burundi)|\bgoma\b|uvira|bukavu"),
    ("Guyana", 6, -60, "Americas", r"guyana|essequibo"),
    ("Armenia-Azerbaijan", 40, 46, "Europe", r"armenia|azerbaijan|nagorno"),
    ("Kosovo", 42.6, 21, "Europe", r"kosovo|serbia|bosnia"),
    ("Aegean", 37, 26, "Europe", r"(greece|greek|cyprus).*(turk)|turk.*(greece|greek|cyprus)"),
    # Seas and straits
    ("Taiwan Strait", 24, 121, "East Asia", r"\btaiwan|kinmen|matsu islands"),
    ("South China Sea", 13, 115, "East Asia", r"south china sea|scarborough|spratly|paracel|second thomas|(philippine|manila).*(china|chinese|beijing)|(china|chinese|beijing).*(philippine|manila)"),
    ("East China Sea", 28, 125, "East Asia", r"east china sea|senkaku|diaoyu|(japan|tokyo).*(chinese|pla|beijing).*(ship|jet|bomber|carrier|coast guard|navy|drone|incursion)|(chinese|pla\b).*(ship|jet|bomber|carrier|coast guard|navy|drone|incursion).*japan"),
    ("Strait of Hormuz", 26.5, 56, "Middle East", r"hormuz|gulf of oman"),
    ("Red Sea", 16, 41, "Middle East", r"red sea|bab el.mandeb|gulf of aden"),
    ("Black Sea", 44, 34, "Europe", r"black sea|crimea|kerch|sevastopol"),
    ("Baltic Sea", 57.5, 20, "Europe", r"\bbaltic|estonia|latvia|lithuania|kaliningrad|gotland"),
    ("The Arctic", 75, 40, "Europe", r"\barctic|barents|greenland|svalbard"),
    ("Caribbean", 15, -73, "Americas", r"caribbean|drug boat|puerto rico"),
    # And countries
    ("Finland", 61.5, 27.5, "Europe", r"finland|finnish|finns|helsinki"),
    ("Poland", 52, 20, "Europe", r"\bpoland|\bpolish|warsaw"),
    ("Romania", 45, 28, "Europe", r"romania|moldova|transnistria"),
    ("Belarus", 53, 28, "Europe", r"belarus|minsk"),
    ("Cuba", 21.8, -79, "Americas", r"\bcuba|havana|guantanamo"),
    ("Venezuela", 10.5, -66, "Americas", r"venezuela|caracas|maduro"),
    ("Haiti", 18.6, -72.3, "Americas", r"haiti|port-au-prince"),
    ("Colombia", 4, -73, "Americas", r"colombia|bogot|\bfarc\b|\beln\b"),
    ("Ecuador", -1.5, -78.5, "Americas", r"ecuador"),
    ("Mexico", 23, -102, "Americas", r"mexic"),
    ("Peru", -10, -75, "Americas", r"\bperu"),
    ("Bolivia", -17, -65, "Americas", r"bolivia"),
    ("Falklands", -51.7, -59, "Americas", r"falkland|malvinas"),
    ("North Korea", 40, 127, "East Asia", r"north korea|pyongyang|kim jong|\bdmz\b|inter-korean"),
    ("South Korea", 37, 127.5, "East Asia", r"south korea|\bseoul\b"),
    ("Myanmar", 21, 96, "East Asia", r"myanmar|rohingya|arakan|(chin|shan|kachin|karen|rakhine) state"),
    ("Bangladesh", 24, 90, "South Asia", r"bangladesh|dhaka|hasina"),
    ("Pakistan", 30, 69, "South Asia", r"pakistan|baloch|islamabad|karachi"),
    ("Afghanistan", 34, 66, "South Asia", r"afghan|taliban|kabul"),
    ("Saudi Arabia", 24, 45, "Middle East", r"saudi|riyadh"),
    ("Iran", 33, 53, "Middle East", r"\biran\b|\biran.s\b|iranian|tehran|persian gulf|natanz|fordow"),
    ("Iraq", 33, 44, "Middle East", r"\biraqi?\b|baghdad|\berbil"),
    ("Yemen", 15, 45, "Middle East", r"houthi|yemen|sanaa"),
    ("Lebanon", 33.8, 35.8, "Middle East", r"leban|hezbollah|beirut"),
    ("Gaza", 31.4, 34.4, "Middle East", r"\bgaza|hamas\b"),
    ("Syria", 35, 38, "Middle East", r"\bsyria|damascus|aleppo"),
    ("Israel", 31.8, 35, "Middle East", r"israel|west bank|\bidf\b|tel aviv|jerusalem"),
    ("Libya", 30, 17, "Africa", r"libya|tripoli|haftar|benghazi"),
    ("South Sudan", 7, 30, "Africa", r"south sudan|juba\b"),
    ("Sudan", 15, 30, "Africa", r"\bsudan|khartoum|el.?fasher|darfur|kordofan|\brsf\b"),
    ("Somalia", 5, 46, "Africa", r"somali|mogadishu|al.shabaa?b"),
    ("Lake Chad", 13, 15, "Africa", r"\bchad|boko haram|iswap"),
    ("Nigeria", 9, 8, "Africa", r"nigerian?\b|\babuja|plateau state"),
    ("Mali", 17, -4, "Africa", r"\bmali\b|malian|bamako|\bjnim\b"),
    ("Burkina Faso", 12, -2, "Africa", r"burkina"),
    ("Niger", 17, 9, "Africa", r"\bniger\b|niamey"),
    ("Mozambique", -12.5, 39, "Africa", r"mozambi|cabo delgado"),
    ("Eastern Congo", -2, 29, "Africa", r"\bcongo|\bdrc\b|kinshasa"),
    ("Ethiopia", 9, 39, "Africa", r"ethiopia|amhara|addis"),
    ("Uganda", 1, 32, "Africa", r"uganda"),
    ("Ukraine", 49, 32, "Europe", r"ukrain|kyiv|kharkiv|odesa|kherson|zaporizhzhia|donetsk|zelensk|dnipro|lviv"),
    ("Russia", 55.7, 37.6, "Europe", r"russia|moscow|kremlin|putin|belgorod|kursk"),
    ("China", 36, 108, "East Asia", r"\bpla\b|people.s liberation army|\b(chinese|china.s) (navy|fleet|carrier|warship|destroyer|coast guard|jet|bomber|military|army)"),
)
PLACES = [(name, lat, lon, region, re.compile(what, re.I)) for name, lat, lon, region, what in PLACES]

# What was done, and what that's worth. A headline gets the most of any that fit.
ACTS = [(points, re.compile(what, re.I)) for points, what in (
    (8, r"nuclear (test|strike|weapon used|alert|attack|detonat)|declares? war|declaration of war|\barticle (4|5|four|five)\b|tactical nuclear|atomic bomb"),
    (6, r"\binvad(es?|ed|ing)\b|\binvasion (begins|under ?way|force)|(?<!failed )(?<!\d{4} )\bcoup\b(?!.{0,20}(plot|leader|trial|anniv))|martial law|shot down|shoots? down|downs? (a |an )?\w* ?(jet|plane|drone|bomber|missile)|assassinat|general mobili[sz]ation|"
        r"reactor (hit|struck|damaged)|nuclear (plant|site|facility) (hit|struck|attack|shell)"),
    (5, r"ballistic missile|cruise missile|hypersonic|air ?space (viol|clos|incursion)|(viol|clos|enter)\w* .{0,30}air ?space|blockad|seiz\w+ .{0,30}(ship|tanker|vessel|boat|town|city|base|capital)|"
        r"(ship|tanker|vessel|warship)s? .{0,30}(seized|sunk|hit|attack|struck|caught fire|mine)|\b(sinks?|sunk|sank)\b|\b(war)?(ship|plane)s\b .{0,20}(circl|encircl|surround)|\bwarships?\b.{0,40}\b(off|near|spotted|coast|enter)|military (action|intervention)|"
        r"(cable|pipeline)s? .{0,20}(cut|sever|sabotag|damaged|blast)|sabotage|scrambl\w+|intercept\w*|evacuat\w+ .{0,20}(embass|citizens|nationals)|embass\w+ .{0,20}(evacuat|clos|storm)|state of emergency|reserves? called up|ultimatum"),
    (4, r"\bclash\w*|air ?strikes?|air raid|\bstrikes? (on|kills?|hits?|in|near|across|against)|missile|recaptur|captur\w+|overrun|\boffensive\b|ambush|raid(s|ed)? .{0,40}(post|base|border|camp)|shell(s|ed|ing)\b|bombard|bombing|suicide bomb|"
        r"drone (strike|attack)|attack\w* .{0,30}(kill|soldier|troops|army|base|port|airport)|kills? .{0,20}(soldier|troops|civilian|people)|(army|troops|rebels?|militants?|gunmen|armed men|jihadists?) .{0,30}(kill|attack|storm|seize)|massacre|fires? (on|at)\b|landmine|"
        r"killed (by|in) .{0,25}(armed|gunmen|attack|strike|militant|rebel|ambush|bomb|soldier|troops)"),
    (3, r"\battack|\bstrikes?\b|struck|\bdrones?\b|incursion|cease.?fire (broken|collapse|violat|ends)|truce (ends|broken|collapse|violat)|violations? as|violates?|mobili[sz]|troops|fighter jets?|bomber|spy plane|submarine|carrier|"
        r"provocation|\bunrest\b|uprising|insurgen|war ?games|live.fire|deploy\w*"),
    (2, r"(military|naval|joint|navy) (drill|exercise)s?|exercises? near|\bwarn(s|ed)?\b|threat\w*|vows? to (respond|retaliate)|retaliat|navy|naval|coast guard|patrol|tension|territorial claim|soldiers|militia"))]
NEEDS_ARMS = re.compile(r"military|army|navy|naval|troops|soldier|warship|missile|drone|jet|bomb|air ?strike|\bstrikes?\b|houthi|hezbollah|hamas|rebel|militant|militia|gunmen|armed|jihad|border|forces|nuclear|war\b|coup|clash|"
                        r"attack|shot down|shoots? down|downs?\b|ambush|blockade|invasion|invad|air ?space|coast guard|submarine|tanker|sabotage|martial law|unrest|intercept|boko haram|m23|rsf|ceasefire|truce|shell|raid|kill|mobili|carrier|fleet|recaptur|overrun|offensive|landmine|provocation|territor|assassin", re.I)
# Good news, or at least not new
CALM = re.compile(r"no (immediate )?plans?|denie[sd]|\bpeace (talks|deal|conference|process|plan)|(truce|cease.?fire) (holds|extended|begins|agreed)|truce holds|declares? .{0,20}cease.?fire|talks\b|reopen|\breturn(s|ed)? home|de-?escalat|"
                  r"pull(s|ed)? (out|back)|withdraw|freed\b|frees\b|released?\b|restarts|resumes (talks|flights|ties|service)|pardon|reset (ties|relations)|security improves|reducing tensions|rallies behind|condolence", re.I)
# Somebody talking, which is worth a little less than something happening
TALK = re.compile(r"lawmakers|\burges?\b|\bwarn(s|ed|ing)?\b|weigh\w*|refus\w*|\bvows?\b|calls (for|on)|accus\w*|trade blame|threat\w*|condemn\w*", re.I)
# Never news
NOT = re.compile(r"\?|^(why|how|what|where|when|who|inside|can|could|will|is|are|should|the (rise|making|story))\b|\b(why|how) |in review|most-clicked|report to congress|\btracker\b|\bpulse\b|has lost [\d,]+ troops|"
                 r"opinion|commentary|analysis|analysts?\b|podcast|\bvideo|\bwatch:|\blive\b|here (are|is)|fact.?check|explain|interview|documentary|in pictures|photos|headline news|year in|\b2026:|: 2026|\bin 20[12]\d\b|years? (after|since|ago|later|on)\b|"
                 r"annivers|monument|museum|medieval|archaeolog|\bmarks? \d|\btop \d+|\d+ (things|ways)|\bbooks?\b|crypto|\bfilm|\bmovie|box office|football|soccer|cricket|\bcup\b|olympic|athlet|\bgames\b|marathon|\bski\b|"
                 r"trade (war|truce|deal|gap)|price war|war on (drugs|crime|scams)|glimpse|bunker talk|\bmisses\b|recipe|memoir|obituary|as early as|coverage|bureau", re.I)
# Not our kind of news, unless it's as bad as an invasion
OTHER = re.compile(r"workers|\bunions?\b|walkout|general strike|strike over|\bpay\b|\bcontract\b|budget|centur(y|ies)|histor|\bai\b|chip|tariff|\bmarkets?\b|stocks?\b|shares\b|economy|economic|gdp|\bloan|\binvest(s|ed|ing|ors?|ments?)?\b|\btax|"
                   r"cartel|scam|trafficking|drug.carrying|robber|gang\b|police (kill|shoot|probe|say)|by police|murder|court|\btrial\b|sentenced|convict|jail|lawsuit|legal action|graft|corruption|"
                   r"landslide|mudslide|flood|earthquake|quake|avalanche|snow|storm(s|y)?\b|typhoon|wildfire|heat ?wave|lightning|el ni.o|weather|ebola|virus|outbreak|cancer|coal mine|derail|crash|retirement home|"
                   r"resort|tourism|tourist|santa|celebrat|sworn in|\bkeel\b|\bmou\b|vote of confidence|widow|would be|designed|unveils?|displays?\b|eyes\b|orders? .{0,20}(jets?|tanks?|ships?)|purchas|procure|\bbuys?\b|buying|to buy|"
                   r"signs? .{0,20}deal|sale of|sells?\b|begin(s)? work|seeks us|starlink|satellite|orbit|hiking|grotto|pharaoh|poll\b|refugee|migrant|asylum|deport|displace|humanitarian|human rights|probe of|donat|robot|sea trial|revives|"
                   r"prototype|next-gen|homegrown|new (missile|drone|tank|ship|radar)|(army|navy|air force|pentagon) wants|\bsays? sorry|admits|resign|appoint|elected|election|parliament|cabinet|funeral", re.I)
POWERS = {"US": r"\bU\.?S\.?\b|america|trump|pentagon|washington", "Russia": r"russia|moscow|kremlin|putin", "China": r"\bchina|chinese|beijing|\bpla\b", "NATO": r"\bnato\b|finland|poland|polish|romania|estonia|latvia|lithuania",
          "India": r"\bindian?\b(?!n ocean)", "Pakistan": r"pakistan", "North Korea": r"north korea|pyongyang|kim jong", "Israel": r"israel", "Iran": r"\biran"}
POWERS = {k: re.compile(v, re.I if k != "US" else 0) if k != "US" else re.compile(r"\bU\.?S\.?\b|America|Trump|Pentagon|Washington") for k, v in POWERS.items()}
# Pairs that would drag everybody else in
DIRE = [{"US", "Russia"}, {"US", "China"}, {"Russia", "NATO"}, {"India", "Pakistan"}, {"India", "China"}, {"US", "North Korea"}, {"Israel", "Iran"}, {"US", "Iran"}]
NUMBERS = dict(dozens=30, scores=40, hundreds=200, thousands=2000)
KILLED = re.compile(r"(?:kill(?:s|ed|ing)?|dead|deaths?|toll)\D{0,25}?\b(\d[\d,]*|dozens|scores|hundreds|thousands)|\b(\d[\d,]*|dozens|scores|hundreds|thousands)\b(?: [\w-]+){0,4} (?:killed|dead|die)", re.I)

OLDEST, MOST, COOLS = 4 * 86400, 10, 1.2                    # seconds, how many places, and how much a day takes off what it's worth
LEAST = 2.4                                                 # what's worth less than that isn't worth worrying about
SAME = 2 * 86400                                            # papers that have a place in the news within this of each other mean the same trouble
EACH, CROWD = 2, 1.5                                        # after so many places in one part of the world, what each one more there has to beat the others by
DREADFUL = 6                                                # what the worst acts are worth, the ones that count whatever else is in the headline
MEMORY = 21                                                 # days of headlines to compare with


def place(title):
    """The place a headline is about, if it's about trouble there: (name, lat, lon, region). Otherwise None."""
    done = act(title)
    if not done or NOT.search(title) or done < DREADFUL and OTHER.search(title) or not NEEDS_ARMS.search(title):
        return None
    return next((spot for *spot, what in PLACES if what.search(title)), None)


def act(title):
    return max((points for points, what in ACTS if what.search(title)), default=0)


def killed(title):
    n = 0
    for m in KILLED.finditer(title):
        v = (m[1] or m[2]).lower().replace(",", "")
        v = NUMBERS.get(v) or int(v)
        if not 1900 < v < 2100:                             # that's a year
            n = max(n, v)
    return n


def worth(title, age=0):
    """How nervous one headline ought to make somebody."""
    who = {k for k, what in POWERS.items() if what.search(title)}
    big = 2 if any(pair <= who for pair in DIRE) else .7 if who else 0
    return act(title) + big + min(math.log10(1 + killed(title)) * 1.1, 2.5) - 4 * bool(CALM.search(title)) - .8 * bool(TALK.search(title)) - COOLS * age / 86400


def unusual(place, counts, day):
    """Up to 2 for a place that's in the news far more than it has been, and less than nothing for one that always is."""
    past = [counts.get(str(day - dt.timedelta(k)), {}).get(place, 0) for k in range(2, MEMORY) if str(day - dt.timedelta(k)) in counts]
    if len(past) < 5:
        return 0
    lately = max(counts.get(str(day - dt.timedelta(k)), {}).get(place, 0) for k in (0, 1))
    return min(max(1.2 * math.log2((lately + 1) / (sum(past) / len(past) + 1)), -1.5), 2)


def pick(stories, now, counts=None):
    """The story for each place, the most worrying first, but not all from one part of the world."""
    there = {}
    for s in stories:
        if not -3600 < now - s["time"] < OLDEST or not (spot := place(s["title"])):
            continue
        there.setdefault(spot[0], []).append(dict(s, place=spot[0], lat=spot[1], lon=spot[2], region=spot[3], worth=worth(s["title"], now - s["time"])))
    out, day = [], dt.datetime.fromtimestamp(now, dt.timezone.utc).date()
    for name, them in there.items():
        best = max(them, key=lambda s: s["worth"])
        papers = {s["paper"] for s in them if abs(s["time"] - best["time"]) < SAME}
        score = best["worth"] + min(.7 * (len(papers) - 1), 2.1) + (unusual(name, counts, day) if counts else 0)
        if score >= LEAST:
            out.append(dict(best, papers=len(papers), worth=round(score, 1)))
    chosen, seen = [], {}
    while out and len(chosen) < MOST:
        s = max(out, key=lambda s: s["worth"] - CROWD * max(seen.get(s["region"], 0) - EACH + 1, 0))
        out.remove(s)
        chosen.append(s)
        seen[s["region"]] = seen.get(s["region"], 0) + 1
    return chosen


def read(rss, paper):
    out = []
    for item in ET.fromstring(rss).iter():
        if item.tag.rpartition("}")[2] != "item":           # one of them's in the older RSS, with namespaces
            continue
        has = {e.tag.rpartition("}")[2]: e.text for e in item}
        when, title = has.get("pubDate") or has.get("date"), text(has.get("title") or "")
        if when and title:
            try:
                at = (dt.datetime.fromisoformat(when) if re.match(r"\d{4}-", when) else parsedate_to_datetime(when.strip()))
                at = (at if at.tzinfo else at.replace(tzinfo=dt.timezone.utc)).timestamp()
            except ValueError:
                continue
            out.append(dict(title=re.sub(r" \(updated\)$|: what we know( so far)?$", "", title, flags=re.I), words=text(has.get("description") or "")[:300], paper=paper, time=round(at)))
    return out


def remember(counts, stories, now):
    """How many different headlines each place had, day by day."""
    per = {}
    for s in {s["title"]: s for s in stories}.values():
        if spot := place(s["title"]):
            day = str(dt.datetime.fromtimestamp(s["time"], dt.timezone.utc).date())
            per.setdefault(day, {}).setdefault(spot[0], []).append(s)
    today = dt.datetime.fromtimestamp(now, dt.timezone.utc).date()
    for day, places in per.items():
        if 0 <= (today - dt.date.fromisoformat(day)).days <= 2:                    # further back, a feed only has some of them
            kept = counts.setdefault(day, {})
            for name, them in places.items():
                kept[name] = max(kept.get(name, 0), len(them))
    counts.setdefault(str(today), {})
    return {d: v for d, v in counts.items() if (today - dt.date.fromisoformat(d)).days < MEMORY}


class Flashpoints(Feed):
    name, title, source = "flashpoints", "Trouble spots", f"{len({p for p, _ in PAPERS})} papers"
    every, keep, gap = 1800, 12 * 3600, 300

    @staticmethod
    def _paper(paper, address):
        try:
            return read(net.get(address, 25), paper)
        except (OSError, ValueError, SyntaxError) as e:     # a ParseError is a SyntaxError
            print(f"flashpoints: nothing from {paper}:", net.clean(e), flush=True)
            return e

    def fetch(self, store, when=None):
        with ThreadPoolExecutor(5) as pool:                 # one that's down doesn't take the rest with it
            found = list(pool.map(lambda p: self._paper(*p), PAPERS))
        stories = [s for f in found if isinstance(f, list) for s in f]
        if not stories:
            raise next((f for f in found if isinstance(f, Exception)), None) or ValueError("no headlines")
        now = time.time()
        counts = remember((store.cache("flashpoints") if store else None) or {}, stories, now)
        if store:
            store.cache("flashpoints", counts)
        return dict(spots=pick(stories, now, counts))

    def empty(self, data):
        return not data["spots"]


FEEDS = [Flashpoints()]
