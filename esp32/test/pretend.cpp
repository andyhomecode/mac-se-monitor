// An ESP32 with no ESP32: the same code, on a PC. Says what it would show and play, a line at a time, for the tests.
//   pretend HOST PORT [silence=ms] [retry=ms] [slow=ms] [room=bytes] [frames=FILE] [quiet]
// slow: how long its screen takes to show a picture. frames: every picture it shows, one after another.
#include <signal.h>
#include <zlib.h>

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <thread>

#include "../src/viewer.h"
using namespace macse;

static std::atomic<bool> stop{false};
static long now() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static unsigned long sum(const uint8_t* p) { return crc32(0, p, PICTURE); }

int main(int n, char** a) {
    if (n < 3) return 2;
    std::map<std::string, std::string> o;
    for (int i = 3; i < n; i++) { std::string s = a[i]; size_t e = s.find('='); o[s.substr(0, e)] = e == std::string::npos ? "" : s.substr(e + 1); }
    auto number = [&](const char* k, int d) { return o.count(k) ? atoi(o[k].c_str()) : d; };
    signal(SIGTERM, [](int) { stop = true; }); signal(SIGINT, [](int) { stop = true; });
    setvbuf(stdout, nullptr, _IOLBF, 0);

    Settings s;
    s.server = {a[1], atoi(a[2])};
    s.silence_ms = number("silence", 15000); s.retry_ms = number("retry", 3000); s.sound_room = number("room", 5 << 20);
    s.on_every = [](const uint8_t* p) { printf("every %08lx\n", sum(p)); };
    Mixer mixer; mixer.volume(1);
    const bool loud = !o.count("quiet");
    Viewer viewer(s, loud ? &mixer : nullptr);

    std::thread ear([&] {                               // the I2S task: says when what's playing changes
        int16_t some[441]; int last = 0; long next = now();
        while (loud && !stop) {
            mixer.render(some, 441);
            for (int16_t v : some) if (v != last) { last = v; printf("level %ld %d\n", now(), v / 256); }
            next += 10;
            std::this_thread::sleep_for(std::chrono::milliseconds(std::max(0L, next - now())));
        }
    });
    static uint8_t picture[PICTURE];
    FILE* frames = o.count("frames") ? fopen(o["frames"].c_str(), "wb") : nullptr;
    std::string said; size_t kept = 0;
    while (!stop) {                                     // the screen's task
        if (viewer.next(picture, 50)) {
            printf("shown %08lx\n", sum(picture));
            if (frames) { fwrite(picture, 1, PICTURE, frames); fflush(frames); }
            std::this_thread::sleep_for(std::chrono::milliseconds(number("slow", 0)));
        }
        std::string t = viewer.trouble();
        if (t != said) { said = t; printf("trouble %s\n", t.c_str()); }
        if (loud && viewer.jukebox()->kept() != kept) { kept = viewer.jukebox()->kept(); printf("kept %zu\n", kept); }
    }
    ear.join();
    if (frames) fclose(frames);
}
