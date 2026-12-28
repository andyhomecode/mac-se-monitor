// The parts that need no network: taking the stream apart, reading a list and a WAV, and mixing.
#include <zlib.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>

#include "../src/http.h"
#include "../src/jukebox.h"
#include "../src/sounds.h"
#include "../src/stream.h"
using namespace macse;

static int checks = 0, failed = 0;
#define CHECK(x) do { checks++; if (!(x)) { failed++; printf("  WRONG  %s:%d  %s\n", __FILE__, __LINE__, #x); } } while (0)

using Bytes = std::vector<uint8_t>;
static std::mt19937 dice(1987);
static Bytes noise(int often) { Bytes b(PICTURE); for (auto& x : b) x = dice() % often ? 0 : dice(); return b; }
static Bytes message(char letter, const Bytes& body) {
    Bytes m{uint8_t(letter), uint8_t(body.size() >> 8), uint8_t(body.size())};
    m.insert(m.end(), body.begin(), body.end());
    return m;
}
static Bytes text(char letter, const char* s) { return message(letter, Bytes(s, s + strlen(s))); }
static Bytes packed(char letter, const Bytes& b) {
    uLongf n = compressBound(b.size()); Bytes z(n);
    compress(z.data(), &n, b.data(), b.size()); z.resize(n);
    return message(letter, z);
}

static void stream() {
    for (int size : {1, 2, 3, 7, 1000, 4096, 1000000}) {        // however it's cut up on the way
        Bytes all, now = noise(1);
        std::vector<Bytes> want{now};
        std::string said, want_said;
        auto put = [&](const Bytes& m) { all.insert(all.end(), m.begin(), m.end()); };
        put(text('S', "Wild Eep")); want_said += "SWild Eep;";
        put(packed('K', now));
        for (int i = 0; i < 30; i++) {
            Bytes flip = noise(i % 3 ? 500 : 2);
            for (size_t k = 0; k < PICTURE; k++) now[k] ^= flip[k];
            put(packed('C', flip)); want.push_back(now);
            if (i % 7 == 0) put(message('C', {}));
            if (i % 5 == 0) { put(text('E', "Flap")); put(text('E', "")); put(text('M', "Siren")); want_said += "EFlap;E;MSiren;"; }
            if (i % 11 == 0) { now = noise(3); put(packed('K', now)); want.push_back(now); }
        }
        Stream s; size_t at = 0; bool same = true;
        s.on_picture = [&](const uint8_t* p) { same = same && at < want.size() && !memcmp(p, want[at].data(), PICTURE); at++; };
        s.on_sound = [&](char l, const std::string& n) { said += l + n + ";"; };
        s.begin();
        bool good = true;
        for (size_t i = 0; i < all.size() && good; i += size) good = s.feed(&all[i], std::min<size_t>(size, all.size() - i));
        CHECK(good); CHECK(same); CHECK(at == want.size()); CHECK(said == want_said);
    }
    // Every kind of nonsense, and that it's fine again after begin()
    Bytes k = packed('K', noise(2)), cut = k, bent = k, small = packed('K', Bytes(PICTURE - 1)), big = packed('K', Bytes(PICTURE + 1));
    cut.resize(k.size() - 9); cut[1] = (cut.size() - 3) >> 8; cut[2] = cut.size() - 3;
    bent[k.size() / 2] ^= 4;
    Stream s; s.begin();
    for (const Bytes& bad : {text('X', "what"), message(0, {}), packed('C', noise(2)), cut, bent, small, big, message('K', {1, 2, 3})}) {
        CHECK(!s.feed(bad.data(), bad.size())); CHECK(*s.why());
        s.begin(); CHECK(s.feed(k.data(), k.size()));
        s.begin();
    }
}

static Bytes wav(int bits, int rate, const Bytes& data, bool extra = false, int channels = 1) {
    Bytes w; auto put = [&](uint32_t v, int n) { while (n--) { w.push_back(v); v >>= 8; } };
    auto word = [&](const char* s) { w.insert(w.end(), s, s + 4); };
    word("RIFF"); put(36 + data.size(), 4); word("WAVE");
    if (extra) { word("LIST"); put(5, 4); for (int i = 0; i < 6; i++) w.push_back('x'); }
    word("fmt "); put(16, 4); put(1, 2); put(channels, 2); put(rate, 4); put(rate * bits / 8, 4); put(bits / 8, 2); put(bits, 2);
    word("data"); put(data.size(), 4); w.insert(w.end(), data.begin(), data.end());
    return w;
}
static TapeRef tape(const Bytes& w) { return Tape::from_wav(w.data(), w.size()); }
static TapeRef level(int v, size_t n = 22254, int rate = 22254) { return tape(wav(8, rate, Bytes(n, 128 + v))); }

static void sounds() {
    TapeRef t = tape(wav(8, 22254, {128, 255, 0}, true));
    CHECK(t && t->length() == 3 && t->at(0) == 0 && t->at(1) == 127 * 256 && t->at(2) == -32768);
    t = tape(wav(16, 44100, {0x34, 0x12, 0xFF, 0xFF}));
    CHECK(t && t->length() == 2 && t->at(0) == 0x1234 && t->at(1) == -1 && t->rate() == 44100);
    Bytes w = wav(8, 22254, Bytes(100, 9));
    CHECK(!tape(wav(8, 22254, Bytes(4), false, 2))); CHECK(!tape(wav(24, 22254, Bytes(6)))); CHECK(!tape(wav(8, 22254, {})));
    for (size_t n = 0; n < w.size(); n++) { TapeRef part = Tape::from_wav(w.data(), n); if (part && part->length() != n - 44) CHECK(!"cut short"); }

    Mixer m; m.volume(1);
    int16_t out[44100];
    CHECK(!m.render(out, 100) && out[0] == 0);
    m.voice(level(1)); m.voice(level(2));                       // cuts off the last
    m.effect(level(4)); m.effect(level(8)); m.effect(level(16)); m.effect(level(32));      // the 4 goes
    m.under(level(64, 50));                                     // very short, and goes round
    CHECK(m.render(out, 20000));
    bool same = true; for (int i = 0; i < 20000; i++) same = same && out[i] == (2 + 8 + 16 + 32 + 64) * 256;
    CHECK(same);
    m.no_effects(); m.render(out, 10); CHECK(out[5] == 66 * 256);
    m.under(nullptr); m.render(out, 10); CHECK(out[5] == 2 * 256);
    int left = 0; while (m.render(out, 1) && left < 50000) left++;
    CHECK(abs(left + 20020 - 44100) <= 2);                      // a second of it is a second, whatever the rate
    for (int rate : {11127, 22254, 44100, 48000}) {
        m.voice(level(5, rate, rate)); left = 0; while (m.render(out, 1)) left++;
        CHECK(abs(left - 44100) <= 4);
    }
    Mixer loud; loud.volume(1);
    for (int i = 0; i < 3; i++) loud.effect(level(127));
    loud.render(out, 10); CHECK(out[3] == 32767);               // it clips, and doesn't wrap round
    for (int i = 0; i < 3; i++) loud.effect(level(-128));
    loud.render(out, 10); CHECK(out[3] == -32768);
    loud.no_effects(); loud.volume(.35); loud.voice(level(100)); loud.render(out, 10); CHECK(abs(out[3] - 100 * 256 * .35) < 200);
}

static void words() {
    auto l = read_list(R"([{"name": "Wild Eep", "url": "/sounds/Wild%20Eep.wav"}, {"url": "/b", "name": "a\"\\, {b}: \u00e9\u2665\ud83d\ude00"}, {"name": "no url"}])");
    CHECK(l.size() == 2 && l[0].name == "Wild Eep" && l[0].url == "/sounds/Wild%20Eep.wav");
    CHECK(l.size() == 2 && l[1].name == "a\"\\, {b}: \u00e9\u2665\U0001F600" && l[1].url == "/b");
    CHECK(read_list("").empty() && read_list("[]").empty() && read_list("{\"name\": \"x\\").empty() && read_list("\"\\u12").empty());
    CHECK(encode("Click - Quiet (1)/é") == "Click%20-%20Quiet%20(1)%2F%C3%A9");
}

int main() {
    stream(); sounds(); words();
    printf("parts: %d checks, %d failed\n%s\n", checks, failed, failed ? "FAIL" : "PASS");
    return failed != 0;
}
