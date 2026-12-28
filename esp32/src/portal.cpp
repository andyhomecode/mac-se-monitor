#include "portal.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

#include <algorithm>
#include <cstdlib>
#include <cstring>

#include "jukebox.h"                                    // for start_thread

namespace macse {

#ifndef MSG_NOSIGNAL
#define MSG_NOSIGNAL 0
#endif

static std::string safe(const std::string& s) {         // anybody nearby can call their network anything, <script> too
    std::string o;
    for (char c : s) { if (strchr("<>&\"'", c) && c) o += "&#" + std::to_string(int(c)) + ";"; else o += c; }
    return o;
}

static std::string decode(const std::string& s) {
    std::string o;
    for (size_t i = 0; i < s.size(); i++) {
        if (s[i] == '+') o += ' ';
        else if (s[i] == '%' && i + 2 < s.size() && isxdigit((unsigned char)s[i + 1]) && isxdigit((unsigned char)s[i + 2])) { o += char(strtol(s.substr(i + 1, 2).c_str(), nullptr, 16)); i += 2; }
        else o += s[i];
    }
    return o;
}

static std::string trim(const std::string& s) {
    const size_t a = s.find_first_not_of(" \t\r\n"), b = s.find_last_not_of(" \t\r\n");
    return a == std::string::npos ? "" : s.substr(a, b - a + 1);
}

bool read_form(const std::string& body, bool whole, const Saved& now, Saved* out, std::string* wrong) {
    std::string wifi, other, password, server;
    for (size_t i = 0; i <= body.size();) {
        const size_t end = std::min(body.find('&', i), body.size()), eq = body.find('=', i);
        if (eq < end) {
            const std::string key = body.substr(i, eq - i), value = decode(body.substr(eq + 1, end - eq - 1));
            if (key == "wifi") wifi = value;
            if (key == "other") other = value;
            if (key == "password") password = value;
            if (key == "server") server = trim(value);
        }
        i = end + 1;
    }
    *out = now;
    auto no = [&](const char* s) { *wrong = s; return false; };
    if (whole) {
        if (!trim(other).empty()) wifi = other;
        if (wifi.empty()) return no("Which Wi-Fi? Pick one, or type its name.");
        if (wifi.size() > 32 || wifi.find('\0') != std::string::npos) return no("That name's too long for a Wi-Fi.");
        if (!password.empty() && (password.size() < 8 || password.size() > 63)) return no("A Wi-Fi password has 8 to 63 letters.");
        if (password.find('\0') != std::string::npos) return no("That can't be a password.");
        out->wifi = wifi; out->password = password;
    } else out->password.clear();                       // the one it has
    if (server.compare(0, 7, "http://") == 0) server = server.substr(7);
    server = server.substr(0, server.find('/'));
    const size_t colon = server.find(':');
    out->port = 8343;
    if (colon != std::string::npos) {
        const std::string port = server.substr(colon + 1);
        if (port.empty() || port.size() > 5 || port.find_first_not_of("0123456789") != std::string::npos || atoi(port.c_str()) < 1 || atoi(port.c_str()) > 65535)
            return no("The number after the colon has to be from 1 to 65535.");
        out->port = atoi(port.c_str());
        server.resize(colon);
    }
    if (server.empty() || server.size() > 253 || server.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-") != std::string::npos)
        return no("That isn't an address for a server.");
    out->host = server;
    return true;
}

std::string dns_answer(const uint8_t* ask, size_t n, const uint8_t ip[4]) {
    if (n < 17 || n > 512 || ask[2] & 0xF8 || ask[4] || ask[5] != 1) return "";     // one plain question
    size_t at = 12;
    while (at < n && ask[at]) { if (ask[at] > 63) return ""; at += ask[at] + 1; }
    if (at + 5 > n) return "";
    const bool a = ask[at + 1] == 0 && ask[at + 2] == 1;                            // the address of. For anything else: there's none
    std::string out(reinterpret_cast<const char*>(ask), at + 5);
    out[2] = char(0x84 | (ask[2] & 1)); out[3] = 0;
    out[7] = a; out[8] = out[9] = out[10] = out[11] = 0;
    if (a) { out += std::string("\xC0\x0C\0\1\0\1\0\0\0\x0A\0\4", 12); out.append(reinterpret_cast<const char*>(ip), 4); }
    return out;
}

static int listener(int type, int port) {
    const int s = socket(AF_INET, type, 0);
    if (s < 0) return -1;
    int on = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    sockaddr_in a{};
    a.sin_family = AF_INET; a.sin_addr.s_addr = htonl(INADDR_ANY); a.sin_port = htons(port);
    if (bind(s, reinterpret_cast<sockaddr*>(&a), sizeof a) || (type == SOCK_STREAM && listen(s, 4))) { close(s); return -1; }
    return s;
}

Portal::Portal(PortalHooks hooks, int http_port, int dns_port)
    : hooks_(std::move(hooks)), http_(listener(SOCK_STREAM, http_port)), dns_(listener(SOCK_DGRAM, dns_port)) {
    worker_ = start_thread("portal", 8192, [this] { work(); });
}

Portal::~Portal() {
    stop_ = true;
    worker_.join();
    if (http_ >= 0) close(http_);
    if (dns_ >= 0) close(dns_);
}

void Portal::work() {
    while (!stop_) {
        fd_set in; FD_ZERO(&in);
        if (http_ >= 0) FD_SET(http_, &in);
        if (dns_ >= 0) FD_SET(dns_, &in);
        timeval t{0, 200000};
        if (select(std::max(http_, dns_) + 1, &in, nullptr, nullptr, &t) <= 0) { if (http_ < 0 && dns_ < 0) std::this_thread::sleep_for(std::chrono::milliseconds(200)); continue; }
        if (dns_ >= 0 && FD_ISSET(dns_, &in)) {
            uint8_t ask[512]; sockaddr_in from{}; socklen_t size = sizeof from;
            const int n = recvfrom(dns_, ask, sizeof ask, 0, reinterpret_cast<sockaddr*>(&from), &size);
            in_addr ip{};
            if (n > 0 && hooks_.wanted() && hooks_.whole() && inet_pton(AF_INET, hooks_.address().c_str(), &ip) == 1) {     // only on our own network
                const std::string out = dns_answer(ask, n, reinterpret_cast<const uint8_t*>(&ip));
                if (!out.empty()) sendto(dns_, out.data(), out.size(), 0, reinterpret_cast<sockaddr*>(&from), size);
            }
        }
        if (http_ >= 0 && FD_ISSET(http_, &in)) {
            const int line = accept(http_, nullptr, nullptr);
            if (line >= 0) { if (hooks_.wanted()) answer(line); close(line); }
        }
    }
}

static std::string header(const std::string& request, const char* name) {           // in small letters, with its colon
    std::string head = request.substr(0, request.find("\r\n\r\n") + 2);
    std::string small = head;
    std::transform(small.begin(), small.end(), small.begin(), [](unsigned char c) { return tolower(c); });
    const size_t at = small.find(std::string("\r\n") + name);
    if (at == std::string::npos) return "";
    const size_t from = at + 2 + strlen(name);
    return trim(head.substr(from, head.find("\r\n", from) - from));
}

void Portal::answer(int line) {
    timeval t{2, 0};
    setsockopt(line, SOL_SOCKET, SO_RCVTIMEO, &t, sizeof t);
    setsockopt(line, SOL_SOCKET, SO_SNDTIMEO, &t, sizeof t);
    std::string request;
    const long until = std::chrono::duration_cast<std::chrono::seconds>(std::chrono::steady_clock::now().time_since_epoch()).count() + 5;
    for (;;) {
        const size_t end = request.find("\r\n\r\n");
        if (end != std::string::npos && request.size() >= end + 4 + std::min(atol(header(request, "content-length:").c_str()), 4096L)) break;
        char some[512];
        const int n = recv(line, some, sizeof some, 0);
        if (n <= 0 || request.size() > 8192 || std::chrono::duration_cast<std::chrono::seconds>(std::chrono::steady_clock::now().time_since_epoch()).count() > until) return;
        request.append(some, n);
    }
    const std::string out = respond(request);
    for (size_t sent = 0; sent < out.size();) {
        const int n = send(line, out.data() + sent, out.size() - sent, MSG_NOSIGNAL);
        if (n <= 0) return;
        sent += n;
    }
    shutdown(line, SHUT_WR);                            // and let it read all of it before the line's closed
    char rest[64];
    while (recv(line, rest, sizeof rest, 0) > 0) if (std::chrono::duration_cast<std::chrono::seconds>(std::chrono::steady_clock::now().time_since_epoch()).count() > until) break;
}

static std::string page(const std::string& body, const char* code = "200 OK") {
    const std::string all = "<!DOCTYPE html><html><head><meta charset=utf-8><meta name=viewport content=\"width=device-width\"><title>Mac SE</title><style>"
        "body{font:17px/1.4 sans-serif;max-width:26em;margin:0 auto;padding:1em;color:#000;background:#fff}h1{font-size:1.3em}"
        "label{display:block;margin:1em 0 .2em}input,select,button{font:inherit;width:100%;box-sizing:border-box;padding:.5em;border:2px solid #000;border-radius:.4em;background:#fff;color:#000}"
        "button{margin-top:1.5em;font-weight:bold}</style></head><body>" + body + "</body></html>";
    return std::string("HTTP/1.0 ") + code + "\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\nContent-Length: " + std::to_string(all.size()) + "\r\n\r\n" + all;
}

std::string Portal::respond(const std::string& request) {
    const std::string address = hooks_.address(), host = header(request, "host:"), from = header(request, "origin:");
    const bool whole = hooks_.whole();
    if (host.substr(0, host.find(':')) != address) {
        // A telephone looking whether there's an internet: take it to the page. On the home network, nobody has a reason to call us anything else
        if (whole && request.compare(0, 4, "GET ") == 0) return "HTTP/1.0 302 Found\r\nLocation: http://" + address + "/\r\nCache-Control: no-store\r\nContent-Length: 0\r\n\r\n";
        return page("<h1>Not here</h1>", "403 Forbidden");
    }
    const Saved now = hooks_.saved();
    if (request.compare(0, 11, "POST /save ") == 0) {
        if (!from.empty() && from != "http://" + host) return page("<h1>Not from there</h1>", "403 Forbidden");      // some other site's page
        Saved s; std::string wrong;
        if (!read_form(request.substr(request.find("\r\n\r\n") + 4), whole, now, &s, &wrong)) return page("<h1>Not quite</h1><p>" + wrong + "</p><p><a href=\"/\">Back</a></p>", "400 Bad Request");
        hooks_.submit(s);
        return page("<h1>Now look at the Mac</h1><p>" + (whole ? "It's joining <b>" + safe(s.wifi) + "</b>. If that works, this network goes away. If not, it says so, and you can try again.</p><p><a href=\"/\">Try again</a>" : std::string("It's starting again, with the new server.")) + "</p>");
    }
    if (request.compare(0, 4, "GET ")) return page("<h1>What?</h1>", "405 Method Not Allowed");
    std::string body = "<h1>The Mac SE's screen</h1><form method=post action=/save>";
    if (whole) {
        body += "<label for=w>Which Wi-Fi?</label><select id=w name=wifi>";
        std::vector<std::string> names = hooks_.networks();
        if (!now.wifi.empty() && std::find(names.begin(), names.end(), now.wifi) == names.end()) names.insert(names.begin(), now.wifi);
        for (const std::string& n : names) body += "<option" + std::string(n == now.wifi ? " selected" : "") + " value=\"" + safe(n) + "\">" + safe(n) + "</option>";
        body += "</select><label for=o>Or its name, if it isn't there</label><input id=o name=other maxlength=32 autocapitalize=none autocorrect=off>"
                "<label for=p>Its password</label><input id=p name=password maxlength=63 type=password autocomplete=off>";
    }
    body += "<label for=s>The server that draws the pictures</label><input id=s name=server autocapitalize=none autocorrect=off value=\"" + safe(now.host) + (now.port == 8343 ? "" : ":" + std::to_string(now.port)) + "\">"
            "<button>" + (whole ? "Join" : "Save") + "</button></form>";
    return page(body);
}

}  // namespace macse
