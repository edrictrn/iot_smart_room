#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <cJSON.h>
#include "relay_policy.h"

namespace DirectRelay {
    static portMUX_TYPE mutex = portMUX_INITIALIZER_UNLOCKED;
    static RelayPolicy policy;
    static String host, user, password;
    static uint8_t channel = 1;
    static bool enabled = false;
    constexpr uint32_t HEARTBEAT_MS = 5000, RETRY_MS = 2000, ACK_FRESH_MS = 12000;
    constexpr int LEASE_SETTING = 115; // Tasmota PulseTime: 100 + 15 seconds.

    String encode(const String &value) {
        const char *hex = "0123456789ABCDEF";
        String out;
        for (size_t i = 0; i < value.length(); ++i) {
            uint8_t c = value[i];
            if (isalnum(c) || c == '-' || c == '_' || c == '.' || c == '~') out += char(c);
            else { out += '%'; out += hex[c >> 4]; out += hex[c & 15]; }
        }
        return out;
    }

    // Bounded network operations run on a worker, never in the PIR/HTTP main loop.
    bool send(const String &command, bool lease, bool desired) {
        WiFiClient client;
        HTTPClient http;
        http.setConnectTimeout(800);
        http.setTimeout(1000);
        http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
        String url = "http://" + host + "/cm?cmnd=" + encode(command);
        if (password.length()) url += "&user=" + encode(user) + "&password=" + encode(password);
        if (!http.begin(client, url)) return false;
        int status = http.GET();
        int length = http.getSize();
        bool ok = false;
        if (status == 200 && length > 0 && length <= 512) {
            String body = http.getString();
            if (body.length() <= 512) {
                cJSON *root = cJSON_Parse(body.c_str());
                String key = (lease ? "PulseTime" : "POWER") + String(channel);
                const cJSON *item = cJSON_GetObjectItemCaseSensitive(root, key.c_str());
                if (lease) {
                    const cJSON *setting = cJSON_GetObjectItemCaseSensitive(item, "Set");
                    ok = cJSON_IsNumber(setting) && setting->valueint == LEASE_SETTING;
                } else {
                    const char *value = cJSON_GetStringValue(item);
                    ok = value && !strcmp(value, desired ? "ON" : "OFF");
                }
                cJSON_Delete(root);
            }
        }
        http.end();
        return ok;
    }

    void worker(void *) {
        bool leaseReady = false;
        for (;;) {
            vTaskDelay(pdMS_TO_TICKS(100));
            if (!WiFi.isConnected()) continue;
            uint32_t now = millis(), revision;
            bool desired, due;
            portENTER_CRITICAL(&mutex);
            due = policy.due(now, HEARTBEAT_MS, RETRY_MS);
            desired = policy.desired; revision = policy.revision;
            if (due) policy.begin(now);
            portEXIT_CRITICAL(&mutex);
            if (!due) continue;
            if (!leaseReady) leaseReady = send("PulseTime" + String(channel) + " " + String(LEASE_SETTING), true, false);
            bool ok = leaseReady && send("Power" + String(channel) + (desired ? " ON" : " OFF"), false, desired);
            portENTER_CRITICAL(&mutex);
            policy.finish(ok, desired, revision, millis());
            portEXIT_CRITICAL(&mutex);
            Serial.printf("DIRECT_RELAY desired=%d ack=%d revision=%lu\n", desired, ok, (unsigned long)revision);
        }
    }

    void want(bool value) {
        portENTER_CRITICAL(&mutex); policy.want(value); portEXIT_CRITICAL(&mutex);
    }

    void begin() {
        Preferences settings;
        if (!settings.begin("smartroom", false)) return;
        // An OTA image with blank secrets keeps provisioned values on the board.
        if (strlen(DIRECT_RELAY_HOST)) {
            if (settings.getString("peerHost", "") != DIRECT_RELAY_HOST) settings.putString("peerHost", DIRECT_RELAY_HOST);
            settings.putBool("peerEnabled", DIRECT_RELAY_ENABLED);
            settings.putUChar("peerChannel", DIRECT_RELAY_CHANNEL);
            if (settings.getString("peerUser", "") != DIRECT_RELAY_USER) settings.putString("peerUser", DIRECT_RELAY_USER);
            if (strlen(DIRECT_RELAY_PASSWORD) && settings.getString("peerPass", "") != DIRECT_RELAY_PASSWORD)
                settings.putString("peerPass", DIRECT_RELAY_PASSWORD);
        }
        host = settings.getString("peerHost", "");
        user = settings.getString("peerUser", "admin");
        password = settings.getString("peerPass", "");
        channel = settings.getUChar("peerChannel", 1);
        enabled = settings.getBool("peerEnabled", false);
        settings.end();
        IPAddress target;
        enabled = enabled && channel >= 1 && channel <= 4 && target.fromString(host);
        if (enabled && xTaskCreate(worker, "direct-relay", 6144, nullptr, 1, nullptr) != pdPASS) enabled = false;
        Serial.printf("DIRECT_RELAY enabled=%d channel=%u\n", enabled, channel);
    }

    String json() {
        RelayPolicy s;
        portENTER_CRITICAL(&mutex); s = policy; portEXIT_CRITICAL(&mutex);
        uint32_t now = millis();
        bool online = enabled && WiFi.isConnected() && s.online(now, ACK_FRESH_MS);
        const char *actual = !s.hasAck ? "null" : s.confirmed ? "true" : "false";
        char buffer[320];
        snprintf(buffer, sizeof(buffer),
            "\"relayDirectEnabled\":%s,\"relayDirectOnline\":%s,\"relayDirectOn\":%s,"
            "\"relayDirectSynced\":%s,\"relayDirectLastAckMs\":%lu,\"relayDirectErrors\":%lu",
            enabled ? "true" : "false", online ? "true" : "false", actual,
            online && s.synced(now, ACK_FRESH_MS) ? "true" : "false",
            (unsigned long)s.lastAck, (unsigned long)s.failures);
        return buffer;
    }
}
