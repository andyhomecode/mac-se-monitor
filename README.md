# Mac SE art display

A 1-bit, 512 × 342 art piece on an original Macintosh SE CRT. It's 1988, but this Mac somehow knows where the space
station is, which antenna is talking to Voyager, who's flying into LaGuardia, when the next F train comes, and how deep the
well in New Paltz is. There are 94 scenes. A server draws them, live, for
whatever's watching: a web page, or the Mac, where an ESP32 gets the pictures and an FPGA pretends to be the logic board.

![Eighteen of the scenes](docs/images/scenes.png)

![Look at this happy Mac SE](photos/2025-04-26-Mac-Logo-from-framebuffer-2.jpg)

**Status:** the server draws the scenes, but only for a web page and a preview on a PC so far. The FPGA drives the CRT. The Wi-Fi
part between them isn't built. See [DESIGN.md](DESIGN.md) for how it works and [PLAN.md](PLAN.md) for
what's next.

> It started as an HDMI video card. That version worked, and it's archived, with
> its full build log, at the tag
> [`hdmi-final`](https://github.com/andyhomecode/mac-se-monitor/tree/hdmi-final).
> [Video of it running](https://youtube.com/shorts/68_aQ-0gMAc).

## The two services

One fetches the data, the other draws the show. They run in Docker on the thinkcentre:

    cp settings.env.example settings.env   # once: put the ntfy topics and any keys in it
    cp config/birthdays.txt.example config/birthdays.txt   # if you like: whose birthdays to count down to
    docker compose up -d --build           # start them, or update them after a git pull
    docker compose logs -f                 # see what they're up to

| | Folder | Address | |
|---|---|---|---|
| Data service | `bs-data-service/` | <http://thinkcentre.local:8342> | Fetches everything, and says how each source is doing. [Its format](bs-data-service/README.md) |
| Display service | `bs-mac-display-service/` | <http://thinkcentre.local:8343> | Draws the show from that, skipping scenes with nothing to say. Never uses the internet |

Everything they're built from is pinned to an exact version, so it's the same every time, but security fixes don't come by themselves.
**Once a month, run `python3 check-packages.py`:** it says what has known problems, and how to update.

They share a folder (a Docker volume). The data service also hands out the same files over HTTP, for other displays.

## Seeing the scenes on a PC

    python3 bs-mac-display-service/getfonts.py             # once: get the 1984 Mac fonts and icons
    python3 bs-mac-display-service/getsounds.py            # and the sounds of an SE, with their icon
    export MAC_DATA=http://thinkcentre.local:8342
    python3 bs-mac-display-service/preview.py              # all the scenes, in a window
    python3 bs-mac-display-service/preview.py radar        # just one
    python3 bs-mac-display-service/preview.py --show       # one movie of the whole show, bs-mac-display-service/out/show.mp4
    python3 bs-mac-display-service/preview.py --out        # PNG, MP4 and raw clips in bs-mac-display-service/out/

Without `MAC_DATA` it looks for a data service on the same computer: `python3 bs-data-service/serve.py`. It can also be a folder.

Keys: space pauses, left/right change scene, s saves a picture, z changes size,
l locks on the scene, r fetches again, q quits. `--sample` makes everything up, and `--when
2026-11-27T12:00` (UTC) replays old radar. Unlike the display, the preview shows every scene, with made-up data if it has to. The display never makes anything up.

Needs Python 3 with numpy, Pillow and tkinter, plus ffmpeg for `--out`.

The fonts are the original bitmaps, read straight out of Apple's April 1984 system disk (System 1.1):
Chicago, New York, Geneva, Monaco, London, San Francisco, Cairo and the rest. They're
Apple's, so they aren't in this repo; `getfonts.py` downloads the disk image from archive.org and
unpacks them into `bs-mac-display-service/data/fonts.npz`. In a scene: `font(12)` is Chicago, `font(9, "Monaco")`,
`font(24, "New York", "bold")`, and `art.cairo("z")` is the dogcow.

The sounds are Apple's, too: `getsounds.py` gets the SE's four from the April 1987 system disk (System 4.1), into `bs-mac-display-service/data/sounds/`. Any other WAV in
that folder shows up at <http://thinkcentre.local:8343/sounds>. Hold Mute to pick which is for what, when it's quiet, and if the apps make any of their own. Those are ours (`effects.py`), so there's nothing to get, except the War Room's text: that's a recording, `data/recordings/Chatter.wav`, copied by hand. The page with the show can't play anything until it's been touched once: that's the browser's rule.

To add a scene, put a class with `name`, `fps`, `frames` and `frame(i)` in
`bs-mac-display-service/scenes/`, and list it in `show.py`. `uses` names the feeds it reads, and `needs` the ones it can't do without. How it opens (window, dialog, loading box) is a few
attributes, listed at the top of `bs-mac-display-service/transitions.py`. Its icon goes in a folder in `macui.py`. `paint.py` has pens and
patterns, `world.py` has maps, and `wx.py` and `craft.py` have weather and spacecraft to draw. Fetching goes in `bs-data-service/feeds/`,
and `bs-mac-display-service/feeds.py` turns the answers into what scenes like.

Tests: `python3 -m unittest discover bs-data-service/tests`, and the same with `bs-mac-display-service/tests`. `python3 bs-mac-display-service/tests/fast.py` runs the display's
in parallel, in two or three minutes. `couch.py NAME` in there shows a scene at the size it is from the couch.

### Where things come from

- Moon map: NASA's [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/), Scientific Visualization Studio
- The Moon's way down to Apollo 11: the Lunar Reconnaissance Orbiter's maps (NASA/GSFC/Arizona State University), by way of [Moon Trek](https://trek.nasa.gov/moon/), and [AS11-40-5874](https://images.nasa.gov/details/as11-40-5874), Buzz Aldrin photographed by Neil Armstrong
- Where the continents were: made with the [GPlates Web Service](https://gws.gplates.org/) from the plate model by [Merdith et al., 2021](https://doi.org/10.1016/j.earscirev.2020.103477), CC BY 4.0. `bs-mac-display-service/getplates.py` turned its coastlines into small maps
- Fossils: engravings from H. Alleyne Nicholson's [*The Ancient Life-History of the Earth*](https://www.gutenberg.org/ebooks/14279), 1877, and H. N. Hutchinson's [*Extinct Monsters*](https://www.gutenberg.org/ebooks/42584), 1893, with plates by J. Smit, both from Project Gutenberg
- Dr. Gneiss's vacation slides: the Library of Congress (the [Detroit Publishing Company](https://www.loc.gov/collections/detroit-publishing-company/) and Carol M. Highsmith), NASA, the U.S. Geological Survey, and Wikimedia Commons, all in the public domain but two, which are cropped and made gray:
  the [San Andreas Fault](https://commons.wikimedia.org/wiki/File:Aerial-SanAndreas-CarrizoPlain.jpg) by John Wiley, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), and [Shiprock](https://commons.wikimedia.org/wiki/File:Shiprock.snodgrass3.jpg) by Bowie Snodgrass, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). `bs-mac-display-service/getplaces.py` lists them
- Stars: [Yale Bright Star Catalog](http://tdc-www.harvard.edu/catalogs/bsc5.html), down to magnitude 5.5
- The map in Traffic Cams: streets, boroughs and neighborhoods from [NYC Open Data](https://opendata.cityofnewyork.us), and the counties around them from the US Census Bureau. `bs-mac-display-service/getcity.py` packs them into `data/city.npz`.
  The cameras are the [NYC Department of Transportation's](https://webcams.nyctmc.org)
- Government surplus: what's for sale, the bids and the pictures are from [GSA Auctions](https://gsaauctions.gov), of the US General Services Administration, which has nothing to do with this. The past ones in `bs-mac-display-service/data/surplus.json` were picked by hand from its site.
  How weird each is was our own idea
- Planets, and the sun up close: photographs by NASA and its missions, in the public domain, through Wikimedia Commons. `bs-mac-display-service/getplanets.py` lists them.
  This isn't a NASA project, and NASA doesn't endorse it
- The constellations' figures: [d3-celestial](https://github.com/ofrohn/d3-celestial), © 2015 Olaf Frohn, BSD 3-Clause, in `bs-mac-display-service/data/constellations-LICENSE.txt`
- The bus to New Paltz: [Trailways](https://trailways.com/)' published timetable. The company has nothing to do with this, and its drivers aren't ducks
- Radar: NWS NEXRAD, through the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/)
- Planes: [adsb.fi](https://adsb.fi/), with routes from adsb.lol
- What planes say: data provided by [Airframes.io](https://airframes.io/) and its community of feeders
- S&P 500, yen and bitcoin: Yahoo Finance's chart endpoint, free but undocumented
- Everything else the scenes show, from the space station to the horoscope: listed source by source in the
  [data service's README](bs-data-service/README.md)
- Jets in the air worldwide: counted from [adsb.fi](https://adsb.fi/)'s files, with [tar1090-db](https://github.com/wiedehopf/tar1090-db)'s list of aircraft.
  The idea, and the level 5 alerts, are Kyle McDonald's [Apocalypse Early Warning System](https://ews.kylemcdonald.net/)
- Aircraft carriers: [USNI News' Fleet Tracker](https://news.usni.org/category/fleet-tracker). DEFCON: a guess by [defconlevel.com](https://www.defconlevel.com/). Trouble spots: headlines by the BBC, Al Jazeera, the Kyiv
  Independent, The War Zone, USNI News and Defense News
- Air traffic: [adsb.fi](https://adsb.fi/), fed by volunteers. At most one question a second
- Airport delays: the [FAA](https://nasstatus.faa.gov/)
- Radar for Japan: the [Japan Meteorological Agency](https://www.jma.go.jp/bosai/nowc/); its map: [Natural Earth](https://www.naturalearthdata.com/)
- ATC map: shoreline from the US Census Bureau, runways from [OurAirports](https://ourairports.com/data/)
- World map, with its lakes: [Natural Earth](https://www.naturalearthdata.com/), public domain
- Splash screens: the 1980s [USGS logo](https://commons.wikimedia.org/wiki/File:Usgs_Logo_Old.gif) and
  [NASA's worm](https://commons.wikimedia.org/wiki/File:NASA_Worm_logo_(black).svg), from Wikimedia Commons. This isn't a NASA or USGS
  project, and neither endorses it
- The MTA's M of the 1980s, on its splash screen, is redrawn from a picture of it. The MTA has nothing to do with this
- The New York City DOT's sign, on the splash screen of Traffic Cams, is from a picture of it, and the city has nothing to do with this. The men at work on either side are GIFs that went around home pages in the 1990s; we don't know whose
- The [seal of New York City](https://commons.wikimedia.org/wiki/File:Seal_of_New_York_City_BW.svg), on 311's splash screen: public domain,
  from Wikimedia Commons. The city has nothing to do with this either
- The Notice Board: the last day's messages on the same [ntfy.sh](https://ntfy.sh) topic as
  [Andy's Bullshit Display](https://github.com/andyhomecode/andysbullshitdisplay), from `NTFY_TOPIC` in `settings.env`. [How to send one](docs/noticeboard.md), or
  use the page at <http://thinkcentre.local:8342/post>, on the home network
- Flight Tracker: flights posted to a topic of their own, `NTFY_FLIGHTS`. Where the planes are: [adsb.fi](https://adsb.fi/) and [adsb.lol](https://adsb.lol/) (ODbL). Airports' time zones:
  [OpenFlights](https://openflights.org/data.php) (ODbL), and airlines' codes: [standing-data](https://github.com/vradarserver/standing-data). Both are in `bs-data-service/data/airports.json`.
  Post one with `./ntfybs`, or from http://thinkcentre.local:8342/post. [How](docs/noticeboard.md#a-flight-to-follow)
- What's broken, if anything: on one that only the data service writes to, `NTFY_LOG`. [When](bs-data-service/README.md#the-log)
- Your lottery tickets: posted to one more topic, `NTFY_LOTTERY`, the same two ways. [How](docs/noticeboard.md#a-lottery-ticket). The winning numbers are from [data.ny.gov](https://data.ny.gov/)
- Around New York: permits, rat inspections and lottery drawings from [NYC Open Data](https://opendata.cityofnewyork.us/) and [data.ny.gov](https://data.ny.gov/); parking, trash and schools from
  [NYC 311](https://portal.311.nyc.gov/)
- Gasoline: the [Energy Information Administration](https://www.eia.gov/petroleum/gasdiesel/)'s weekly survey
- Odd news: headlines and first lines by [United Press International](https://www.upi.com/Odd_News/)
- Japanese: X11's 14-dot k14 font, in the public domain, in `bs-mac-display-service/data/kanji.npz`
- The Japanese lessons' Japanese: [Noto Sans CJK JP](https://github.com/notofonts/noto-cjk) Bold, © Adobe, under the
  [SIL Open Font License 1.1](https://openfontlicense.org). `getkanji.py` keeps only the letters we use, in `bs-mac-display-service/data/japanese.otf`
- The large hiragana, written stroke by stroke: from [KanjiVG](https://kanjivg.tagaini.net) by Ulrich Apel,
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), and so is our version, `bs-mac-display-service/data/kana.json`
- The Japanese lessons' words, phrases and hints are our own (`bs-mac-display-service/lessons.py`). They aren't from the textbook of that name
- News photos are from [NPR](https://www.npr.org) and its photographers, covers from the Sonos, and the pictures in the top ten
  from Wikipedia. They're fetched for this one screen and never kept in this repo
- Today in history: Wikipedia's [On this day](https://en.wikipedia.org/wiki/Wikipedia:Selected_anniversaries), text CC BY-SA
- Fonts: Apple, 1984, from the [System 1.1 disk](https://archive.org/details/mac-os-system-1.1-finder-1.1g-macintosh-system-disk-apr-1984-3.5-400k)
- Toasters, and the city at night: after After Dark, by Berkeley Systems. Drawn from scratch
- The Happy Mac: Susan Kare's, from the Mac's ROM. Its surprised face is ours
- Icons: Susan Kare's originals, 1984, from the same disk, wherever there is one. The MacPaint document and the bomb are from
  posters of her icons. Kermit's frog is from [Mac Kermit](https://www.kermitproject.org/mac.html), Columbia University, off a
  screenshot. The rest were drawn for this project in their spirit.
- Elevators, and what's wrong with the F: the MTA's [live feeds](https://www.mta.info/developers)
- The sea: NOAA's [National Data Buoy Center](https://www.ndbc.noaa.gov/). Ferries: NYC Ferry's live positions and NYC DOT's timetable
- The photographs of cats: the Library of Congress, by [Harry Whittier Frees](https://www.loc.gov/photos/?q=harry+whittier+frees), Harris & Ewing and the National Photo Company, and [Eadweard Muybridge's cat](https://www.loc.gov/item/98514094/). No known restrictions. `getcats.py` cut them out. The facts are ours
- The paper of a hundred years ago: the Library of Congress, [Chronicling America](https://www.loc.gov/collections/chronicling-america/). In the public domain
- Space View: [NOAA STAR](https://www.star.nesdis.noaa.gov/GOES/)'s GOES pictures, Himawari's from [NICT](https://himawari8.nict.go.jp/), [NASA EPIC](https://epic.gsfc.nasa.gov/) and the
  [NASA Image and Video Library](https://images.nasa.gov/). The comet is by ESA/Rosetta/MPS for the OSIRIS team. A few are in `bs-mac-display-service/data/sample/`
- NYC Party is drawn and written here, except for some pictures from Susan Kare's Cairo. The stores, clubs and brunch in it are made up, and it has nothing to do with the MTA, Citi Bike or anyone else that it makes fun of
- Tetris, Missile Command and Oregon Trail were written and drawn again here, after the ones from the 1980s, for one screen at home. Nothing in them was copied from the games, and they have nothing to do with The Tetris Company, Atari or MECC
- GTA VI is a parody, drawn and written here. It has nothing to do with Rockstar Games or Sierra
- Museum: [The Met's Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) pictures, CC0. Two are in `bs-mac-display-service/data/sample/`
- The museum's rooms, `bs-mac-display-service/data/rooms/`, are made by `getrooms.py` from photographs on Wikimedia Commons. Whose photograph each statue is,
  and its license, are in [its own list](bs-mac-display-service/data/rooms/statues/README.md). Two are whole rooms:
  [Winged Victory of Samothrace](https://commons.wikimedia.org/wiki/File:Victoria_de_Samotracia_en_el_Museo_del_Louvre.jpg) by Valeria Esparza Arias, CC0, and
  [Michelangelo's David](https://commons.wikimedia.org/wiki/File:Michelangelo%27s_David_2015.jpg) by Livioandronico2013,
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), cropped and made gray, and so is our version, `accademia.png`. The mobile, the cubist head and the halls the statues stand in are our own
- Restaurant inspections: NYC Health, on [NYC Open Data](https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j)
- Smokey Bear: the U.S. Forest Service's, made into dots by `bs-mac-display-service/getsmokey.py`. He isn't in the public domain: the law ([18 U.S.C. 711](https://www.law.cornell.edu/uscode/text/18/711))
  keeps anyone from making money with him without permission. This project doesn't make any, and the Forest Service has nothing to do with it
- Engraved hands, public domain, from Wikimedia Commons:
  [hand with card](https://commons.wikimedia.org/wiki/File:Hand_with_Card_(Franklin_Type_Foundry).png), Franklin Type Foundry, 1889;
  [pointing hand](https://commons.wikimedia.org/wiki/File:Right_Index_1_from_Cincinnati_Type_Foundry_1882.png), Cincinnati Type Foundry, 1882
- The rest of the Notice Board's engravings, `bs-mac-display-service/data/cuts/cut_*.png`: public domain, from the Cincinnati Type Foundry's
  [Fifteenth Book of Specimens](https://archive.org/details/fifteenthbookofs00cincrich), 1882, and the Franklin Type Foundry's
  [Convenient Book of Specimens](https://archive.org/details/convenientbookof00allirich), 1889, at the Internet Archive

## What's here

- `bs-data-service/`: gets the data and shares it
- `bs-mac-display-service/`: the display service. Draws the scenes, with a preview for the PC, and sends them live to every screen
- `compose.yaml`: runs both
- `copy-projects.sh`: puts this project and its two neighbors on the thinkcentre, which is backed up
- `check-packages.py`: looks for known security problems in what they use
- `docs/`: the Notice Board, and how each scene does from the couch

## The Mac itself, and the keypad

This project is the server. What it talks to has projects of its own:

- **[`mac-se-analog`](https://github.com/andyhomecode/mac-se-analog):** the FPGA, the wiring, and [how to drive a Mac SE's CRT](https://github.com/andyhomecode/mac-se-analog/blob/main/docs/driving-the-mac-crt.md), with the connector, the timing, oscilloscope traces, and what went wrong.
  The [build log](https://github.com/andyhomecode/mac-se-analog/blob/main/docs/build-log.md) is there too, late nights included. It was part of this project until December 28, 2026
- **[`mac-se-keyboard`](https://github.com/andyhomecode/mac-se-keyboard):** the keypad with two knobs, and a little console with an LCD

They belong next to each other in one folder, since their notes link to each other. `./copy-projects.sh` puts all three on the thinkcentre that way.

## Disclaimer

This is an experimental project. Proceed with caution when modifying vintage
hardware. And remember kids, electricity kills. Be very, very careful around the CRT.
