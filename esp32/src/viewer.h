// A screen's whole connection to the display service: watch() on the web page, for any ESP32, or a PC.
//
//   macse::Mixer mixer;
//   macse::Viewer viewer({{"192.168.1.20", 8343}}, &mixer);
//   for (;;) if (viewer.next(picture, 1000)) show(picture);        // and in another task: mixer.render(samples, n)
//
// The network has a thread of its own, which never waits for the screen. So a slow screen misses some pictures, but is never behind.
#pragma once
#include <atomic>
#include <condition_variable>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <thread>

#include "http.h"
#include "jukebox.h"
#include "stream.h"

namespace macse {

struct Settings {
    Server server;
    int silence_ms = 15000;                             // after so long with nothing at all, it's lost. It says something every 5 s
    int retry_ms = 3000;                                // until the next try
    size_t sound_room = 5 << 20;                        // bytes of sounds to keep
    std::function<void(const uint8_t*)> on_every;       // for tests: every picture there's been, on the network's thread
};

class Viewer {
public:
    explicit Viewer(Settings settings, Mixer* mixer = nullptr);     // no mixer, no sounds
    ~Viewer();
    // Waits for a picture that's newer than the last one this gave. False if there was none in time, and `to` is as it was
    bool next(uint8_t* to, int wait_ms);
    void wait(int ms);                                  // until there's a new picture, or so long
    bool live() const { return live_; }                 // connected, and there's been a picture
    std::string trouble();                              // if not, why. For a person to read
    Jukebox* jukebox() { return jukebox_.get(); }
private:
    void watch();
    Settings settings_;
    Stream stream_;
    Call call_;
    std::unique_ptr<Jukebox> jukebox_;
    uint8_t* latest_;
    unsigned made_ = 0, given_ = 0;
    std::string trouble_ = "connecting";
    std::mutex lock_;
    std::condition_variable news_;
    std::atomic<bool> live_{false}, stop_{false};
    std::thread watcher_;
};

}  // namespace macse
