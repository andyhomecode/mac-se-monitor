#ifdef ESP_PLATFORM
#include "wifi.h"

#include <algorithm>
#include <cstring>

#include "esp_event.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "nvs_flash.h"

namespace macse {

static const char* DRAWER = "macse";                    // where it's kept in the flash

Wifi::Wifi() {
    if (nvs_flash_init() != ESP_OK) { nvs_flash_erase(); ESP_ERROR_CHECK(nvs_flash_init()); }
    ESP_ERROR_CHECK(esp_netif_init());
    const esp_err_t loop = esp_event_loop_create_default();
    if (loop != ESP_ERR_INVALID_STATE) ESP_ERROR_CHECK(loop);       // that's when there's one already
    esp_netif_create_default_wifi_sta();
    esp_netif_create_default_wifi_ap();
    wifi_init_config_t c = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&c));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));        // we keep it ourselves, and only once it's worked
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, happened, this));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, happened, this));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));                 // or a picture can wait a tenth of a second for it to wake up
}

void Wifi::happened(void* self, const char* base, int32_t id, void* data) {
    Wifi& w = *static_cast<Wifi*>(self);
    if (base == IP_EVENT) {
        if (!w.trying_) return;                         // it's been told to leave since
        w.ip_ = static_cast<ip_event_got_ip_t*>(data)->ip_info.ip.addr;
        w.joined_ = true;
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        w.joined_ = false;
        if (w.trying_) esp_wifi_connect();              // takes a second or more to fail, so this doesn't spin
    }
}

void Wifi::join(const std::string& name, const std::string& password) {
    leave();
    wifi_config_t c = {};
    memcpy(c.sta.ssid, name.data(), std::min(name.size(), sizeof c.sta.ssid));
    memcpy(c.sta.password, password.data(), std::min(password.size(), sizeof c.sta.password));
    c.sta.threshold.authmode = password.empty() ? WIFI_AUTH_OPEN : WIFI_AUTH_WPA_PSK;
    c.sta.scan_method = WIFI_ALL_CHANNEL_SCAN; c.sta.sort_method = WIFI_CONNECT_AP_BY_SIGNAL;       // the best of several with one name
    c.sta.pmf_cfg.capable = true;
    esp_wifi_set_config(WIFI_IF_STA, &c);
    trying_ = true;
    esp_wifi_connect();
}

void Wifi::leave() {
    trying_ = false;
    joined_ = false;
    esp_wifi_disconnect();
}

void Wifi::hotspot(const std::string& name, const std::string& password) {
    if (open_) return;
    esp_wifi_set_mode(WIFI_MODE_APSTA);
    wifi_config_t c = {};
    memcpy(c.ap.ssid, name.data(), std::min(name.size(), sizeof c.ap.ssid));
    c.ap.ssid_len = std::min(name.size(), sizeof c.ap.ssid);
    memcpy(c.ap.password, password.data(), std::min(password.size(), sizeof c.ap.password - 1));
    c.ap.authmode = WIFI_AUTH_WPA2_PSK; c.ap.max_connection = 4; c.ap.channel = 1;
    esp_wifi_set_config(WIFI_IF_AP, &c);
    open_ = true;
}

void Wifi::no_hotspot() {
    if (!open_) return;
    open_ = false;
    esp_wifi_set_mode(WIFI_MODE_STA);
}

int Wifi::guests() {
    wifi_sta_list_t list = {};
    return open_ && esp_wifi_ap_get_sta_list(&list) == ESP_OK ? list.num : 0;
}

std::string Wifi::address() {
    if (open_) return "192.168.4.1";                    // which it always is, if it isn't told otherwise
    const uint32_t ip = ip_;
    return std::to_string(ip & 255) + "." + std::to_string(ip >> 8 & 255) + "." + std::to_string(ip >> 16 & 255) + "." + std::to_string(ip >> 24);
}

std::vector<std::string> Wifi::networks() {
    std::vector<std::string> names;
    wifi_scan_config_t c = {};
    if (esp_wifi_scan_start(&c, true) != ESP_OK) return names;      // it's busy joining one. A name can be typed, too
    uint16_t n = 24;
    std::vector<wifi_ap_record_t> found(n);
    if (esp_wifi_scan_get_ap_records(&n, found.data()) != ESP_OK) return names;
    for (int i = 0; i < n; i++) {
        const char* s = reinterpret_cast<const char*>(found[i].ssid);
        const std::string name(s, strnlen(s, 32));
        if (!name.empty() && std::find(names.begin(), names.end(), name) == names.end()) names.push_back(name);
    }
    return names;
}

int Wifi::strength() { wifi_ap_record_t r; return joined_ && esp_wifi_sta_get_ap_info(&r) == ESP_OK ? r.rssi : 0; }

static std::string get(nvs_handle_t h, const char* key, const std::string& otherwise) {
    size_t n = 0;
    if (nvs_get_str(h, key, nullptr, &n) != ESP_OK || !n) return otherwise;
    std::string s(n, 0);
    if (nvs_get_str(h, key, &s[0], &n) != ESP_OK) return otherwise;
    s.resize(n - 1);
    return s;
}

Saved Wifi::load(Saved s) {
    nvs_handle_t h;
    if (nvs_open(DRAWER, NVS_READONLY, &h) != ESP_OK) return s;
    s.wifi = get(h, "wifi", s.wifi); s.password = get(h, "password", s.password); s.host = get(h, "host", s.host);
    uint16_t port;
    if (nvs_get_u16(h, "port", &port) == ESP_OK) s.port = port;
    nvs_close(h);
    return s;
}

void Wifi::save(const Saved& s) {
    nvs_handle_t h;
    if (nvs_open(DRAWER, NVS_READWRITE, &h) != ESP_OK) return;
    nvs_set_str(h, "wifi", s.wifi.c_str()); nvs_set_str(h, "password", s.password.c_str()); nvs_set_str(h, "host", s.host.c_str());
    nvs_set_u16(h, "port", s.port);
    nvs_commit(h);
    nvs_close(h);
}

void Wifi::restart() { esp_restart(); }

}  // namespace macse
#endif
