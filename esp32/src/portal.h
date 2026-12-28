// The page where a person picks the Wi-Fi and the server, and the little name server that makes a telephone open it by itself.
// Plain sockets again, so it's tested on a PC.
#pragma once
#include <atomic>
#include <functional>
#include <string>
#include <thread>
#include <vector>

#include "setup.h"

namespace macse {

struct PortalHooks {
    std::function<bool()> wanted;                       // is anybody meant to see it now?
    std::function<bool()> whole;                        // over the hotspot: the Wi-Fi, too. If not, over the home network: only the server
    std::function<std::string()> address;               // ours, as in http://address/
    std::function<std::vector<std::string>()> networks; // the ones in the air
    std::function<Saved()> saved;
    std::function<void(const Saved&)> submit;
};

class Portal {
public:
    Portal(PortalHooks hooks, int http_port = 80, int dns_port = 53);
    ~Portal();
private:
    void work();
    void answer(int line);
    std::string respond(const std::string& request);
    PortalHooks hooks_;
    int http_, dns_;
    std::atomic<bool> stop_{false};
    std::thread worker_;
};

// For the tests
bool read_form(const std::string& body, bool whole, const Saved& now, Saved* out, std::string* wrong);
std::string dns_answer(const uint8_t* ask, size_t n, const uint8_t ip[4]);      // empty if it isn't a question we answer

}  // namespace macse
