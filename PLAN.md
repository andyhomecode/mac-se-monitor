# Plan and notes

What's next, what's done, and what we've learned. The design itself is in
[DESIGN.md](DESIGN.md), and the wiring in [hardware/WIRING.md](hardware/WIRING.md).

Last updated 2026-12-27.

**Priority: the core first.** Get any picture from the server to the CRT, reliably.
The scenes are ahead of the hardware: there are 94.

## Where things stand

**Start here next: S2, the director** (under Server structure), or the SPI protocol (step 2). The data service (S1) is done and
running on the thinkcentre.

| Part | Status |
|---|---|
| Mac video timing in the FPGA | Worked on the real CRT in 2025, on the Primer. Moved to the Nano: passes simulation and builds |
| SPI receiver, two frame buffers | Not started |
| ESP32 player | Not started |
| Data service | `bs-data-service/` runs in Docker on the thinkcentre: 95 feeds, as files and over HTTP, with a status page |
| Display service | `bs-mac-display-service/` runs there too: picks and draws 94 scenes, for a web page so far. Clips for the ESP32 aren't started |
| Carrier board | Schematic and wiring list done. Not built |
| Parts | All ordered or on hand, as of 2026-12-22 |

## Before the parts arrive

Nothing here needs hardware.

- [x] **1. Set up tools.** OSS CAD Suite (2026-12-22) is in `~/tools/oss-cad-suite`: simulator, builder and
      USB loader. PlatformIO was already here.
- [ ] **2. Write down the SPI protocol.** How a frame starts and ends, how to
      say "show it", and what happens to a broken one. Keep it tiny. **"Show it" carries a transition number
      and a length in frames** from the start, so transitions fit later without changing the protocol. 0 is
      a plain cut, and the only one the core needs; a number it doesn't know should also be a cut.
- [ ] **3. FPGA core, in simulation.** SPI receiver, two buffers, swap at vertical sync,
      ready signal.
      *Done when:* frames from `bs-mac-display-service/` sent into the simulated SPI pins come out of the video pin
      pixel for pixel, sync timing matches the current design, a swap never tears, and a
      cut-off frame leaves the old picture up.
- [x] **4. Nano project.** `fpga/`: the Happy Mac alone, with new pins, clock and memory. Builds in 15 s, meets
      timing (120 MHz possible, 15.66 needed), and uses 1% of the logic and 10 of 46 block RAMs.
      In simulation all 175,104 pixels are right. Not yet run on a real board.
- [ ] **5. Clip format.** A clip needs a "play once, then go on to this one" mark, for the way into a scene. Measure compression on the real clips (plane and toasters are about 7 MB raw,
      nearly all of the ESP32's PSRAM).
      It also needs an "interrupt": drop the current clip partway through, for keys and alerts.
      *Done when:* it's written down, and a decoder gives back identical frames.
- [ ] **6. ESP32 player.** Wi-Fi, fetch a clip, hold it in PSRAM, send frames on time, fall back when
      the server's gone.
      *Done when:* it compiles, and its clip decoder passes tests on the PC.
- [ ] **7. Smallest useful server.** Serves one clip, then a rotation.
      *Done when:* a pretend ESP32 on the PC can fetch and play from it.

## Server structure

Most of the data sources on [Andy's Bullshit Display](https://github.com/andyhomecode/andysbullshitdisplay) will
come to this server later. Before adding any, split the server into four parts, running as two services on the
thinkcentre. Decided 2026-12-23. The two services were split 2026-12-24; the display service is still being divided up.

- **The data service** runs the feeds: it fetches, prepares and saves.
- **The display service** runs the scenes, the director and the clip maker, and handles the keys. It never uses the
  internet, so a slow website can't hold up a key press.

They share a folder of saved data, one entry per feed, with the time it was fetched. The data service writes each file under a
temporary name, then renames it, so the display never reads half a file. The display notices new files and switches to them
between pictures. For something wanted right now, such as the route of the plane just picked, the display sends the data service a
short local request, shows what it already has, and fills in the rest when it comes.

**Where to split the preparation:** the data service hands over facts, such as rain on the screen's grid or a list of
planes. Anything about looks (dithering, fonts, layout, wording) stays in the scenes, so changing a look never touches the data service.

- **Feeds** get the data. One small file per source, instead of one big `feeds.py`. Each says how often to refresh
  and when its data is too old to show. The last good answer stays on disk.
- **Scenes** only draw, from the saved data. Each describes itself: name, icon, length, how often to show it, and
  whether it has anything to say right now. Today that's spread over lists in `preview.py` and `macui.py`.
- **The director** picks what's next: alerts first, then key presses, then a weighted random pick. It also handles
  night hours and burn-in. The PC preview uses the same director as the real display.
- **The clip maker** draws clips ahead of time, so the next one is ready when it's needed.

This server gets its own copy of every feed and shares no code with the other project. The other display may read this data service
instead of fetching for itself: [how that would work](bs-data-service/README.md#for-andys-bullshit-display). The ntfy topic and any keys
(MTA buses need one) go in `settings.env`, ignored by git.

The first idea was about 10 new scenes that shared layouts. Instead nearly every source got its own (2026-12-24). Since December 26 they're in
eleven folders on the desktop, and a few are loose on it: alerts, the Notice Board, the stereo and the countdowns.

| Folder | Scenes |
|---|---|
| Weather | Local on the 8s (with air, tides, sun, the South Pole and the river), comfort, the radar, hurricanes, aurora, air quality |
| New York | What's useful: the MTA (F trains, buses, and what's wrong with them), Citi Bike docks, closed streets, the camera at Clinton & Grand, the city's Emergency Management, events around town, the bus to New Paltz |
| Only in NY | What's fun: the Empire State Building's lights, 311 complaints, restaurant inspections, elevators out of order, rats, the harbor, what's keeping the lights on |
| Data | Stocks, inflation, the debt clock, the yen, gasoline, bitcoin, sports |
| Reading | The newspaper, news by modem, the paper of 100 years ago, odd news, Wikipedia's top ten, word of the day, the Supreme Court, philosophy, the museum, calendar |
| Space | The moon, the Planetarium, the ISS, astronauts, launches, Deep Space Network with the Voyagers, asteroids and fireballs |
| Earth | Earthquakes, volcanoes, the sea, the iceberg, wildfires, the New Paltz well |
| Control Room | The War Room, air traffic control, the Flight Tracker, the airport, the Apocalypse Early Warning System |
| Woo Woo | Horoscope, star charts, Magic 8 Ball, Look Up, Deep Thoughts, Middle-earth, the lottery, the casino, Etch A Mac, arithmetic |
| Japan | Tokyo, and beginner's Japanese: numbers, hiragana, vocabulary and phrases |
| Screen Savers | Those |

Deleted on December 26: Untitled (a ransom note, with no use yet) and Subway (every train on a map nobody could follow), with its two feeds. They're in git, up to `fd6c449`.

Left out: the other project's retirement countdown and the one to a video game.

**Alerts interrupt.** Each one is Info, Notice or Emergency (`alarms.py` says which is which). Holding the right knob in Alerts picks which pop up in a box
over whatever's on, within seconds, even if that's locked: Notice and up, unless somebody says otherwise. It also picks for how long: 4, 8 or 20 seconds.
An emergency blinks the screen, stays up for 20 seconds whatever's been picked, and comes back every 2 minutes for an hour or until it's over. The others pop up once. What's popped up is remembered over a
restart. They wait while the list of apps or a box of options is open. Pressing a knob closes one, and its button goes black for a moment. The city marks nearly everything "extreme", traffic jams and restored trains included, so `alarms.py` leaves those out.

In this order:

- [x] **S1. Split up the feeds,** and run them as the data service (2026-12-24). The preview reads only what it shares.
      Checked against the old code on the same recorded replies: every scene came out pixel for pixel the same.
      *Done when:* the preview runs with the network unplugged, on the last good data.
- [ ] **S5. Google Calendar.** The calendar program shows only holidays now. Later it should show our own events, with their windows and reminders, from Google Calendar:
      a new feed in the data service, with the login in `settings.env`. The web page and JSON are open to anyone on the home
      network, so decide first how much of an event to share.
- [ ] **S2. Scenes describe themselves, and the director picks.** Try it on two or three scenes. Started: scenes name the
      feeds they use and need, and `bs-mac-display-service/show.py` goes round in order, skipping any with nothing to say, for the preview and the
      display alike. New scenes say their own length, and alerts interrupt. Still to come: icon in the scene, weights, night hours.
      *Done when:* adding a scene means adding one file.
- [ ] **S3. Move the rest of the 12 scenes over.** *Done when:* they look the same as before.
- [x] **S4. Add new sources** (2026-12-24). All of them, each with a feed and a scene to show it. ATC now draws the paths planes have
      really flown, and ends with the last hour and a half played back.

Step 7, the smallest useful server, doesn't have to wait for this.

## The keyboard

A small battery-powered Bluetooth keypad with two knobs, one to pick an app and one for what's in it, and a few buttons. For this display only. Decided 2026-12-23, replacing the wired remote for two displays; nothing built.

- **It connects to the thinkcentre,** not the Mac's ESP32. The director lives there, keys can change meaning without
  reflashing anything, and the power key has to work while the Mac, and the ESP32 inside it, is off.
- **It should feel instant.** The ESP32 drops the current clip partway through (the "interrupt" in step 5). If there's
  room, it keeps a few favorite clips in memory so they start at once.

We're building our own, with a printed case and keycaps. That's a separate project, in `~/code/mac-se-keyboard`.
It's a plain Bluetooth LE keyboard: each key sends one code, and this server decides what each means.
It only sends to the host chosen on the keypad, which should be the thinkcentre.

**Two knobs and six buttons** (Andy, 2026-12-25), replacing the 14 keys and one knob. The keyboard project has been told, and will try some layouts. Its codes for
them aren't chosen yet, so copy its table here when they are. The web page has them all now, as `POST /key/<name>`:

| Control | Name | What it does |
|---|---|---|
| Apps knob, turned | `pageup`, `pagedown` | Goes from folder to folder: the recent apps, what's pinned, those on the desktop, then each folder, and round again. The first touch only brings them up, at the folder and the app that were picked last, or at the recent ones if nothing has been yet. They go away after 10 seconds |
| Apps knob, pressed | `up` | Opens the app that's picked |
| Apps knob, held | `up-hold` | A list of what's pinned. Turning goes up and down it, and a press opens one. Held again, it goes away |
| Apps knob, held in the list of apps | `up-hold` | The options of the app that's picked: Pin, and its place among the pinned ones; Hide; and Time to Show. Turning goes from one to the next and a press changes it. The place and the time are then changed by turning, until another press. Done, or holding either knob, puts the box away, and so do 30 seconds without a key |
| Inside knob, in the list of apps | `left`, `right`, `down` | Goes through the apps in the folder, one at a time, round and round. Pressed, opens the one that's picked, as the Apps knob does. In the list of what's pinned, and in an app's options, either knob will do |
| Inside knob, turned | `left`, `right` | Goes through what's in the app. After 2.5 seconds' rest its details open by themselves. If they're open already, goes on to the next one's |
| Inside knob, pressed | `down` | Opens the details at once, and closes them again. In Stocks it goes on to the next market |
| Inside knob, held | `down-hold` | Back one level: closes the details, and from there lets the app run itself again, from its beginning. The same in every app but the Planetarium, where it calls the flying saucer, the Stereo, and apps with something to choose inside them: there it brings up a box with that, and puts it away (`prefs.py`) |
| Inside knob, in the Stereo | the same | Turned: the next song, or the one before. Pressed: pauses the music, or lets it go on. Held: the catalog of playlists and favorite albums, and out of it again. In the catalog, turning goes through them and a press plays one: in the living room, the dining room and at the desk together, at their usual volumes |
| Apps knob, in the Stereo | the same | Turned: the volume, in all the rooms that play together, with the balance between them as it is. Pressed or held, it's the same as everywhere: the list of apps, and what's pinned. With the list up, it goes through the folders as usual |
| Both knobs, in Etch A Mac | the same | Once somebody has opened it, or touched the Inside knob in it: the Apps knob draws left and right, and the Inside knob down and up. The Apps knob pressed quits, which brings up the list of apps where it was, and held still brings up what's pinned. The Inside knob pressed shakes it clean, and held brings up its box |
| Both knobs, in NYC Party, Tetris, Missile Command and Mario Bros. | the same | While somebody's playing, both are for the game, and the screen says first what each does. The Apps knob pressed leaves, except in NYC Party's Eat a Slice, where it bites. When they play by themselves, the Apps knob still picks apps |
| Power | `power` | Blanks the screen, and puts it back. The smart outlet, once there is one |
| Lock | `lock` | Stays on this app for an hour |
| Play/Pause | `play` | Pauses the Sonos, or lets it go on. Works with the screen off or a screen saver on, and leaves the screen as it is |
| Play/Pause, held | `play-hold` | Brings up the Stereo app, from anywhere: from another app, a dark screen or a screen saver |
| Quiet | `quiet` | Once: only emergencies, until 4 AM. Twice: no alerts at all, and a crossed-out bell shows in the menu bar. A third time: all of them again |
| Mute | `mute` | Sound on or off, until it's pressed again, even after an update. A loudspeaker shows in the menu bar. Turning it off beeps. **Held:** the Sounds app |
| Screen Saver | `saver` | One of the Screen Savers folder, over whatever's on, from a shuffled deck. Another takes over every five minutes, or when the Inside knob is turned or pressed. Anything else wakes the screen. They never come round by themselves. Picking one in the folder starts it too |

With the screen off or the screen saver on, the first press of anything only wakes it up (but the Inside knob changes the screen saver), and the show goes on from where it was. A restart forgets all of these.

### Moving around

On the web page, point at a knob and scroll: a notch of the mouse's wheel is a click of the knob. Or drag it round. On a PC's keyboard, Page Up, Page Down and Up are the
Apps knob, and Left, Right and Down the other. Half a second makes a press a hold, on both. The page sends the hold while it's still down, and nothing when it's let go: the keypad should too.

The Inside knob works in the alerts, the calendar, Wikipedia, the horoscope, 311, the stocks and other charts (to change the scale), the Japanese
lessons, and ATC, which goes straight to picking planes: no airports yet. After 30 seconds without a
key the scene runs itself again. The inspections and the museum take a little longer to open, to show the street or
the room first, and do so again at each turn. Wikipedia and the Japanese cards open only with a click, because the
card is what was picked. A scene joins in by having `stops()` and `pick()`: see `Show.key` in `show.py`.

**An older plan, from when there was one knob.** Still wanted: airports in ATC, and fast turns. The rest has been overtaken by the table above.

**Left and Right change scene; the knob works inside it.** Turn to choose, press to go deeper, Magnifier to zoom. Left and
Right always leave the scene, so there's no way to get stuck. In ATC:

| Knob | Turning it | Pressing it |
|---|---|---|
| Airports (start here) | Next airport | Start picking planes |
| Planes | Moves the highlight | Open that plane's details |
| Details | Next plane, details still open | Back to airports |

- **Going back:** hold the knob to go up one level. The last press returns to the top, and so do 30 seconds without a key.
  Holding needs the keypad to move its settings off the knob and onto a long press of the power key.
- **Power key:** a short press turns the Mac on or off. A long press opens the keypad's own settings and sends nothing here.
  Ignore more presses for a few seconds after each one, so the CRT isn't switched on and off quickly.
- **Plane order** is by angle around the airport, so the highlight sweeps round like the radar beam.
- **Show what the knob controls:** the airport's name inverted, or a box around the plane.
- **Fast turns:** there are 20 clicks per turn, each a separate key press. Skip to the latest position instead of playing
  a move for each. Move the highlight at once, but wait for 300 ms of rest before fetching anything.
- **Lock** stops the rotation, not the scene: it keeps moving and gets new data. Left, Right and the scene keys still work, and lock on
  the new scene. It runs out after an hour, against burn-in. A padlock shows in the menu bar, when there is one.
- **Simpler scenes:** the knob does the one obvious thing, such as older messages in Notice Board. If there's nothing deeper,
  pressing does nothing.

### How fast

Estimates, except the drawing times, which were measured on the ThinkPad. Nothing has been timed end to end.

| From key press to the CRT | Time |
|---|---|
| Keypad and Bluetooth | 10 to 25 ms |
| Server draws an ATC frame | 5 ms (7 at worst) |
| Wi-Fi to the ESP32 | 5 to 30 ms, with spikes over 100 |
| SPI to the FPGA at 10 MHz | 18 ms a frame |
| Wait for vertical sync, then the beam | 0 to 33 ms |
| **Total** | **about 40 to 110 ms, typically 70** |

That needs three things:

- **A live path.** The server sends single frames as they're drawn, and the ESP32 shows them at once. Fetching a whole clip
  first would take seconds. Guest mode (under Later) needs the same thing.
- **Wi-Fi power saving off** on the ESP32, or it can add 100 ms or more.
- **Scenes ready before they're asked for.** Building ATC took 0.14 s with live data. The radar took 20 s the
  first time, nearly all of it downloading, and 0.8 s once the pictures were saved. So S1 fixes this, not a faster language.

- [ ] **K1. Range test.** Pair any Bluetooth keyboard with the thinkcentre and type from where the Mac will sit.
      *Done when:* it works reliably from there. If not, try a USB Bluetooth adapter on an extension cord.
- [ ] **K2. Keys in the preview.** *Done when:* a key press zooms the right window open. Needs the director (S2).
- [ ] **K3. Keys on the CRT,** once clips play there.
- [ ] **K4. Moving around.** ATC first, then decide what the knob and Magnifier do in each other scene.
- [ ] **K5. Time it.** Film the key and the CRT together in slow motion. *Done when:* the knob is typically under 100 ms.

## When the parts arrive

Each step uses only things already proven by the one before.

- [ ] **8. Nano alone, on USB.** Happy Mac build. Scope hsync, vsync and video against
      `reference-docs/oscope-saves/`.
- [ ] **9. ESP32 alone, on USB.** Check PSRAM size, 5 V input, printed pin labels, Wi-Fi.
- [ ] **10. ESP32 to Nano, short jumpers, no Mac.** Test patterns at 10 MHz, then faster. Needs a way to
      see errors, such as a checksum light on the Nano.
- [ ] **11. Build the carrier board** and do the checks in WIRING.md.
- [ ] **12. On the CRT.** Happy Mac first, then a still, then 30 fps.
- [ ] **13. Inside the case.** Wi-Fi with it closed, J12's 5 V under load, then a week of running.

## Later

- **Micromorts,** an app Andy wants (2026-12-25): how likely different activities are to kill you, in micromorts, one-in-a-million chances of dying.
  A HyperCard stack, like the Planetarium.
- Smart outlet, night schedule, maybe an occupancy sensor
- Moving images around against burn-in
- More scenes and data sources (see Server structure), and a live test of the plane feed

### The Apocalypse Early Warning System

Built on 2026-12-25 (and since the 26th our own level 5 raises the alert, not only the one Kyle McDonald sends out), after Kyle McDonald's <https://ews.kylemcdonald.net/>: the `flying` and `early_warning` feeds, the Early Warning app in the Control Room folder
(`scenes/apocalypse.py`), and an alert. We count for ourselves, from the same adsb.fi files he uses, and keep only the counts.

- **5 is the worst, and 1 is calm.** Our 5 is as far over the usual as the most unusual hour of the past year.
- **Only his level 5 interrupts,** from his RSS feed, if it's less than 2 hours old. The box says what the jets are doing, and that it may be a holiday, as it was on December 18, 2026.
- [ ] **Compare our level with his** for a few weeks, then decide if ours may interrupt too. On his year of numbers our simple idea of "usual" missed by about 60 jets, and his by 42.
- [ ] **Ask adsb.fi** if using the `globe_history` files is all right. They're public, but not in the documented API. **Tell Kyle McDonald,** too.
- "Unlisted" is the FAA's LADD list. His "untracked" is something else, planes without a real address, and there are only a handful.

**The War Room** (`scenes/warroom.py`, 2026-12-25) goes with it, on a wire globe: the carriers at sea, command planes, tankers, spy planes, military planes
gone quiet, and a guess at DEFCON. It never interrupts. `vector.py` has the globe and the letters, for other scenes.

**Other sources, looked at and not built:**

- **Ships going dark, by AIS:** free data only reaches about 50 miles from shore, and warships may switch it off whenever they like, so silence mostly means nothing.
  With the radio stick (see Ships in the harbor) we could tell for New York's harbor: a Navy ship that stops while it's well within range.

- **GPS jamming,** from <https://gpsjam.org/>: a file a day of where airplanes' GPS goes wrong. A map of trouble spots. Ask him first.
- **Closed airspace,** from the FAA (`tfr.faa.gov/tfrapi/exportTfrList`): free, no key. "VIP" ones say where the president is about to be.
- **ACARS,** the text messages between airliners and the ground, from <https://app.airframes.io/>: needs a key. Or our own: the USB radio stick for the ships would do.

### Alerts that say how long they last

Asked for on 2026-12-24, and not started. An emergency comes back every 2 minutes for an hour (`NAG_FOR` in `show.py`), whatever it is. Each should
have its own time:

- **Until its source says it's over,** where there is one: weather warnings have an end, and the jets go back to a lower level.
- **Otherwise by its kind:** say 15 minutes for an earthquake, and for an airplane squawking until it lands or stops.
- **A web page to write a notice:** a form with the title, words, priority, link, picture, icon and font, each from a list with pictures of them, that sends it to ntfy the right way ([how](docs/noticeboard.md)). For now it's `curl` or ntfy's own app.
- **An ntfy message can say it itself,** with a tag such as `30m` or `2h`. Without one, an hour, as now.
- Feeds give an `until` time, the scene passes it on, and `Show._due()` goes by that. The box can say it too: "until 6:00 PM".

### Ships in the harbor

The harbor only has ferries. Cargo ships, tugs and liners say where they are by radio (AIS), and the free service that passed that on,
aisstream.io, stopped giving out keys and closes on December 31, 2026. We could listen ourselves: a USB radio stick (RTL-SDR, about $30), a small
VHF antenna at a window, and the AIS-catcher program on the thinkcentre. The East River is close enough. The `harbor` feed would get
`kind: "ship"` with a name, what it is, and where it's bound. AISHub gives access to everyone else's in return for sharing.

### Make every scene readable from the couch

Under way on the branch `couch-pass`. The rule, and how each scene is doing: [docs/couch-pass.md](docs/couch-pass.md).

### The speaker

Asked for on 2026-12-24: the Mac's own speaker, starting with the Beep. The web page has sounds; the Mac's speaker isn't started.

- **Where it plugs in:** the SE's speaker goes to the logic board, not the analog board (service guide, volume 1, page 2), so with our
  electronics in place of the logic board nothing else drives it. Measure it before choosing an amplifier: resistance, and which wire is which.
- **The right tool is the ESP32, with a small I2S amplifier** such as a MAX98357A. It can play recordings, so it can do any sound: the
  real Beep, Boing, Clink-Klank, Monkey and Sosumi, a modem dialing for the news, a click for the knob. It already gets
  things over Wi-Fi and has the memory. It needs three free pins, 5 V and ground.
- **The FPGA could only do the Beep simply:** a square wave from a counter, on one pin, through a transistor and a capacitor. It's the
  most like 1984, and has perfect timing, but any other sound would need memory and a player. Keep it as a quick first test.
- **Never drive the speaker straight from a pin** of either one.
- **How it would work:** a scene names a sound along with its picture, and the server sends it before it's needed, so it plays at once.
  Volume is still to do. Mute and quiet at night are done. Critical alerts beep first, since the menu bar only blinks because there's no sound.
- **The server's part is done** (2026-12-28): it says what to play and when, in `/stream.bin?sounds` (DESIGN.md), and the web page plays it. We have an SE's own four sounds and 18 later ones, and 57 of ours for inside the apps, all at `/sounds`. For those the ESP32 has to mix up to five at once. The ESP32 only has to fetch the WAVs in `/sounds.json` and play them. They're 8 or 16 bits, one channel, at 11 to 44 kHz. Which is for what, and the quiet hours, are picked in the Sounds app.
- *Done when:* an urgent message beeps on the real speaker as its box opens.

### Asked for on December 25, 2026

That day's list is built. Home control was too, then taken out again: see Decisions.

### Security: what's left

Both services were gone through on 2026-12-25. Anyone at home, or on Tailscale, can see everything and press the music's buttons, which is fine. What's left to do:

- [ ] **Only answer to our own name.** A browser lets a website talk only to itself. But a bad website can change what its own name points to, from its server to
  the thinkcentre. Then someone at home who has that page open is, as far as the browser knows, still on that website, and the page can read our feeds and use our buttons
  (it's called DNS rebinding). The browser still says which name it was asked for, in the `Host` header. So the fix is to answer only to names we know, `thinkcentre.local`,
  `thinkcentre`, `bs-data-service`, `localhost` and plain IP addresses, and refuse the rest: about ten lines in each `Server`. Not urgent: all it could do is pause the music, change the scene and read
  the latest message.
- [ ] **No internet for the display service.** It never needs any. That's a firewall rule on the thinkcentre, so it's in that computer's own list.
- [ ] **Run `python3 check-packages.py` once a month.**

### Things the spare FPGA room could do

The core needs about 22 of 46 block RAMs and very little logic. None of these need new hardware.

- **Real grays.** Light a pixel for part of its time slot, so it glows dimmer: no flicker, no dither. An SE
  never could. Unknown: whether its video circuit is fast enough. A scope experiment.
- **Transitions at 60 fps** (we want these: first after the core works; the look is settled in
  `bs-mac-display-service/transitions.py`: window zooms, plus HyperCard effects for full-screen scenes, no fades), done by the FPGA from the two frames it already holds. Inspiration: the gallery in
  [Decker](https://beyondloom.com/decker/transitions.html#gallery), a modern take on HyperCard. Each of its
  transitions is a small function of the old picture, the new one, and how far along it is (0 to 1). For us they fall into two kinds:
  - *Choose, per pixel, old or new:* wipes, boxes, blinds, slits, dissolve, melt, circle, clock, star, heart. The
    FPGA only needs a rule on x, y and time. Wipes, boxes and blinds are just comparisons, so start there.
  - *Move or squash the pictures:* slides, stretches, rotates, page turns. The FPGA reads from a different address.
  - Loading the next frame during a transition would take a third buffer: about 33 of 46 block RAMs.
- **Sprites:** toasters or a plane gliding at 60 fps over a still background, for almost no data.
- **Guest mode: share a screen to the SE.** Not started; needs a "live" mode on the ESP32 that shows frames
  as they arrive (about 5 Mbit/s at 30 fps, uncompressed).
  - Mac: [UxPlay](https://github.com/FDH2/UxPlay) on the server is an AirPlay receiver, can act as a second
    display, and can hand the video to our program (`-vrtp`). Linux: send plain video with ffmpeg or GStreamer.
  - Hard parts: text is unreadable when 1080p is shrunk to 512 × 342 (use big type, or zoom near the pointer);
    Atkinson shimmers on moving video (fixed pattern where it moves) and needs to be in C, not Python.
  - First test: UxPlay into the PC preview window. No hardware needed.
- **The server's own 512 × 342 desktop.** Not started; simpler than guest mode, so try it first. Xvfb gives Linux
  a virtual screen of exactly that size, and our program grabs it and sends it to the ESP32 (same "live" mode).
  - Nothing is shrunk, so bitmap fonts stay sharp. With a 1-bit theme only photos and video need dithering, and
    a still screen sends nothing.
  - Hands-off, it's another scene: a terminal, now playing, a text adventure. Hands-on, control it over VNC.
  - Limits: laptop windows can't be dragged onto it (that's guest mode), big modern apps won't fit, the mouse
    will lag a little, and the server still has to rotate scenes against burn-in.
  - [Trammell Hudson](https://trmm.net/Mac-SE_video/) drove an SE's CRT from a virtual Linux screen this way.
  - First test: a terminal in a bitmap font, in the PC preview window. No hardware needed.
- **Self-running art,** such as Conway's Game of Life. Also a good fallback when the network is down.
- **Longer loops** in the Nano's 8 MB of SDRAM, about 380 frames.
- **A pop-up when somebody's caught at Clinton & Grand** (Andy, 2026-12-26: maybe, in the future). The camera draws a red crossed box around an illegal turn, so a new one could be spotted
  in the pictures as they come. One can stay on a parked car for minutes, so only new ones count. It would mean watching the video all the time, not just while the app's on.

## Open questions

- Does the Mac's ESP32 need clips at all? There's a live stream now, of only what's changed ([The stream](DESIGN.md#the-stream)), and a key press gets through it at once.
  Clips would ride out bad Wi-Fi better. Try the stream first, inside the Mac.
- Can J12's 5 V supply both boards, including Wi-Fi peaks?
- What should the ESP32 show when it has no clip at all? Andy's answer (2026-12-26), for when we get to it:
  - **While the server's coming up:** the Happy Mac, as if it's booting.
  - **No Wi-Fi:** an error that says to join its hotspot to set it up, with a QR code for joining, if there's room.
  - **Wi-Fi, but anything else goes wrong,** such as a TCP error or a 500: that error, on the Mac's screen.
  - **The server's side:** if it can still send a picture, it draws an error screen. If not, an HTTP error with a message for the ESP32 to show.

## Decisions

2026-12-22 unless marked.

- **Not HDMI.** Modern desktops look bad in 1-bit, so we draw every pixel. The old version is at tag `hdmi-final`.
- **Server draws, ESP32 plays, FPGA displays.** Looks change without reflashing anything.
- **SPI, one data line,** starting at 10 MHz. Fast enough for 30 fps.
- **Tang Nano 20K** instead of the Primer: same block RAM, simple headers.
- **Hand-wired perfboard,** not a custom PCB.
- **Straight to the Nano.** An earlier plan tested the link on the Primer first.
- **One repo.** `andysbullshitdisplay` stays as it is, for inspiration only.
- **Open-source FPGA tools** (Yosys, nextpnr, Apicula) instead of Gowin's. Free Gowin Education for Linux is the fallback.
- **Power from the Mac's 5 V,** with jumper JP1 to break it for USB.
- **Smart outlet for blanking.** Short blanks are black frames; the syncs never stop.
- **Structure before sources** (2026-12-23). Feeds, scenes, director and clip maker come before any new data source.
- **Bluetooth keyboard, for this display only** (2026-12-23), instead of a wired remote for two displays.
- **The keyboard is its own project** (2026-12-23), `mac-se-keyboard`. What the keys do stays here.
- **The Sleep key is the power key** (2026-12-23). It switches the smart outlet instead of blanking the screen. Holding it
  opens the keypad's settings, which leaves holding the knob free for going back.
- **Two services, data and display** (2026-12-23), sharing a folder, instead of background threads in one program.
- **Docker on the thinkcentre** (2026-12-24), one container each. The shared folder is a volume the display can only read.
- **Names: `bs-data-service` and `bs-mac-display-service`** (2026-12-24), for folders and containers alike, in the Compose project `bs-displays`. They were `data-service` and `server`.
- **The web service is the folder over HTTP** (2026-12-24): same names, same JSON. It grows by adding fields, never by changing them.
- **Made-up data is only for the preview** (2026-12-24). The display skips a scene instead.
- **No passwords or tokens** (2026-12-25). Nothing here is secret, and anyone at home can already use the lights, the speakers and the ntfy topic.
- **No lights or shades** (2026-12-25). The House app worked, but it was the one thing besides music that did something in the real world. It's in git, up to commit `a9e9ef8`.
- **What's worth interrupting for is the display's to decide** (2026-12-25), all of it in `bs-mac-display-service/alarms.py`. The feeds pass on the official severity and urgency.
- **adsb.fi, not OpenSky** (2026-12-24), for air traffic: it can be asked every 30 seconds, which is what the paths need.
- **Pause is for programs only** (2026-12-25), as `POST /pause`. It's gone from the web page, with the menu of scenes, Previous and Next.
- **The display service sleeps when nobody's watching** (2026-12-26). Someone is if they hold `/stream` open or keep asking for the picture.
- **Two knobs and six buttons** (2026-12-25), on the web page and then on the keypad.
- **Clarus, the text adventure and the night train are gone** (2026-12-24). They were demos from before there was data.
- **Stay with Python** (2026-12-23). Drawing is about 5 ms of a 70 ms response; the slow parts are downloads.
- **The keypad connects to the thinkcentre** (2026-12-23), because the ESP32 loses power with the Mac.
- **Left and Right change scene, the knob works inside it** (2026-12-23), not the other way round. The knob suits long
  lists, and bumping it can't throw you out of a scene.

## Keeping the docs

When updating the README and other docs, **keep the interesting parts**: how the FPGA talks to the Mac's
analog board, the research, the testing, the oscilloscope traces, the photos, the mistakes. Move them
if they're in the way, but don't cut them. They live in `docs/`. Add new traces and findings as we go.

Before adding a photo, shrink it to about 1400 pixels and strip its metadata. Phone photos are 4 MB each and
carry GPS coordinates, and this repo is public.

## Notes

- 27 MHz × 29 / 50 gives 15.66 MHz, within 0.05% of the Mac's pixel clock.
- The 2025 video code lost the last two pixels of every line. Fixed in `fpga/src/mac_video.v`.

- J12 pins 6 and 7 are −5 V and −12 V, not "nc" as the old README said. That's from the
  SE/30 diagram and Trammell Hudson's measurements on an SE.
- The Nano has no diode between USB and its 5 V pin.
- Nano pins 71–76 and 86 are shared with its USB chip.
- GPIO35–37 on the ESP32 belong to the PSRAM.
- `main.v` still has a leftover `assign J16 = scale_crop;`. It goes away with the HDMI code.
- Lessons from the HDMI version are in [docs/driving-the-mac-crt.md](docs/driving-the-mac-crt.md).
