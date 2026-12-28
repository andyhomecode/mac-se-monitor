// Which sound to play when: play(), effect() and hum() on the web page, with the same rules. Fetches the sounds
// before they're needed, and keeps them.
#pragma once
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <functional>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include "http.h"
#include "sounds.h"

namespace macse {

struct Listed { std::string name, url; };
std::vector<Listed> read_list(const std::string& json); // what /sounds.json says

class Jukebox {
public:
    Jukebox(Server server, Mixer& mixer, size_t room);  // room: how many bytes of sounds to keep at most
    ~Jukebox();
    void heard(char letter, const std::string& name);   // S, E or M, from the stream
    void connected();                                   // see what's on the list, and fetch what isn't here
    void lost();                                        // nobody will say when to stop now
    size_t kept();                                      // how many are here
private:
    using Clock = std::chrono::steady_clock;
    struct Wanted { char letter; std::string name; Clock::time_point asked; unsigned number; };
    struct Kept { TapeRef tape; unsigned used; };
    void work();
    TapeRef fetch(const std::string& url);
    bool fetch_list();
    void keep(const std::string& name, TapeRef tape);
    TapeRef find(const std::string& name);              // with the lock held
    void start(const Wanted& w, TapeRef tape);          // the same

    Server server_;
    Mixer& mixer_;
    size_t room_;
    std::mutex lock_;
    std::condition_variable wake_;
    std::map<std::string, Kept> shelf_;
    size_t full_ = 0;
    unsigned uses_ = 0, last_voice_ = 0, last_hush_ = 0;
    std::string under_;                                 // what should be going round and round
    std::deque<Wanted> now_;                            // asked for, and not here
    std::deque<Listed> later_;                          // on the list, and not here
    bool look_ = false;
    std::atomic<bool> stop_{false};
    Call call_;
    std::thread worker_;
};

std::thread start_thread(const char* name, size_t stack, std::function<void()> what);

}  // namespace macse
