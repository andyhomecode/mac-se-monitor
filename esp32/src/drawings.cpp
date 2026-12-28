#include "drawings.h"

#include <algorithm>
#include <cstring>
#include <vector>

#include "qr.h"
#include "stream.h"
#if !__has_include("art_data.h")
#error "The font and the icons aren't here yet. In mac-se-monitor/esp32: make art"
#endif
#include "art_data.h"

namespace macse {

static void dot(uint8_t* p, int x, int y, bool white) {
    if (x < 0 || y < 0 || x >= WIDTH || y >= HEIGHT) return;
    uint8_t& b = p[y * 64 + x / 8];
    const uint8_t m = 128 >> (x & 7);
    b = white ? b | m : b & ~m;
}
static void box(uint8_t* p, int x, int y, int w, int h, bool white) { for (int j = y; j < y + h; j++) for (int i = x; i < x + w; i++) dot(p, i, j, white); }
static void desktop(uint8_t* p) { for (size_t i = 0; i < PICTURE; i++) p[i] = i / 64 % 2 ? 0x55 : 0xAA; }

struct Glyph { int from, wide, left, move; };
static Glyph glyph(int c) {
    int k = c >= art::FIRST && c <= art::LAST ? c - art::FIRST : -1;
    if (k < 0 || art::OFFSETS[k] == -1) k = art::LAST - art::FIRST + 1;         // the "missing" box
    return {art::EDGES[k], art::EDGES[k + 1] - art::EDGES[k], art::OFFSETS[k] >> 8, art::OFFSETS[k] & 255};
}
static std::vector<int> letters(const std::string& s) { // one for each, even if it's not one of ours: a network can be called anything
    std::vector<int> out;
    for (unsigned char c : s) if (c < 0x80) out.push_back(c); else if (c >= 0xC0) out.push_back(-1);
    return out;
}
int text_width(const std::string& s) { int w = 0; for (int c : letters(s)) w += glyph(c).move; return w; }

static int write(uint8_t* p, int x, int y, const std::string& s, int times = 1) {
    for (int c : letters(s)) {
        const Glyph g = glyph(c);
        for (int j = 0; j < art::FONT_H * times; j++) for (int i = 0; i < g.wide * times; i++) {
            const int from = g.from + i / times;
            if (art::FONT[j / times * ((art::FONT_W + 7) / 8) + from / 8] >> (7 - from % 8) & 1) dot(p, x + g.left * times + i, y + j, false);
        }
        x += g.move * times;
    }
    return x;
}
static std::string cut(std::string s, int wide) {       // with three dots, if it's too long
    if (text_width(s) <= wide) return s;
    while (!s.empty() && text_width(s + "...") > wide) {
        while ((s.back() & 0xC0) == 0x80) s.pop_back(); // the rest of a letter
        s.pop_back();
    }
    return s + "...";
}
static int paragraph(uint8_t* p, int x, int y, int wide, const std::string& s) {        // gives where the next one goes
    std::string line;
    for (size_t i = 0; i <= s.size();) {
        const size_t end = std::min(s.find(' ', i), s.size());
        const std::string word = cut(s.substr(i, end - i), wide), more = line.empty() ? word : line + " " + word;
        if (text_width(more) > wide) { write(p, x, y, line); y += art::LINE; line = word; } else line = more;
        i = end + 1;
    }
    if (!line.empty()) { write(p, x, y, line); y += art::LINE; }
    return y;
}

// The Mac's box: a thin line, a white gap, a thick line. Gives its corner
struct Corner { int x, y; };
static Corner alert(uint8_t* p, int w, int h, int moment) {
    static const int way[9][2] = {{0, 0}, {-1, -1}, {1, 1}, {-1, 1}, {1, -1}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}};
    const int* to = way[(moment % 9 + 9) % 9];
    const int x = (WIDTH - w) / 2 + to[0] * std::min(40, (WIDTH - w) / 2 - 4), y = (HEIGHT - h) / 2 + to[1] * std::min(40, (HEIGHT - h) / 2 - 4);
    desktop(p);
    box(p, x, y, w, h, false); box(p, x + 1, y + 1, w - 2, h - 2, true);
    box(p, x + 3, y + 3, w - 6, h - 6, false); box(p, x + 5, y + 5, w - 10, h - 10, true);
    return {x, y};
}

static void icon(uint8_t* p, int x, int y, int w, int h, const uint8_t* white, const uint8_t* shape) {
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        const int at = j * ((w + 7) / 8) + i / 8, bit = 7 - i % 8;
        if (shape[at] >> bit & 1) dot(p, x + i, y + j, white[at] >> bit & 1);
    }
}

void draw_happy_mac(uint8_t* p, int loaded) {
    desktop(p);
    icon(p, (WIDTH - art::HAPPY_W) / 2, (HEIGHT - art::HAPPY_H) / 2, art::HAPPY_W, art::HAPPY_H, art::HAPPY, art::SHAPE);
    // From the left, next to each other but not joined up, as they always were
    if (loaded > 0) icon(p, 12, HEIGHT - 44, 32, 32, art::WIFI, art::WIFI_SHAPE);
    if (loaded > 1) icon(p, 50, HEIGHT - 44, 32, 32, art::JOINED, art::JOINED_SHAPE);
}

void draw_hotspot(uint8_t* p, const std::string& name, const std::string& password, const std::string& address, const std::string& why, int moment) {
    const Corner c = alert(p, 480, 236, moment);
    const Qr q = qr(wifi_code(name, password));
    const int k = 5, side = q.n * k, qx = c.x + 24, qy = c.y + (236 - side) / 2;
    for (int y = 0; y < side; y++) for (int x = 0; x < side; x++) if (q.at(y / k, x / k)) dot(p, qx + x, qy + y, false);
    const int x = qx + side + 24, wide = c.x + 480 - 20 - x;
    int y = paragraph(p, x, c.y + 18, wide, why.empty() ? "This Mac isn't on the Wi-Fi yet." : why) + 8;
    y = paragraph(p, x, y, wide, "1. Point a telephone's camera at this, or join its network:") + 4;
    write(p, x + 16, y, name, 1); y += art::LINE;
    write(p, x + 16, y, password, 2); y += 2 * art::LINE + 6;
    y = paragraph(p, x, y, wide, "2. A page opens. If it doesn't, go to http://" + address) + 8;
    paragraph(p, x, y, wide, "3. Pick your Wi-Fi there.");
}

void draw_trouble(uint8_t* p, const std::string& what, const std::string& hint, int moment) {
    const Corner c = alert(p, 400, 150, moment);
    const int row = (art::BOMB_W + 7) / 8;
    for (int j = 0; j < art::BOMB_H * 2; j++) for (int i = 0; i < art::BOMB_W * 2; i++)
        if (art::BOMB[j / 2 * row + i / 16] >> (7 - i / 2 % 8) & 1) dot(p, c.x + 20 + i, c.y + 22 + j, false);
    int y = paragraph(p, c.x + 104, c.y + 24, 274, "Sorry, there's nothing to show.") + 6;
    y = paragraph(p, c.x + 104, y, 274, what) + 6;
    paragraph(p, c.x + 104, y, 274, hint);
}

}  // namespace macse
