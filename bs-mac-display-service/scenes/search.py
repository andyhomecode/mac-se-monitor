"""App Search: an address book with every app in it, by its name and by what it's about (Andy, December 29, 2026). It lives on the desktop.

The tabs down the left are the letters, and the left knob goes through them, as it goes through the folders in the list of apps. The right one goes down that letter's page, and a press opens
the app. That's the same as opening it from the list: it's a recent one from then on, and it comes round more often. A press of the left knob brings up the list, as ever.
An app is under every word of its name, and under each of its TOPICS: Surplus is an auction, so it's under A. The words are for finding things by, so they're what somebody would think of first."""
import functools

import numpy as np

import art
import macui
from paint import pen, turn_page
from screen import H, W, font

NAME = "search"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LEFT, TOP, RIGHT, BOTTOM = 70, 25, W - 7, H - 5             # the page
TAB, BIG = 32, 54                                           # how tall a tab is, and the one that's picked
ROW, ROWS = 50, 6                                           # how tall a line is, and how many fit
RINGS = LEFT + 13                                           # the holes in the paper
FIRST = LEFT + 28                                           # where the lines on it start
FPS, FLIP = 24, 6                                           # frames for a page to turn
SMALL = {"a", "the", "of", "it", "vi"}                        # words in a name that nobody would look under

TOPICS = {
    "gazette": "Headlines, History, Newspaper, Today",
    "notice": "Messages, Memos",
    "weather": "Weather, Forecast, Temperature, Rain, Snow, Umbrella, Sunset, Tides",
    "comfort": "Humidity, Weather",
    "departures": "Subway, F Train, Buses, Trains, Delays",
    "citibike": "Exercise, Rides",
    "tower": "Skyscraper, Lights, Building",
    "complaints": "Complaints, Noise, Neighbors",
    "stocks": "Markets, Money, Nasdaq, Gold, VIX, Investments, Wall Street",
    "macro": "Inflation, Jobs, Debt, Yield Curve, Dollars, Unemployed",
    "news": "Headlines, Kermit",
    "oldpaper": "History, Yesteryear",
    "moon": "Phases",
    "planetarium": "Stars, Solar System, Quiz",
    "quakes": "Earthquakes",
    "geology": "Rocks, Fossils, Dinosaurs",
    "volcanoes": "Eruptions, Lava, USGS",
    "warroom": "Military, Globe",
    "atc": "Air Traffic, Planes, Kennedy, LaGuardia",
    "tracker": "Planes",
    "horoscope": "Zodiac, Astrology, Signs, Fortunes",
    "chart": "Zodiac, Astrology, Couples, Love",
    "casino": "Betting, Odds, Gambling, Predictions, Kalshi",
    "etch": "Drawing, Toys, Knobs",
    "arithmetic": "Math, Owl",
    "japan": "Japan",
    "numbers": "Japanese, Counting",
    "stereo": "Music, Albums, Songs, Records",
    "countdown": "Holidays, Christmas, Xmas, New Year, Vacations",
    "radar": "Rain, Snow, Doppler",
    "alert": "Warnings, Emergencies, Danger",
    "streets": "Parades, Roads, Bridges",
    "corner": "Traffic, Cars, No Turns",
    "cams": "Video, Highways, Roads, Jams",
    "oem": "Emergencies, Notify NYC, Disasters",
    "inspections": "Restaurants, Food, Health, Grades, Kitchens, Mice, Violations",
    "lifts": "Escalators, Subway, Lifts",
    "yen": "Currency, Exchange, Japan, Money",
    "oddnews": "Weird, Tabloid, Headlines, UPI",
    "wikipedia": "Encyclopedia, Popular, Knowledge",
    "iss": "International, Space Station, Orbit",
    "astronauts": "Crew, Zero Gravity",
    "air": "Pollution, Smog, Canary, Haze, Breathing",
    "wildfires": "Fires, Smokey, Forests, Bears",
    "sea": "Ocean, Waves, Buoy, Water",
    "iceberg": "Antarctica, Ocean",
    "well": "Water, River, Drought, Upstate",
    "plane": "LaGuardia, Jets, Landings, Queens",
    "apocalypse": "Jets, Doomsday, Military, Unlisted",
    "sounds": "Volume, Noise, Quiet",
    "magic8": "Fortunes, Questions, Yes or No, Eight Ball",
    "lookup": "Flyovers, Fireworks, Drones, Jets",
    "thoughts": "Humor, Jokes, Quotes, Handey",
    "catfacts": "Animals, Kittens, Pets",
    "codes": "Buildings, Construction, Rules, Law",
    "quest": "Tolkien, Rings, Hobbits, Elves",
    "gta": "Cars, Crime, Driving",
    "nycparty": "Minigames, Games, Tokens",
    "tetris": "Blocks, Russia, Puzzles, Games",
    "missiles": "Defense, Games",
    "oregon": "Dysentery, Pioneers, Games, History",
    "lottery": "Jackpots, Powerball, Mega Millions, Gambling",
    "hiragana": "Japanese, Kana",
    "vocabulary": "Japanese, Words, Flash Cards",
    "hurricanes": "Storms, Atlantic",
    "aurora": "Northern Lights, Kp Index, Solar Storms",
    "around": "Fairs, Festivals, Parks, Things to Do, Outings",
    "trailways": "Bus, Upstate, Timetable, Ducks",
    "rats": "Animals, Vermin, Pests",
    "harbor": "Boats, Ferries, Ships, Periscope",
    "power": "Electricity, Energy, Kilowatts, Utilities, Nuclear",
    "gas": "Fuel, Prices, Honda, Odyssey",
    "bitcoin": "Crypto, Money, Currency, Investments",
    "surplus": "Auctions, Government, Bids, Weird, Bargains, Junk, Shopping, Unusual",
    "word": "Dictionary, Language, English, Definitions",
    "scotus": "Law, Justices, Judges, Opinions",
    "philosophy": "Ideas, Wisdom, Quotes",
    "launch": "Rockets",
    "dsn": "Voyager, Radio, NASA, Signals",
    "spaceview": "Photos, Earth, Galaxies, Hubble, Universe",
    "sayit": "Japanese",
    "phrases": "Japanese, Greetings, Talking",
    "sports": "Mets, Yankees, Knicks, Liberty, Baseball, Basketball",
    "museum": "Art, Paintings, Metropolitan, Sculpture",
    "calendar": "Dates, Holidays, Months, Year",
    "asteroids": "Meteors",
    "toasters": "Kitchen",
    "nightlights": "UFO",
    "mirrorlines": "Reflections",
    "happymac": "Macintosh, Icons",
    "wiremaze": "Labyrinth",
    "life": "Conway, Cells",
    "fractals": "Math, Dragon, Infinity",
    "lightspeed": "Stars, Warp",
    "grandfinale": "Fireworks, July Fourth",
}


@functools.lru_cache(None)
def look_up():
    """{letter: [(scene, what it's called, the topic it's there for, or "" if it's there for its name)]}. Names that start with the letter come first, then those with a later word that does, and then the topics."""
    pages = {c: [] for c in LETTERS}
    for name, _, called in macui.ICONS:
        if name not in TOPICS:
            continue                                        # a folder, the Trash, or this
        there = {}
        for k, word in enumerate(w for w in called.replace("-", " ").split() if w[0].isalpha() and w.lower() not in SMALL):
            there.setdefault(word[0].upper(), (min(k, 1), called, name, called, ""))
        for topic in TOPICS[name].split(", "):
            there.setdefault(topic[0], (2, topic, name, called, topic))
        for c, line in there.items():
            pages[c].append(line)
    return {c: [line[2:] for line in sorted(some, key=lambda line: (line[0], line[1].lower(), line[3]))] for c, some in pages.items()}


class Search:
    name, fps, frames, seconds = NAME, FPS, FPS * 60, 60
    asked, hands, both = True, 60, True                     # it never comes round by itself, and both knobs are its own
    box = 6, TOP, RIGHT - 5, BOTTOM - TOP + 1

    def __init__(self, sample=False, when=None):
        self.at = [0, 0]                                    # which letter, and which app on its page. It stays there until next time
        self.can = None                                     # for the show: a Future of the scenes that have something to show. The others are gray
        self.flip = None                                    # [the page before, which way, how many frames ago]
        self.desk = macui.desktop(("File", "Edit", "Find"))
        self.desk[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0

    def begin(self):
        self.flip = None

    @property
    def page(self):
        return look_up()[LETTERS[self.at[0]]]

    @property
    def picked(self):
        """The scene the bar's on."""
        return self.page[self.at[1]][0]

    # -- by hand

    def turned_left(self, way):
        self.flip = [self._paper(), way, 0]
        self.at = [(self.at[0] + way) % len(LETTERS), 0]

    def turned(self, way):
        self.at[1] = (self.at[1] + way) % len(self.page)

    def pressed(self):
        return "open"

    # -- the picture

    def _paper(self):
        """The page, without the tabs."""
        f, big, page, at = self.desk.copy(), font(24), self.page, self.at[1]
        can = self.can.result() if self.can and self.can.done() and not self.can.exception() else None
        first = min(max(at - ROWS // 2, 0), max(len(page) - ROWS, 0))
        some = page[first:first + ROWS]
        with pen(f) as d:
            d.rectangle((LEFT + 3, TOP + 3, RIGHT + 3, BOTTOM + 3), 0)
            d.rectangle((LEFT, TOP, RIGHT, BOTTOM), 1, 0)
            for y in (TOP + 26, (TOP + BOTTOM) // 2, BOTTOM - 26):
                d.ellipse((RINGS - 6, y - 6, RINGS + 6, y + 6), 0)
            for k in range(1, ROWS):
                for x in range(FIRST, RIGHT - 4, 3):
                    d.point((x, TOP + 6 + k * ROW), 0)
            for k, (name, called, topic) in enumerate(some):
                y = TOP + 7 + k * ROW
                d.text((FIRST + 44, y + 9), called, 0, big)
                if topic:
                    x = RIGHT - 26 - int(big.getlength(topic))
                    d.text((x, y + 9), topic, 0, big)
                    for dot in range(x - 10, FIRST + 48 + int(big.getlength(called)), -8):
                        d.rectangle((dot, y + 29, dot + 1, y + 30), 0)
                macui._more_rows(d, RIGHT - 12, y + ROW // 2, k == 0 and first > 0, k == ROWS - 1 and first + ROWS < len(page))
        for k, (name, *_) in enumerate(some):
            row = f[TOP + 7 + k * ROW:TOP + 6 + (k + 1) * ROW, FIRST:RIGHT - 1]
            art.stamp(row, macui._icons()[name], 6, 8)
            if can is not None and name not in can:
                macui._gray(row)
            if first + k == at:
                row ^= True
        return f

    def _tabs(self, f, slid):
        """The letters down the side, round and round, with the picked one in the middle. slid: how far they still have to go, in tabs."""
        middle = (TOP + BOTTOM) // 2
        g = f[TOP:BOTTOM + 1].copy()
        with pen(g) as d:
            for k in range(-5, 6):
                y = middle - TOP + round((k + slid) * TAB) + (0 if not k else (BIG - TAB) // 2 * (1 if k > 0 else -1)) - TAB // 2
                if k:
                    c = LETTERS[(self.at[0] + k) % len(LETTERS)]
                    d.rounded_rectangle((LEFT - 38, y, LEFT + 8, y + TAB), 6, 1, 0)
                    d.text((LEFT - 19 - int(font(24).getlength(c)) // 2, y + 1), c, 0, font(24))
        g[:, LEFT + 1:] = f[TOP:BOTTOM + 1, LEFT + 1:]
        g[:, LEFT] = False
        f[TOP:BOTTOM + 1] = g
        c = LETTERS[self.at[0]]
        with pen(f) as d:
            d.rounded_rectangle((6, middle - BIG // 2, LEFT + 8, middle + BIG // 2), 9, 0)
            d.rectangle((LEFT + 1, middle - BIG // 2, LEFT + 8, middle + BIG // 2), 1)
            d.text((38 - int(font(48).getlength(c)) // 2, middle - 32), c, 1, font(48))

    def frame(self, i):
        f, slid = self._paper(), 0
        if self.flip:
            old, way, n = self.flip
            k = (n + 1) / (FLIP + 1)
            f = turn_page(old, f, k, LEFT, RIGHT + 1, TOP, BOTTOM + 1) if way > 0 else turn_page(f, old, 1 - k, LEFT, RIGHT + 1, TOP, BOTTOM + 1)
            slid = way * (1 - k)
            self.flip = [old, way, n + 1] if n + 1 < FLIP else None
        self._tabs(f, slid)
        return macui.round_corners(f)
