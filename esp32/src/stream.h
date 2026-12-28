// Takes /stream.bin apart, as the web page's JavaScript does (watch() in ../bs-mac-display-service/serve.py).
// The format is in ../DESIGN.md, under "The stream". Knows nothing about networks, so it's easy to test.
#pragma once
#include <cstddef>
#include <cstdint>
#include <functional>
#include <string>

namespace macse {

constexpr int WIDTH = 512, HEIGHT = 342;
constexpr size_t PICTURE = WIDTH * HEIGHT / 8;          // 21,888 bytes. 1 is lit, the leftmost dot is the high bit

// Memory for big things: from the PSRAM on an ESP32. Gives nullptr if there's none left
void* big_alloc(size_t n);
void big_free(void* p);

// Unpacks zlib. True only if it comes to exactly `size` bytes
bool unpack(const uint8_t* in, size_t n, uint8_t* out, size_t size);

class Stream {
public:
    Stream();
    ~Stream();
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;

    std::function<void(const uint8_t* picture)> on_picture;             // the whole picture, after each change
    std::function<void(char letter, const std::string& name)> on_sound; // S, E or M

    void begin();                                       // a new connection: the first message has to be a whole picture
    bool feed(const uint8_t* data, size_t n);           // false if it's nonsense: hang up, and begin again
    const uint8_t* picture() const { return picture_; }
    const char* why() const { return why_; }

private:
    bool message();
    bool wrong(const char* why) { why_ = why; return false; }
    uint8_t *body_, *picture_, *fresh_;                 // what's coming in, the picture, and room to unpack into
    uint8_t head_[3];
    size_t have_ = 0, length_ = 0;                      // of the message so far, with its three first bytes
    bool whole_ = false;                                // there's a picture to change
    const char* why_ = "";
};

}  // namespace macse
