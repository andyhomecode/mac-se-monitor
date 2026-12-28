#include "viewer.h"

#include <chrono>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace macse {

Viewer::Viewer(Settings settings, Mixer* mixer) : settings_(std::move(settings)), latest_(static_cast<uint8_t*>(big_alloc(PICTURE))) {
    if (!latest_) abort();
    if (mixer) jukebox_.reset(new Jukebox(settings_.server, *mixer, settings_.sound_room));
    watcher_ = start_thread("stream", 8192, [this] { watch(); });
}

Viewer::~Viewer() {
    { std::lock_guard<std::mutex> l(lock_); stop_ = true; }
    news_.notify_all();
    call_.interrupt();
    watcher_.join();
    big_free(latest_);
}

std::string Viewer::trouble() { std::lock_guard<std::mutex> l(lock_); return trouble_; }

bool Viewer::next(uint8_t* to, int wait_ms) {
    std::unique_lock<std::mutex> l(lock_);
    news_.wait_for(l, std::chrono::milliseconds(wait_ms), [this] { return stop_ || made_ != given_; });
    if (made_ == given_) return false;
    memcpy(to, latest_, PICTURE);
    given_ = made_;
    return true;
}

void Viewer::wait(int ms) {
    std::unique_lock<std::mutex> l(lock_);
    news_.wait_for(l, std::chrono::milliseconds(ms), [this] { return stop_ || (live_ && made_ != given_); });
}

void Viewer::watch() {
    bool news = false;
    stream_.on_picture = [&](const uint8_t* p) { news = true; if (settings_.on_every) settings_.on_every(p); };
    stream_.on_sound = [&](char letter, const std::string& name) { if (jukebox_) jukebox_->heard(letter, name); };
    std::vector<uint8_t> some(4096);

    while (!stop_) {
        std::string why;
        stream_.begin();
        if (!call_.get(settings_.server, jukebox_ ? "/stream.bin?sounds=all" : "/stream.bin", settings_.silence_ms)) why = call_.why();
        else {
            if (jukebox_) jukebox_->connected();
            while (!stop_) {
                const int n = call_.read(some.data(), some.size());
                if (n <= 0) { why = n ? "it's gone quiet" : settings_.server.host + " hung up"; break; }
                news = false;
                const bool good = stream_.feed(some.data(), n);
                if (news) {                             // only the latest, if there were several
                    std::lock_guard<std::mutex> l(lock_);
                    memcpy(latest_, stream_.picture(), PICTURE);
                    made_++;
                    live_ = true;
                    trouble_.clear();
                }
                if (news) news_.notify_all();
                if (!good) { why = stream_.why(); break; }
            }
        }
        call_.hang_up();
        live_ = false;
        if (jukebox_) jukebox_->lost();
        std::unique_lock<std::mutex> l(lock_);
        trouble_ = why;
        news_.wait_for(l, std::chrono::milliseconds(settings_.retry_ms), [this] { return bool(stop_); });
    }
}

}  // namespace macse
