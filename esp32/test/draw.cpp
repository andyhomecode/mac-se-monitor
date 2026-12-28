// Every screen an ESP32 draws by itself, one after another, for test_drawings.py
#include <cstdio>
#include <vector>

#include "../src/drawings.h"
#include "../src/stream.h"
using namespace macse;

int main() {
    std::vector<uint8_t> guard(PICTURE + 200, 0x5C);
    uint8_t* p = guard.data() + 100;
    auto out = [&] { fwrite(p, 1, PICTURE, stdout); };
    draw_happy_mac(p); out();
    draw_hotspot(p, "Mac SE", "abcd2345ef", "192.168.4.1", "", 0); out();
    draw_hotspot(p, "Mac SE", "abcd2345ef", "192.168.4.1", "Couldn't join \"A network with quite a long name\". Was the password right?", 2); out();
    draw_trouble(p, "thinkcentre.local doesn't answer.", "It keeps trying. To use another server, go to http://192.168.1.50", 0); out();
    for (int m = 0; m < 9; m++) { draw_trouble(p, "The server says HTTP 500.", "It keeps trying. To use another server, go to http://192.168.1.50", m); out(); }
    for (int m = 0; m < 9; m++) { draw_hotspot(p, "Mac SE", "wwwwwwwwww", "192.168.4.1", "Can't join \"WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW\". It keeps trying, or you can pick another:", m); out(); }
    draw_trouble(p, std::string(300, 'W') + " \xC3\xA9\xE2\x99\xA5 " + std::string(200, '\xFF'), "", -7); out();
    for (int i = 0; i < 100; i++) if (guard[i] != 0x5C || guard[PICTURE + 100 + i] != 0x5C) return 1;
}
