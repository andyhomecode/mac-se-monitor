// What's on the screen: the server's pictures, or one of ours if there aren't any. A device asks this for pictures, and shows them.
#pragma once
#include <functional>

#include "setup.h"
#include "viewer.h"

namespace macse {

enum class Look { KEEP, SERVER, HAPPY, HOTSPOT, TROUBLE };
// The rule. gone: milliseconds since there was last a picture from the server, or since power-on
Look decide(Setup::State wifi, bool live, bool ever, long gone, bool broken, const Patience& p);

// Starting up. The extensions come one at a time, as they load, and never so fast that nobody sees them:
// the server's first picture is often there within a second, and waits.
class Boot {
public:
    explicit Boot(const Patience& p) : p_(p) {}
    void step(long since_on, bool online, bool live, Look look);
    int loaded() const { return loaded_; }              // 0, 1 with the Wi-Fi, 2 with the server
    bool done() const { return done_; }
private:
    Patience p_;
    int loaded_ = 0;
    long next_ = -1;
    bool done_ = false;
};

class Screen {
public:
    // address: where the page is, on whichever network we're on now
    Screen(Viewer& viewer, Setup& setup, std::function<std::string()> address, Patience patience = {});
    // Waits for the next picture to show. False if there was none in time, and `to` is as it was
    bool next(uint8_t* to, int wait_ms);
    Look look() const { return look_; }
    bool page_wanted() const { return look_ == Look::HOTSPOT || look_ == Look::TROUBLE; }   // only then does the portal answer
private:
    Viewer& viewer_;
    Setup& setup_;
    std::function<std::string()> address_;
    Patience patience_;
    std::atomic<Look> look_{Look::KEEP};
    bool ever_ = false;
    long on_, last_live_;
    Boot boot_;
    std::string drawn_;                                 // what's on it now, in words
};

long now_ms();

}  // namespace macse
