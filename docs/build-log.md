# Build log

How the first version, the HDMI video card, got made. Copied as written at the time
from the README at tag [`hdmi-final`](https://github.com/andyhomecode/mac-se-monitor/tree/hdmi-final), so it's roughly newest first,
then a second list, oldest first. What it taught us about the Mac's CRT is in
[driving-the-mac-crt.md](driving-the-mac-crt.md).

![The workbench, April 2025](../photos/2025-04-08-workbench.jpg)

![Block diagram of the HDMI version](images/hdmi-version-block-diagram.jpg)

## 2026

- **2026-12-22** New direction: a Wi-Fi art display, because modern desktops look bad in
  1-bit. New board designed, scenes mocked up on a PC, and the Happy Mac rebuilt for the
  Tang Nano 20K with open-source tools. In simulation every pixel is right. It also turned up
  a bug in the 2025 video code that nobody had noticed on the real screen: see
  [the CRT page](driving-the-mac-crt.md#a-two-pixel-bug).

## 2025

- 2025 08 01

Got it working well using external HDMI decoder.  Works both with scaling and cropping to top left.  Converstion to black and white looks rough, though.

- update 2025 07 27

Changing directions, ditching external HDMI decoder, doing it all in the FPGA.  

Got VGA-level EDID working to Windows. Woooo!

Next up, hook HDMI decoder to the o-scope outputs to test

Then migrate the Mac Generator and output code over.

- update 2025 05 4 

It works! HDMI image is shown on the mac monitor!

Problems are it doesn't scale right to the full height/depth of the screen.  Black bar above and below. Need to implement a gray scale dithering--hard black & white isn't usable.

PROBLEM: Pin R9 on the FPGA is used by the TTL RGB cable connector for rgb_odck (dot clock) and onboard is FASTRD_N, which is used to communicate with the External Flash memory used to "boot" the FPGA.  The HDMI device is sending the dotclck down and messes up reads on boot, so the FPGA won't configure itself.  

TODO: Use the breakout boards to move the dot clock to someplace else harmless, like one of the lesser color bits, and map it in the FPGA.

pin 30 (or Pin 11 upside down) is the problem.


- 2025 06 01 

[3D printed a baseplate to hold the boards (STL file)](https://github.com/andyhomecode/mac-se-monitor/blob/hdmi-final/baseplate/mac-se-plate-with-holes.stl)

Added two FPC-40 breakout boards to resolve the
FASTRD_N / HDMI Clock conflict.

Also, apparently N9 is used for SSPI?  Had to move HSYNC to A15

Tried to wire everything up according to this spreadsheet:
https://docs.google.com/spreadsheets/d/1DQ0Bn34Bpvun2SG3j3DgHXgf2LKgcCpmRKTwamXn-GM/edit?usp=sharing

But that didn't work.  Either I miswired something or I got my logic wrong.
Either way, it's time for bed.

Good news is the Mac Video ouput of the test pattern still works and it boots up on its own now that the HDMI RGB input isn't blocking the FASTRD_N.

2025 07 20 ---  Resuming work.  Pulled out all the wires between the HDMI decoder and the
FPGA. Going to start clean, just using control lines and the most-significant bit of each color.

First going to check the outputs on the HDMI line with the oscilloscope.  Make sure they're what I'm expecting.

Then plug into the FPGA.

Got it working--video shows on the external monitor but it's all messed up.  Moving my hand over the wiring connecting the HDMI decoder module and the FPGA shows that it's just the signals are getting noisy because of the long, unshielded wires running near each other. 

- new plan.  Move all of it into the FPGA.  Gowin has HDMI RX IP that should work on this chip.

https://www.gowinsemi.com/en/about/detail/latest_news/59/

(update--this was a terrible idea. Went back to using external hardware)

- I'm stopping for today but will reboot this project to use the IP and do it all in one chip!
the Dock has an HDMI connector on it too.


- Got the Arduino setting the PLL working.
    Spent hours struggling because Claude couldn't set it right. 
    Found example code and just had Claude write the timing data, which worked.
- Got a first untested draft of the Verilog for the FPGA -- untested but compiled. ✅
    Spent an hour trying to mount the FPGA as a drive to drop the compiled .JED to it.
    Turns out I need a dumb USB-A to USB-C cable and that works. Actual USB-C doesn't.
-  Gave up on using external PLL since I got the Gowin internal clock working, no need for external PLL or Arduino to configure it
- Vibe coded huge hunks of Verilog based on ancient technical specifications.
- Implemented key Verilog modules:
    - **Mac SE Timing Generator**: Updated with Classic II specs.
    - **Scaler**: Nearest-neighbor scaling logic. UNTESTED
    - **Color Converter**: Simple RGB-to-monochrome thresholding. UNTESTED
    - **Frame Buffer**: Added BRAM instantiation for synchronization. UNTESTED
- Fiddled with the Mac_se_timing generator until it looked good on the oscilloscope
- I think I had trouble diagnosing clock timings because my cheapo-scope maxes out at 20MHz
- Plugged it into the Mac on 2025 04 26 AND IT WORKED OUT OF THE BOX
- video was a little to the right because the clock was a little slow
- fiddled with the front porch and other timings and got it looking good
- Got the BSRAM initialized with the Mac Icon and hooked showing it (vibe coded a BMP -> initialization file formatter in python, bram_initializer.py)
- 2025 05 03 Figured out why I couldn't read any data from the TFP401--the flat ribbon cable only makes electrical connection when upside down.  Pin 40 is now 1. 
- 2025 05 03 IT IS ALIVE!!! Had to use Gemini Deep Research to figure out the proper timings for TTL RGB and was able to get scaled addresses to write into the buffer!!!  Now the problem is that the whole image is shifted 1/2 the screen to the right and wrapped around, has a top front porch that's pretty big and the bottom of the image is off the screen, and there's jitter in the bottom half of the image.  BUT IT IS ALIVE!!!
- 2025 05 04 IT WORKS!!!  By adding a buffer between reading the incoming HDMI->TTL RGB stream and the framebuffer, it seems to have fixed some timing problems. DE HSYNC VSYNC and DATA were all exactly right on the incoming lines, now that I'm grabbing it all at once, it's writing the right data to the framebuffer.  No jitter. No shifting from a delay
