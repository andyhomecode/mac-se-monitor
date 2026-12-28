// The sounds, as the web page plays them: one voice, up to three effects over it, and one that goes round and round
// under the rest. The device asks for what comes next, as samples, and sends them to its speaker.
#pragma once
#include <cstdint>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

namespace macse {

class Tape {                                            // one sound, ready to play
public:
    // From a WAV with one channel, of 8 or 16 bits, at any rate. nullptr if it isn't one, or there's no memory left.
    // Most are 8 bits at 22,254 a second, as on a Mac. But not all: "Chatter" may be 16 bits at 44,100
    static std::shared_ptr<Tape> from_wav(const uint8_t* wav, size_t n);
    ~Tape();
    int at(size_t i) const { return bytes_ == 1 ? (data_[i] - 128) * 256 : int16_t(data_[2 * i] | data_[2 * i + 1] << 8); }
    size_t length() const { return length_; }           // in samples
    size_t size() const { return length_ * bytes_; }    // in bytes
    uint32_t rate() const { return rate_; }
private:
    Tape() = default;
    uint8_t* data_ = nullptr;
    size_t length_ = 0;
    uint32_t rate_ = 0;
    int bytes_ = 1;
};
using TapeRef = std::shared_ptr<Tape>;
TapeRef startup_beep();                                 // the one a Mac SE makes when it's switched on

class Mixer {
public:
    explicit Mixer(uint32_t rate = 44100) : rate_(rate) {}
    void volume(float v) { std::lock_guard<std::mutex> l(lock_); volume_ = int(v * 256); }      // the web page has .35
    void voice(TapeRef tape);                           // an SE has one: a new sound cuts off the last
    void effect(TapeRef tape);                          // three at once, and a fourth cuts off the first
    void no_effects();
    void under(TapeRef tape);                           // round and round until the next, or nullptr
    bool render(int16_t* out, size_t n);                // the next n samples. False if it's all silence
private:
    struct Player { TapeRef tape; uint64_t at = 0; };   // 32 bits of sample, and 32 of the way to the next
    void add(Player& p, int32_t* sum, size_t n, bool round);
    std::mutex lock_;
    uint32_t rate_;
    int volume_ = 90;                                   // of 256
    Player voice_, under_;
    std::vector<Player> effects_;
};

}  // namespace macse
