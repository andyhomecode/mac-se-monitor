# What every ESP32 screen shares

The code that the Mac SE's ESP32 and the console's have in common: it holds the display service's stream open, keeps the picture up to date, and gets and mixes the sounds.
It works as the web page's JavaScript does, and has the same rules. How to talk to the server is in [DESIGN.md](../DESIGN.md#talking-to-the-server).

It's a PlatformIO library in plain C++17, with ordinary sockets and threads, so the very same code runs on a PC, where it's tested. The Mac's program uses it from `mac-se-analog/esp32`, with

    lib_deps = symlink://../../mac-se-monitor/esp32

## Using it

```cpp
macse::Mixer mixer(44100);
macse::Settings s;  s.server = {"192.168.1.2", 8343};
macse::Viewer viewer(s, &mixer);                        // or no mixer, for no sounds

while (true) if (viewer.next(picture, 1000)) show(picture);     // 21,888 bytes, as in /screen.bin
// and in another task, forever:  mixer.render(samples, n);     then send them to the speaker
```

`viewer.live()` says whether there's a server, and `viewer.trouble()` what's wrong if there isn't. It never gives up. Start Wi-Fi first.

| File | |
|---|---|
| `stream` | Takes the messages apart, and keeps the picture |
| `http` | Asks for something, and reads what comes |
| `sounds` | Reads a WAV, of 8 or 16 bits and any rate, and mixes: one voice, three effects, and one going round and round under them |
| `jukebox` | Which sound to play when. Fetches them ahead of time, and keeps up to 5 MB |
| `viewer` | All of that together, on threads of its own |

## Testing

- `make -j4 test`: the parts, then a pretend ESP32 against a pretend server that cuts messages up, sends nonsense, goes quiet and hangs up. It all runs with checks for misused memory, and the pretend ESP32 with one for threads in each other's way, too.
- `make real`: a minute of the real display service. Every picture is compared, dot for dot, with one worked out separately.

## Not done yet

- **What to show when something's wrong:** the Happy Mac while the server's coming up, how to set up the Wi-Fi, and errors. For now the last picture stays, and `trouble()` has the words.
- **Setting up Wi-Fi** from a hotspot. The Mac's program has the name and password built in.
- **Sending what's pressed,** which only the console needs.
- **The console's chip.** It has been built for the ESP32-S3 but not the ESP32-P4, and hasn't run on either.
- **An hour** against the real server, which is E3 in [PLAN.md](../PLAN.md#the-esp32s-code). A minute is the most so far.
