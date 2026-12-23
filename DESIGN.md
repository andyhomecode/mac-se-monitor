# Mac SE art display: design

Started 2026-12-22. For status and next steps, see [PLAN.md](PLAN.md).

An art piece on the original Macintosh SE CRT: one full-screen scene at a time,
some showing live data, some just nice to look at. It replaces the HDMI video
card this repo started as.

## Why not HDMI any more

- The input resolution was too high, so it had to be scaled or cropped.
- Modern Linux/Mac/Windows desktops draw everything gray and anti-aliased.
  Turned into 1-bit, that looks bad.
- If we draw every pixel ourselves at 512 × 342, 1-bit, it can be as crisp as an
  original Mac.

## Architecture

    thinkcentre  --Wi-Fi-->  ESP32-S3  --SPI-->  FPGA  -->  Mac SE analog board
    data, scenes,            clips, frame        framebuffer,   CRT
    rendering                timing              Mac video timing

| Part | Does | Doesn't |
|---|---|---|
| **thinkcentre** | Gets the data, renders finished 1-bit frames, picks the scenes, moves things around against burn-in, controls the smart outlet | |
| **ESP32-S3** | Receives clips over Wi-Fi, holds them in PSRAM, cuts them into frames, plays them on its own clock. Shows the last loop or a clock if the server is gone | Render scenes or process data |
| **FPGA** | Receives frames over SPI into a back buffer, swaps at vertical sync, generates Mac video | Sprites or effects, at least at first |

Changing how something looks should only ever mean changing server code.

## The numbers

- **Frame:** 512 × 342 × 1 bit = 175,104 bits = 21,888 bytes.
- **Refresh:** 15.6672 MHz / (704 × 370) = 60.15 Hz, 16.6 ms per frame. The
  current clock is close to this, not exact.
- **Wi-Fi:** 30 fps uncompressed is about 5.3 Mbit/s.
- **SPI, one data line:** 17.5 ms per frame at 10 MHz, 8.8 ms at 20 MHz, plus
  overhead. 10 MHz is enough for 30 fps. 4-bit SPI is there if we need it.
- **FPGA block RAM:** 828 Kbit. One frame takes about 11 of 46 blocks at 1 bit
  wide, so two buffers take about 22.
- **ESP32 with 8 MB PSRAM:** about 320 raw frames in 7 MB, or 10 s at 30 fps.
  Compression would stretch that.

## Hardware

- **FPGA: Tang Nano 20K**, replacing the Tang Primer 20K. Same class of chip and
  same block RAM, on simple pin headers. No need for more LUTs: buffering uses
  block RAM, and the long buffer is in the ESP32. The Nano's 8 MB of in-chip
  SDRAM stays unused.
- **ESP32-S3 N16R8** (16 MB flash, 8 MB PSRAM; two clone boards) with an external antenna connector, so the antenna can
  sit away from the CRT and the metal chassis.
- **74AHCT125** buffer: 3.3 V to 5 V for video, hsync and vsync. (The FPGA
  drove the Mac directly at 3.3 V before and it worked; this is for margin and
  protection.)
- **Hand-wired perfboard**, modules in sockets. No custom PCB.

### Connections

| From | To | Signals |
|---|---|---|
| ESP32 | FPGA | SPI clock, data, chip select, ground |
| FPGA | ESP32 | vsync / ready for next frame |
| FPGA | J12, through the buffer | video, hsync, vsync, ground |
| J12 | both modules | +5 V |

J12 pins (from the README): grounds 1–5 and 8, video 9, hsync 10, vsync 11,
+5 V 12 and 13, +12 V 14. **Pins 6 and 7 are −5 V and −12 V.**

Pins are chosen: see [hardware/WIRING.md](hardware/WIRING.md) for the schematic and wiring list.

### Wiring rules

Long, unshielded wires ruined the HDMI signals, so:

- SPI wires under about 2 inches, with a ground wire beside the clock.
- About 33 Ω in series with clock and data, at the ESP32 end.
- 0.1 µF at the buffer's power pin.
- Start SPI at 10 MHz, then raise it.
- Keep it all away from the CRT's high voltage.
- Avoid the Nano's boot and flash pins. On the Primer, the HDMI clock on R9
  (FASTRD_N) stopped the FPGA booting.
- Never connect USB while J12 powers the boards: the Nano has no diode between them.
  Take jumper JP1 off first.

## FPGA changes

- **Keep:** `mac_se_timing_generator.v`, and reading the framebuffer on the Mac
  pixel clock.
- **Remove:** HDMI/RGB input, scaler, crop, `scale_crop` switch.
- **Add:** SPI receiver on the framebuffer's write port, second buffer, swap at
  vertical sync, vsync/ready output.
- **Regenerate for the Nano:** pin assignments, clock/PLL and block RAM modules.
- **Keep the smiling Mac** as the power-on image until the first frame arrives.

## Blanking and burn-in

- **Moving things around:** the server's job.
- **Short blanks:** send black frames, but **never stop hsync or vsync**. In
  compact Macs hsync also drives the high-voltage circuit, so stopping or
  glitching it can stress old parts.
- **Off at night and when nobody's around:** a smart outlet cuts power to the
  whole Mac, which also rests the tube's heater.
- **Occupancy sensor (maybe):** mmWave rather than PIR, so it notices someone
  sitting still. Turn off after 30–60 minutes empty, to avoid constantly power-cycling an
  old supply.
- The ESP32 loses power too, so the server sends a fresh clip after every boot.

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

- `mockup/macui.py` has the shared Mac parts: gray desktop, menu bar, windows, title and
  scroll bars, alert box, buttons, check boxes, rounded screen corners. Use them so the
  scenes match. Toasters stay full screen, since they're a screen saver.
- **Info displays are windows on one shared desktop,** each with an icon. To change scene, the
  window shrinks to its icon in flickering outlines, the next icon blinks, and its window
  zooms open. Full-screen scenes use HyperCard-style effects: iris, barn door, wipe, blinds,
  checkerboard. See `mockup/transitions.py`; every change passes through the desktop.
- No clock in the menu bar: clips are drawn ahead of time, so it would be wrong.
- `mockup/art.py` has our own icons, Kare-like.
- **Fonts are the real 1984 bitmaps** (`mockup/getfonts.py`). Chicago for anything the Mac itself would say.
  Otherwise New York for reading, Geneva for small print, Monaco for fixed-width (Geneva isn't), London for
  mastheads, San Francisco for ransom notes, Cairo for pictures. Whole-number sizes only.
- The dogcow is the actual pixel design, `z` in Cairo. (A homemade one was tried and dropped 2026-12-22.)
- 19th-century engravings suit the screen and the era: everyone pasted them into MacPaint
  around 1990. Take them from scans of the original books, which are out of copyright,
  not from modern clip-art collections. They're in `mockup/data/cuts/`; list sources in the README.
- The moon is NASA's map of it, lit for tonight's phase. Its libration and tilt
  aren't modelled; north is up.
- Stars are real, in their real places (`mockup/sky.py`): around the moon, and
  looking north from New York behind the plane.

## Reuse

- `~/code/andysbullshitdisplay`: lots of data feeds, and a PC build (`host/`)
  that runs them. They're written for 8 characters, so we'd want the data
  underneath, not the finished text. **Decided 2026-12-22:** leave that project alone
  and use it as inspiration; this repo has its own small feeds in `mockup/feeds.py`.
- `~/code/led-weather`: radar fetching, and the same send-a-clip,
  play-it-locally plan.

## Plan, status and open questions

Those are in [PLAN.md](PLAN.md).
