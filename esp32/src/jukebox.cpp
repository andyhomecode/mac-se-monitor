#include "jukebox.h"

#include <cstdlib>
#include <functional>

#include "stream.h"
#ifdef ESP_PLATFORM
#include "esp_pthread.h"
#endif

namespace macse {

constexpr auto TOO_LATE = std::chrono::milliseconds(400);       // a sound that couldn't be fetched by then isn't played
constexpr int PATIENCE = 5000;
constexpr long LONGEST = 2 << 20;                               // bytes in one sound

std::thread start_thread([[maybe_unused]] const char* name, [[maybe_unused]] size_t stack, std::function<void()> what) {
#ifdef ESP_PLATFORM
    auto c = esp_pthread_get_default_config();                  // threads get 3 KB of stack if you don't ask
    c.stack_size = stack; c.thread_name = name; c.prio = 5;
    esp_pthread_set_cfg(&c);
#endif
    return std::thread(std::move(what));
}

// Just enough JSON: a list of objects, whose values are all strings
std::vector<Listed> read_list(const std::string& s) {
    std::vector<Listed> list;
    Listed one;
    std::string text, key;
    bool value = false;
    for (size_t i = 0; i < s.size(); i++) {
        const char c = s[i];
        if (c == '{') one = {}, value = false;
        else if (c == ':') value = true;
        else if (c == ',') value = false;
        else if (c == '}') { if (!one.name.empty() && !one.url.empty()) list.push_back(one); }
        else if (c == '"') {
            text.clear();
            auto four = [&] { uint32_t v = strtoul(s.substr(i + 1, 4).c_str(), nullptr, 16); i += 4; return v; };
            for (i++; i < s.size() && s[i] != '"'; i++) {
                if (s[i] != '\\') { text += s[i]; continue; }
                if (++i >= s.size()) break;
                if (s[i] != 'u') { const char e = s[i]; text += e == 'n' ? '\n' : e == 't' ? '\t' : e; continue; }
                uint32_t u = four();
                if (u >= 0xD800 && u < 0xDC00 && s.compare(i + 1, 2, "\\u") == 0) { i += 2; u = 0x10000 + ((u - 0xD800) << 10) + (four() - 0xDC00); }
                if (u < 0x80) text += char(u);
                else if (u < 0x800) { text += char(0xC0 | u >> 6); text += char(0x80 | (u & 63)); }
                else if (u < 0x10000) { text += char(0xE0 | u >> 12); text += char(0x80 | (u >> 6 & 63)); text += char(0x80 | (u & 63)); }
                else { text += char(0xF0 | u >> 18); text += char(0x80 | (u >> 12 & 63)); text += char(0x80 | (u >> 6 & 63)); text += char(0x80 | (u & 63)); }
            }
            if (!value) key = text;
            else if (key == "name") one.name = text;
            else if (key == "url") one.url = text;
        }
    }
    return list;
}

Jukebox::Jukebox(Server server, Mixer& mixer, size_t room) : server_(std::move(server)), mixer_(mixer), room_(room) {
    worker_ = start_thread("sounds", 8192, [this] { work(); });
}

Jukebox::~Jukebox() {
    { std::lock_guard<std::mutex> l(lock_); stop_ = true; }
    wake_.notify_all();
    call_.interrupt();
    worker_.join();
}

size_t Jukebox::kept() { std::lock_guard<std::mutex> l(lock_); return shelf_.size(); }

TapeRef Jukebox::find(const std::string& name) {
    auto it = shelf_.find(name);
    if (it == shelf_.end()) return nullptr;
    it->second.used = ++uses_;
    return it->second.tape;
}

void Jukebox::start(const Wanted& w, TapeRef tape) {
    const bool late = Clock::now() - w.asked > TOO_LATE;
    if (w.letter == 'S' && w.number == last_voice_ && !late) mixer_.voice(tape);            // or there's a newer one
    if (w.letter == 'E' && w.number == last_hush_ && !late) mixer_.effect(tape);            // or they've gone on
    if (w.letter == 'M' && w.name == under_) mixer_.under(tape);                            // better late than never
}

void Jukebox::heard(char letter, const std::string& name) {
    std::lock_guard<std::mutex> l(lock_);
    Wanted w{letter, name, Clock::now(), 0};
    if (letter == 'S') w.number = ++last_voice_;
    if (letter == 'E' && name.empty()) { last_hush_++; mixer_.no_effects(); }
    if (letter == 'E') w.number = last_hush_;
    if (letter == 'M') {
        if (name == under_) return;
        under_ = name;
        mixer_.under(nullptr);
    }
    if (name.empty()) return;
    if (TapeRef tape = find(name)) return start(w, tape);
    now_.push_back(w);
    wake_.notify_all();
}

void Jukebox::connected() {
    { std::lock_guard<std::mutex> l(lock_); look_ = true; }
    wake_.notify_all();
}

void Jukebox::lost() { heard('M', ""); heard('E', ""); }

TapeRef Jukebox::fetch(const std::string& url) {
    TapeRef tape;
    if (!call_.get(server_, url, PATIENCE) || call_.length() <= 0 || call_.length() > LONGEST) { call_.hang_up(); return tape; }
    const size_t n = call_.length();
    uint8_t* wav = static_cast<uint8_t*>(big_alloc(n));
    if (wav && call_.read_all(wav, n)) tape = Tape::from_wav(wav, n);
    call_.hang_up();
    big_free(wav);
    return tape;
}

bool Jukebox::fetch_list() {
    std::string json;
    if (!call_.get(server_, "/sounds.json", PATIENCE)) return false;
    uint8_t some[512];
    int n;
    while ((n = call_.read(some, sizeof some)) > 0 && json.size() < 100000) json.append(reinterpret_cast<char*>(some), n);
    const bool all = call_.length() < 0 || json.size() == size_t(call_.length());
    call_.hang_up();
    if (!all) return false;
    std::lock_guard<std::mutex> l(lock_);
    later_.clear();
    for (auto& s : read_list(json)) if (!shelf_.count(s.name)) later_.push_back(s);
    return true;
}

void Jukebox::keep(const std::string& name, TapeRef tape) {    // with the lock held
    while (!shelf_.empty() && full_ + tape->size() > room_) {   // the one that's been quiet the longest goes
        auto oldest = shelf_.begin();
        for (auto it = shelf_.begin(); it != shelf_.end(); ++it) if (it->second.used < oldest->second.used) oldest = it;
        full_ -= oldest->second.tape->size();
        shelf_.erase(oldest);
    }
    if (full_ + tape->size() > room_ || shelf_.count(name)) return;
    full_ += tape->size();
    shelf_[name] = {tape, ++uses_};
}

void Jukebox::work() {
    std::unique_lock<std::mutex> l(lock_);
    for (;;) {
        wake_.wait(l, [this] { return stop_ || look_ || !now_.empty() || !later_.empty(); });
        if (stop_) return;
        if (!now_.empty()) {                                    // these first
            const Wanted w = now_.front();
            now_.pop_front();
            TapeRef tape = find(w.name);
            if (!tape) {
                l.unlock();
                tape = fetch("/sounds/" + encode(w.name) + ".wav");
                l.lock();
                if (tape) keep(w.name, tape);
            }
            if (tape) start(w, tape);
        } else if (look_) {
            look_ = false;                                      // if it can't be had, then the next time we're connected
            l.unlock(); fetch_list(); l.lock();
        } else {
            const Listed s = later_.front();
            later_.pop_front();
            if (shelf_.count(s.name)) continue;
            l.unlock();
            TapeRef tape = fetch(s.url);
            l.lock();
            if (tape && full_ + tape->size() <= room_) keep(s.name, tape);      // never at the cost of one that's here
        }
    }
}

}  // namespace macse
