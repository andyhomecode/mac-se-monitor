// A QR code, for a telephone to read off the screen. Bytes only, level L, versions 1 to 5: up to 106 letters.
// The same as ../bs-mac-display-service/qr.py, and tested against it.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

namespace macse {
struct Qr { int n = 0; std::vector<uint8_t> dark; bool at(int y, int x) const { return dark[y * n + x]; } };
Qr qr(const std::string& text);                         // n is 0 if it's too long
std::string wifi_code(const std::string& name, const std::string& password);       // what a telephone joins a network by
}
