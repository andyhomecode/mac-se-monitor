#include "screen.h"

#include <algorithm>
#include <chrono>

#include "drawings.h"

namespace macse {

long now_ms() {
    static const auto start = std::chrono::steady_clock::now();
    return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - start).count();
}

Look decide(Setup::State wifi, bool live, bool ever, long gone, bool broken, const Patience& p) {
    if (live) return Look::SERVER;
    if (wifi == Setup::HOTSPOT || wifi == Setup::TRYING) return Look::HOTSPOT;
    if (ever && gone < p.keep) return Look::KEEP;       // it's often back before anybody notices
    if (wifi == Setup::JOINING) return Look::HAPPY;
    if (broken) return Look::TROUBLE;                   // it answers, but with an error, so it isn't just coming up
    return gone < p.happy ? Look::HAPPY : Look::TROUBLE;
}

Screen::Screen(Viewer& viewer, Setup& setup, std::function<std::string()> address, Patience patience)
    : viewer_(viewer), setup_(setup), address_(std::move(address)), patience_(patience), on_(now_ms()), last_live_(on_), boot_(patience) {}

void Boot::step(long now, bool online, bool live, Look look) {
    if (done_) return;
    if (look == Look::HOTSPOT || look == Look::TROUBLE) { done_ = true; return; }      // it isn't going to be a normal start
    if (next_ < 0) next_ = p_.alone;
    if (now < next_) return;
    if (loaded_ == 0 && online) { loaded_ = 1; next_ = now + p_.icon; }
    else if (loaded_ == 1 && live) { loaded_ = 2; next_ = now + p_.last; }
    else if (loaded_ == 2) done_ = true;
}

bool Screen::next(uint8_t* to, int wait_ms) {
    for (const long until = now_ms() + wait_ms;;) {
        const long now = now_ms();
        setup_.tick(now);
        const bool live = viewer_.live();
        if (live) { last_live_ = now; ever_ = true; }
        const std::string trouble = viewer_.trouble();
        const Setup::State wifi = setup_.state();
        Look look = decide(wifi, live, ever_, now - last_live_, trouble.compare(0, 4, "HTTP") == 0, patience_);
        boot_.step(now - on_, wifi == Setup::ONLINE, live, look);
        const bool starting = !boot_.done();
        if (starting && look != Look::HOTSPOT && look != Look::TROUBLE) look = Look::HAPPY;
        const int loaded = starting ? boot_.loaded() : wifi == Setup::ONLINE;
        look_ = look;
        const int slice = std::clamp(until - now, 0L, 100L);
        if (look == Look::SERVER) {
            if (viewer_.next(to, slice)) { drawn_.clear(); return true; }
        } else {
            // Drawn again only if something's changed
            const int moment = now / patience_.moment;
            const std::string address = address_(), why = setup_.why();
            std::string words = std::to_string(int(look));
            if (look == Look::HAPPY) words += " " + std::to_string(loaded);
            if (look == Look::HOTSPOT) words += why + address + std::to_string(moment);
            if (look == Look::TROUBLE) words += trouble + address + std::to_string(moment);
            if (look != Look::KEEP && words != drawn_) {
                drawn_ = words;
                if (look == Look::HAPPY) draw_happy_mac(to, loaded);
                if (look == Look::HOTSPOT) draw_hotspot(to, setup_.hotspot_name, setup_.hotspot_password, address, why, moment);
                if (look == Look::TROUBLE) {
                    std::string what = trouble.empty() ? "The server's gone" : trouble;
                    if (what.compare(0, 4, "HTTP") == 0) what = "The server says " + what;
                    draw_trouble(to, what + ".", "It keeps trying. To use another server, go to http://" + address, moment);
                }
                return true;
            }
            if (live) std::this_thread::sleep_for(std::chrono::milliseconds(std::min(slice, 50)));      // there's a picture, and it can wait
            else viewer_.wait(slice);
        }
        if (now_ms() >= until) return false;
    }
}

}  // namespace macse
