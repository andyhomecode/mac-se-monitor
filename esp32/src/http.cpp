#include "http.h"

#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

#include <algorithm>
#include <cstdlib>
#include <cstring>

namespace macse {

#ifndef MSG_NOSIGNAL
#define MSG_NOSIGNAL 0
#endif

bool Call::get(const Server& server, const std::string& path, int patience_ms) {
    hang_up();
    why_.clear(); early_.clear(); length_ = -1;

    addrinfo hints{}, *found = nullptr;
    hints.ai_family = AF_INET; hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(server.host.c_str(), std::to_string(server.port).c_str(), &hints, &found) || !found)
        return wrong("can't find " + server.host);
    const int line = socket(AF_INET, SOCK_STREAM, 0);
    if (line < 0 || line >= FD_SETSIZE) { if (line >= 0) close(line); freeaddrinfo(found); return wrong("no sockets left"); }
    { std::lock_guard<std::mutex> l(lock_); line_ = line; }

    timeval patience{patience_ms / 1000, (patience_ms % 1000) * 1000};
    fcntl(line, F_SETFL, fcntl(line, F_GETFL, 0) | O_NONBLOCK);         // or it could wait for minutes
    int went = connect(line, found->ai_addr, found->ai_addrlen);
    if (went && errno == EINPROGRESS) {
        fd_set out; FD_ZERO(&out); FD_SET(line, &out);
        timeval t = patience;
        int error = 0; socklen_t n = sizeof error;
        went = select(line + 1, nullptr, &out, nullptr, &t) == 1 && !getsockopt(line, SOL_SOCKET, SO_ERROR, &error, &n) && !error ? 0 : -1;
    }
    freeaddrinfo(found);
    if (went) return wrong(server.host + " doesn't answer");
    fcntl(line, F_SETFL, fcntl(line, F_GETFL, 0) & ~O_NONBLOCK);
    setsockopt(line, SOL_SOCKET, SO_RCVTIMEO, &patience, sizeof patience);
    setsockopt(line, SOL_SOCKET, SO_SNDTIMEO, &patience, sizeof patience);
    int on = 1;
    setsockopt(line, IPPROTO_TCP, TCP_NODELAY, &on, sizeof on);

    // 1.0, so the answer is never in chunks
    const std::string ask = "GET " + path + " HTTP/1.0\r\nHost: " + server.host + ":" + std::to_string(server.port) + "\r\n\r\n";
    for (size_t sent = 0; sent < ask.size();) {
        const int n = send(line, ask.data() + sent, ask.size() - sent, MSG_NOSIGNAL);
        if (n <= 0) return wrong(server.host + " hung up");
        sent += n;
    }
    std::string head;
    size_t end;
    while ((end = head.find("\r\n\r\n")) == std::string::npos) {
        char some[512];
        const int n = recv(line, some, sizeof some, 0);
        if (n <= 0 || head.size() > 8192) return wrong(server.host + " hung up");
        head.append(some, n);
    }
    early_ = head.substr(end + 4);
    head.resize(end + 2);
    const size_t space = head.find(' ');
    const int code = head.compare(0, 5, "HTTP/") || space == std::string::npos ? 0 : atoi(head.c_str() + space);
    if (code != 200) return wrong(code ? "HTTP " + std::to_string(code) : "that isn't a web server");
    std::transform(head.begin(), head.end(), head.begin(), [](unsigned char c) { return tolower(c); });
    const size_t at = head.find("\r\ncontent-length:");
    if (at != std::string::npos) length_ = atol(head.c_str() + at + 17);
    return true;
}

int Call::read(uint8_t* to, size_t most) {
    if (!early_.empty()) {
        const size_t n = std::min(most, early_.size());
        memcpy(to, early_.data(), n);
        early_.erase(0, n);
        return n;
    }
    return line_ < 0 ? -1 : recv(line_, to, most, 0);
}

bool Call::read_all(uint8_t* to, size_t n) {
    while (n) {
        const int some = read(to, n);
        if (some <= 0) return false;
        to += some; n -= some;
    }
    return true;
}

void Call::hang_up() {
    std::lock_guard<std::mutex> l(lock_);
    if (line_ >= 0) close(line_);
    line_ = -1;
}

void Call::interrupt() {
    std::lock_guard<std::mutex> l(lock_);
    if (line_ >= 0) shutdown(line_, SHUT_RDWR);
}

std::string encode(const std::string& name) {
    std::string out;
    for (unsigned char c : name) {
        if (isalnum(c) || (c && strchr("-_.!~*'()", c))) out += c;
        else { out += '%'; out += "0123456789ABCDEF"[c >> 4]; out += "0123456789ABCDEF"[c & 15]; }
    }
    return out;
}

}  // namespace macse
