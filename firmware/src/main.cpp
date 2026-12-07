#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Preferences.h>
#include <Wire.h>
#include "room_lcd.h"
#include <Update.h>
#include <cJSON.h>
#include <mbedtls/sha256.h>
#include <ctype.h>
#include <esp_arduino_version.h>
#include <esp_random.h>
#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif
#include "page.h"
#include "direct_relay.h"

constexpr const char *nodeId = "room";
WebServer server(80);
Adafruit_NeoPixel roomPixels(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);
String wifiSsid, wifiPassword, lanPassword;

// Provision once over USB. Secret-free OTA images reuse the board's NVS settings.
void loadConnectionSettings() {
    Preferences settings;
    if (!settings.begin("smartroom", false)) {
        Serial.println("CONFIG NVS unavailable; network disabled");
        return;
    }
    const char *keys[] = {"ssid", "wifiPass", "lanPass"};
    const char *provided[] = {WIFI_SSID, WIFI_PASSWORD, LAN_PASSWORD};
    String *values[] = {&wifiSsid, &wifiPassword, &lanPassword};
    const bool provisionWifi = strlen(WIFI_SSID) > 0;
    for (int i = 0; i < 3; ++i) {
        String stored = settings.getString(keys[i], "");
        const bool provision = i < 2 ? provisionWifi : strlen(LAN_PASSWORD) >= 8;
        if (provision && stored != provided[i]) settings.putString(keys[i], provided[i]);
        *values[i] = provision ? String(provided[i]) : stored;
    }
    settings.end();
    Serial.printf("CONFIG storedWifi=%d storedLan=%d\n", wifiSsid.length() > 0, lanPassword.length() >= 8);
}

bool manualMode = false, led = false, motion = false, hadMotion = false;
bool pirReady = false, dhtValid = false, sampled = false;
uint32_t bootAt, bootId, lastMotion, lastSample, sampleSeq = 0, rebootAt = 0;
int lightRaw = 0;
float temperature = 0, humidity = 0;
mbedtls_sha256_context firmwareHash;
bool uploadOpen = false, uploadVerified = false;
String expectedHash;
const char *headers[] = {"X-Room-Command", "X-Firmware-SHA256"};

constexpr uint8_t DHT20_ADDRESS = 0x38;
constexpr uint8_t STATUS_BUSY_MASK = 0x80;
constexpr uint8_t CALIBRATED = 0x08;

uint8_t dht20Checksum(const uint8_t *bytes, size_t size) {
    uint8_t crc = 0xff;
    for (size_t i = 0; i < size; ++i) {
        crc ^= bytes[i];
        for (int bit = 0; bit < 8; ++bit) {
            crc = (crc & 0x80) ? (crc << 1) ^ 0x31 : crc << 1;
        }
    }
    return crc;
}

bool readDht20() {
    Wire.beginTransmission(DHT20_ADDRESS);
    Wire.write(0xac);
    Wire.write(0x33);
    Wire.write(0x00);
    if (Wire.endTransmission() != 0) {
        Serial.println("DHT20 valid=0 error=no_response_at_0x38");
        return false;
    }

    delay(100);
    uint8_t frame[7];
    if (Wire.requestFrom(DHT20_ADDRESS, sizeof(frame)) != sizeof(frame)) {
        Serial.println("DHT20 valid=0 error=incomplete_frame");
        return false;
    }
    for (auto &byte : frame) byte = Wire.read();
    if ((frame[0] & STATUS_BUSY_MASK) || !(frame[0] & CALIBRATED)) {
        Serial.printf("DHT20 valid=0 status=0x%02X\n", frame[0]);
        return false;
    }
    if (dht20Checksum(frame, 6) != frame[6]) {
        Serial.println("DHT20 valid=0 error=crc");
        return false;
    }

    uint32_t rawHumidity = (uint32_t(frame[1]) << 12) | (uint32_t(frame[2]) << 4) | (frame[3] >> 4);
    uint32_t rawTemperature = (uint32_t(frame[3] & 0x0f) << 16) | (uint32_t(frame[4]) << 8) | frame[5];
    humidity = rawHumidity * (100.0f / 1048576.0f);
    temperature = rawTemperature * (200.0f / 1048576.0f) - 50.0f;
    return true;
}

void setLed(bool value) {
    if (led == value) return;
    led = value;
    DirectRelay::want(value);
    roomPixels.fill(led ? roomPixels.Color(255, 255, 255) : 0);
    roomPixels.show();
    Serial.printf("LED state=%d mode=%s\n", led, manualMode ? "MANUAL" : "AUTO");
}

void updateLighting(uint32_t now) {
    const bool wasReady = pirReady, wasMotion = motion;
    if (!pirReady) pirReady = now - bootAt >= MOTION_WARMUP_MS;
    motion = pirReady && digitalRead(PIR_PIN);
    if (wasReady != pirReady || wasMotion != motion) {
        Serial.printf("MOTION ready=%d active=%d deviceMs=%lu\n", pirReady, motion, (unsigned long)now);
    }
    if (motion) {
        hadMotion = true;
        lastMotion = now;
    }
    if (hadMotion && !motion && now - lastMotion >= MOTION_HOLD_MS) hadMotion = false;
    if (!manualMode) setLed(hadMotion);
}

String stateJson() {
    char body[520], temp[20] = "null", rh[20] = "null";
    if (dhtValid) {
        snprintf(temp, sizeof(temp), "%.1f", temperature);
        snprintf(rh, sizeof(rh), "%.1f", humidity);
    }
    snprintf(body, sizeof(body),
        "{\"nodeId\":\"%s\",\"temperature\":%s,\"humidity\":%s,\"lightRaw\":%d,"
        "\"sampled\":%s,\"dhtValid\":%s,\"sampleSeq\":%lu,\"bootId\":%lu,\"deviceMs\":%lu,\"fwVersion\":\"%s\","
        "\"actuator\":%s,\"motion\":%s,\"pirReady\":%s,\"mode\":\"%s\",\"led\":%s,\"ledPin\":%u}",
        nodeId, temp, rh, lightRaw, sampled ? "true" : "false", dhtValid ? "true" : "false",
        (unsigned long)sampleSeq, (unsigned long)bootId, (unsigned long)millis(), FW_VERSION, "true",
        motion ? "true" : "false", pirReady ? "true" : "false", manualMode ? "MANUAL" : "AUTO", led ? "true" : "false", unsigned(LED_PIN));
    String result(body);
    result.remove(result.length() - 1);
    return result + ",\"ledType\":\"WS2812\",\"ledCount\":" + String(LED_COUNT) + "," + DirectRelay::json() + "}";
}

bool authorized() {
    return lanPassword.length() >= 8 && server.authenticate("room", lanPassword.c_str());
}

bool requireAuth() {
    if (authorized()) return true;
    server.requestAuthentication();
    return false;
}

void reject(int code, const char *message) {
    server.send(code, "application/json", String("{\"ok\":false,\"error\":\"") + message + "\"}");
}

void command() {
    if (!requireAuth()) return;
    if (server.header("X-Room-Command") != "1" || server.arg("plain").length() > 256) {
        return reject(400, "command_not_available");
    }
    String body = server.arg("plain");
    cJSON *root = cJSON_ParseWithLengthOpts(body.c_str(), body.length() + 1, nullptr, true);
    const cJSON *method = cJSON_GetObjectItemCaseSensitive(root, "method");
    const cJSON *params = cJSON_GetObjectItemCaseSensitive(root, "params");
    const char *name = cJSON_GetStringValue(method);
    const char *value = cJSON_GetStringValue(params);
    const char *error = nullptr;
    if (name && !strcmp(name, "setMode") && value && (!strcmp(value, "AUTO") || !strcmp(value, "MANUAL"))) {
        manualMode = !strcmp(value, "MANUAL");
        updateLighting(millis());
    } else if (name && !strcmp(name, "setLed") && cJSON_IsBool(params)) {
        if (manualMode) setLed(cJSON_IsTrue(params));
        else error = "select_manual_first";
    } else {
        error = "invalid_command";
    }
    cJSON_Delete(root);
    if (error) return reject(409, error);
    server.send(200, "application/json", String("{\"ok\":true,\"state\":") + stateJson() + "}");
}

bool validHash(const String &hash) {
    if (hash.length() != 64) return false;
    for (unsigned int i = 0; i < hash.length(); ++i) if (!isxdigit((unsigned char)hash[i])) return false;
    return true;
}

void abortUpload() {
    if (uploadOpen) {
        Update.abort();
        mbedtls_sha256_free(&firmwareHash);
        uploadOpen = false;
    }
}

void uploadChunk() {
    HTTPUpload &upload = server.upload();
    switch (upload.status) {
        case UPLOAD_FILE_START:
            abortUpload();
            uploadVerified = false;
            if (!ALLOW_OTA || !authorized() || rebootAt) return;
            expectedHash = server.header("X-Firmware-SHA256");
            expectedHash.toLowerCase();
            if (!validHash(expectedHash) || !Update.begin(UPDATE_SIZE_UNKNOWN)) return;
            mbedtls_sha256_init(&firmwareHash);
            if (mbedtls_sha256_starts(&firmwareHash, 0) != 0) {
                mbedtls_sha256_free(&firmwareHash);
                Update.abort();
                return;
            }
            uploadOpen = true;
            break;
        case UPLOAD_FILE_WRITE:
            if (uploadOpen &&
                (mbedtls_sha256_update(&firmwareHash, upload.buf, upload.currentSize) != 0 ||
                 Update.write(upload.buf, upload.currentSize) != upload.currentSize)) abortUpload();
            break;
        case UPLOAD_FILE_END:
            if (uploadOpen) {
                uint8_t digest[32];
                char hex[65];
                bool hashOk = mbedtls_sha256_finish(&firmwareHash, digest) == 0;
                if (hashOk) {
                    for (size_t i = 0; i < 32; ++i) snprintf(hex + 2 * i, 3, "%02x", digest[i]);
                    hashOk = expectedHash == hex;
                }
                if (hashOk && upload.totalSize && Update.end(true)) uploadVerified = true;
                else Update.abort();
                mbedtls_sha256_free(&firmwareHash);
                uploadOpen = false;
            }
            break;
        case UPLOAD_FILE_ABORTED:
            abortUpload();
            break;
    }
}

void setup() {
    Serial.begin(115200);
    // USB host backpressure must never delay control acknowledgments.
    Serial.setTxTimeoutMs(0);
    bootAt = millis();
    bootId = esp_random();
    roomPixels.begin();
    roomPixels.setBrightness(LED_BRIGHTNESS);
    roomPixels.clear();
    roomPixels.show();
    Serial.printf("LIGHT driver=WS2812 pin=%u count=%u brightness=%u\n", LED_PIN, LED_COUNT, LED_BRIGHTNESS);
    pinMode(PIR_PIN, INPUT);
    Wire.begin(DHT20_SDA, DHT20_SCL, 100000);
    Wire.setTimeOut(100);
    initRoomLcd();
    analogReadResolution(12);
    Serial.printf("BOOT node=%s fw=%s sensor=DHT20\n", nodeId, FW_VERSION);
    loadConnectionSettings();
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    if (wifiSsid.length()) WiFi.begin(wifiSsid.c_str(), wifiPassword.c_str());
    server.collectHeaders(headers, sizeof(headers) / sizeof(headers[0]));
    server.on("/", HTTP_GET, []() { if (requireAuth()) server.send(200, "text/html; charset=utf-8", ROOM_PAGE); });
    server.on("/api/state", HTTP_GET, []() {
        if (requireAuth()) { server.sendHeader("Cache-Control", "no-store"); server.send(200, "application/json", stateJson()); }
    });
    server.on("/api/command", HTTP_POST, command);
    server.on("/api/firmware", HTTP_POST, []() {
        if (!requireAuth()) return;
        if (!uploadVerified) return reject(400, "firmware_not_verified");
        server.send(202, "application/json", "{\"ok\":true,\"status\":\"restarting\"}");
        uploadVerified = false;
        rebootAt = millis() + 1000;
    }, uploadChunk);
    server.onNotFound([]() { reject(404, "not_found"); });
    server.begin();
    DirectRelay::begin();
}

void loop() {
    uint32_t now = millis();
    updateLighting(now);
    if (now - bootAt >= 1500 && (!sampled || now - lastSample >= SAMPLE_MS)) {
        lastSample = now;
        sampled = true;
        ++sampleSeq;
        lightRaw = analogRead(LIGHT_PIN);
        dhtValid = readDht20();
        Serial.printf("SAMPLE seq=%lu sensor=DHT20 valid=%d temp=%.2f humidity=%.2f adc=%d\n",
            (unsigned long)sampleSeq, dhtValid, dhtValid ? temperature : NAN, dhtValid ? humidity : NAN, lightRaw);
    }
    updateRoomLcd(dhtValid, temperature, humidity, manualMode, led, pirReady, motion);
    // Repeat network status so opening Serial after boot still reveals the IP.
    static uint32_t lastNetworkReport = 0;
    static int previousWifiStatus = -1;
    static IPAddress previousIp;
    const int wifiStatus = WiFi.status();
    const bool connected = wifiStatus == WL_CONNECTED;
    const IPAddress currentIp = connected ? WiFi.localIP() : IPAddress();
    if (wifiStatus != previousWifiStatus || currentIp != previousIp || now - lastNetworkReport >= 15000) {
        lastNetworkReport = now;
        previousWifiStatus = wifiStatus;
        previousIp = currentIp;
        if (connected) {
            Serial.printf("LAN http://%s rssi=%d dBm\n", currentIp.toString().c_str(), WiFi.RSSI());
        } else {
            const char *state = wifiStatus == WL_NO_SSID_AVAIL ? "network_not_found" :
                wifiStatus == WL_CONNECT_FAILED ? "connect_failed" :
                wifiStatus == WL_CONNECTION_LOST ? "connection_lost" :
                wifiStatus == WL_DISCONNECTED ? "disconnected" : "connecting";
            Serial.printf("WIFI state=%s code=%d configured=%d\n", state, wifiStatus, wifiSsid.length() > 0);
        }
    }
    if (connected) server.handleClient();
    if (rebootAt && static_cast<int32_t>(millis() - rebootAt) >= 0) ESP.restart();
    delay(2);
}
