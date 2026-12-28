"""The names of the city's traffic cameras, as somebody would say them. The city's own are a mixture of street corners and what an engineer wrote on a drawing:
"C2-BQE-02_WB_at_Union_St-Ex26" is the BQE at Union St, and "Sands St @ Jay St - quad - ptz - 149.26" is Sands St at Jay St."""
import re

ROADS = dict(SIE="Staten Island Expwy", WSE="West Shore Expwy", MDE="Major Deegan Expwy", BRE="Bruckner Expwy", CBE="Cross Bronx Expwy", CBX="Cross Bronx Expwy", GE="Gowanus Expwy", PE="Prospect Expwy", GCP="Grand Central Pkwy",
             MLK="MLK Expwy", VWE="Van Wyck Expwy", TNE="Throgs Neck Expwy", KWV="Korean War Vets Pkwy", WST="West St", BRP="Bronx River Pkwy", SHE="Sheridan Blvd", CVE="Clearview Expwy")
BRIDGES = dict(BB="Brooklyn Bridge", WBB="Williamsburg Bridge", MHB="Manhattan Bridge", QBB="Queensboro Bridge")
SHORT = dict(Avenue="Ave", Av="Ave", Street="St", Boulevard="Blvd", Parkway="Pkwy", Road="Rd", Drive="Dr", Expy="Expwy", Exwy="Expwy", Expressway="Expwy", Turnpike="Tpke", Highway="Hwy", Allan="Allen", Hutchhinson="Hutchinson",
             Moshulu="Mosholu", Sapn="Span", Sapan="Span", Colonade="Colonnade", Hyland="Hylan", Rvr="River", Twr="Tower", Bklyn="Brooklyn", Brklyn="Brooklyn", BRK="Brooklyn", Manh="Manhattan", Mahn="Manhattan", Anch="Anchorage", Furmn="Furman",
             Concrse="Concourse", Edwrd="Edward", Crry="Curry", Frsh="Fresh", Crk="Creek", Bloomngdale="Bloomingdale", Twn="Town", Brx="Bronx", Tun="Tunnel", Qns="Queens", Dekalb="DeKalb", Ped="Pedestrian", Walk="Walk", Entr="Entrance", Ent="Entrance", ENT="Entrance",
             Jt="Joint", Parson="Parsons", Jct="Junction", Bet="Between", Btwn="Between", Rt="Route", Intr="Interchange", Amst="Amsterdam", Br="Bridge", Bl="Blvd", Cr="Circle", Pk="Park", Mtrpolitan="Metropolitan", Stewrt="Stewart", Kosc="& Kosciuszko",
             Vrrazano="& Verrazzano", Hamltn="Hamilton", Tyrllan="Tyrellan", Outrbr="& Outerbridge", Walkr="Walker", QnCnt="Queens Center", CBX="Cross Bronx", Hutch="& Hutchinson", SIE="Staten Island Expwy", WSE="West Shore Expwy", QMT="Midtown Tunnel",
             CPN="Central Park North", CPW="Central Park West", QBB="Queensboro Bridge", UL="", MLK="MLK Expwy", Audobon="Audubon", Sheridian="Sheridan", Delancy="Delancey", Drumgoogle="Drumgoole", Christies="Chrystie", Lafeyette="Lafayette", Erickson="Ericsson",
             Cortland="Cortlandt", Malcom="Malcolm", Cater="Carter", Hanger="Hangar", Boscobe="Boscobel", Verrazano="Verrazzano", Narrow="Narrows", Terr="Terrace", Midspan="Middle", Sur="", NSR="", EB="", WB="", NB="", SB="", Med="", Ctr="", Cntr="")
KEPT = {"FDR", "BQE", "LIE", "GCP", "GWB", "JFK", "NYC", "LGA", "9A", "II", "III", "BBT", "BRT"}
SMALL = {"and", "of", "to", "from", "the", "at", "between", "south", "north", "west", "east", "above", "before", "bound", "ramp", "exit", "entrance", "in", "on"}
KIND = r"(?:st|street|ave?|avenue|rd|road|dr|drive|pl|place|ln|lane)\b"


def ordinal(n):
    return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _word(w):
    """One word, spelled and capitalized as on a street sign."""
    bare = w.strip(".")
    if bare.upper() in KEPT:
        return bare.upper()
    if m := re.fullmatch(r"(\d+)(st|nd|rd|th)", bare, re.I):
        return ordinal(int(m[1]))
    for one in (bare, bare.capitalize()):
        if one in SHORT:
            return SHORT[one]
    if bare.lower() in SMALL and bare != bare.capitalize():
        return bare.lower()
    if len(bare) < 2 or not (bare.isupper() or bare.islower()):
        return bare
    return bare.capitalize()


def tidy(text):
    """Part of a name: one street, most of the time."""
    text = re.sub(r"\([^)]*\)|\b[NSEW]/B\b|\b[NS]B\b|\b(?:[NSEW] )?S/R\b|\b[NSEW] SR\b", " ", text)
    text = re.sub(r"^B (?=\d+ St|Mott)", "Beach ", text.strip()).replace("Beach Mott", "Mott")
    text = re.sub(r"(?<=\d)(?=(?:Ave?|St)\b)|(?<=\b[EW])(?=\d)", " ", text)
    text = re.sub(r"\s*/\s*", " / ", text)
    text = re.sub(rf"\b(\d+)(?=\s+{KIND})", lambda m: ordinal(int(m[1])), text, flags=re.I)
    return " ".join(filter(None, (_word(w) for w in text.split()))).strip(" -,/").replace("Expwy Expwy", "Expwy").replace("Under Cliff", "Undercliff").replace("Vander Voort", "Vandervoort")


def called(name):
    """What to call a camera, from the city's name for it."""
    name = " ".join(name.split())
    if m := re.match(r"C\d-(\w+?)-\w+?[-_ ]", name):        # a highway
        place = re.sub(r"[-_ ]+E[xX](?=[\d-])[-\w]*$", "", name[m.end():].replace(".", ". ")).replace("_", " ")
        place = re.sub(r"^\W*(?:(?:[NSEW]B|[NSEWM]|Cntr|Ctr|Med)\b[- ]*)+", "", place)
        between = re.match(r"(?:Btwn|Bet)\b", place)
        place = re.sub(r"\b(?:Int|Intr|UP|LL)\b\W*|-(?:TNB|CBX)$", "", re.sub(r"^at\b\s*", "", place)).strip(" -")
        return f"{ROADS.get(m[1], m[1])} {'' if between else 'at '}{re.sub('^Between', 'between', tidy(place.replace('-', ' ')))}"
    name = re.sub(r"\b(?:quad|ptz|video detection|(?:east|west)bound)\b", "", name, flags=re.I)
    name = re.sub(r"(?:[\s-]*-)?[\s-]*\b\d+\.\d+\s*$", "", name)                              # where its wire comes out
    name = re.sub(r"\(\s*\)|\s*-\s*Manhattan$|\s*-\s*(?=(?:East|West|North|South)$)|\s+-\s+(?=Ent)", " ", re.sub(r"-\s+(East|West|North|South)$", r" \1", re.sub(r"[\s-]+\d+\.\d+[\s-]*$", "", name))).rstrip(" -")
    if m := re.match(r"(BB|WBB|MHB|QBB)\b", name):
        rest = re.sub(r"^[\s#-]*\d*[A-Z]?\b", "", name[m.end():])
        rest = re.sub(r"\b[NS][IO]R\b[\s-]*\d*|\b(?:[NS] )?(?:URDWY?|URW|LRDWY|LRW)\b|\b(?:North|South) (?:Outer )?Rdwy\b|\bUL\b|\bLL\b|\bCM\b", " ", rest)
        rest = tidy(re.sub(r"^above\b", "", rest.replace("@", " ").strip(" -/"), flags=re.I).strip())
        return f"{BRIDGES[m[1]]} at {rest}" if rest else BRIDGES[m[1]]
    name = re.sub(r"\bBPU\b", "", name).strip(" -")
    if m := re.match(r"(\d)\s?(?:st|nd|rd) camera (\w+) bound$", name, re.I):                  # by the Battery Park underpass
        return f"Battery Underpass, {m[2]}bound"
    street, _, rest = name.partition("@")
    if not rest:
        street, _, rest = re.sub(r"\s+(?:and|at)\s+", " @ ", name, count=1).partition("@") if re.search(r"\w\s+(?:and|at)\s+\w", name) and "ENT" not in name else (name, "", "")
    if m := re.match(r"(.+?)\s*\b(?:Bet\.?|between)\s+(.+)", street if not rest else "", re.I):
        return f"{tidy(m[1])} between {tidy(m[2])}"
    others = [t for t in (tidy(p) for p in rest.split("@")) if t]
    street = tidy(street)
    return f"{street} at {' & '.join(others)}" if street and others else street or " & ".join(others) or name
