# Mac SE art display

A 1-bit, 512 × 342 art piece on an original Macintosh SE CRT: the moon, the
weather radar, whoever is flying into LaGuardia, flying toasters. A server draws the pictures, an
ESP32 plays them, and an FPGA pretends to be the Mac's logic board.

![Look at this happy Mac SE](photos/2025-04-26-Mac-Logo-from-framebuffer-2.jpg)

**Status:** the FPGA drives the CRT. The scenes run as a mockup on a PC. The Wi-Fi
part isn't built. The plan is in [DESIGN.md](DESIGN.md).

> It started as an HDMI video card. That version worked, and it's archived, with
> its full build log, at the tag
> [`hdmi-final`](https://github.com/andyhomecode/mac-se-monitor/tree/hdmi-final).
> [Video of it running](https://youtube.com/shorts/68_aQ-0gMAc).

## Mockup

    python3 mockup/preview.py              # all the scenes, in a window
    python3 mockup/preview.py radar        # just one
    python3 mockup/preview.py --out        # PNG, MP4 and raw clips in mockup/out/

Keys: space pauses, left/right change scene, s saves a picture, z changes size,
r fetches again, q quits. `--sample` uses a made-up plane, and `--when
2026-11-27T12:00` (UTC) replays old radar.

Needs Python 3 with numpy, Pillow and tkinter, plus ffmpeg for `--out`. It uses
ChicagoFLF from `~/ChicagoFLF.ttf` or `$CHICAGO_TTF`, which isn't included here;
without it you get DejaVu Sans.

To add a scene, put a class with `name`, `fps`, `frames` and `frame(i)` in
`mockup/scenes/`, and list it in `preview.py`. Fetching goes in `mockup/feeds.py`.

### Where things come from

- Moon map: NASA's [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/), Scientific Visualization Studio
- Stars: [Yale Bright Star Catalog](http://tdc-www.harvard.edu/catalogs/bsc5.html), down to magnitude 5.5
- Radar: NWS NEXRAD, through the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/)
- Planes: [adsb.fi](https://adsb.fi/), with routes from adsb.lol
- Toasters: after After Dark, by Berkeley Systems

## What's here

- `mockup/`: scenes, their data, and the PC preview
- `Gowin/macse-tang-20k/`: the FPGA project (Tang Primer 20K). `main.v` still has the
  HDMI input, which the SPI receiver will replace
- `bram_initializer/`: turns a 512 × 342 BMP into the FPGA's power-on picture
- `hardware/`: schematic and [wiring list](hardware/WIRING.md) for the new board
- `baseplate/`: 3D-printed plate that holds the boards in the Mac
- `reference-docs/`: Mac SE schematics and timing, Gowin manuals, scope captures of
  the working video signals
- `photos/`: the happy Mac, and the wiring

## Mac video wiring

This is the old Primer wiring. The new board is in [hardware/WIRING.md](hardware/WIRING.md).
J12 pins marked ! carry voltages that would kill it; an earlier version of this list called
6 and 7 "nc".

3.3 V from the FPGA works on the analog board's inputs.

```plaintext
- GPIO wiring
    Active      P6  T6  mac_pixel_clock
    HSYNC       T7  R8  VSYNC
    VIDEO       P8  T8
                T9  P9
                gnd gnd
                3v3 3v3


- Mac J-12 Connector from Analog board to Digital board
    gnd         1   8   gnd
    gnd         2   9   video
    gnd         3   10  HSYNC
    gnd         4   11  VSYNC
    gnd         5   12  +5v
    -5v  !      6   13  +5v
    -12v !      7   14  +12v !
```

![Mac Classic II timing diagram](reference-docs/mac_classic_ii_timing.png)

## Learned the hard way

- The Tang Primer needs a plain USB-A to USB-C cable to program it. C to C doesn't work.
- Pin R9 is FASTRD_N, used to read the boot flash. A signal on it stops the FPGA
  from booting.
- Long unshielded wires next to each other ruin fast signals.
- The picture sat too far right until `H_ACTIVE_START` went from 192 to 185.

## TODO

- OUTSTANDING (2026-12-22): check how the scale/crop switch on J16 is wired (to high or to ground? external resistor?). The comment in `main.v` says pull-down, but `macse-tang-20k.cst` sets `PULL_MODE=UP`. Also remove the leftover `assign J16 = scale_crop;` in `main.v`. Check at the machine before flashing.
- Everything in [DESIGN.md](DESIGN.md)

## Disclaimer

This is an experimental project. Proceed with caution when modifying vintage
hardware. And remember kids, electricity kills. Be very, very careful around the CRT.
