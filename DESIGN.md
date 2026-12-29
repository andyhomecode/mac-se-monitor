# Mac SE art display: design

Started 2026-12-22. For status and next steps, see [PLAN.md](PLAN.md).

An art piece on the original Macintosh SE CRT: one full-screen scene at a time,
some showing live data, some just nice to look at. It replaces the HDMI video
card this repo started as.

This is the server's design, and how it talks to its screens. What's inside the Mac, the ESP32's wiring, the FPGA and the CRT, is a project of its own since December 28, 2026: `~/code/mac-se-analog`.

## Why not HDMI any more

- The input resolution was too high, so it had to be scaled or cropped.
- Modern Linux/Mac/Windows desktops draw everything gray and anti-aliased.
  Turned into 1-bit, that looks bad.
- If we draw every pixel ourselves at 512 × 342, 1-bit, it can be as crisp as an
  original Mac.

## Architecture

                               +-->  web page
    thinkcentre  --network-->  +-->  console:  ESP32-P4  -->  LCD
    data, scenes,              +-->  Mac SE:   ESP32-S3  --SPI-->  FPGA  -->  analog board, CRT
    drawing                                                        framebuffer, Mac video timing

The server draws one show, live, and every screen shows it. They all get it the same way: see [One design for every screen](#one-design-for-every-screen).

| Part | Does | Doesn't |
|---|---|---|
| **thinkcentre** | Gets the data, renders finished 1-bit frames, picks the scenes, hides the menu bar now and then against burn-in, controls the smart outlet | |
| **ESP32** | Holds the stream open, keeps the picture up to date, and passes it on: to the FPGA in the Mac, to the LCD in the console. Plays the sounds. Draws only one thing itself, what's wrong when there's no server | Render scenes, process data, or keep pictures for later |
| **FPGA** | Receives frames over SPI into a back buffer, swaps at vertical sync, generates Mac video, wanders the picture against burn-in | Sprites or effects, at least at first |

Changing how something looks should only ever mean changing server code.

## Talking to the server

All that a device needs to know: the ESP32 in the Mac, the console, the keypad, or anything else. Other projects link here instead of keeping a copy, so if any of it changes, change it here
(Andy, December 28, 2026). The server is the display service on the thinkcentre, port 8343, over plain HTTP. Make its address a setting.

### One design for every screen

The web page, the console and the Mac work the same way (Andy, December 28, 2026). If something works on the page, the server's side of it is right for the others. A screen has five jobs, and only the last step of each is its own:

| Job | Web page | Console (ESP32-P4) | Mac SE (ESP32-S3) |
|---|---|---|---|
| Hold `/stream.bin` open, and keep one picture by flipping what's changed | JavaScript | The shared code | The shared code |
| Show it | A canvas | Doubled and turned, on the LCD | Over SPI to the FPGA, which swaps it in at vertical sync |
| Play the sounds | The browser | A speaker, if it gets one | The Mac's own speaker |
| Send what's pressed | Its knobs and buttons, or a PC's keys | Its own knobs and buttons | Has none. The keypad talks to the thinkcentre |
| When there's no server | Fades the picture, and keeps trying | Says what's wrong, and keeps trying | The same |

- **Nothing's made ahead of time.** An earlier plan had the server make clips, which the ESP32 would fetch, keep and play by its own clock. That can't answer a knob, so it's dropped. If the Wi-Fi inside the Mac turns out to be bad,
  the first thing to try is a short delay there. We'll change the design only if we need to.
- **Nothing's special to one screen on the server.** It doesn't know who's asking. What a screen needs, all of them can have.
- **The code for both ESP32s is written once** and kept here, next to the server it talks to: Wi-Fi, the stream, the sounds, sending what's pressed, and the error screens. Each device adds how to show a picture, how to make a sound, and which pins its controls are on.
  It's in [`esp32/`](esp32/README.md), which says what's done. It builds on a PC as well, so it's tested against the real server without any hardware.
- **What it says when something's wrong** (Andy, December 26, 2026): the Happy Mac while the server's coming up, as if it's booting. With no Wi-Fi, how to join its hotspot to set it up, with a QR code if there's room. For anything else, such as a TCP error or a 500, that error.
  If the server can still send a picture, it draws the error itself.

### Who's watching

The display service sleeps when nobody is: it draws nothing, and uses next to no CPU. There's one rule, and it's about HTTP, not about who's asking:

- **Watching** is holding `/stream.bin` or `/stream` open, or asking for `/screen.png` or `/screen.bin` at least every 30 seconds. A key press counts as a look, too.
- **30 seconds after the last look** the show stops where it is. `/healthz` still says it's fine, and `/status.json` says `asleep`. Asking those isn't watching.
- **The next look wakes it.** The first picture sent is always a new one. After more than a minute the show begins again from the desktop with a new scene;
  locked or paused, with the same app and its latest data. Critical alerts are looked for again at once.
- **The web page** holds `/stream.bin` only while it can be seen. In a hidden tab it hangs up.
- **A viewer that vanishes without a goodbye,** as the ESP32 will when the Mac is switched off, is given up on after about 20 seconds.

An ESP32 connects the same way: it holds one stream open while its screen is on.

### The stream

`GET /stream.bin` is for every device: the console, the Mac's ESP32, and the web page, so the page shows whether it works (Andy, 2026-12-26). It never ends. It's one message after another:

| Bytes | |
|---|---|
| 1 | A letter, `K` or `C` |
| 2 | How many bytes follow, high byte first |
| that many | Packed with zlib. Unpacked it's always 21,888 bytes, laid out as in `/screen.bin`: rows top down, leftmost dot in the high bit, 1 for white |

- **`K` is a whole picture.** The first message always is, and so is one every 30 seconds or so, in case a device has got a dot wrong. A new scene can come as one too, if that's shorter.
- **`C` is what's changed:** a 1 for each dot to flip. XOR it with the picture you have.
- **A length of 0** means nothing's changed. It comes when nothing else has for 5 seconds, to say the server's still there.
- **After 15 seconds with nothing at all,** take the connection for lost and make a new one. Do the same for a letter that isn't one of those, or a picture of the wrong size.
- **Do every message in order,** since each builds on the one before. If several have come, only the last needs to be shown.
- **A slow device is no trouble.** Changes are always from the last picture sent to that device, so the server skips the ones it had no time for.

**Sounds** come the same way, for a device that asks for `/stream.bin?sounds` (December 28, 2026). Between the pictures there's a third letter:

- **`S` is a sound to play right now.** What follows is its name, as plain text and not packed. It comes before the picture it belongs to, and never more than a second late. It isn't a picture, so the next `C` is still against the last picture.
- **Get the sounds first.** `/sounds.json` is a list of `{name, url}` of the ones picked now, and each url is a small WAV with one channel. Fetch them when starting, and keep them. Somebody can pick another at any time, so an `S` may name one that isn't there yet: fetch `/sounds/` and its name, and play it if that was quick. An SE has one voice: a new one cuts off the last.
- **Mute is the server's business.** When it's on, no `S` comes, and none come in the quiet hours.
- **With `/stream.bin?sounds=all` come the ones from inside the apps, too,** as two more letters, made up like `S`:
  - **`E` is an effect:** a flap, a honk. Up to three play at once, along with an `S`, and a fourth cuts off the first. With no name, all of them stop: whoever was listening has gone on.
  - **`M` goes round and round under the rest,** such as a siren or the dance music, until the next `M`. With no name, it's quiet. Somebody who connects in the middle is told, too. If the connection's lost, stop it.
  - `/sounds.json` lists them as well, unless they're turned off. All 62 come to 2 MB, so they fit in the ESP32's 8 MB. Most are 22,254 a second and 8 bits, but not all: some are 11,127 a second, and some 16 bits, even at 44,100. So read what each WAV says (December 28, 2026).

`GET /screen.bin` is one whole picture, 21,888 bytes and not packed. It's the easiest to begin with.
`GET /stream` is the same show as PNGs, for anything else. A picture that stays up comes once more after a tenth of a second, because Chrome only shows one when the next begins,
and then every 5 seconds.

### The controls

Two knobs that press, and six buttons. A device says what was done, with `POST /key/<name>` and no body, and the server decides what that means. It answers 202, and closes the connection.

| Control | Back | On | Pressed | Held |
|---|---|---|---|---|
| **Apps knob** (left) | `pageup` | `pagedown` | `up` | `up-hold` |
| **Inside knob** (right) | `left` | `right` | `down` | `down-hold` |
| **Play/Pause** | | | `play` | `play-hold` |
| **Mute** | | | `mute` | `mute-hold` |
| **Power, Lock, Quiet, Screen Saver** | | | `power`, `lock`, `quiet`, `saver` | |

What each one does is in [PLAN.md](PLAN.md#the-keyboard), and a device needn't know. Clockwise is on. These are only names: `pageup` doesn't mean a keyboard's Page Up.

1. **A press or a hold, never both.** For the four controls that can be held, a press goes out when it's let go, if that's within half a second. The hold goes out at half a second, while it's still down, since people keep holding until
   something happens. Then nothing when it's let go. The other buttons can go out at once.
2. **One for each click of a knob,** never skipping or adding any, and no acceleration.
3. **In the order they were made,** one at a time, from a queue of their own, so a slow one never holds up the picture. Turning and then pressing at once is the most common thing anyone does.
4. **Holding doesn't repeat it,** and there's no press-and-turn and no double press.
5. **The left knob is only for apps,** and everything inside an app is the right one. The words on the screen say "the right knob", so it has to be on the right.

### How it's doing

`GET /status.json`, once a second at most. `off` says that somebody has pressed Power: a device with a backlight should turn it off, and let go of the stream. A key press wakes the show. `locked`, `quiet`, `silent` and `muted` are there, too, for a device that wants to show them:
anything can change them, so don't keep count by yourself.

## The numbers

- **Frame:** 512 × 342 × 1 bit = 175,104 bits = 21,888 bytes.
- **Wi-Fi:** 30 fps uncompressed is about 5.3 Mbit/s.
- **The stream** is about 0.07 Mbit/s on average, and 0.22 in the busiest second we've measured (2026-12-26).
- **ESP32 with 8 MB of PSRAM:** a picture is 22 KB and all the sounds 1.9 MB, so there's plenty of room.

## Blanking and burn-in

- **Bigger changes** are the server's job. Anything that looks good full screen fills it, on black with no menu
  bar. In the preview's rotation the menu bar is now lit about 40% of the time; it was about 80%.
- **Small wandering** is the FPGA's: it moves the whole picture by a dot now and then. That softens edges and text, but
  can't save solid white areas like the menu bar.
- **Short blanks:** send black frames, and keep them coming. The Mac's own video never stops.
- **Off at night and when nobody's around:** a smart outlet cuts power to the
  whole Mac, which also rests the tube's heater.
- **Occupancy sensor (maybe):** mmWave rather than PIR, so it notices someone
  sitting still. Turn off after 30–60 minutes empty, to avoid constantly power-cycling an
  old supply.
- The ESP32 loses power too. When it's back it opens the stream again, and the first message is always a whole picture.

## Drawing for this tube

- **Pure 1-bit.** No anti-aliasing, no scaling.
- **No flickering grays.** The phosphor fades almost at once, so a lit pixel
  flashes 60 times a second. Lighting it every other refresh to fake gray drops
  that to 30, which is visible. Make grays with still patterns.
- **30 fps animation is fine:** each frame is shown twice, so lit pixels still
  flash at 60.
- **Dithering:** Atkinson, as on the original Mac, wherever possible. Dither a picture once,
  then move the result; recalculated on every frame, it crawls. Radar is the exception:
  each picture really is new. Atkinson drops the faintest grays, so lift them first.
- **Style:** don't imitate LEDs. Original Mac bitmap fonts, Kare-style icons, dithered radar,
  window zooms and HyperCard wipes. No fades or dissolves.

### Look

- **It's seen from the couch, about 10 feet away,** on a 9-inch screen: 3.4 degrees wide. Letters 13 dots tall are the smallest anyone can read there. So
  capitals are at least 24 dots tall for what matters (New York or Chicago 36), 32 or more for the main fact (48, 72, 96), and never under 18 (24 point) for the rest.
  What doesn't fit is cut, or takes its turn. `couch.py` shows a scene as it looks from there. `docs/couch-pass.md` says what each scene gave up for this, in December 2026.
- **It plays by itself, as art.** Most people only look, so what's interesting, useful or fun comes to them, one thing at a time. The inside knob goes on, or back,
  through the same things, and **a click shows something extra** about the one that's up. `scenes/slides.py` does all of that.
- **The Mac's own parts stay as they were:** menu bars, title bars, buttons, scroll bars and icons on the desktop are their original size and design, never enlarged. They're
  scenery, so nothing that matters is only there. What's inside a window can be any size, as in any application. An icon or a Cairo picture used as a picture can be any size too.
- **No Balloon Help.** It can only ever be too small.

- `bs-mac-display-service/macui.py` has the shared Mac parts: gray desktop, menu bar, windows, title and
  scroll bars, alert box, buttons, check boxes, rounded screen corners. Use them so the
  scenes match.
- **Every scene opens from one shared desktop.** Its icon blinks and something zooms open in flickering
  outlines. `bs-mac-display-service/transitions.py` does all of it; a scene picks a way in with one attribute:
  - *Window:* it stays in its window (News, Notice Board).
  - *Dialog:* the Mac's face-and-"!" icon, a Full Screen check box and OK (weather radar).
  - *Splash screen:* the program's moving logo, for 1.25 seconds (stocks: our own, in 1980s stripes).
  - *Loading box:* a picture, a progress bar and the wristwatch (horoscope, Magic 8 Ball, gas).
  - *Short film:* a second or two, all over the screen. The War Room has a tank battle in wire (`tank.py`), and ATC its antenna (`antenna.py`).
- **The desktop has twelve folders** (`macui.FOLDERS`, Andy's sorting of December 26, 2026, and Games since): what's useful in New York apart from what's only fun, and numbers, horoscopes and big boards in ones of their own. Only Alerts, the Notice Board, the Stereo, the Countdown and App Search are loose. One opens on the way to a scene and closes after, and stays open
  between two scenes in the same folder.
- **Splash screens can be the real thing:** the 1980s USGS logo for the well and the quakes, NASA's worm for space. The city's DOT for Traffic Cams is under construction, with two men at work off home pages of the 1990s.
- **It's 1987:** no words of ours mention AI, or sound like it: no "Thinking…", and no "Reticulating splines…" either. A loading message says what somebody with that job would be
  doing then, such as "Reading the meter…".
- **Each source looks like the 1988 thing that would have shown it:** The Weather Channel's Local on the 8s, Mission Control's map,
  a Solari departures board, While You Were Out slips, a stadium scoreboard, the Times Square debt clock, Kermit over a modem,
  a HyperCard stack, a cassette deck. Anything with a place gets a map (`world.py`).
- Full-screen scenes arrive with HyperCard-style effects: iris, barn door, wipe, blinds, checkerboard. They leave as if
  someone hit Command-Q: a "Quit?" box, then outlines shrinking to the icon.
- **ATC is a tour, lettered like War Room** (`scenes/atc.py`): the region with how many are near each airport, then the arrow drags a box around LaGuardia, Kennedy and Newark in turn, and
  the scope zooms in and goes through a few planes on their way in or out, saying who each one is in the panel at the left. Airliners under 10,000 feet, or the higher ones too when there are fewer than four.
  Words stay beside the scope, never on it, with no old paths and no replay: that was a tangle, and with no words at all it was too bare. The knob picks a plane, and a click has its details.
- **Pick an airliner and the cockpit's printer starts** (`cockpit.py`): a second after its details open, a strip of paper comes up beside them
  with what the plane and its pilots have told the ground, in plain words. Five messages at most, with time to read each one.
- **Early Warning is an application** (`scenes/apocalypse.py`), so any page says where you are: a palette of tools on the left with the current one picked, a window on the right,
  the level in bombs, and scroll bars that mean it. The graphs scroll from two weeks ago up to now, and the map from America to Asia.
- **So is Citi Bike** (`scenes/citibike.py`): the station's window, a pair of eyes, and a window that turns through the stations nearby. The rider and the
  dogcow belong to the desktop, not to a window: out along the bottom, home along the top of a window and over whatever's there, in black with a white edge. The
  eyes follow them. Kare's dogcow looks to the left, so he's turned round to go right: **whoever moves faces the way they're going**.
- **Weather** (`scenes/weather.py`, "Local 8s" on the desktop) is the whole forecast in one app, with Comfort and the radar in it. The channel's logo, in the corner of each page, is a Mac out in the weather we're having (`logos.sky`): under an umbrella, in the sun, under the Moon, in the snow. White by day, black at night. It opens with a Happy Mac under an umbrella (`logos.weather`) until the sun comes out, and
  the same umbrella is its icon: ours, in Kare's manner, as she never drew one. Its map (`scenes/fronts.py`) is the National Forecast Chart for the
  Northeast. Everything on it is one of four textures that fall, and a click says which is which. In the chart's data, a front's teeth are on the left of the way it's drawn.
- **Comfort** (`scenes/comfort.py`) is a graph with words for areas: temperature across, dew point up, and the part we're in is white. The dew point can't be above the
  temperature, so the corner that leaves has the answer in it, large. Dots show the last day. It's one of Weather's pages, and the app called Comfort is the Weather app
  with only that page (`class Comfort(Weather)`), so there's one drawing, one title bar, one crawl and one opening.
- **Prices are drawn as sizes** (`scenes/inflation.py`, in Macro Econ): each thing stands next to itself in 1987, this Mac's year, as large as its price is next to everything else's.
  So college towers, a car is half a car, and a television is a speck. The pump really blows up the balloon.
- **Gasoline is what you'd see at the station** (`scenes/gas.py`): the sign with its 9/10, and a pump with numbers on wheels. The arrows and the chart come after.
- **What's on is posters on a construction fence** (`scenes/around.py`), pasted over the last ones. The city's list is mostly lawns being closed and weddings, so a poster takes a word that says it's for
  everybody (`SORTS`), and private things never get one (`NEVER`).
- **Look Up** (`scenes/lookup.py`) is what's going to be in the air: flyovers, fireworks and drone shows, from Notify NYC and the permits, and a duck when there's nothing. The planes have an empty sky. Never draw one with the city, and never draw the two towers in this app.
- **Streets** (`scenes/streets.py`) has parades and processions on a map, their route in marching ants, and the week's closings on the sign behind a barricade. The city's words are boiled down to one line, such as "One lane closed", so a click always has all of them.
- **Clinton & Grand** (`scenes/corner.py`) is a neighbor's camera, live, in a window: Traffi, by SKC Future Industries, which has to be named on the screen. The video's fetched only while somebody's looking.
  It's dithered in a fixed pattern, and a dot only changes when the street does, or it would shimmer. That also makes it cheap to send: 0.16 Mbit/s. Bright colors are made white, so the red boxes show. All of the camera's picture is shown,
  a dot for a dot. It's as wide as the screen only with the check box behind the held knob, and then it's all there is: no figures (Andy, December 28, 2026).
- **Traffic Cams** (`scenes/cams.py`) is any of the city's 970 traffic cameras, found on a map (`citymap.py`): a grid of nine squares, the knob goes from one to the next, and a click zooms in, until there are 12 cameras or fewer and the knob goes
  through those. The square that's picked blinks (Andy, December 28, 2026), black for white, as anything picked on a Mac is, and with an edge in between. Squares without a camera are passed over. The map's always a square, so each of its squares is the same map, three times as large. A long press on a camera
  makes it a favorite, right away and without a box to answer (Andy, December 28, 2026), and on the map it zooms out. With favorites, it opens on their button, so a click is enough. The knob should never have to wait: the pictures on either side
  are fetched before it gets there. By itself it goes through the favorites, or if there are fewer than three, others too, and of those it looks through three ahead of time and shows the sharpest: in the rain, half the lenses in town are a smear. It's a slide show, since that's all the city sends,
  so each picture gets MacPaint's dither and not the fixed pattern that video needs. The names are the city's, made into something to say (`camnames.py`). They're the Department of Transportation's cameras, and the window says so. The icon's Kare's convertible, from Cairo, on a black road so it shows on the wheel.
- **Surplus** (`scenes/surplus.py`) is the federal government's auctions, the weirdest things first (Andy, December 28, 2026). It opens on a catalog: The Weirdest, Highest Bids, Ending Soon, Nobody's Bid, Around New York, Past Auctions, and Watching if there are any.
  Then the knob goes from lot to lot, a click has what they say about it, with a button to watch it, and holding the knob goes back out, a step at a time, which it says on the screen. If nobody touches the catalog for 10 seconds, it goes by itself, as in the rotation (both Andy, December 28, 2026). How weird something is comes from `weird.py`, 1,700 words and phrases rated from 0 to 10, read off 24,000 lots that have closed: aircraft, spacecraft and scientific things at the top, desks at the bottom.
  The longest phrase wins, so a laser printer isn't a laser. More weird words add a little, and so does the price: up to 3.5 points, a point for each zero past $1,000. To change a rating, move the word to another line. `lotnames.py` makes the names readable: no serial numbers, no shouting.
  By itself it deals lots by chance, but a weird one has a much better one, and every fourth is a past auction. Those never say "sold", since the government may turn the highest bid down.
- **Emergency Management** (`scenes/oem.py`) is a telephone that isn't ringing, most of the time. Its notices, when there are some, look like a station's emergency slide, and stay a day. A click opens the whole one in a window that scrolls down by itself. It starts with the 1984 apple (`big_apple` in `logos.py`, without the year). A notice is never cut short without "…", since its last words can be "has been canceled".
- **The VIX has a meter and two words** (`moods.py`): an unusual adverb and an unusual adjective, for how frightened Wall Street is.
- **Fun about real buildings stays with the rat** (`scenes/rats.py`): its name and hat are ours. The address, the day and the finding are the city's, and nothing's added.
- **Odd news is a supermarket tabloid** (`scenes/oddnews.py`): the shouting is ours, the headlines are UPI's as written.
- **The lottery is the drawing on television** (`scenes/lottery.py`), with the odds behind a click. Tickets somebody has posted come first, as paper (`slip.py`), and a pencil goes round
  what matched.
- **A winning ticket stops everything** (`scenes/winner.py`), whether it's four dollars or the jackpot: the word, a slot machine, money falling, the ticket, and fireworks with cryptids. It goes
  through the same rules as an alert, but it's the whole screen and not a box. The top prizes count as emergencies, so they come back for an hour. It isn't in the Alarm Center: that's for trouble.
- **Colors are patterns, with a key** (`scenes/tower.py`): the Empire State Building's lights, with the words next to them. An old friend climbs it now and then.
- **Elevators** (`scenes/lifts.py`): the brass dial over the doors counts what's out of order, somebody's always stuck in the cab, and a broken escalator is stairs.
- **The Planetarium is a HyperCard stack** (`scenes/planetarium.py`), but white on black and without the menu bar, since a planetarium is dark: cards with a Home button, arrows and HyperCard's own ways of turning them. Home is a card with five chapters:
  tonight's sky over New York, the solar system in straight lines, a star quiz, and an encyclopedia of planets and stars. The knob stays inside a chapter (`turn`), and a press goes
  back Home. The sky has the whole screen and no strip: it goes all the way round in 65 seconds over a compass, with the time in the corner and a faint dashed line for the ecliptic. In the daytime it's tonight's at nine. Everything in it is computed, so it needs no feed. Shooting stars go by, and every five minutes on the screen or so a flying saucer
  (`scenes/visitors.py`). One in ten comes for the dogcow, and one in twenty lands, builds a pyramid with straight sides, polishes it, and signs it with a laser: an ankh whose loop is one of them. Holding the knob calls one. Stars are drawn larger than life, and distances in the solar system are squeezed.
- **The bus to New Paltz** (`scenes/trailways.py`) is a cartoon over a timetable. The cartoon's for fun; the small buses on the line under it are where the timetable says they are. The knob goes
  through the buses, and a press prints a ticket.
- **Screen savers** (`scenes/savers.py`, `scenes/toasters.py`) are only for the button, or picked from their folder. Besides the toasters they're our own: a city whose windows go on and off
  (nothing but windows, on real boxes in perspective, so each building shows two sides), a Happy Mac that sees the corners coming, mirrored lines, a wire maze, Life, fractals, stars and fireworks. Everything moves or goes dark in time, since that's what they're for.
- **The Inspector's restaurants are a shuffled deck** too: every one once, then a new shuffle.
- **What comes on by itself is a mix** (`mix.py`): a shuffled deck of everything, so each app gets its turn, and in between, up to half the time, what's been opened by hand.
  Those are drawn by how often, lately, with more weight for picks at about this hour and on this day of the week. A pick counts half as much after a month, and one that's left within 20 seconds doesn't count.
- **The app picker is two great wheels that meet in the middle, one for each knob** (`macui.chooser`, Andy, December 26, 2026). They're in a window that floats over what's on, with their axles just outside it. The left one has the folders on its spokes, and the
  right one the apps in the folder that's picked, round and round, with a heavier line where it starts over. The app wheel never changes the folder. Another folder sends it round in a blur, and it stops at the first app in there.
  They turn the way the knobs do, clockwise for the next one, so on the left that comes down from above and on the right up from below. A press of either opens what's picked.
  Smoked plastic covers both: the Mac's own gray for what can't be picked, with an opening over the two that are, as in a floppy's shutter. They read as one line. The spokes on either side of it stand a little further off, so its edges don't cut names in half.
  Before this there were two drums, side by side (`dae4873`), and before that a page of icons for each folder (`76b25b6`).
  It opens at the folder and the app that were picked last, also after a restart, as a Mac's folder is still open when a program quits. Before anything's been opened, it's at the recent ones.
  There's no going into folders and no Back: that took too many steps (Andy, December 26, 2026). Anywhere else, holding the knob brings up what's pinned, as a list (`macui.pick_list`).
- **App Search finds an app by its first letter** (`scenes/search.py`, Andy, December 29, 2026). It's an address book on the desktop, all in Chicago: letters on tabs down the left, for the left knob, and that letter's page on the right, for the right one. An app is under every word of its name, and under the few topics somebody
  would look for it by, so A has Aurora, and Surplus for its auctions. The names come first, then the topics, with the word it's there for. `TOPICS` has them, and a test says so if a new app has none. Every letter has something; X has only Xmas.
  Opening an app from there is the same as from the picker: it's a recent one, it comes round more often, and the picker opens at it. App Search itself isn't a recent one, and it never comes round by itself.
- **Each app has options** (`macui.options`, Andy, December 26, 2026), for the knob held down on it in the picker. All of them are kept in the settings file.
  - **Pin** puts it in the Pinned folder, up to 12 of them, and beside it a pop-up menu says where. The menu shows everything pinned in the order it would be, and the check mark is where this app was.
  - **Hide** keeps it from coming on by itself. It can still be picked. Alerts still pop up, and a new emergency still brings Alerts on, even if that's hidden.
  - **Time to Show** is how long it's on when it comes on by itself. Opened by hand it's always Long. The slider is the volume control from Apple's 1984 Control Panel, lying down, and the rabbit and the tortoise are the ones from its keyboard speed.
- **Short, Medium and Long aren't only times** (`tour.py`): each app has its own three lengths, and shows what's worth it in each. Medium is the app as it is. Short, 10 to 30 seconds, is what matters most: today's
  temperature and the days ahead, the top two stories, the DEFCON. Where nothing matters most, such as odd news or Japanese, the parts take turns from one visit to the next. Long, up to 3 minutes, adds what a click would show,
  each thing once, or what there isn't usually time for: every price, the other seas, more planets. An app with nothing to add goes slower. If an app that's on already is opened by hand, it starts again as Long.
  A new app gets all that from its stops; the attributes at the top of `tour.py` are for when it knows better.
- **The Casino** (`scenes/casino.py`): each bet at Kalshi or Polymarket is on the game that suits it. A yes or no is a slot machine with Kare's fruit, a contest is a race,
  and the rest are wheels, with slices as wide as the odds. The inside knob's click plays one, and how it comes out is luck at the real odds. No money, and no way to bet.
- **Etch A Mac is a toy with two knobs, and so is this** (`scenes/etch.py`). It breaks the rule that the left knob is only for apps, as only NYC Party, Tetris, Missile Command and the Stereo's volume do besides (Andy, December 26 and 27, 2026): there it draws across, the right one draws
  up and down, the left button quits, back to the list of apps, and the right one shakes it. Only while it's in somebody's hands, though, and the buttons on the screen say so. When it comes round by itself, the left knob still picks apps, and it draws
  by itself: "hello" as in 1984, New York, or one of Kare's pictures from Cairo, turned into a single line by walking over its dots (`walk`). What somebody drew comes round first, until it's shaken or the server restarts.
  Anything else that needs both knobs says `both` and has `turned_left(way)` and `quit()`.
- **The Stereo works like one** (`scenes/stereo.py`): the knob skips songs, a press pauses, and the reels and the counter stop with the music. It opens at once, over whatever's there, with no desktop. What the knobs do is on three Dymo labels (`dymo.py`), stuck on a little crooked, each on its knob's side. Between them the tape counter has small wheels that roll like an odometer's. It counts seconds, not minutes, as those did: 059, then 060, with a fourth wheel from 1,000. The last wheel never stops turning, one number a second, and takes the next one with it from 9 to 0 (Andy, December 28, 2026). Sonos only tells whole seconds, so our own clock turns them unless it's more than 1.25 seconds off. They spin to wherever another song is. There are no level meters, since they'd be made up (Andy, December 27, 2026). The tape going from one reel to the other is how far the song is; there's no other bar, only an arrow for those who never had a cassette.
- **What can be chosen inside an app is behind its own knob, held** (`prefs.py`, `macui.settings`): a dialog box with pop-up menus, check boxes and Done. An app only has to list them in `settings()`. It's kept with the show's other settings, and the app starts over with it.
- **The Magic 8 Ball has somebody in it:** 124 of them, and everybody takes turns unless one's picked. Their name is in the corner of the ball. An answer that's too long for 36 pt on the triangle comes closer until it fills the screen. What they say is in `bs-data-service/data/magic8.txt`, made for editing by hand.
- **The Notice Board is a hand with a card, and one thing beside it** (`scenes/notice.py`): the picture that came with the notice, a QR code for its link (`qr.py`), its icon (`clip.py`), or an engraving. A picture and a code go one over the other. The words are written, stamped or pointed at, and the picture arrives in any of a dozen odd ways, dealt anew each time (`engraved.py`). Small words get a magnifying glass, with the card still in sight behind it. A click on a code holds the card up close: its edge and the thumb stay. `gallery.py` is a web page of every picture there is to ask for. High priority goes first with a frame that blinks. Holding the right knob has Add More and Throw This Away, which asks "Throw this notice away?", on Cancel; an app does that with a `question()`.
- **The moon is in its window or it fills the screen,** by a check box. It used to go from one to the other.
- **The horoscope shows only the signs that are checked** in its box: all twelve, unless somebody says otherwise. The same box has the zodiac: Sidereal gives the dates when the sun is really in front of those stars, about 24 days later than the traditional ones (Lahiri's reckoning, as in India). What a sign says is the same either way.
- **A curtain with moons and stars** (`mystic.py`) closes over the desktop and opens on the horoscope, and again on the way out, in place of the usual boxes (`curtain`). The signs turn into each other eight ways, one after another, in a rush of sparks: HyperCard's iris, wipe, checkerboard and blinds, and a star, a moonrise and a swirl. Each sign's stars turn into its words the same way, but never in the one that the sign came in by.
- **57 things can happen to the moon** (`scenes/lunacy.py`, `scenes/menagerie.py`, `scenes/apollo.py`): it's cheese, an egg, a yo-yo, a record; a cow jumps over it; it unexpectedly quits; a white elephant balances on it; cryptids walk in front of it and say sorry; it comes closer, by real maps, down to Neil and Buzz and a photograph. One is only for December (`SEASONS`). A click deals the next one from a shuffled deck, so all of them come before any comes again, and clicking during one goes on to the next. One moon in twelve has one by itself, and a moon that's locked on the screen has one every half hour (`stirs`). In the window, a click fills the screen for as long as it takes. The knob still turns through the facts. The moon is full for most of them, whatever tonight's phase, so there's something to see on a new moon. To add one, write a function with `@egg(seconds)`. An app does this with `clicked()`.
  or loading box (`straight`). Holding the knob opens the catalog, the household's Sonos
  playlists as tapes, and its favorite albums with a record on them. It looks for new ones each time it opens. The Apps knob is the volume here, as Andy asked, though it's for apps everywhere else (`both`): one click is one step in the living room, up to 60. It looks like a television's from 1990 (`osd.py`), with a taller block where the volume usually is, and the other rooms follow in the proportion they have in `SONOS_ROOMS`. One goes on in the living room, the dining room and at the desk together, each at its usual volume (`SONOS_ROOMS` in `settings.env`). Skips and pauses happen right away,
  but **starting something new in the house waits for a press** (`settle = None` in a scene): only going past it never does.
- **Alerts isn't there on a good day** (Andy, December 28, 2026, in place of the happy Mac that used to be). Somebody who opens it gets the talking face, "Nothing here", and two buttons: Settings, for which alerts pop up and for how long, and OK.
- **Trouble spots**, in the War Room: 21 papers from every part of the world. A headline is scored by what was done, by whom, how many died, how many papers have it, and whether that's unusual there (`feeds/flashpoints.py` keeps count for three weeks, so that part starts working after five days). Two places from one part of the world, and then the others get their turn. When three papers agree that something's very bad, it's a Notice in Alerts, once a day for each place.
- **Supreme Court** (`scenes/scotus.py`): an application with windows. The two sides sit in the pans of a scale, which never settles, and then there's the question. A decision comes with the gavel. A click on the building shows the bench, seated as they really are: the chief in the middle, then by seniority from one side to the other. They have no faces, on purpose.
- **Wildfires** (`scenes/wildfires.py`, `smokey.py`): it's Smokey's own face, from the Forest Service. His sign says how many are burning, not how dangerous it is today: the only sources for that ask programs to stay away. The map closes in on the four biggest. Clicks are the real outline of a fire next to Manhattan, and how many were started by people.
- **Air Quality** (`scenes/air.py`): the view of midtown, or of the Gunks, with as much haze in front of it as there is outside, lit or dark by the hour. The canary sings up to 50, sits up to 100, hunches up to 150, and then it's on its back. A click is three months against what's usual.
- **The Sea** (`creatures.py`): seven visitors take turns, 20 seconds each. **New Paltz** (`bigfoot.py`): one time in three, somebody walks by.
- **Notice Board** (`scenes/notice.py`, `engraved.py`): nobody knows how a notice will arrive. The words are written by a hand with a pen, or stamped, or somebody walks on and points at them; the picture comes by one of a dozen odd ways, or is stamped a bit crooked; a handkerchief may wipe the card first; and small words get a magnifying glass, which grows until they can be read from the couch, with the card still behind it, then shrinks and is taken away. It's one real hand, with its card taken away and other things put in it. No engraving comes back until all of them have been.
- **Cat Facts** (`scenes/catfacts.py`, `kitty.py`): a photograph in a window for four seconds, then one fact at 36 pt, and a cat with the run of the desktop. It walks on top of the window, hunts the arrow, bats the scroll bar, sleeps, gets out of the Trash, types, and pushes things off while it looks at you. There are 17 of these, dealt from a deck, with five coats. The cat's drawn by code, as balls in a row with one line around all of them, so that a new pose is a few numbers. The one that runs is Muybridge's, from 1887. The right knob goes from fact to fact. A press gets the cat to do something else.
- **Geology** (`scenes/geology.py`, `gneiss.py`, `rocks.py`) is a program for school, with windows, menus and Dr. Ruby Gneiss (you say it "nice"), who talks in a balloon. The ages of the Earth as one day on a clock, and down a cliff on a rope; 600 million years of continents, with a star on New York; plate edges, volcanoes, earthquakes, mountains, water, ice and the rock cycle in cutaway, each rock in the pattern geologists use for it, more or less; and 20 fossils, knocked out of the rock with a hammer. She also climbs 13 periods of time like stairs (`deeptime.py`), shows films of what went wrong (how we got the Moon, the snowball, the meteor) and of the sea going up and down, and has 21 slides from her vacation, from Sideling Hill to the Himalayas (`geofacts.py`, `getplaces.py`), and 61 facts at 36 pt. `rockkey.py` is a tree to find out what rock it is: 14 questions and 18 rocks. A click on it hands over the vinegar and the hammer, the knob picks the answer, and a click goes down that branch, with a little map to show where you are. By itself it's a class of seven, dealt from decks, and in one class out of three the last fossil runs away. The inside knob goes through all of it. A click is a pop quiz, or more about a slide or a step, or for a fossil, how it was pictured in 1893, or the Earth it lived on. The coasts are today's, carried back with their plates, since nobody knows where the beaches were. `getplates.py`, `getfossils.py` and `getplaces.py` made what's in `data/`; they don't run on the thinkcentre.
- **Cryptids** (`cryptids.py`): Bigfoot, the Yeti, Mothman, the Jersey Devil, Nessie, the Flatwoods Monster, a jackalope and a tsuchinoko, all cut out the same way, each standing, walking, dancing and in outline. They turn up now and then: by the well in New Paltz, under the aurora, on the iceberg, in the harbor, on the bus and in front of it, in the museum, in the rats' lineup, by the big dish, among the toasters, and in front of the moon. One is dancing at the end of the Wire Maze ("You found me!"). One time in five, one leans into the Etch A Mac, leaves, and draws itself. And one scene in 70 (`show.PEEKS`), somebody leans into whatever's on, but never an alert or a game.
- **The Countdown** (`scenes/countdown.py`) goes all year, to every major holiday in America and Japan. Each has a picture of its own in fat dots (`printshop.py`), on one of The Print Shop's pages from 1984: a sign with a border, a banner on fanfold paper, a poster with rays, or gift wrap. Christmas and New Year keep their streets, and the day before either, it's the only one. On the day of anything, nothing is counted: it's a party (`PARTIES`), another two each time. Birthdays are in `config/birthdays.txt`, which stays out of git. The next three come by themselves, the inside knob goes through the year, a click says what one's about, and holding it picks the country. Japan's begin at midnight in Tokyo. Its icon is Kare's present.
- **Space View** (`scenes/spaceview.py`): the last 24 hours of the Earth from the weather satellites, as a film in dots that hold still, and NASA's best pictures, which come in a line at a time as Voyager's did. Two films and three pictures a visit, dealt from shuffled decks. Holding the inside knob picks the Earth, everything else, or both. The pictures are chosen by hand (`bs-data-service/feeds/spaceview.py`), as they looked in one bit. Its icon is Kare's Saturn, from Cairo.
- **NYC Party** (`scenes/nycparty.py`, `minigames/`) is 30 games about New York, a few seconds each, for one knob or both. A subway sign before each says what the knobs do, and Kare's hand points at them. The points are subway tokens, up to 10 a game, and they fall into a backpack at the end. In Office Job there's a Post-it on the monitor, out of about a hundred, and some are about the month or the week (`indoors.stickies`). Street Fight has 39 pairs (`minigames/fighters.py`), dealt from a shuffled deck: a new one is two drawings and a line in `FIGHTS`. About one punch in eight is a flying kick, a spin or a combo instead (`Fighter.COOL`). In Haggle, the man on 47th Street has a price that he won't say, and a good one is within 20% of it; his counters were tuned by playing it a thousand times in each of three sensible ways, so that they win about half. In Wash Rotation the undercover cop has 17 ways to say that they're under arrest (`BUSTS`). In Subway Sleep one's eyes are shut for about 5 seconds, or longer if one shuts them early. The time that's left isn't shown (`Mini.clock`), and the dreams keep time badly on purpose. In The Gallerist each shop on the block wants half a million, more or less, and won't say, but what the owner does say gets warmer; the checks aren't refunded. It ends with an opening, one piece from each gallery (`minigames/galleries.py`), or if nobody sold, with the owners dancing in the street. Every other game ends with a picture too (`minigames/endings.py`, `endings_indoors.py`), 4.4 seconds, one for having done well and one or two for not: what became of everybody. A press skips it. In one game out of four (`kit.GUESTS`), somebody isn't a person: whoever a game lists in `guests()` can turn out to be a cryptid, and it walks, dances and sits like the others, or a game's `draw` finds a place for its `visitor` (the Landlord paints over them). Eat a Slice, the self-checkout and the revolving door have none. By itself it plays one, two or three of them, for Short, Medium and Long (`GAMES`, `Round`), with its own bots, which are good but not perfect. It's over when the backpack's full, so how long that takes changes while it plays. The first touch brings up the title, to pick one game or a round of six. While a round's on, both knobs are for the game, and a press of the left one leaves, except in Eat a Slice, where it bites. `minigames/kit.py` has what they share: a pen with 256 grays that are dithered at the end, the New Yorkers (any hair, hat, skin and shirt, from the front or the side, drawn from a few numbers), the signs and the tokens. A new game is a `Mini`: what it's called, what the knobs do, `turn`, `press`, `step`, `draw`, `time_up`, and `bot`. Add it to `GAMES`, and how it ends to `ENDS`. In Street Fight the computer takes whichever knob nobody touches.
- **Building Codes** (`scenes/codes.py`, `building.py`, `morecodes.py`, `citycodes.py`) is a corporate training course from 1988, with Inspector Ida Beam in a hard hat: 76 lessons in plumbing, wiring, building and New York, each a drawing that moves, and 32 questions with three answers. The knob goes from page to page, and a click gets one more thing out of her. On a question, a click begins the answer, the knob goes between the three, and a click hands it in; the certificate at the end counts them. Held down, the knob brings up the four chapters; a click on one brings up its lessons, with a check mark by each that they've been to, and a click on a lesson goes there. Held again, it goes back a level. By itself it gives one lesson from each chapter, a question and the certificate. The numbers in the first three chapters are from the national codes (IRC, IPC and NEC), and New York City's own can want more. The New York chapter has 22 of the city's own: Local Law 11, sidewalk sheds, fire escapes, how bright the signs have to be in Times Square, setbacks, heat, window guards and so on.
- **Phrases** (`genki.Phrases`) goes one speech balloon at a time (Andy, December 27, 2026). It asks in Japanese or in English, and the answer is the other one. By hand, the knob goes from balloon to balloon and on into the next card, and a press shows or hides the answers on all of them until that person's gone. Two quick presses bring up the options, or holding the knob does, as everywhere: the first press of the two is taken back. What used to be behind a press, when to say it, is in the Long version.
- **Three old games** (`scenes/oldgames.py` is the cabinet, `oldgames/` the games; Andy, December 27, 2026): Tetris, Missile Command and Oregon Trail. Mario Bros. was the fourth, until Andy took it out on December 28, 2026. By itself each one plays, as in an arcade. A touch of the right knob, or opening it by hand, and it's somebody's: a page says how, then a new game. By itself, Tetris lets each piece float down in its own time, whatever level it says it's on: it's for watching, and it was stressful (Andy, December 29, 2026). In Tetris the left knob moves, the right one rotates and a press of it drops. In Missile Command the two aim and a press fires. The left one's button leaves. Oregon Trail is all on the right knob, so the left one still picks apps there. The best score lasts until the server restarts. All the pictures were drawn here; none are from the games.
- **The Games folder** has the things that somebody plays: NYC Party, the three old games, GTA VI, Etch A Mac and Arithmetic. The Lottery's there too (Andy, December 28, 2026).
- **GTA VI fell through a time machine** (`scenes/gta.py`, `miami.py`): Grand Theft Auto as Sierra would have sold it in 1987, on 638 floppies, with the first Larry's manners. Seven sets to walk through, and Miami from above. It's drawn at half size in fat dots, in its own lettering: inside the game there's no Macintosh (Andy, December 27, 2026). Only the inside knob: on foot it walks, and a press asks what to do; in the car it steers, a press is the gas, on and off, and two back up. By itself it plays itself, by turning the same knob, and it does that too when whoever's playing has been gone 25 seconds. It's a new game every time it's opened, so the loading screen always comes up, and a press skips it (Andy, December 27, 2026). Whatever they answer, they're old enough. At home, left of the beach, there are chores, and the knob's what's in their hands: it pushes the vacuum, rolls the paint, and lifts the weights, while the other one gives advice. Crime doesn't pay: the store has five dollars or a candy bar, the bank has a big bag with a dollar sign on it, and there's a fight to be had in the bar, a cartoon one, in a cloud. Then it's a run to the car with it overhead, and a getaway that never works: when it's playing itself something happens to the car after half a minute, and somebody who's really good at it runs out of gas after five. Every one ends with BUSTED, their booking photos, and the first disk again. A job has one place to get to, from somewhere along the beach. Then it's MISSION COMPLETE, and they're on foot at the Flamingo. Stopping the car for a few seconds asks if they want to get out, unless the police are there (Andy, December 27, 2026). Between the bar and the store is Rent-a-Disguise, with 13 costumes for either of them: the knob goes through them, on the person, and a press is that one. The dark glasses stay on. They wear it everywhere, to the dance floor and the booking photo, until the first disk comes up again. Hitting anything brings the police, one car for each star up to four, some from behind and some from ahead: they go straight for the car when they can see it, and along its trail when they can't, so they never cut through a building. Stopping next to one is being caught, and staying out of sight loses them. So does the Pay 'n Spray (there are four, and an arrow to the nearest when they're wanted): the car comes out another gray, for ten dollars. Lucia carries whatever flamingos they've taken, even into the booking photo. There's dancing at the Last Disco, where each turn's another move, and Bigfoot's there one time in four. The jokes stay PG: people always jump out of the way. Its icon is Kare's palm tree, from Cairo.
- **Middle-earth** (`scenes/quest.py`): Dark Castle, 1986, with somebody else's heroes. One famous line at a time in Venice, over a room from the story that moves a little, with the game's strip along the bottom. Some lines are the movies' and some the book's; a click says whose it is and where it comes from.
- **Flight Tracker** (`scenes/tracker.py`): a clock with flaps, as at the airport, counting down to when somebody's flight leaves or lands, and the way from one place to the other along the bottom. Then a map with night on it. Where the plane is when nobody hears it is a guess, and the map says how long ago it was heard. A click tells the rest.
- **Astronauts** (`scenes/astronauts.py`): the crew floats by their station with their flags on their chests (`flags.py`), and then each has a page with their portrait in dots, or a suit with the visor down if there's no portrait. Their faces are only in their own portraits, never in the drawing. A click is everybody's days in space, as bars.
- **Launch is a vector display from the 1970s** (`vector.py`): lines, and nothing filled in.
- **Stocks** (`scenes/stocks.py`, Andy, December 28, 2026): holding the right knob has a menu for each one: off, on, or an alert when it's moved that much in a day, and again each time it moves that much more (`alarms.moves`). Those pop up, but aren't in the Alarm Center. Add More goes to the data service's page, which takes a name or a ticker. The graphs of three months and ten years also say what that comes to in a year, compounded.
- **Macro Econ is the whole economy in one app** (`scenes/macro.py`, Andy, December 28, 2026): what was at the back of Stocks, Inflation and the debt clock. Stocks has only markets. By itself it shows some of each kind, with others taking turns, and holding the right knob says which kinds there are.
  **It's a set of Macintosh applications, each with a few windows and a slider under them that works them all** (`scenes/tools.py`, Andy, the same day). The slider is the Control Panel's volume control (`macui.slider`), at its own size, with what it's at in large type beside it. By itself, the arrow drags it. The right knob goes from one application to the next, a click takes hold of the slider, which turns black, and then the knob moves it until another click lets go. It never takes hold by itself.
  - *Yield Curve*, by week: a wooden roller coaster. The past year goes by, and then three cars ride it, slowly up and fast down, with last year's in dashes.
  - *One Hundred People*, by month: those without work are only outlines, and the others do the wave. Two small windows have the numbers.
  - *Inflation*, by month: a window each for Headline CPI, Core CPI, PPI and PCE, its real names, with one line of words and then a chart from edge to edge, shaded as far as the slider has got. The four have one scale, and dashes at the Fed's 2 percent. There were trucks (Andy took them out the same day: the charts are what matters).
  - *A Century of Inflation*, by year, and a balloon as big as it was. When prices fell it lies on the floor.
  - *One Dollar*, by year, as large as what it buys. *1987 and Now*, by thing.
  - *National Debt*: the sign near Times Square turns over in its window, and the slider says what it adds while you wait, from a second to a year.
  - *Coming Up*: a notch for the day of each report, and the Mac's own watch waits for it.
- **A box of settings with more than five menus scrolls,** and its menus line up (`macui.settings`).
- **Alerts are alert boxes,** a stack of them, with the talking Mac twice its size and a moving picture of the trouble. The menu bar blinks first, as it did with the sound off, each box beeps, and the arrow clicks through them. Closed by hand, a box's button goes black for a moment first. A real danger gets a picture but no joke button. An ntfy message is only its words, large. A critical alert is a plain box over whatever's on, with just the face, a title, the message in large type and Don't Panic: the whole screen blinks twice, slowly, and after 20 seconds, however long the others are set to stay, the arrow comes over and clicks the button. It comes back every 2 minutes for an hour. With a link, its words and its QR code take turns. So they do in the Alarm Center. If there's a web address in what an alert says, its code is at the bottom of the page with all of it (`alarms.address`). Everyday news of a flight pops up, but isn't in there. The Quiet button lets only emergencies through until 4 in the morning. A second press stops those too, with a crossed-out bell in the menu bar, and a third brings everything back. Each says so with one of Apple's three talking faces of 1984: "!", none (ours: the same one without its balloon) and "*". An alert waits while the app picker or a box of options is open, since the knobs are theirs then. **One that pops up has two buttons, Acknowledge and Close** (Andy, December 28, 2026): the right knob goes from one to the other, either way, with the ring and the arrow on the one that's picked, and a click clicks it. It starts on Close. One that's acknowledged never pops up again, and for a day neither does anything about the same thing (the same warning sent again, the same flight, the same stock), unless it’s worse (`alarms.hush`). It’s still in the Alarm Center, and holding the knob opens that. With somebody at the knob a box stays 12 more seconds, and left alone it always clicks Close.
- **The Daily Macintosh, the dictionary and Wikipedia are things you page through:** a paper with a story to a page, a book, a stack of cards. The pages turn by themselves (`paint.turn_page`). In the paper, a click has all of the story, from NPR's pages of only words, with a code for it at the end. One from history goes on with how Wikipedia's page about it begins. Long text is its first sentence or two, in its own words.
- **Power is SimCity,** then a box with how many hair dryers it all is, and one with a pie chart in MacPaint patterns: the city is for fun, the box is for reading.
- **Modem is Mac Kermit,** version 0.9(40), 1988, with its own menus and a hello from the frog. It dials behind that, and NPR's 1971 logo scrolls by in letters, then the headlines, twice the size. A click asks it for the start of the story. No login, no file transfer: straight to the news.
- **A game to come is TV before kickoff:** the crowd, the field, and each team sliding on from its own side with its city over its name. Visitors are on top and
  white, home's black. Football has helmets, basketball has basketballs, and for baseball the visitors have a bat and home has a glove, since visitors bat
  first. A helmet has the team's first letter: the real logos are the teams' own.
- **A game on now is an arena:** the light-bulb scoreboard over the crowd, and little players acting out the last few real plays. Ours are solid and go to the right.
- **Too much for one visit?** A scene with a `begin()` goes on from where it was last time: the horoscopes do three at a time.
- **The sea is as high as the buoy says,** made of plain waves on top of each other, and seen from a small boat through a long lens. Only the duck isn't to scale.
- **The harbor is through a periscope** in the Upper Bay, with the real ferries at their real bearings. They're drawn a little large, so they can be made out.
- **A hundred years ago comes spinning in** like a newspaper in a movie. The Library of Congress knows where each word is on the page, so
  the largest headlines can be cut out. Ones with words that were ordinary then, and are slurs now, are left in the archive.
- **The inspector is a detective,** with rain and a street lamp, and ends with the city's own report: the grade card on the left, as on the real one, and what was
  wrong on the right, pests first. Only his voice is made up: his lines are in `scenes/noir.py`, and take turns. Names, dates, points and grades are the city's. New York gives an A, B or C, never an F, and when it
  hasn't given one the card says Grade Pending. These are real places, so the report's short words never say more than the city's code does.
- **The museum has a sculpture in every room,** and they come from a shuffled deck (`Museum.deck`), so each has its turn before one comes again. Two rooms are
  photographs, the Louvre with the Winged Victory and the Accademia with David. Two are ours: a mobile that turns, and a cubist head. The rest are statues from Andy's
  list, each cut out of a photograph and stood on a plinth with its name, in one of seven halls drawn in `scenes/rooms.py`. Marble goes in the dark halls and bronze
  in the light ones, or it can't be seen from the couch. To add one: a line in `data/rooms/statues.json`, then `getrooms.py`, which also writes the credits.
  Only sculptures in the public domain in the US, and photographs that are free to use. Calder's, Giacometti's, Moore's, Bourgeois's, Koons's, Botero's, Cornell's
  and most of Picasso's work is still in copyright: don't copy it. The Chicago Picasso isn't, because a court said so in 1970.
- **The War Room is a vector screen** from a movie of 1983: only lines, capitals drawn stroke by stroke, a wire globe that swings round and locks on. It says what's known and how old it is. Trouble spots come from the `flashpoints` feed: a headline has to name a place and something military. The hottest for each place gets the globe, with its words under it.
- **MTA is two things:** the board, and behind a click the signs, white on black with the stripe and the lines' own bullets, as they hang in the stations. The knob stays with whichever is up (`turn`, `jump`). Something wrong right now comes round by itself after the board.
- **ATC has only the coast, the runways and triangles.** Rings and heading marks hid the map. Tails are the last six miles. The knob picks from the scope that's up, the region or an airport, and begins with the plane it's talking about (`looking_at`). It opens with its antenna going round and a signal bouncing off an airliner (`antenna.py`).
- **Deep Space has the Voyagers in it** (`scenes/voyagers.py` is only a part now): who's on the line, then the two farthest things there are.
- **An alert's details are one long page** that goes up by itself (`scenes/reader.py`): its title again, large, how bad, how long, then every word.
- **Anything longer than its window follows the knob** (`Scroll` in `scenes/reader.py`, Andy, December 28, 2026). It goes down by itself, for people who only look, until somebody turns the right knob: from then on it's two lines a click, up or down, and it stays where it's put. At either end it
  stops, and a press closes it, so the knob never leaves in the middle of reading. It stays open for as long as it takes to read. One that fits its window lets the knob go on to the next thing, as before. The signs about trouble on the subway scroll too, but aren't opened, so past the end of one is the next.
  With only one alert, a turn opens it. A scene does this with `reader.show()`, or by leaving a `Scroll` in its `reading`.
- **The lessons in the Japan folder teach beginner's Japanese:** an abacus, a practice sheet with a brush, flash cards that turn over, Japanese first in one app and English first in another, and two of
  Cairo's people talking with subtitles. The Japanese always comes first, then a few seconds to guess. The click has more: how to count
  things with that number, the letter's whole column, a sentence with the word, when to say the phrase. Each visit goes on from the last.
- **An airplane's details have a map of its route,** a great circle, with the airplane where it really is. It's from the route on file for
  the flight number. With none on file, the map only says which way it's headed: nothing's made up.
- **Lessons are read from across the room:** Japanese in smooth outline letters, drawn at the size they're shown (`kanji.large`), and never a small font blown up.
  English is 24 points or more. What doesn't fit at that size takes its turn, or goes.
- **Japanese names** are in KanjiTalk's kind of letters, by `kanji.py`: the 1984 fonts would leave a blank.
- **311's phone is the Calculator** desk accessory with a receiver. It dials next to the city's seal.
- Seals and the USGS badge hold still. Only NASA's worm draws in.
- **What makes a sound** is picked in the Sounds app (`scenes/sound.py`, `sounds.py`, December 28, 2026), in the Control Room folder, or by holding Mute. It never comes round by itself. There are five things to pick for:
  an alert, an emergency (once, as its blinks start; in the Alarm Center each box of the stack beeps as it pops up), a message box, the knobs, and opening an app, which starts as None. Turning in a menu plays each one, a press keeps it, and holding the knob changes nothing. OK goes back to the app that was on before.
  Turning Mute off plays the alert, as the Control Panel did, to say how loud it is. The other buttons say nothing. In code: `Show.sound(event, after)`, or for a sound that goes with a picture, a scene's `noises`. Those play once each time it comes on.
- **The sounds inside the apps are ours** (`effects.py`, December 28, 2026): made out of numbers, so they're in git, all but one (below), and listed at `/sounds` under the Mac's own. They're heard only when somebody has opened the app or is using its knob, and for 3 minutes after the last touch. An app that comes round by itself is silent.
  "Inside apps" in the Sounds app turns them off. In code: a scene has an `effects.Din`, and tells it what happens as it draws: `play`, `follow` for what goes by the clock, `step` for what turns over, and `loop`. The show decides if it's heard. An app's own sound takes the place of the knob's click.
  Who has them: the Modem (its call takes 2 seconds longer when somebody's opened it), the War Room, the flaps of Flight Tracker and MTA, Trailways' horn, the Casino, the Lottery, the Supreme Court, the Horoscope, The Daily Macintosh, Tetris, Missile Command, Oregon Trail and GTA VI. Not ATC (Andy, December 28, 2026). The War Room's klaxon is for a DEFCON that isn't what it was when somebody last looked.
  A lottery ticket that wins rings by itself, since that's an alert.
  The Horoscope has wind chimes: down all of them as its curtain closes, up as it opens, and a few of the smallest for each change of page. A curtain is the only thing that's heard between two apps, and also only if somebody's there (`Show.stage`).
  In GTA VI's lounge the music's muffled until somebody plays the jukebox. Then it's as loud as on the floor, for 48 seconds. Small loudspeakers have no bass, so nothing should be only that.
- **The War Room's text has a recording:** the blips of a movie's display as it writes, 13 of them in .76 seconds, going round and round while something's being written, and pausing when the text does. A WAV in `data/recordings/` with the name of one of our sounds takes its place, and this one's `Chatter.wav`. It isn't ours, so it's not in git: without it, the War Room has the chatter from `effects.py`. It's 16 bits at 44,100, since half of it is higher than 22,254 can hold.
- **It's quiet from 10 PM to 8 AM,** unless the Sounds app says otherwise. Quiet is quiet: even an emergency only blinks then. Picking a sound in the app makes none either, so the app says it's quiet now.
- **Where the sounds are from:** Simple Beep, Clink-Klank, Boing and Monkey are an SE's own four, sample for sample from the April 1987 system disk (`getsounds.py`), and so is the app's loudspeaker, which was the Control Panel's. The rest are from later Macs.
  Some of those were in stereo, and an SE has one speaker, so they're mixed to one. All of them can be heard at `/sounds`. They're Apple's, so none are in git.
- **The bomb says why** when someone asks for a scene that has nothing to show. The scene that's on carries on after it.
- **An empty app stays out of the rotation, and says so in a few large words** (`macui.empty`, Andy, December 28, 2026): Alerts and the Flight Tracker with the talking face, the Notice Board with an engraving, dealt from a deck of empty chairs, an open trunk and people who shrug. Beside OK is a button for whatever could only be done
  inside the app: Settings, or Add More. The box goes away after 6 seconds if nobody touches the knob, and the scene that's on carries on. An app does this with a `bare()`. When the last notice is thrown away, the next app comes on. The bomb is still there for trouble, such as no word from ntfy.
  The board's own web page is always up, so with no notices it has its two cards about the moon.
- **Add More** (`macui.add_more`) is in the settings of the Notice Board, the Flight Tracker, the Lottery and Stocks: a card with a QR code for the page where all of those are posted, and its address in letters. Each goes to its own part of it, with only that showing and a link to the rest (`adds`, as in `/post?lotto`; Andy, December 28, 2026). It's up for two minutes, or until a press. The Notice Board's settings have Throw This Away, too, which still asks first. In settings that's a `prefs.Button`.
- The way in plays once, and then the scene loops.
- No clock in the menu bar. That was because pictures were going to be drawn ahead of time. They're live now, so there could be one.
- **Icons are Susan Kare's originals whenever there is one** (`art.original()`, from the 1984 system disk). Our own are the moon,
  radar, plane, newspaper, scope and chart, in `bs-mac-display-service/art.py`, and most of those in folders, in `icons.py`: 1984 had no
  satellite dish. Cairo supplies the rest, and most of the little pictures inside the scenes.
  More originals to draw on, as screenshots: `reference-docs/macicons/` (MacWrite, MacPaint, MacDraw, HyperCard, Font/DA Mover,
  Disk First Aid, ResEdit and others).
- **Fonts are the real 1984 bitmaps** (`bs-mac-display-service/getfonts.py`). Chicago for anything the Mac itself would say.
  Otherwise New York for reading, Geneva for small print, Monaco for fixed-width (Geneva isn't), London for
  mastheads, Cairo for pictures. Whole-number sizes only.
- **Emoji become Cairo pictures** (`bs-mac-display-service/emoji.py`): Cairo was the emoji of 1984. The thumbs, heart
  and crying eye are ours, drawn to match. Ones with nothing close are dropped.
- The dogcow is the actual pixel design, `z` in Cairo. (A homemade one was tried and dropped 2026-12-22.)
- 19th-century engravings suit the screen and the era: everyone pasted them into MacPaint
  around 1990. Take them from scans of the original books, which are out of copyright,
  not from modern clip-art collections, or a picture with somebody's watermark on it. They're in `bs-mac-display-service/data/cuts/`; list sources in the README.
- The moon is NASA's map of it, lit for tonight's phase. Its libration and tilt
  aren't modelled; north is up.
- Stars are real, in their real places (`bs-mac-display-service/sky.py`): around the moon, and
  looking north from New York behind the plane.

## Reuse

- `~/code/andysbullshitdisplay`: lots of data feeds, and a PC build (`host/`)
  that runs them. They're written for 8 characters, so we'd want the data
  underneath, not the finished text. **Decided 2026-12-22:** leave that project alone
  and use it as inspiration; this repo has its own small feeds in `bs-data-service/feeds/`. It may read ours instead one day.
- `~/code/led-weather`: radar fetching.

## Plan and status

Both are in [PLAN.md](PLAN.md).
