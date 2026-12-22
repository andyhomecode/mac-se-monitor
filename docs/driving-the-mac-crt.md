# Driving a Macintosh SE's CRT from an FPGA

The SE's screen has no video chip of its own. The logic board sends three plain digital signals to
the analog board, and that sweeps the beam. Replace the logic board with
something that makes the same three signals, and the original tube, case and power supply all
work as they did in 1987.

![Test pattern on the SE, 26 April 2025](../photos/2025-04-26-test-pattern-1.jpg)

**Be careful:** the CRT and analog board can hold a dangerous charge even when unplugged.

## The connector: J12

| Pin | Wire | Signal | | Pin | Wire | Signal |
|---|---|---|---|---|---|---|
| 1 | black | ground | | 8 | black | ground |
| 2 | black | ground | | 9 | white | **video** |
| 3 | black | ground | | 10 | purple | **hsync** |
| 4 | black | ground | | 11 | gray | **vsync** |
| 5 | black | ground | | 12 | orange | +5 V |
| 6 | blue | **−5 V** | | 13 | orange | +5 V |
| 7 | green | **−12 V** | | 14 | yellow | +12 V |

Pinout and wire colours measured on an SE by
[Trammell Hudson](https://trmm.net/Mac-SE_video/), whose page made this project possible.

The inputs are 5 V TTL, but they go straight into a 74LS38 NAND gate, which is happy with
**3.3 V straight from an FPGA**. We ran it that way in 2025.

![FPGA wired to the Mac](../photos/2025-04-26-FPGA-to-Mac-wiring.jpg)

## The signals

- **hsync:** its falling edge starts a line.
- **vsync:** its falling edge starts a frame. hsync keeps going throughout.
- **video:** one bit per pixel, no gray. **Low is lit.** It must sit high outside the picture.

| | Measured on an SE (Hudson) | What our FPGA makes |
|---|---|---|
| Pixel clock | about 16 MHz (15.6672 by Apple's numbers) | 15.66 MHz |
| Line | 45 µs | 704 clocks, 44.96 µs |
| hsync low | 18.4 µs | 228 clocks, 14.6 µs |
| hsync falling to first pixel | 11.2 µs | 172 clocks, 11.0 µs |
| Pixels in a line | 512, about 33 µs | 512, 32.7 µs |
| Frame | 16.64 ms, 60.10 Hz | 370 lines, 16.63 ms, 60.12 Hz |
| vsync low | 180 µs | 4 lines, 180 µs |
| vsync falling to first line | 1.26 ms | 28 lines, 1.27 ms |
| vsync falling to hsync falling | 8 µs | 14 clocks, 0.9 µs |

Two of ours differ from the SE: hsync's width and its offset from vsync. The tube
didn't mind either. The numbers came from this Classic II diagram, then one tweak by eye:
the picture sat too far right until its start moved from clock 192 to 185.

![Classic II timing diagram](../reference-docs/mac_classic_ii_timing.png)

Odd but true: **the picture starts while hsync is still low.** Most video hardware can't do that,
which is why others found Raspberry Pis and off-the-shelf display controllers such a fight.
An FPGA just counts to 704.

## On the oscilloscope

All from the FPGA, 25 April 2025, the day before it first met the Mac. (Some of the
original file names say 2024.)

**vsync with video, and hsync with video.** On the right, video starts before hsync comes back up.

![vsync, hsync and video](images/scope-syncs-and-video.png)

**hsync (blue) and the visible part of the line (orange), 2 µs per division**

![hsync and active](images/scope-hsync-active.png)

**vsync (blue) and the visible lines (orange), 200 µs per division.** 28 lines of nothing, then the picture.

![vsync and active](images/scope-vsync-active.png)

**hsync carries on through the vsync pulse, 50 µs per division**

![vsync and hsync](images/scope-vsync-hsync.png)

**The pixel clock.** It's really a square wave: this scope runs out at 20 MHz, so it draws a sine. It reads
15.39 MHz, because that clock came from the FPGA's own rough oscillator. The new
one is made from a crystal.

![Pixel clock](images/scope-pixel-clock.png)

The full set is in [`reference-docs/oscope-saves/`](../reference-docs/oscope-saves/).

## It works

Plugged in on 26 April 2025, it worked first time. Then a picture from the FPGA's
memory:

![Happy Mac](../photos/2025-04-26-Mac-Logo-from-framebuffer-2.jpg)

He's a negative here. The picture was black on white with 1 for white, and that day's code sent it out
as is, so the 1s went out high and stayed dark. This photo is how we know that **low is lit**. The code has
inverted it since May 2025.

## A two-pixel bug

Found in simulation in December 2026. The 2025 video code asked its memory for each pixel two clocks too late,
so every line began with its first pixel three times over, and the last two
never appeared:

| Position on the line | 0 | 1 | 2 | 3 | 4 | … | 509 | 510 | 511 |
|---|---|---|---|---|---|---|---|---|---|
| Column shown, 2025 | 0 | 0 | 0 | 1 | 2 | … | 507 | 508 | 509 |
| Column shown, now | 0 | 1 | 2 | 3 | 4 | … | 509 | 510 | 511 |

On a Happy Mac or a scaled-down desktop you'd never see it. On pictures drawn pixel by pixel, you would.
[`fpga/src/mac_video.v`](../fpga/src/mac_video.v) keeps the same syncs and asks a clock ahead.
`make sim` in `fpga/` checks all 175,104 pixels, and compares the syncs with the 2025 version clock by clock.

## Things that bit us

- **Boot pins.** A signal on the Primer's R9 (FASTRD_N) stops the FPGA reading its flash, so it never starts.
- **Long wires.** Video broke up when a hand moved near a bundle of unshielded wires. Keep fast signals short.
- **Upside-down ribbon.** The 40-pin display cable only made contact one way up: pin 1 became pin 40.
- **USB.** The Primer programs over a plain A-to-C cable, not C-to-C.
- **Crossing clocks.** Incoming video and the Mac run on different clocks. Going through a dual-port
  memory, and registering the inputs first, fixed the jitter.

## More reading

- [Trammell Hudson: Mac SE video](https://trmm.net/Mac-SE_video/)
- [nerdhut: Macintosh Classic CRT](https://nerdhut.de/2016/06/26/macintosh-classic-crt-1/), with a Raspberry Pi and a BeagleBone
- In `reference-docs/`: SE schematics, Apple's service guides, and our own notes from the start
