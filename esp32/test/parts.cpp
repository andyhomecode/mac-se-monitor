// The parts that need no network: taking the stream apart, reading a list and a WAV, and mixing.
#include <zlib.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>

#include "../src/http.h"
#include "../src/jukebox.h"
#include "../src/portal.h"
#include "../src/qr.h"
#include "../src/screen.h"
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

// A radio with a script: which password's right, who's there, and what it was told
struct Script : Radio {
    std::string right = "secret12", log, name; bool on = false, ap = false, up = true; int people = 0; Saved kept;
    void join(const std::string& n, const std::string& p) override { log += "join " + n + "; "; on = up && p == right; }
    bool joined() override { return on; }
    void leave() override { on = false; }
    void hotspot(const std::string&, const std::string&) override { if (!ap) log += "hotspot; "; ap = true; }
    void no_hotspot() override { if (ap) log += "closed; "; ap = false; }
    int guests() override { return people; }
    void save(const Saved& s) override { kept = s; log += "save; "; }
    void restart() override { log += "restart; "; }
};
static Saved with(const char* wifi, const char* password, const char* host = "a.local") { Saved s; s.wifi = wifi; s.password = password; s.host = host; return s; }

static void setting_up() {
    long t = 0;
    auto run = [&](Setup& s, long ms) { for (const long end = t + ms; t < end; t += 100) s.tick(t); };
    {   // Nothing saved: the hotspot at once. A wrong password, then a right one
        Script r; Setup s(r, with("", ""), "Mac SE", "x"); t = 0;
        run(s, 200); CHECK(s.state() == Setup::HOTSPOT && r.log == "hotspot; ");
        s.submit(with("Home", "wrong123")); run(s, 1000); CHECK(s.state() == Setup::TRYING && s.why().find("Trying") == 0 && r.ap);
        run(s, 20000); CHECK(s.state() == Setup::HOTSPOT && s.why().find("Couldn't join \"Home\"") == 0 && r.kept.wifi.empty());
        run(s, 200000); CHECK(r.log == "hotspot; join Home; ");      // and it doesn't go on trying that one
        s.submit(with("Home", "secret12")); run(s, 300);
        CHECK(r.log == "hotspot; join Home; join Home; save; restart; " || r.log.find("save; restart; ") != std::string::npos);
        CHECK(r.kept.wifi == "Home" && r.kept.password == "secret12" && r.kept.host == "a.local");
    }
    {   // One we know, and the router's slow. Then it's gone for a while, and comes back
        Script r; Setup s(r, with("Home", "secret12"), "Mac SE", "x"); t = 0; r.up = false;
        run(s, 40000); CHECK(s.state() == Setup::JOINING && !r.ap);
        r.on = true; run(s, 200); CHECK(s.state() == Setup::ONLINE && r.log == "join Home; ");
        r.on = false; run(s, 40000); CHECK(s.state() == Setup::JOINING && !r.ap);
        run(s, 6000); CHECK(s.state() == Setup::HOTSPOT && r.ap && s.why().find("Can't join") == 0);
        r.log.clear(); r.people = 1; run(s, 200000); CHECK(r.log.empty());       // somebody's on it, so leave the radio alone
        r.people = 0; r.up = true; run(s, 300);
        CHECK(s.state() == Setup::ONLINE && !r.ap && r.log == "join Home; closed; " && s.why().empty());
    }
    {   // It keeps trying the one it knows by itself, but not all the time
        Script r; r.up = false; Setup s(r, with("Home", "secret12"), "Mac SE", "x"); t = 0;
        run(s, 45000 + 600000); int tries = 0; for (size_t i = 0; (i = r.log.find("join", i)) != std::string::npos; i++) tries++;
        CHECK(tries >= 7 && tries <= 11);
    }
    {   // Online, and only the server's changed: the Wi-Fi and its password are kept
        Script r; Setup s(r, with("Home", "secret12"), "Mac SE", "x"); t = 0; run(s, 300);
        s.submit(with("", "", "b.local")); run(s, 200);
        CHECK(r.log == "join Home; save; restart; " && r.kept.wifi == "Home" && r.kept.password == "secret12" && r.kept.host == "b.local");
    }
    const std::string p = make_password([]() -> uint32_t { return dice(); }), p2 = make_password([]() -> uint32_t { return dice(); });
    CHECK(p.size() == 10 && p != p2 && (p + p2).find_first_of("ilo01") == std::string::npos);
}

static void what_to_show() {
    Patience p; using S = Setup; using L = Look;
    CHECK(decide(S::JOINING, false, false, 0, false, p) == L::HAPPY);
    CHECK(decide(S::JOINING, false, false, 44000, false, p) == L::HAPPY);
    CHECK(decide(S::HOTSPOT, false, false, 0, false, p) == L::HOTSPOT);
    CHECK(decide(S::TRYING, false, true, 0, false, p) == L::HOTSPOT);
    CHECK(decide(S::ONLINE, false, false, 1000, false, p) == L::HAPPY);
    CHECK(decide(S::ONLINE, true, true, 0, false, p) == L::SERVER);
    CHECK(decide(S::ONLINE, false, true, 3000, false, p) == L::KEEP);
    CHECK(decide(S::ONLINE, false, true, 3000, true, p) == L::KEEP);
    CHECK(decide(S::ONLINE, false, true, 8000, true, p) == L::TROUBLE);
    CHECK(decide(S::ONLINE, false, true, 8000, false, p) == L::HAPPY);
    CHECK(decide(S::ONLINE, false, true, 31000, false, p) == L::TROUBLE);
    CHECK(decide(S::JOINING, false, true, 31000, false, p) == L::HAPPY);
}

static void starting() {
    Patience p; using L = Look;
    auto when = [&](long online, long live) {              // {when each icon came, and when it was over}
        Boot b(p); std::vector<long> at; int was = 0;
        for (long t = 0; t < 60000 && !b.done(); t += 10) { b.step(t, t >= online, t >= live, L::HAPPY); if (b.loaded() != was) { was = b.loaded(); at.push_back(t); } if (b.done()) at.push_back(t); }
        return at;
    };
    CHECK((when(0, 0) == std::vector<long>{1500, 2300, 3500}));             // all at once: they still come one by one
    CHECK((when(4000, 9000) == std::vector<long>{4000, 9000, 10200}));      // slowly: as they load
    CHECK((when(4000, 4100) == std::vector<long>{4000, 4800, 6000}));
    CHECK((when(4000, 99999) == std::vector<long>{4000}));
    for (L l : {L::HOTSPOT, L::TROUBLE}) { Boot b(p); b.step(100, false, false, l); CHECK(b.done()); }
}

static void beep() {
    TapeRef t = startup_beep();
    CHECK(t && t->rate() == 22254 && t->length() == 11100);
    auto loud = [&](size_t from) { int most = 0; for (size_t i = from; i < from + 370; i++) most = std::max(most, abs(t->at(i)) >> 8); return most; };
    CHECK(loud(0) > 110 && loud(5550) < loud(0) * .7 && loud(10300) < loud(5550) * .8 && loud(10300) > 20);        // it dies away, and is still ringing
    CHECK(abs(t->at(11099)) >> 8 <= 1 && abs(t->at(11080)) >> 8 <= 6);                                             // when it's cut off, but not with a click
    int ups = 0; for (size_t i = 1; i < 7400; i++) ups += t->at(i - 1) < 0 && t->at(i) >= 0;
    CHECK(abs(ups - 200) <= 1);                                             // 601 Hz
    int jump = 0; for (size_t i = 3700; i < t->length(); i++) jump = std::max(jump, abs(t->at(i) - t->at(i - 1)) >> 8);
    CHECK(jump < 25);                                                       // no clicks once the corners are gone
}

static void the_page() {
    Saved now = with("Home", "secret12"), s; std::string wrong;
    CHECK(read_form("wifi=Caf%C3%A9+%26+Co&other=&password=a%2Bb%25c%26d%3D1&server=192.168.1.27", true, now, &s, &wrong));
    CHECK(s.wifi == "Caf\u00e9 & Co" && s.password == "a+b%c&d=1" && s.host == "192.168.1.27" && s.port == 8343);
    CHECK(read_form("wifi=A&other=B&password=&server=+http://x.local:99/ ", true, now, &s, &wrong) && s.wifi == "B" && s.password.empty() && s.host == "x.local" && s.port == 99);
    CHECK(read_form("wifi=Evil&password=whatever1&server=c.local", false, now, &s, &wrong) && s.wifi == "Home" && s.password.empty() && s.host == "c.local");
    for (const char* bad : {"", "wifi=&server=a", "wifi=A&password=short&server=a", "wifi=A", "wifi=A&server=a:0", "wifi=A&server=a:99999", "wifi=A&server=a:x", "wifi=A&server=a%20b",
                            "wifi=A&server=a%0d%0aX:1", "wifi=123456789012345678901234567890123&server=a", "wifi=A%00B&server=a", "wifi=A&server=%3Cb%3E"})
        { wrong.clear(); CHECK(!read_form(bad, true, now, &s, &wrong) && !wrong.empty()); }
    const uint8_t ip[4] = {192, 168, 4, 1};
    std::string ask("\x12\x34\1\0\0\1\0\0\0\0\0\0\7captive\5apple\3com\0\0\1\0\1", 35);
    std::string got = dns_answer(reinterpret_cast<const uint8_t*>(ask.data()), ask.size(), ip);
    CHECK(got.size() == ask.size() + 16 && got.substr(0, 2) == "\x12\x34" && got[7] == 1 && got.substr(got.size() - 4) == std::string("\xC0\xA8\4\1", 4));
    ask[32] = 28; got = dns_answer(reinterpret_cast<const uint8_t*>(ask.data()), ask.size(), ip);
    CHECK(got.size() == ask.size() && got[7] == 0);             // IPv6: no such thing
    for (int i = 0; i < 200000; i++) {                          // anything at all, and asan is watching
        std::vector<uint8_t> junk(dice() % 80); for (auto& b : junk) b = dice() % 3 ? dice() % 8 : dice();
        if (junk.size() > 6 && dice() % 2) { junk[2] = 1; junk[4] = 0; junk[5] = 1; }
        dns_answer(junk.data(), junk.size(), ip);
        std::string form; for (int k = dice() % 40; k > 0; k--) form += "wifi=&server%0aA+:/"[dice() % 19];
        read_form(form, true, now, &s, &wrong);
    }
}

int main(int n, char** a) {
    if (n > 1) {                                                // for test_drawings.py: the squares of a QR code
        const Qr q = qr(a[1]);
        for (int y = 0; y < q.n; y++) { for (int x = 0; x < q.n; x++) putchar('0' + q.at(y, x)); putchar('\n'); }
        return 0;
    }
    stream(); sounds(); words(); setting_up(); what_to_show(); starting(); beep(); the_page();
    printf("parts: %d checks, %d failed\n%s\n", checks, failed, failed ? "FAIL" : "PASS");
    return failed != 0;
}
