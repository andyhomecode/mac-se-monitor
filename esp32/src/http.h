// The little of HTTP that a screen needs: ask for something, and read what comes. Plain sockets, which are the same
// on a PC and an ESP32.
#pragma once
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <string>

namespace macse {

struct Server { std::string host; int port = 8343; };

class Call {
public:
    ~Call() { hang_up(); }
    // Connects and asks. True if the answer is 200, and then read() gives the rest. If not, why() says what went wrong
    bool get(const Server& server, const std::string& path, int patience_ms);
    int read(uint8_t* to, size_t most);                 // 0 at the end, under 0 if it's lost, or nothing came in time
    bool read_all(uint8_t* to, size_t n);
    long length() const { return length_; }             // of the answer, or -1 if it didn't say
    const std::string& why() const { return why_; }
    void hang_up();
    void interrupt();                                   // from another thread: whatever it's waiting for ends now
private:
    bool wrong(const std::string& why) { hang_up(); why_ = why; return false; }
    std::mutex lock_;
    int line_ = -1;
    long length_ = -1;
    std::string why_, early_;                           // early: what came along with the headers
};

std::string encode(const std::string& name);            // for a URL, like JavaScript's encodeURIComponent

}  // namespace macse
