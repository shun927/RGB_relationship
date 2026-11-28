#pragma once
// BLE status for a phone (iPhone: nRF Connect or LightBlue). 2026-10-22.
// - Standard Battery Service 0x180F / Battery Level 0x2A19 (percent, read + notify).
// - "RGB Orb" service: Status (text, read + notify) and Command (text, write).
//   Command accepts the same text as USB serial: "ir", "ir <duty%> [Hz]", "status", "forget".
// Writes are open (no pairing): anyone nearby with a BLE app could change the IR
// setting. Build with -DORB_BLE=0 to remove BLE entirely.
#ifndef ORB_BLE
#define ORB_BLE 1
#endif
#if ORB_BLE
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include "freertos/FreeRTOS.h"

namespace orbble {
constexpr const char *kService = "7d3c0001-6b2a-4f3e-9a1d-52b0c0ffee01";
constexpr const char *kStatus  = "7d3c0002-6b2a-4f3e-9a1d-52b0c0ffee01";
constexpr const char *kCommand = "7d3c0003-6b2a-4f3e-9a1d-52b0c0ffee01";

inline portMUX_TYPE &mux() { static portMUX_TYPE m = portMUX_INITIALIZER_UNLOCKED; return m; }
inline char *pending() { static char buf[48] = {0}; return buf; }
inline bool &hasPending() { static bool v = false; return v; }
inline bool &connected() { static bool v = false; return v; }
inline bool &running() { static bool v = false; return v; }
inline BLECharacteristic *&battery() { static BLECharacteristic *c = nullptr; return c; }
inline BLECharacteristic *&status() { static BLECharacteristic *c = nullptr; return c; }

// Writes arrive on the BLE task: copy the text and let loop() run it.
class CommandCallbacks : public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *c) override {
        String v = c->getValue();
        portENTER_CRITICAL(&mux());
        size_t n = 0;
        for (; n < v.length() && n < 47; ++n) {
            const char ch = v[n];
            if (ch == '\r' || ch == '\n') break;
            pending()[n] = ch;
        }
        pending()[n] = 0;
        hasPending() = n > 0;
        portEXIT_CRITICAL(&mux());
    }
};
class ServerCallbacks : public BLEServerCallbacks {
    void onConnect(BLEServer *) override { connected() = true; }
    void onDisconnect(BLEServer *s) override { connected() = false; if (running()) s->startAdvertising(); }
};

inline bool begin(const char *name) {
    BLEDevice::init(name);
    BLEServer *server = BLEDevice::createServer();
    if (!server) return false;
    server->setCallbacks(new ServerCallbacks());
    BLEService *bas = server->createService(BLEUUID((uint16_t)0x180F));
    battery() = bas->createCharacteristic(BLEUUID((uint16_t)0x2A19),
        BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
    battery()->addDescriptor(new BLE2902());
    uint8_t zero = 0; battery()->setValue(&zero, 1);
    BLEService *svc = server->createService(kService);
    status() = svc->createCharacteristic(kStatus,
        BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
    status()->addDescriptor(new BLE2902());
    status()->setValue("starting");
    BLECharacteristic *cmd = svc->createCharacteristic(kCommand,
        BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
    cmd->setCallbacks(new CommandCallbacks());
    bas->start(); svc->start();
    BLEAdvertising *adv = BLEDevice::getAdvertising();
    // Build the packets explicitly so phones always see the name (iOS showed "N/A"
    // with the library defaults). Advertising: flags + name + Battery Service.
    BLEAdvertisementData advData;
    advData.setFlags(0x06);                                   // LE General Discoverable, BR/EDR not supported
    advData.setName(name);
    advData.setCompleteServices(BLEUUID((uint16_t)0x180F));
    adv->setAdvertisementData(advData);
    BLEAdvertisementData scanData;                            // scan response: the RGB Orb service
    scanData.setCompleteServices(BLEUUID(kService));
    adv->setScanResponseData(scanData);
    adv->setMinInterval(800);   // 0.5 s (units of 0.625 ms): low average current
    adv->setMaxInterval(1600);  // 1.0 s
    running() = true;
    return adv->start();
}
inline bool takeCommand(char *out, size_t size) {
    if (!running() || !hasPending()) return false;
    portENTER_CRITICAL(&mux());
    size_t n = 0;
    for (; n + 1 < size && pending()[n]; ++n) out[n] = pending()[n];
    out[n] = 0; hasPending() = false;
    portEXIT_CRITICAL(&mux());
    return n > 0;
}
inline void publish(uint8_t percent, const char *text) {
    if (!running()) return;
    battery()->setValue(&percent, 1);
    status()->setValue(text);
    if (connected()) { battery()->notify(); status()->notify(); }
}
inline void end() {
    if (!running()) return;
    running() = false;
    BLEDevice::deinit(false);
}
}
#endif
