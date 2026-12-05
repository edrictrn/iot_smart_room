#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Lab 3 uses 0x21. The two common PCF8574 backpack addresses are also supported.
LiquidCrystal_I2C *roomLcd = nullptr;

void initRoomLcd() {
    const uint8_t candidates[] = {0x21, 0x27, 0x3f};
    for (uint8_t address : candidates) {
        Wire.beginTransmission(address);
        if (Wire.endTransmission() != 0) continue;
        roomLcd = new LiquidCrystal_I2C(address, 16, 2);
        roomLcd->init();
        roomLcd->backlight();
        Serial.printf("LCD detected=1 address=0x%02X\n", address);
        return;
    }
    Serial.println("LCD detected=0 (DHT20 and web remain available)");
}

void updateRoomLcd(bool valid, float temp, float rh, bool manual, bool ledOn,
                   bool ready, bool motionActive) {
    if (!roomLcd) return;
    static uint32_t previous = 0;
    static char displayed[2][17] = {};
    const uint32_t now = millis();
    if (now - previous < 1000) return;
    previous = now;
    char rows[2][17];
    if (valid) snprintf(rows[0], sizeof(rows[0]), "T:%.1fC H:%.1f%%", temp, rh);
    else snprintf(rows[0], sizeof(rows[0]), "T:--.-C H:--.-%%");
    snprintf(rows[1], sizeof(rows[1]), "%s L:%s P:%s", manual ? "MAN" : "AUTO",
             ledOn ? "ON" : "OFF", ready ? (motionActive ? "1" : "0") : "--");
    for (uint8_t row = 0; row < 2; ++row) {
        const size_t length = strlen(rows[row]);
        memset(rows[row] + length, ' ', 16 - length);
        rows[row][16] = '\0';
        if (strcmp(rows[row], displayed[row]) == 0) continue;
        roomLcd->setCursor(0, row);
        roomLcd->print(rows[row]);
        memcpy(displayed[row], rows[row], sizeof(rows[row]));
    }
}
