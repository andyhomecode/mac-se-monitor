# Carrier board wiring

ESP32-S3 → Tang Nano 20K → 74AHCT125 → Mac SE analog board (J12), on perfboard
with everything socketed. **Designed 2026-12-22, not built or tested yet.**

![Schematic](carrier.png)

Source: `carrier.kicad_sch` (KiCad 9). `carrier.pdf` prints better.

## Danger

- **J12 pins 6, 7 and 14 carry −5 V, −12 V and +12 V.** Insulate them. Any of them
  touching this board will probably kill it.
- **Never have USB and the Mac's 5 V connected together.** The Nano has only a fuse
  between its 5 V pin and its USB port, no diode. Take **JP1** off before plugging in
  USB, and use one USB cable at a time.
- The CRT and analog board hold a dangerous charge, even unplugged.

## Finding the pins

- **Nano:** chip side up, USB at the top. L1–L20 go down the left header, R1–R20
  down the right. The board is labelled with FPGA pin numbers.
- **ESP32:** antenna at the top, chip side up. The numbers are positions down the left
  header on Espressif's own board. **Go by the printed GPIO labels:** this one is a clone.
- **74AHCT125:** notch at the top, 1–7 down the left, 8–14 *up* the right.

## Wires

Tick them off as you go.

### ESP32 to Nano: under 2 inches, a ground wire beside the clock

| ✓ | From | Through | To |
|---|---|---|---|
| ☐ | ESP32 GPIO12 (SCK) | R1, 33 Ω, at the ESP32 end | Nano pin 77 (L5) |
| ☐ | ESP32 GPIO11 (MOSI) | R2, 33 Ω, at the ESP32 end | Nano pin 27 (L8) |
| ☐ | ESP32 GPIO10 (CS) | | Nano pin 28 (L9) |
| ☐ | Nano pin 29 (L12), vsync / ready | | ESP32 GPIO13 |

### Nano to Mac

| ✓ | Signal | Nano | 74AHCT125 in | 74AHCT125 out | J12 |
|---|---|---|---|---|---|
| ☐ | video | pin 42 (R5) | 2 | 3 | 9 |
| ☐ | hsync | pin 41 (R6) | 5 | 6 | 10 |
| ☐ | vsync | pin 48 (R10) | 9 | 8 | 11 |

- ☐ R3, R4, R5: 10 kΩ from each of 74AHCT125 pins 2, 5 and 9 to the **Nano's 3V3** (R16),
  not to 5 V. They hold video black and both syncs idle until the FPGA has started.
- ☐ 74AHCT125 pins 1, 4, 10, 12, 13 to ground. Pin 11 stays empty.

### Power

- ☐ J12 pins 12 and 13 → JP1 → the +5 V rail
- ☐ +5 V rail → ESP32 5V, Nano 5V (R1), 74AHCT125 pin 14
- ☐ J12 pins 1, 2, 3, 4, 5, 8 → the ground rail
- ☐ Ground rail → ESP32 GND, Nano GND (R2, R15, L20), 74AHCT125 pin 7
- ☐ C1, 220 µF (100 or more is fine), 10 V or higher, across the rail near the ESP32. Mind the polarity
- ☐ C2, 0.1 µF, right at 74AHCT125 pins 14 and 7

Don't join the two boards' 3V3 pins.

## Checks before the Mac

1. Nothing in the sockets, multimeter: no short from +5 V to ground, and none from
   either to J12 pins 6, 7 or 14.
2. On the ESP32 clone, check that its **5V pin works as an input**. Some need a solder
   jumper closed (often marked IN-OUT).
3. JP1 off, J12 unplugged, one USB cable: about 5 V on the rail, 3.3 V on the Nano's 3V3.
4. Scope 74AHCT125 pins 3, 6 and 8: compare with `reference-docs/oscope-saves/`.
   Expect 5 V swings, hsync about 22.3 kHz and vsync about 60.15 Hz.
5. USB out, J12 in, JP1 on. Measure J12's 5 V with Wi-Fi running: it should stay above 4.75 V.

## Why these pins

- All the Nano's header pins are 3.3 V.
- **77** can feed a global clock line, which is what an SPI clock wants. The others
  chosen go only to the Nano's LCD connector, so **don't plug in an LCD**.
- **Avoided on the Nano:** 71–76 and 86 (shared with its USB chip), 25, 26, 52 and 53 (HDMI),
  51, 54–56 (audio), 80 and 85 (SD card), 79 (RGB LED), 15–20 (LEDs), 49 (LCD backlight).
- **Avoided on the ESP32:** GPIO35–37 (used by the PSRAM), 0, 3, 45, 46 (boot settings),
  19 and 20 (USB). GPIO10–12 are the fast SPI pins.

From the [Nano 20K schematic, rev 1.30](https://download.kamami.pl/p1188735-Tang_Nano_20K_3921_Schematics.pdf),
[Sipeed's pin map](https://wiki.sipeed.com/hardware/en/tang/tang-nano-20k/nano-20k.html), and
[Espressif's DevKitC-1 schematic](https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-DevKitC-1_V1.1_20221130.pdf).
J12's supply pins are from [Trammell Hudson's measurements](https://trmm.net/Mac-SE_video/) on an SE, and
agree with the SE/30 diagram in `reference-docs/`. Measure yours before connecting anyway.
