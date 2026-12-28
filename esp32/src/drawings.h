// The three things a screen draws by itself. Everything else comes from the server.
#pragma once
#include <cstdint>
#include <string>

namespace macse {
// Each fills a whole picture. `moment` moves the box somewhere else, so it doesn't burn in: add one every minute
// The Happy Mac, as while a Mac starts, and along the bottom its extensions, as they load: 1 is the Wi-Fi, 2 the server, too
void draw_happy_mac(uint8_t* p, int loaded = 0);
void draw_hotspot(uint8_t* p, const std::string& name, const std::string& password, const std::string& address, const std::string& why, int moment);
void draw_trouble(uint8_t* p, const std::string& what, const std::string& hint, int moment);
int text_width(const std::string& s);
}
