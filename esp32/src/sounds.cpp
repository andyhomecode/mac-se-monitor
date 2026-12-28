#include "sounds.h"

#include <algorithm>
#include <cstring>

#include "stream.h"

namespace macse {

static uint32_t little(const uint8_t* p, int n) {
    uint32_t v = 0;
    while (n--) v = v << 8 | p[n];
    return v;
}

TapeRef Tape::from_wav(const uint8_t* wav, size_t n) {
    if (n < 12 || memcmp(wav, "RIFF", 4) || memcmp(wav + 8, "WAVE", 4)) return nullptr;
    TapeRef tape(new Tape);
    bool known = false;
    for (size_t i = 12; i + 8 <= n;) {
        const uint8_t* chunk = wav + i;
        size_t size = std::min<size_t>(little(chunk + 4, 4), n - i - 8);        // the last one can be cut short
        if (!memcmp(chunk, "fmt ", 4) && size >= 16) {
            uint32_t kind = little(chunk + 8, 2), channels = little(chunk + 10, 2), bits = little(chunk + 22, 2);
            tape->rate_ = little(chunk + 12, 4);
            tape->bytes_ = bits / 8;
            known = kind == 1 && channels == 1 && (bits == 8 || bits == 16) && tape->rate_ >= 1000 && tape->rate_ <= 200000;
        } else if (!memcmp(chunk, "data", 4)) {
            tape->length_ = known ? size / tape->bytes_ : 0;
            if (!tape->length_ || !(tape->data_ = static_cast<uint8_t*>(big_alloc(tape->size())))) return nullptr;
            memcpy(tape->data_, chunk + 8, tape->size());
            return tape;
        }
        i += 8 + size + (size & 1);
    }
    return nullptr;
}

Tape::~Tape() { big_free(data_); }

void Mixer::voice(TapeRef t) { std::lock_guard<std::mutex> l(lock_); voice_ = {std::move(t), 0}; }
void Mixer::under(TapeRef t) { std::lock_guard<std::mutex> l(lock_); under_ = {std::move(t), 0}; }
void Mixer::no_effects() { std::lock_guard<std::mutex> l(lock_); effects_.clear(); }
void Mixer::effect(TapeRef t) {
    if (!t) return;
    std::lock_guard<std::mutex> l(lock_);
    effects_.push_back({std::move(t), 0});
    if (effects_.size() > 3) effects_.erase(effects_.begin());
}

void Mixer::add(Player& p, int32_t* sum, size_t n, bool round) {
    if (!p.tape) return;
    const Tape& t = *p.tape;
    const uint64_t step = (uint64_t(t.rate()) << 32) / rate_, end = uint64_t(t.length()) << 32;
    for (size_t k = 0; k < n; k++) {
        const size_t i = p.at >> 32, next = i + 1 < t.length() ? i + 1 : round ? 0 : i;
        const int a = t.at(i), b = t.at(next), part = uint32_t(p.at) >> 17;     // 15 bits of the way from one to the other
        sum[k] += a + ((b - a) * part >> 15);
        p.at += step;
        if (p.at >= end) {
            if (!round) { p.tape = nullptr; return; }
            p.at %= end;
        }
    }
}

bool Mixer::render(int16_t* out, size_t n) {
    std::lock_guard<std::mutex> l(lock_);
    const bool any = voice_.tape || under_.tape || !effects_.empty();
    int32_t sum[256];
    while (n) {
        const size_t some = std::min<size_t>(n, 256);
        memset(sum, 0, sizeof sum);
        add(voice_, sum, some, false);
        add(under_, sum, some, true);
        for (auto& e : effects_) add(e, sum, some, false);
        for (size_t k = 0; k < some; k++) out[k] = std::clamp((sum[k] * volume_) >> 8, -32768, 32767);
        out += some; n -= some;
    }
    effects_.erase(std::remove_if(effects_.begin(), effects_.end(), [](const Player& e) { return !e.tape; }), effects_.end());
    return any;
}

}  // namespace macse
