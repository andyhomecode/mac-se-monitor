# Plan and notes

What's next, what's done, and what we've learned. The design itself is in
[DESIGN.md](DESIGN.md), and the wiring in [hardware/WIRING.md](hardware/WIRING.md).

Last updated 2026-12-22.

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
      *Done when:* it's written down, and a decoder gives back identical frames.
- [ ] **6. ESP32 player.** Wi-Fi, fetch a clip, hold it in PSRAM, send frames on time, fall back when
      the server's gone.
      *Done when:* it compiles, and its clip decoder passes tests on the PC.
- [ ] **7. Smallest useful server.** Serves one clip, then a rotation.
      *Done when:* a pretend ESP32 on the PC can fetch and play from it.

## The remote

A tiny beige keyboard with one key per scene. It controls this display **and**
[Andy's Bullshit Display](https://github.com/andyhomecode/andysbullshitdisplay). It can be built before the CRT
works: the PC preview and the other display are enough to test with. Goes in `remote/`. Idea and
decisions 2026-12-22; nothing built.

- **Brain: the spare ESP32-S3, on Wi-Fi, powered over USB.** Not Bluetooth: a Bluetooth keyboard talks to one
  device at a time, and there are two. A cord also means no battery and no waiting for it to wake up. The original
  keyboards had a cord too; use a coiled one.
- **It only says which key was pressed,** as a tiny message to the whole home network. Each display decides what that
  means, so either works without the other. Such messages can get lost, so send each three times, numbered so
  repeats are ignored. Anyone on the network could send one, which is fine for changing scenes.
- **Wiring:** each switch goes from its own pin to ground. GPIO 4, 5, 6, 7, 15, 16, 17 and 18 are free. No circuit board.
- **Case and caps:** our own design in the spirit of the early Mac keyboards, in OpenSCAD, for the Prusa Mini+
  (one color, 180 mm bed). MX-style switches. Inspiration: [ASK60](https://geekhack.org/index.php?topic=103683.0).
- **Two-color keycaps on a one-color printer:** print them face down with flat tops. The icons go in the first layer in black, then
  pause, change filament, and the beige prints around and over them. All the caps on one plate, so it's
  one or two changes in total. Redraw the icons at 16 x 16, 0.8 mm per pixel.

| Key | Mac SE | Bullshit Display (first guess) |
|---|---|---|
| Moon | Moon | Moon phase |
| Radar | Radar | Weather |
| Airport | Airport | Plane on approach |
| Clip Art | Clip Art | Magic 8 Ball |
| Toasters | Toasters | Something useless |
| Next | Next scene | Next item |
| Sleep (wide) | Blank the screen | Dim |

- [ ] **R1. Keys in the preview.** `preview.py` obeys the messages, sent from a script. *Done when:* a key message zooms
      the right window open.
- [ ] **R2. Breadboard remote.** The spare ESP32 and two switches change scenes in the preview.
- [ ] **R3. One keycap,** to test the fit on the switch, the icon size and the filament change.
- [ ] **R4. The Bullshit Display listens.** A change in that repo.
- [ ] **R5. Case, all the caps, and wiring.**

The Mac's ESP32 must also act at once, so **the clip protocol (steps 5 to 7) needs an "interrupt":** drop
the current clip partway through.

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
- More scenes and data sources, and a live test of the plane feed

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

- Does the ESP32 pull clips, or does the server push them?
- Can J12's 5 V supply both boards, including Wi-Fi peaks?
- What should the ESP32 show when it has no clip at all?

## Decisions

All 2026-12-22.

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
