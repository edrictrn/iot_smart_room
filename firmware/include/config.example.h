#pragma once
#include <Arduino.h>

constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
constexpr char LAN_PASSWORD[] = "";
constexpr bool ALLOW_OTA = false;

#ifndef FW_VERSION
#define FW_VERSION "1.2.1"
#endif

// GPIO numbers, not connector labels. Verify against your board revision.
// YoloUNO red I2C1 connector, matching the tested DHT20 wiring.
constexpr uint8_t DHT20_SDA = 11;
constexpr uint8_t DHT20_SCL = 12;
constexpr uint8_t LIGHT_PIN = 1; // A0, Grove A0-A1
constexpr uint8_t PIR_PIN = 8; // D5, Grove D5-D6
constexpr uint8_t LED_PIN = 48; // Onboard D13, not the RGB LED on GPIO45
constexpr bool LED_ACTIVE_HIGH = true;
constexpr uint32_t SAMPLE_MS = 5000;
constexpr uint32_t MOTION_WARMUP_MS = 60000;
constexpr uint32_t MOTION_HOLD_MS = 30000;
