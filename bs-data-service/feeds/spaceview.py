"""Pictures from space. The Earth as it's been for the last day, from the weather satellites and from NASA's camera a million miles out. And the best there are of
everything else, from NASA's library: chosen by hand, because most of them turn to mush in black and white."""
import datetime as dt
import hashlib
import io
import re
import time
import urllib.parse

import net
import pictures
from feeds import Feed

GOES = "https://cdn.star.nesdis.noaa.gov/GOES{sat}/ABI/{where}/GEOCOLOR/{at:%Y%j%H%M}_GOES{sat}-ABI-{name}-GEOCOLOR-{size}.jpg"
HIMAWARI = "https://himawari8.nict.go.jp/img/D531106/1d/550/{at:%Y/%m/%d/%H%M%S}_0_0.png"
EPIC = "https://epic.gsfc.nasa.gov/"
HOUR, HOURS, BLANK = 3600, 24, 9000                         # BLANK: bytes. A picture smaller than this only says there isn't one
GLOBE, SCREEN = 342, 512                                    # how large we keep them, in pixels
ASSETS = "https://images-api.nasa.gov/asset/"
LARGE = 1000


def _goes(sat, where, name, size, minute=0):
    return lambda at: GOES.format(sat=sat, where=where, name=name, size=size, at=at + dt.timedelta(minutes=minute))


# key, what it shows, the satellite, how far up it is in miles, where a picture is, how large to keep it
SATELLITES = [
    ("americas", "The Americas", "GOES-19", 22236, _goes(19, "FD", "FD", "678x678"), GLOBE),
    ("asia", "Asia & Australia", "Himawari-9", 22236, lambda at: HIMAWARI.format(at=at), GLOBE),
    ("pacific", "The Pacific", "GOES-18", 22236, _goes(18, "FD", "FD", "678x678"), GLOBE),
    ("home", "Home", "GOES-19", 22236, _goes(19, "SECTOR/ne", "ne", "600x600", 1), SCREEN)]

# NASA's name for it, what it is, who took it, when, something about it, and what to look at: how far across and down, and how much of it, 1 for as much as fits
BEST = [
    ("PIA17172", "Saturn, from Behind", "Cassini", 2013, "Cassini hid in Saturn\u2019s shadow and looked back toward the sun. Everyone on Earth was asked to look up and wave.", (.5, .5, 1)),
    ("PIA06193", "Saturn", "Cassini", 2004, "It\u2019s 126 pictures, sewn together. Taking them took two hours.", (.5, .5, 1)),
    ("PIA21046", "Saturn, from Above", "Cassini", 2016, "It\u2019s almost summer up north. Summer there lasts more than seven years.", (.5, .5, 1)),
    ("PIA11141", "Saturn, on Edge", "Cassini", 2008, "The rings are 170,000 miles across, and in most places about 30 feet thick.", (.5, .5, 1)),
    ("PIA18303", "Saturn\u2019s Rings", "Cassini", 2015, "The rings, and behind them their own shadows, on the clouds.", (.5, .5, 1)),
    ("PIA21376", "Jupiter", "Juno", 2016, "From Earth it\u2019s never a crescent. An amateur made this one out of Juno\u2019s pictures.", (.6, .5, 1)),
    ("PIA00235", "Jupiter", "Voyager 1", 1979, "The speck beside it is Io, a moon that\u2019s covered with volcanoes.", (.5, .5, 1)),
    ("PIA00144", "Jupiter and Two Moons", "Voyager 1", 1979, "Io is over the Great Red Spot, a storm that\u2019s wider than the Earth. Europa is to the right.", (.5, .5, 1)),
    ("as08-14-2383", "Earthrise", "Apollo 8", 1968, "Christmas Eve, 1968. Three people went around the moon, and there was home, coming up.", (.55, .55, .8)),
    ("as11-40-5903", "Buzz Aldrin", "Apollo 11", 1969, "Neil Armstrong took it. He\u2019s in it, too: look in the visor.", (.5, .24, 1)),
    ("as11-40-5877", "One Small Step", "Apollo 11", 1969, "There\u2019s no wind on the moon, so it\u2019s still there, and will be for millions of years.", (.5, .6, .8)),
    ("as17-148-22727", "The Blue Marble", "Apollo 17", 1972, "Taken by the last people to go to the moon for 53 years.", (.5, .5, 1)),
    ("S84-27031", "Bruce McCandless", "Challenger", 1984, "The first person to float free, with only a jet pack to bring him home.", (.5, .2, .55)),
    ("carina_nebula", "Cosmic Cliffs", "Webb", 2022, "The tallest of these peaks is about seven light-years high. There are new stars inside.", (.5, .5, 1)),
    ("PIA03606", "The Crab Nebula", "Hubble", 2005, "In 1054 this star blew up, and in China they wrote it down. You could see it in the daytime.", (.5, .5, 1)),
    ("PIA04215", "The Horsehead", "Hubble", 1999, "A cloud so thick that light can\u2019t get through. It\u2019s about 1,500 light-years away.", (.5, .5, 1)),
    ("PIA15226", "The Sombrero", "Hubble", 2003, "It weighs as much as 800 billion suns. We see it from almost exactly the side.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e001925", "The Whirlpool", "Hubble", 2011, "Thirty-one million light-years away. New stars are made in its arms.", (.5, .5, 1)),
    ("PIA04921", "Andromeda", "GALEX", 2003, "The nearest big galaxy, two and a half million light-years away. It\u2019s coming this way.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e000842", "Pillars of Creation", "Hubble", 2014, "By infrared light, which goes right through them. There are stars growing at the tips.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e001061", "As Far as Hubble Sees", "Hubble", 2014, "Nearly every dot is a galaxy. There are about 10,000, in a bit of sky a tenth as wide as the moon.", (.5, .5, 1)),
    ("PIA19952", "Pluto", "New Horizons", 2015, "The bright part\u2019s its heart. It took nine and a half years to get there.", (.5, .5, 1)),
    ("PIA19808", "Curiosity", "Curiosity", 2015, "A self-portrait on Mars, at arm\u2019s length. The wheels are 20 inches across.", (.55, .5, 1)),
    ("PIA06739", "Its Own Shadow", "Opportunity", 2004, "It was sent to Mars for 90 days. It went on for more than fourteen years.", (.5, .45, 1)),
    ("PIA00300", "Olympus Mons", "Viking", 1978, "A volcano on Mars, more than twice as tall as Everest and as wide as Arizona.", (.5, .5, 1)),
    ("PIA10368", "Phobos", "Mars Orbiter", 2008, "A moon of Mars, 14 miles across. Whatever made that dent very nearly broke it.", (.5, .5, 1)),
    ("PIA00478", "Venus", "Magellan", 1991, "It\u2019s always cloudy, so this was done by radar. It\u2019s about 870 degrees down there.", (.5, .5, 1)),
    ("PIA00723", "Europa", "Voyager, Galileo", 1996, "It\u2019s ice, all cracked, over an ocean with more water than all of ours.", (.4, .55, 1)),
    ("PIA08954", "Enceladus", "Cassini", 2007, "A little moon of Saturn. Geysers at its south pole throw ice far out into space.", (.5, .6, 1)),
    ("PIA06228", "Titan", "Cassini", 2005, "A moon with clouds, rivers and rain. What rains is natural gas.", (.5, .5, 1)),
    ("PIA02210", "Neptune", "Voyager 2", 1989, "The dark spot was a storm as wide as the Earth. A few years later it was gone.", (.5, .5, 1)),
    ("PIA00346", "Uranus", "Voyager 2", 1986, "Voyager looked back as it left. Nobody\u2019s been there since.", (.5, .5, 1)),
    ("PIA02247", "Goodbye, Triton", "Voyager 2", 1989, "Neptune\u2019s big moon, and the last that Voyager saw. It goes around backward.", (.5, .5, 1)),
    ("PIA00452", "The Pale Blue Dot", "Voyager 1", 1990, "From four billion miles away. That\u2019s here. That\u2019s home. Everyone you ever heard of lived there.", (.6, .56, .8)),
    ("PIA18423", "A Comet", "Rosetta", 2014, "Comet 67P, two and a half miles long and shaped like a duck. The picture\u2019s from Europe\u2019s space agency.", (.5, .4, .85)),
    ("PIA21078", "Ceres", "Dawn", 2016, "The biggest thing among the asteroids. The bright spot in that crater is salt.", (.5, .5, 1)),
    ("PIA00094", "Copernicus", "Lunar Orbiter", 1966, "A crater on the moon, 58 miles across, by a camera that developed its own film up there.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e001245", "The Sun", "Solar Observatory", 2014, "The flash on the left is a flare. The moon\u2019s just leaving, at the lower right.", (.5, .5, 1)),
    ("AFRC2017-0233-005", "Eclipse", "A NASA jet", 2017, "August 21, 2017. The moon went exactly in front of the sun, all the way across America.", (.5, .5, 1)),
    ("art002e016318", "Eclipse, from the Moon", "Artemis II", 2026, "April 6, 2026. Out there it lasted far longer than any of ours.", (.6, .5, 1)),
    ("art002e021278", "Earthset", "Artemis II", 2026, "April 6, 2026. The Earth goes down behind the moon, and the radio goes quiet.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e000637", "The Twin Jet Nebula", "Hubble", 2015, "A star on its way out, with wings. They\u2019re opening at 600,000 miles an hour.", (.5, .5, 1)),
    ("PIA03294", "The Helix", "Spitzer", 2006, "What\u2019s left of a star like ours. We have about five billion years.", (.5, .5, 1)),
    ("PIA20294", "Eta Carinae", "Hubble", 1995, "In the 1840s it was suddenly one of the brightest stars in the sky. Nobody\u2019s sure why.", (.5, .5, 1)),
    ("PIA03519", "Cassiopeia A", "Three telescopes", 2005, "A star blew up about 340 years ago, by our clocks, and hardly anybody noticed.", (.5, .5, 1)),
    ("PIA13125", "Omega Centauri", "WISE", 2010, "Ten million stars, in a ball.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e000382", "The Bubble Nebula", "Hubble", 2016, "Blown by one enormous star. It\u2019s seven light-years across, and still growing.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e000607", "The Veil", "Hubble", 2015, "A star blew up about 8,000 years ago. These are some of the pieces.", (.5, .5, 1)),
    ("GSFC_20171208_Archive_e001327", "The Antennae", "Hubble", 2013, "Two galaxies run into each other. It takes hundreds of millions of years.", (.5, .5, 1)),
    ("PIA12348", "The Milky Way", "Three telescopes", 2009, "The middle of our own galaxy. In there is a black hole that weighs as much as four million suns.", (.5, .5, 1)),
    ("PIA03096", "Mountains of Creation", "Spitzer", 2005, "Towers of dust, lit up at the ends by the stars being born inside.", (.45, .4, 1))]
MARKS = {"PIA00452": (344 / 453, 344 / 614)}                # there we are: how far across the whole picture, and how far down


def gray(body, size):
    im = pictures.look(body).convert("RGB").convert("L").resize((size, size))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=86)
    return out.getvalue()


class EarthView(Feed):
    name, title, source = "earthview", "The Earth, from space", "NOAA, Japan's NICT, NASA EPIC"
    every, keep = 1200, 18 * HOUR

    def fetch(self, store, when=None):
        now, views, missing = time.time(), [], 0
        had = {f["picture"] for v in (store.cache("earthview") or {}).get("views", ()) for f in v["frames"]}
        for key, what, craft, up, where, size in SATELLITES:
            last, frames = int(now - 900) // HOUR * HOUR, []
            for t in range(last - (HOURS - 1) * HOUR, last + 1, HOUR):
                name = f"pictures/earthview/{key}-{t}.jpg"
                if name not in had or not store.has_picture(name):
                    try:
                        body = net.get(where(dt.datetime.fromtimestamp(t, dt.timezone.utc)), 20)
                        if len(body) < BLANK:
                            continue
                        store.picture(name, gray(body, size))
                    except (OSError, ValueError) as e:      # they miss one now and then, and the newest can be late
                        missing += 1
                        if missing in (1, 30):
                            print(f"earthview: no {key}:", net.clean(e), flush=True)
                        if missing > 60:
                            break
                        continue
                frames.append(dict(time=t, picture=name))
            if len(frames) > 2:
                views.append(dict(key=key, what=what, craft=craft, miles_up=up, frames=frames))
        try:
            views.append(self._epic(store))
        except (OSError, ValueError, KeyError, IndexError) as e:
            print("earthview: nothing from EPIC:", net.clean(e), flush=True)
        if not views:
            raise ValueError("no pictures at all")
        store.cache("earthview", dict(views=views))
        return dict(views=views)

    @staticmethod
    def _epic(store):
        """The latest day it's sent, a few days ago: it's a million miles away, and in no hurry."""
        frames = []
        for p in net.get_json(EPIC + "api/natural", 30)[-22:]:
            at = dt.datetime.strptime(p["date"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
            if not re.fullmatch(r"\w+", p["image"]):
                raise ValueError("a strange name")
            name = f"pictures/earthview/epic-{round(at.timestamp())}.jpg"
            if not store.has_picture(name):
                store.picture(name, gray(net.get(f"{EPIC}archive/natural/{at:%Y/%m/%d}/jpg/{p['image']}.jpg", 40), GLOBE))
            d = p["dscovr_j2000_position"]
            frames.append(dict(time=round(at.timestamp()), picture=name))
        return dict(key="epic", what="All of It", craft="DSCOVR", miles_up=round((d["x"] ** 2 + d["y"] ** 2 + d["z"] ** 2) ** .5 / 1.609344 / 1000) * 1000, frames=frames)


class DeepSpace(Feed):
    name, title, source = "deepspace", "The best of space", "NASA's image library"
    every, keep, gap = 24 * HOUR, 60 * 24 * HOUR, 600

    def fetch(self, store, when=None):
        out, troubles = [], 0
        for code, what, craft, year, about, (x, y, zoom) in BEST:
            name = f"pictures/deepspace/{hashlib.sha1(code.encode()).hexdigest()[:12]}.jpg"
            if not store.has_picture(name):                 # once is enough: they don't change
                try:
                    self._keep(store, code, name)
                    time.sleep(.3)
                except (OSError, ValueError, KeyError, StopIteration) as e:
                    troubles += 1
                    print(f"deepspace: no {code}:", net.clean(e), flush=True)
                    if troubles > 5:
                        break
                    continue
            out.append(dict(id=code, what=what, craft=craft, year=year, about=about, x=x, y=y, zoom=zoom, mark=MARKS.get(code), picture=name))
        if not out:
            raise ValueError("no pictures at all")
        self.short = len(out) < len(BEST)
        return dict(pictures=out)

    def next(self, fetched):
        return fetched + (1800 if getattr(self, "short", False) else self.every)

    @staticmethod
    def _keep(store, code, name):
        files = [i["href"] for i in net.get_json(ASSETS + urllib.parse.quote(code), 30)["collection"]["items"]]
        address = next(f for size in ("~medium.jpg", "~large.jpg", "~orig.jpg") for f in files if f.endswith(size))
        im = pictures.look(net.get(urllib.parse.quote(address.replace("http://", "https://"), safe=":/~"), 60)).convert("L")
        im.thumbnail((LARGE * 2, LARGE) if im.width > 1.5 * im.height else (LARGE, LARGE * 2))
        body = io.BytesIO()
        im.save(body, "JPEG", quality=88)
        store.picture(name, body.getvalue())


FEEDS = [EarthView(), DeepSpace()]
