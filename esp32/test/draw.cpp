// Every screen an ESP32 draws by itself, one after another, for test_drawings.py. With a file's name, the startup beep, as a WAV to listen to.
#include <cstdio>
#include <vector>

#include "../src/drawings.h"
#include "../src/sounds.h"
#include "../src/stream.h"
using namespace macse;

int main(int n, char** a) {
    if (n > 1) {
        Mixer m(44100); m.volume(.35f); m.voice(startup_beep());
        std::vector<int16_t> s(44100 * 3 / 2); m.render(s.data(), s.size());
        FILE* f = fopen(a[1], "wb"); if (!f) return 1;
        auto put = [&](uint32_t v, int k) { while (k--) { fputc(v & 255, f); v >>= 8; } };
        fputs("RIFF", f); put(36 + 2 * s.size(), 4); fputs("WAVEfmt ", f); put(16, 4); put(1, 2); put(1, 2); put(44100, 4); put(88200, 4); put(2, 2); put(16, 2); fputs("data", f); put(2 * s.size(), 4);
        for (int16_t v : s) put(uint16_t(v), 2);
        return fclose(f);
    }
    std::vector<uint8_t> guard(PICTURE + 200, 0x5C);
    uint8_t* p = guard.data() + 100;
    auto out = [&] { fwrite(p, 1, PICTURE, stdout); };
    draw_happy_mac(p); out();
    draw_happy_mac(p, 1); out();
    draw_happy_mac(p, 2); out();
    draw_hotspot(p, "Mac SE", "abcd2345ef", "192.168.4.1", "", 0); out();
    draw_hotspot(p, "Mac SE", "abcd2345ef", "192.168.4.1", "Couldn't join \"A network with quite a long name\". Was the password right?", 2); out();
    draw_trouble(p, "thinkcentre.local doesn't answer.", "It keeps trying. To use another server, go to http://192.168.1.50", 0); out();
    for (int m = 0; m < 9; m++) { draw_trouble(p, "The server says HTTP 500.", "It keeps trying. To use another server, go to http://192.168.1.50", m); out(); }
    for (int m = 0; m < 9; m++) { draw_hotspot(p, "Mac SE", "wwwwwwwwww", "192.168.4.1", "Can't join \"WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW\". It keeps trying, or you can pick another:", m); out(); }
    draw_trouble(p, std::string(300, 'W') + " \xC3\xA9\xE2\x99\xA5 " + std::string(200, '\xFF'), "", -7); out();
    for (int i = 0; i < 100; i++) if (guard[i] != 0x5C || guard[PICTURE + 100 + i] != 0x5C) return 1;
}
