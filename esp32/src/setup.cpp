#include "setup.h"

namespace macse {

Setup::Setup(Radio& radio, Saved saved, std::string name, std::string password, Patience patience)
    : hotspot_name(std::move(name)), hotspot_password(std::move(password)), radio_(radio), patience_(patience), saved_(std::move(saved)) {}

Setup::State Setup::state() { std::lock_guard<std::mutex> l(lock_); return state_; }
std::string Setup::why() { std::lock_guard<std::mutex> l(lock_); return why_; }
Saved Setup::saved() { std::lock_guard<std::mutex> l(lock_); return saved_; }

void Setup::submit(const Saved& s) {
    std::lock_guard<std::mutex> l(lock_);
    asked_ = s;
    if (asked_.wifi.empty()) { asked_.wifi = saved_.wifi; asked_.password = ""; }
    if (asked_.wifi == saved_.wifi && asked_.password.empty()) asked_.password = saved_.password;
    new_ = true;
}

void Setup::open(long now, const std::string& why) {
    radio_.leave();
    radio_.hotspot(hotspot_name, hotspot_password);     // it may be open already
    why_ = why;
    last_ = now;
    go(HOTSPOT, now);
}

void Setup::tick(long now) {
    std::lock_guard<std::mutex> l(lock_);
    if (!started_) {
        started_ = true;
        if (saved_.wifi.empty()) return open(now, "");
        radio_.join(saved_.wifi, saved_.password);
        go(JOINING, now);
    }
    if (new_) {
        new_ = false;
        if (state_ == ONLINE && asked_.wifi == saved_.wifi && asked_.password == saved_.password) {     // only the server's changed
            radio_.save(asked_);
            return radio_.restart();
        }
        radio_.leave();
        radio_.join(asked_.wifi, asked_.password);
        why_ = "Trying to join \"" + asked_.wifi + "\"...";
        return go(TRYING, now);
    }
    const long been = now - since_;
    switch (state_) {
    case JOINING:
        if (radio_.joined()) { why_ = ""; return go(ONLINE, now); }
        if (been >= patience_.join) open(now, "Can't join \"" + saved_.wifi + "\". It keeps trying, or you can pick another:");
        break;
    case ONLINE:                                        // the radio is already trying to get it back
        if (!radio_.joined()) go(JOINING, now);
        break;
    case HOTSPOT:
        if (saved_.wifi.empty()) break;
        if (radio_.joined()) { radio_.no_hotspot(); why_ = ""; return go(ONLINE, now); }
        if (radio_.guests()) {                          // looking for a network would throw them off
            if (last_ < 0) { radio_.leave(); last_ = now; }
        } else if (last_ >= 0 && now - last_ >= patience_.again) { radio_.join(saved_.wifi, saved_.password); since_ = now; last_ = -1; }
        else if (last_ < 0 && been >= patience_.tryout) { radio_.leave(); last_ = now; }
        break;
    case TRYING:
        // Only now that it works is it kept. Then it all starts afresh, with the new settings
        if (radio_.joined()) { radio_.save(asked_); return radio_.restart(); }
        if (been >= patience_.tryout) open(now, "Couldn't join \"" + asked_.wifi + "\". Was the password right?");
        break;
    }
}

std::string make_password(uint32_t (*dice)()) {
    const std::string from = "abcdefghjkmnpqrstuvwxyz23456789";         // 31 of them. No i, l, o, 0 or 1
    std::string out;
    while (out.size() < 10) { const uint32_t d = dice() & 31; if (d < from.size()) out += from[d]; }
    return out;
}

}  // namespace macse
