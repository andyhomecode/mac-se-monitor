#include "qr.h"

#include <algorithm>
#include <cstdlib>

namespace macse {

static const int ROOM[] = {19, 34, 55, 80, 108}, EXTRA[] = {7, 10, 15, 20, 26};     // bytes of data, and of error correction

static int times(int a, int b) {                        // in the field that the error correction is done in
    int r = 0;
    for (; b; b >>= 1) { if (b & 1) r ^= a; a = a << 1 ^ (a & 128 ? 0x11d : 0); }
    return r;
}

static std::vector<uint8_t> extra(const std::vector<uint8_t>& data, int many) {     // Reed and Solomon's bytes
    std::vector<int> maker{1};
    for (int k = 0, e = 1; k < many; k++, e = times(e, 2)) {
        maker.push_back(0);
        for (int i = maker.size() - 1; i > 0; i--) maker[i] ^= times(maker[i - 1], e);
    }
    std::vector<int> left(data.begin(), data.end());
    left.resize(data.size() + many);
    for (size_t k = 0; k < data.size(); k++)
        for (int i = 0, lead = left[k]; i <= many; i++) left[k + i] ^= times(maker[i], lead);
    return std::vector<uint8_t>(left.begin() + data.size(), left.end());
}

static bool mask(int k, int y, int x) {
    switch (k) {
    case 0: return (y + x) % 2 == 0;
    case 1: return y % 2 == 0;
    case 2: return x % 3 == 0;
    case 3: return (y + x) % 3 == 0;
    case 4: return (y / 2 + x / 3) % 2 == 0;
    case 5: return y * x % 2 + y * x % 3 == 0;
    case 6: return (y * x % 2 + y * x % 3) % 2 == 0;
    default: return ((y + x) % 2 + y * x % 3) % 2 == 0;
    }
}

static int penalty(const Qr& q) {                       // how hard it is to read: the fewer the better
    const int n = q.n;
    int score = 0, dark = 0;
    for (int way = 0; way < 2; way++) for (int a = 0; a < n; a++) {
        auto at = [&](int b) { return way ? q.at(b, a) : q.at(a, b); };
        for (int b = 0, run = 0; b < n; b++) {
            run = b && at(b) == at(b - 1) ? run + 1 : 1;
            score += run == 5 ? 3 : run > 5;
        }
        for (int b = 0; b + 11 <= n; b++) {             // looks like one of the large squares
            int seen = 0;
            for (int k = 0; k < 11; k++) seen = seen << 1 | at(b + k);
            if (seen == 0x5D0 || seen == 0x05D) score += 40;
        }
    }
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) {
        dark += q.at(y, x);
        if (y && x && q.at(y, x) == q.at(y - 1, x) && q.at(y, x) == q.at(y, x - 1) && q.at(y, x) == q.at(y - 1, x - 1)) score += 3;
    }
    return score + abs(dark * 20 - n * n * 10) / (n * n) * 10;
}

Qr qr(const std::string& text) {
    int v = 0;
    while (v < 5 && int(text.size()) + 2 > ROOM[v]) v++;
    if (v == 5) return {};
    std::vector<uint8_t> data(ROOM[v]);
    size_t at = 0;
    auto put = [&](int value, int bits) { while (bits--) { if (at / 8 < data.size()) data[at / 8] |= (value >> bits & 1) << (7 - at % 8); at++; } };
    put(4, 4); put(text.size(), 8);
    for (unsigned char c : text) put(c, 8);
    for (size_t i = text.size() + 2, k = 0; i < data.size(); i++, k++) data[i] = k % 2 ? 17 : 236;
    for (uint8_t b : extra(data, EXTRA[v])) data.push_back(b);

    Qr q; const int n = q.n = 21 + 4 * v;
    q.dark.assign(n * n, 0);
    std::vector<uint8_t> taken(n * n);
    auto set = [&](int y, int x, bool d) { if (y >= 0 && x >= 0 && y < n && x < n) { q.dark[y * n + x] = d; taken[y * n + x] = 1; } };
    auto square = [&](int cy, int cx, int r) {          // rings around a middle
        for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) {
            const int ring = std::max(abs(y), abs(x));
            set(cy + y, cx + x, r == 4 ? ring != 4 && ring != 2 : ring != 1);
        }
    };
    for (int k = 8; k < n - 8; k++) { set(6, k, k % 2 == 0); set(k, 6, k % 2 == 0); }
    square(3, 3, 4); square(3, n - 4, 4); square(n - 4, 3, 4);
    if (v) square(n - 7, n - 7, 2);
    auto form = [&](Qr& to, int said) {                 // which level and mask, in two places
        static const int place[15] = {0, 1, 2, 3, 4, 5, 7, 8, 7, 5, 4, 3, 2, 1, 0};
        for (int k = 0; k < 15; k++) {
            const bool d = said >> (14 - k) & 1;
            const int y1 = k < 8 ? 8 : place[k], x1 = k < 8 ? place[k] : 8, y2 = k < 7 ? n - 1 - k : 8, x2 = k < 7 ? 8 : n - 15 + k;
            to.dark[y1 * n + x1] = to.dark[y2 * n + x2] = d;
            taken[y1 * n + x1] = taken[y2 * n + x2] = 1;
        }
        to.dark[(n - 8) * n + 8] = 1; taken[(n - 8) * n + 8] = 1;
    };
    form(q, 0);
    size_t bit = 0;
    bool up = true;
    for (int x = n - 1; x > 0; x -= 2, up = !up) {      // up and down in columns of two, from the right
        if (x == 6) x--;
        for (int k = 0; k < n; k++) for (int c = x; c >= x - 1; c--) {
            const int y = up ? n - 1 - k : k;
            if (taken[y * n + c]) continue;
            q.dark[y * n + c] = bit / 8 < data.size() && (data[bit / 8] >> (7 - bit % 8) & 1);
            bit++;
        }
    }
    Qr best; int least = 1 << 30;
    for (int m = 0; m < 8; m++) {
        Qr tried = q;
        for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) if (!taken[y * n + x]) tried.dark[y * n + x] ^= mask(m, y, x);
        int said = (8 | m) << 10;
        for (int k = 14; k >= 10; k--) if (said >> k & 1) said ^= 0x537 << (k - 10);
        form(tried, (((8 | m) << 10) | said) ^ 0x5412);
        const int score = penalty(tried);
        if (score < least) { least = score; best = tried; }
    }
    return best;
}

std::string wifi_code(const std::string& name, const std::string& password) {
    auto careful = [](const std::string& s) { std::string o; for (char c : s) { if (std::string("\\;,:\"").find(c) != std::string::npos) o += '\\'; o += c; } return o; };
    return "WIFI:T:WPA;S:" + careful(name) + ";P:" + careful(password) + ";;";
}

}  // namespace macse
