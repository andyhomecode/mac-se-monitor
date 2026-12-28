#include "stream.h"

#include <cstdlib>
#include <cstring>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#if __has_include("miniz.h")
#include "miniz.h"                                      // it's in the chip's ROM
#else
#include "rom/miniz.h"
#endif
#else
#include <zlib.h>
#endif

namespace macse {

void* big_alloc(size_t n) {
#ifdef ESP_PLATFORM
    return heap_caps_malloc(n, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
#else
    return malloc(n);
#endif
}

void big_free(void* p) { free(p); }

bool unpack(const uint8_t* in, size_t n, uint8_t* out, size_t size) {
#ifdef ESP_PLATFORM
    static tinfl_decompressor* d = static_cast<tinfl_decompressor*>(malloc(sizeof(tinfl_decompressor)));    // 11 KB: too big for the stack
    if (!d) return false;
    tinfl_init(d);
    size_t took = n, made = size;
    auto end = tinfl_decompress(d, in, &took, out, out, &made, TINFL_FLAG_PARSE_ZLIB_HEADER | TINFL_FLAG_COMPUTE_ADLER32 | TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF);
    return end == TINFL_STATUS_DONE && made == size;
#else
    uLongf made = size;
    return uncompress(out, &made, in, n) == Z_OK && made == size;
#endif
}

constexpr size_t MOST = 65535;                          // two bytes of length can't say more

Stream::Stream() : body_(static_cast<uint8_t*>(big_alloc(MOST))), picture_(static_cast<uint8_t*>(big_alloc(PICTURE))),
                   fresh_(static_cast<uint8_t*>(big_alloc(PICTURE))) {
    if (!body_ || !picture_ || !fresh_) abort();        // at the very start, so it can only be a wrong setting for the PSRAM
}

Stream::~Stream() { big_free(body_); big_free(picture_); big_free(fresh_); }

void Stream::begin() { have_ = length_ = 0; whole_ = false; why_ = ""; }

bool Stream::feed(const uint8_t* data, size_t n) {
    while (n) {
        if (have_ < 3) {
            head_[have_++] = *data++; n--;
            if (have_ < 3) continue;
            length_ = head_[1] << 8 | head_[2];
            if (!strchr("KCSEM", head_[0]) || !head_[0]) return wrong("a letter that isn't one of those");
        } else {
            size_t some = length_ - (have_ - 3);
            if (some > n) some = n;
            memcpy(body_ + have_ - 3, data, some);
            have_ += some; data += some; n -= some;
        }
        if (have_ == 3 + length_) {
            if (!message()) return false;
            have_ = 0;
        }
    }
    return true;
}

bool Stream::message() {
    const char letter = head_[0];
    if (letter != 'K' && letter != 'C') {
        if (on_sound) on_sound(letter, std::string(reinterpret_cast<char*>(body_), length_));
        return true;
    }
    if (!length_) return true;                          // nothing's changed, and the server's still there
    if (letter == 'C' && !whole_) return wrong("a change, with no picture to change");
    if (!unpack(body_, length_, fresh_, PICTURE)) return wrong("not a picture");
    if (letter == 'C') for (size_t i = 0; i < PICTURE; i++) picture_[i] ^= fresh_[i];
    else memcpy(picture_, fresh_, PICTURE);
    whole_ = true;
    if (on_picture) on_picture(picture_);
    return true;
}

}  // namespace macse
