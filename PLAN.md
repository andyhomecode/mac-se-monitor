# Plan and notes

What's next, what's done, and what we've learned. The design itself is in
[DESIGN.md](DESIGN.md), and the wiring in [hardware/WIRING.md](hardware/WIRING.md).

Last updated 2026-12-23.

**Priority: the core first.** Get any picture from the server to the CRT, reliably.
More scenes, nicer graphics and new data sources come last. The four first scenes
are enough to test with.

## Where things stand

| Part | Status |
|---|---|
| Mac video timing in the FPGA | Worked on the real CRT in 2025, on the Primer. Moved to the Nano: passes simulation and builds |
| SPI receiver, two frame buffers | Not started |
| ESP32 player | Not started |
| Server | `server/` fetches the data, draws the scenes and previews them on a PC, and can write raw clips. Serving them over Wi-Fi isn't started |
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
      *Done when:* frames from `server/` sent into the simulated SPI pins come out of the video pin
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
come to this server later. Before adding any, split the server into four parts. Decided 2026-12-23; nothing built.

- **Feeds** get the data. One small file per source, instead of one big `feeds.py`. Each says how often to refresh
  and when its data is too old to show. They run in the background and keep the last good answer on disk, so a
  scene never waits for the network.
- **Scenes** only draw, from the saved data. Each describes itself: name, icon, length, how often to show it, and
  whether it has anything to say right now. Today that's spread over lists in `preview.py` and `macui.py`.
- **The director** picks what's next: alerts first, then key presses, then a weighted random pick. It also handles
  night hours and burn-in. The PC preview uses the same director as the real display.
- **The clip maker** draws clips ahead of time, so the next one is ready when it's needed.

This server gets its own copy of every feed and shares no code with the other project. The ntfy topic and any keys
(MTA buses need one) go in a private settings file here, ignored by git. Today the topic is read from the other project.

**About 10 new scenes, not 40.** Most sources share a layout:

| Scene | Shows |
|---|---|
| Control Panel | Weather, air quality, UV, tides |
| Departures board | Trains, buses, Citi Bike |
| Mission Control | Space station, launches, asteroids, Voyager |
| Scrapbook and Gazette pages | News, Wikipedia, word of the day |
| Alert box | Weather warnings, earthquakes, urgent messages. Can interrupt anything |

The desktop is already full at 12 icons, so new ones go in folders that open.

In this order:

- [ ] **S1. Split up the feeds,** with background fetching and saved answers.
      *Done when:* the preview runs with the network unplugged, on the last good data.
- [ ] **S2. Scenes describe themselves, and the director picks.** Try it on two or three scenes.
      *Done when:* adding a scene means adding one file.
- [ ] **S3. Move the rest of the 12 scenes over.** *Done when:* they look the same as before.
- [ ] **S4. Add new sources,** a group at a time. The other project's recorded replies can serve as test data.

Step 7, the smallest useful server, doesn't have to wait for this.

## The keyboard

A small Bluetooth keyboard that switches the display to a particular scene: one key per scene, plus Next and
Sleep. For this display only. Decided 2026-12-23, replacing the wired remote for two displays; nothing built.

- **Connect it to the thinkcentre if it's in range.** The director lives there, any Bluetooth keyboard works, and
  keys can change meaning without reflashing anything.
- **Otherwise, to the Mac's ESP32,** which passes the key press on to the server. The ESP32-S3 only does Bluetooth
  LE, so the keyboard would have to be an LE one. It would also share the radio with Wi-Fi, inside a metal chassis.
- **It should feel instant.** The ESP32 drops the current clip partway through (the "interrupt" in step 5). If there's
  room, it keeps a few favorite clips in memory so they start at once.

Keys to start with: Moon, Radar, Airport, Clip Art, Toasters, Next, and a wide Sleep that blanks the screen.

- [ ] **K1. Range test.** Pair any Bluetooth keyboard with the thinkcentre and type from where the Mac will sit.
      *Done when:* we know which of the two it connects to.
- [ ] **K2. Keys in the preview.** *Done when:* a key press zooms the right window open. Needs the director (S2).
- [ ] **K3. Keys on the CRT,** once clips play there.

### If we build our own

Optional: a bought keyboard does the job. The spare ESP32-S3 can act as a Bluetooth LE keyboard, which works with either end.

- **Wiring:** each switch goes from its own pin to ground. GPIO 4, 5, 6, 7, 15, 16, 17 and 18 are free. No circuit board.
- **Power:** a coiled USB cord, like the original keyboards had, saves a battery and waiting for it to wake up.
- **Case and caps:** our own design in the spirit of the early Mac keyboards, in OpenSCAD, for the Prusa Mini+
  (one color, 180 mm bed). MX-style switches. Inspiration: [ASK60](https://geekhack.org/index.php?topic=103683.0).
  Goes in `remote/`.
- **Two-color keycaps on a one-color printer:** print them face down with flat tops. The icons go in the first layer in black, then
  pause, change filament, and the beige prints around and over them. All the caps on one plate, so it's
  one or two changes in total. Redraw the icons at 16 x 16, 0.8 mm per pixel.
- Print one keycap first, to test the fit on the switch, the icon size and the filament change.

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

- Smart outlet, night schedule, maybe an occupancy sensor
- Moving images around against burn-in
- More scenes and data sources (see Server structure), and a live test of the plane feed

### Things the spare FPGA room could do

The core needs about 22 of 46 block RAMs and very little logic. None of these need new hardware.

- **Real grays.** Light a pixel for part of its time slot, so it glows dimmer: no flicker, no dither. An SE
  never could. Unknown: whether its video circuit is fast enough. A scope experiment.
- **Transitions at 60 fps** (we want these: first after the core works; the look is settled in
  `server/transitions.py`: window zooms, plus HyperCard effects for full-screen scenes, no fades), done by the FPGA from the two frames it already holds. Inspiration: the gallery in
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

## Open questions

- Does the ESP32 pull clips, or does the server push them? Either way, a key press has to get through at once.
- Does the keyboard connect to the thinkcentre or the ESP32? (K1 decides.)
- Can J12's 5 V supply both boards, including Wi-Fi peaks?
- What should the ESP32 show when it has no clip at all?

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
