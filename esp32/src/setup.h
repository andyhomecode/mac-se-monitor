// Getting on the Wi-Fi, and asking a person when it can't: the decisions, without the radio, so they can be tested.
#pragma once
#include <cstdint>
#include <mutex>
#include <string>

namespace macse {

struct Saved { std::string wifi, password, host = "thinkcentre.local"; int port = 8343; };

class Radio {                                           // wifi.h has the real one
public:
    virtual ~Radio() = default;
    virtual void join(const std::string& name, const std::string& password) = 0;      // and keep trying until told otherwise
    virtual bool joined() = 0;                          // and has an address
    virtual void leave() = 0;                           // stop trying
    virtual void hotspot(const std::string& name, const std::string& password) = 0;       // nothing happens if it's open already
    virtual void no_hotspot() = 0;
    virtual int guests() = 0;                           // how many telephones are on it
    virtual void save(const Saved& s) = 0;              // where it's still there after the power's been off
    virtual void restart() = 0;
};

struct Patience {                                       // all in milliseconds
    long join = 45000;                                  // for the Wi-Fi we know, until the hotspot opens. A router takes a while after a power cut
    long tryout = 20000;                                // for one that somebody has just typed in
    long again = 60000;                                 // from one try to the next while the hotspot's open
    long keep = 5000;                                   // the last picture stays this long after the server's gone
    long happy = 30000;                                 // and then a Happy Mac, until it's this long
    long alone = 1500;                                  // at power-on: the Happy Mac by itself, at least this long
    long icon = 800;                                    // from one extension to the next, at least
    long last = 1200;                                   // and a look at the last one, before the first picture
    long moment = 60000;                                // until a box moves over, against burn-in
};

class Setup {
public:
    enum State { JOINING, ONLINE, HOTSPOT, TRYING };
    Setup(Radio& radio, Saved saved, std::string hotspot_name, std::string hotspot_password, Patience patience = {});
    void tick(long now);                                // several times a second
    void submit(const Saved& s);                        // from the page, on any thread. An empty password for the same network is the old one
    State state();
    std::string why();                                  // for the person at the hotspot: what went wrong, if anything did
    Saved saved();
    const std::string hotspot_name, hotspot_password;
private:
    void open(long now, const std::string& why);
    void go(State s, long now) { state_ = s; since_ = now; }
    Radio& radio_;
    Patience patience_;
    std::mutex lock_;
    Saved saved_, asked_;
    bool started_ = false, new_ = false;
    State state_ = JOINING;
    long since_ = 0, last_ = 0;
    std::string why_;
};

std::string make_password(uint32_t (*dice)());          // ten letters and digits, none that look alike

}  // namespace macse
