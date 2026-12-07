#pragma once
#include <Arduino.h>

constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
constexpr char LAN_PASSWORD[] = "";
constexpr bool ALLOW_OTA = false;

#ifndef FW_VERSION
#define FW_VERSION "1.3.1"
#endif

// GPIO numbers, not connector labels. Verify against your board revision.
// YoloUNO red I2C1 connector, matching the tested DHT20 wiring.
constexpr uint8_t DHT20_SDA = 11;
constexpr uint8_t DHT20_SCL = 12;
constexpr uint8_t LIGHT_PIN = 1; // A0, Grove A0-A1
constexpr uint8_t PIR_PIN = 8; // D5, Grove D5-D6
constexpr uint8_t LED_PIN = 6; // WS2812 module data, D3 on Grove D3-D4
constexpr uint16_t LED_COUNT = 4;
constexpr uint8_t LED_BRIGHTNESS = 32; // 0-255; modest brightness for the demo
constexpr uint32_t SAMPLE_MS = 5000;
constexpr uint32_t MOTION_WARMUP_MS = 60000;
constexpr uint32_t MOTION_HOLD_MS = 30000;

// Wi-Fi peer. Blank host in an OTA image reuses provisioned NVS settings.
constexpr bool DIRECT_RELAY_ENABLED = false;
constexpr char DIRECT_RELAY_HOST[] = "";
constexpr uint8_t DIRECT_RELAY_CHANNEL = 1;
constexpr char DIRECT_RELAY_USER[] = "admin";
constexpr char DIRECT_RELAY_PASSWORD[] = "";
