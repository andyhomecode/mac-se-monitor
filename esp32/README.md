# What every ESP32 screen shares

The code that the Mac SE's ESP32 and the console's have in common: it holds the display service's stream open, keeps the picture up to date, and gets and mixes the sounds.
It also starts up like a Mac, sets up the Wi-Fi from a telephone, and shows what's wrong when there's no picture.
It works as the web page's JavaScript does, and has the same rules. How to talk to the server is in [DESIGN.md](../DESIGN.md#talking-to-the-server).

It's a PlatformIO library in plain C++17, with ordinary sockets and threads, so the very same code runs on a PC, where it's tested. The Mac's program uses it from `mac-se-analog/esp32`, with

    lib_deps = symlink://../../mac-se-monitor/esp32

**First, once:** `make art`. The error screens use the first Mac's font and icons, which are Apple's, so they stay out of git. It takes them from the display service's `data/`.

## Using it

```cpp
macse::Mixer mixer(44100);
macse::Wifi wifi;
macse::Saved saved = macse::Wifi::load({});             // the Wi-Fi and the server, if they've been set up
macse::Setup setup(wifi, saved, "Mac SE", macse::make_password(esp_random));
macse::Settings s;  s.server = {saved.host, saved.port};
macse::Viewer viewer(s, &mixer);                        // or no mixer, for no sounds
macse::Screen screen(viewer, setup, [&] { return wifi.address(); });
macse::Portal portal({...});                            // the page to set it up. See mac-se-analog/esp32/src/main.cpp

while (true) if (screen.next(picture, 1000)) show(picture);     // 21,888 bytes, as in /screen.bin
// and in another task, forever:  mixer.render(samples, n);     then send them to the speaker
```

| File | |
|---|---|
| `stream` | Takes the messages apart, and keeps the picture |
| `http` | Asks for something, and reads what comes |
| `sounds` | Reads a WAV, of 8 or 16 bits and any rate, and mixes: one voice, three effects, and one going round and round under them |
| `jukebox` | Which sound to play when. Fetches them ahead of time, and keeps up to 5 MB |
| `viewer` | The connection to the server: all of those together, on threads of its own |
| `setup` | Getting on the Wi-Fi, and when to ask for help. Only the decisions |
| `wifi` | The real radio, and what's saved. The only file that needs an ESP32 |
| `portal` | The page to set it up with, and the little name server that makes a telephone open it |
| `drawings`, `qr` | The Happy Mac, how to set it up, and what's wrong |
| `screen` | Which of those to show, or the server's picture |

## Starting up

Like a Mac: `startup_beep()`, then the Happy Mac on gray, then its extensions along the bottom left, one at a time as they load: pieces of a jigsaw, next to each other but not joined, and with no names, as they were. **Wi-Fi** comes when it's on the network, and **Connected** when there's a picture from the server.
That's often too quick to see, so each stays up for about a second at least, and a normal start takes 3.5 seconds or more.

The beep is made the way the Mac made it: [a square wave, averaged with itself until it's flat](https://www.folklore.org/Boot_Beep.html). The pitch is right, about 600 Hz. How fast it dies away, and that it's cut off after half a second, are by ear.
`make drawings` leaves it in `build/startup-beep.wav`, and the screens in `build/startup.png`. The two icons are ours, since Susan Kare never had to draw a Wi-Fi.

## What it shows when there's no picture

| | |
|---|---|
| The server's just gone | The last picture, for 5 seconds. It's often back by then |
| Joining the Wi-Fi, or waiting for the server | The Happy Mac, with the extensions that have loaded. For the server, until it's been 30 seconds |
| No Wi-Fi set up, or it can't be joined in 45 seconds | How to set it up, with a QR code for joining its own network |
| Anything else, or an error such as a 500 | The bomb, what's wrong, and where the page is |

The boxes move a little every minute, so they don't burn in.

**Setting it up:** its own network is called Mac SE, with a new password every time it starts, which only the screen shows. The page there asks for the Wi-Fi and the server. They're saved only once the Wi-Fi has been joined, so a wrong password does no harm.
While nobody's on its network it also tries the Wi-Fi it knows, once a minute, so it gets over a power cut by itself.
On the home network the page can only change the server, and it's only there while the bomb is up. Neither page ever shows the Wi-Fi's password.

## Testing

- `make -j4 test`: the parts, the drawings, then a pretend ESP32 against a pretend server that cuts messages up, sends nonsense, goes quiet and hangs up. The setup is played through as well, with a pretend radio, from the hotspot to a restart.
  It all runs with checks for misused memory, and the pretend ESP32 with one for threads in each other's way, too. The drawings are left in `build/screens.png`, to look at.
- `make real`: a minute of the real display service. Every picture is compared, dot for dot, with one worked out separately. On December 28, 2026 it ran for an hour (`FOR=3600`): 35,516 pictures, all of them right, on one connection.

## Not done yet

- **Sending what's pressed,** which only the console needs.
- **The unpacking on an ESP32,** which is done by the chip's ROM there, and by zlib on a PC.
- **The real radio.** `wifi.cpp` builds, and that's all that can be said until there's a board to try it on.
- **The console's chip.** It has been built for the ESP32-S3 but not the ESP32-P4, and hasn't run on either.
- **A restart of the real server.** It gets over a pretend one's.
