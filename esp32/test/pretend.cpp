// An ESP32 with no ESP32: the same code, on a PC. Says what it would show and play, a line at a time, for the tests.
//   pretend HOST PORT [silence=ms] [retry=ms] [slow=ms] [room=bytes] [frames=FILE] [quiet]
//           [screens] [wifi=NAME] [http=PORT] [dns=PORT] [patience=join,tryout,again,keep,happy] [boot=alone,icon,last]
// screens: with the error screens and the Wi-Fi set-up, and a pretend radio, which knows one network: "Home é", and its password "opensesame".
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

#include "../src/portal.h"
#include "../src/screen.h"
#include "../src/viewer.h"
using namespace macse;

static std::atomic<bool> stop{false};
static long now() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static unsigned long sum(const uint8_t* p) { return crc32(0, p, PICTURE); }

class PretendRadio : public Radio {                     // takes 200 ms to join
public:
    void join(const std::string& n, const std::string& p) override { printf("radio join %s\n", n.c_str()); right_ = n == "Home é" && p == "opensesame"; since_ = now(); }
    bool joined() override { return right_ && now() - since_ > 200; }
    void leave() override { right_ = false; }
    void hotspot(const std::string& n, const std::string& p) override { if (!open) printf("radio hotspot %s %s\n", n.c_str(), p.c_str()); open = true; }
    void no_hotspot() override { if (open) printf("radio no hotspot\n"); open = false; }
    int guests() override { return 0; }
    void save(const Saved& s) override { printf("radio save %s/%s/%s/%d\n", s.wifi.c_str(), s.password.c_str(), s.host.c_str(), s.port); }
    void restart() override { printf("radio restart\n"); stop = true; }
    std::atomic<bool> open{false};
private:
    std::atomic<bool> right_{false}; std::atomic<long> since_{0};
};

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
    const bool screens = o.count("screens");
    Patience patience;
    if (o.count("patience")) sscanf(o["patience"].c_str(), "%ld,%ld,%ld,%ld,%ld", &patience.join, &patience.tryout, &patience.again, &patience.keep, &patience.happy);
    if (o.count("boot")) sscanf(o["boot"].c_str(), "%ld,%ld,%ld", &patience.alone, &patience.icon, &patience.last);
    Saved saved; saved.wifi = o["wifi"]; saved.password = "opensesame"; saved.host = a[1]; saved.port = atoi(a[2]);
    PretendRadio radio;
    Setup setup(radio, saved, "Mac SE", "abcd2345ef", patience);
    auto address = [] { return std::string("127.0.0.1"); };
    Screen screen(viewer, setup, address, patience);
    std::unique_ptr<Portal> portal;
    if (screens) portal.reset(new Portal({[&] { return screen.page_wanted(); }, [&] { return bool(radio.open); }, address,
        [] { return std::vector<std::string>{"Home é", "<script>alert(1)</script>", "It's \"me\""}; }, [&] { return setup.saved(); }, [&](const Saved& s) { setup.submit(s); }}, number("http", 0), number("dns", 0)));
    int look = -1;
    static uint8_t picture[PICTURE];
    FILE* frames = o.count("frames") ? fopen(o["frames"].c_str(), "wb") : nullptr;
    std::string said; size_t kept = 0;
    while (!stop) {                                     // the screen's task
        if (screens ? screen.next(picture, 50) : viewer.next(picture, 50)) {
            printf("shown %08lx\n", sum(picture));
            if (frames) { fwrite(picture, 1, PICTURE, frames); fflush(frames); }
            std::this_thread::sleep_for(std::chrono::milliseconds(number("slow", 0)));
        }
        if (screens && int(screen.look()) != look) { look = int(screen.look()); printf("look %s\n", (const char*[]){"KEEP", "SERVER", "HAPPY", "HOTSPOT", "TROUBLE"}[look]); }
        std::string t = viewer.trouble();
        if (t != said) { said = t; printf("trouble %s\n", t.c_str()); }
        if (loud && viewer.jukebox()->kept() != kept) { kept = viewer.jukebox()->kept(); printf("kept %zu\n", kept); }
    }
    ear.join();
    if (frames) fclose(frames);
}
