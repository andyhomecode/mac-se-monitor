// The real radio: only on an ESP32. Espressif's own calls, not Arduino's, so the console can use it, too.
#pragma once
#ifdef ESP_PLATFORM
#include <atomic>
#include <string>
#include <vector>

#include "setup.h"

namespace macse {

class Wifi : public Radio {
public:
    Wifi();                                             // starts the radio. One of these, once
    static Saved load(Saved otherwise);                 // what was saved, or that if there's nothing
    void join(const std::string& name, const std::string& password) override;
    bool joined() override { return joined_; }
    void leave() override;
    void hotspot(const std::string& name, const std::string& password) override;
    void no_hotspot() override;
    int guests() override;
    void save(const Saved& s) override;
    void restart() override;
    std::string address();                              // of the page: the hotspot's while it's open, or else ours at home
    bool hotspot_open() const { return open_; }
    std::vector<std::string> networks();                // takes a couple of seconds. The strongest first
    int strength();                                     // dBm, or 0
private:
    static void happened(void* self, const char* base, int32_t id, void* data);
    std::atomic<bool> joined_{false}, trying_{false}, open_{false};
    std::atomic<uint32_t> ip_{0};
};

}  // namespace macse
#endif
