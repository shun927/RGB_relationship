#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <initializer_list>
#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "esp_sleep.h"
#include "V6Pins.h"

#if defined(ESP32) && (!defined(ARDUINO_USB_CDC_ON_BOOT) || ARDUINO_USB_CDC_ON_BOOT != 1)
#error "GPIO44 controls LED power. Enable USB CDC so Serial cannot configure UART0 RX on GPIO44."
#endif

namespace v6 {
#if defined(ESP32)
RTC_DATA_ATTR static uint32_t batteryWaitOff = 0;
#else
static uint32_t batteryWaitOff = 0;
#endif
// No sensor object is required: OFF at boot also shuts down an already-powered
// IMU after a reset. Check the device ID before writing its power registers.
#if defined(IMU_LSM6DS3TR_C)
constexpr uint8_t kImuAddress = 0x6A;
#else
constexpr uint8_t kImuAddress = 0x68; // GY-521 AD0 is tied to GND.
#endif
inline bool readImuRegister(TwoWire &bus, uint8_t reg, uint8_t &value) {
    bus.beginTransmission(kImuAddress);
    bus.write(reg);
    if (bus.endTransmission(false) != 0 ||
        bus.requestFrom(kImuAddress, uint8_t(1)) != 1) return false;
    value = bus.read();
    return true;
}

inline bool powerDownImu(TwoWire &bus) {
    uint8_t id = 0;
#if defined(IMU_LSM6DS3TR_C)
    if (!readImuRegister(bus, 0x0F, id) || id != 0x6A) return false;
    bool ok = true;
    for (uint8_t reg : {uint8_t(0x10), uint8_t(0x11)}) {
        uint8_t value = 0;
        if (!readImuRegister(bus, reg, value)) { ok = false; continue; }
        bus.beginTransmission(kImuAddress);
        bus.write(reg);
        bus.write(uint8_t(value & 0x0F)); // ODR[7:4] = 0000: power-down
        const bool written = bus.endTransmission() == 0;
        const bool readBack = readImuRegister(bus, reg, value);
        ok = written && readBack && (value & 0xF0) == 0 && ok;
    }
    return ok;
#else
    // MPU6050 WHO_AM_I does not include the AD0 address-selection bit.
    if (!readImuRegister(bus, 0x75, id) || id != 0x68) return false;
    uint8_t value = 0;
    if (!readImuRegister(bus, 0x6B, value)) return false;
    // SLEEP=1, CYCLE=0. Preserve clock/temp fields and never issue DEVICE_RESET.
    const uint8_t sleeping = uint8_t((value & 0x1F) | 0x40);
    bus.beginTransmission(kImuAddress);
    bus.write(uint8_t(0x6B));
    bus.write(sleeping);
    if (bus.endTransmission() != 0) return false;
    return readImuRegister(bus, 0x6B, value) &&
           (value & 0xE0) == 0x40 && (value & 0x1F) == (sleeping & 0x1F);
#endif
}

class SwitchPower {
public:
    explicit SwitchPower(void (*shutdown)()) : shutdown_(shutdown) {}

    void begin() {
        // Set the desired low state before releasing holds from deep sleep.
        for (uint8_t pin : {kIrTxPin, kDataPin, kEnablePin}) {
            if (pin != kEnablePin) rtc_gpio_deinit(static_cast<gpio_num_t>(pin));
            // Arduino-ESP32 3.x ignores digitalWrite() before pinMode(); the
            // held pins stay LOW until gpio_hold_dis() below either way.
            pinMode(pin, OUTPUT);
            digitalWrite(pin, LOW);
        }
        gpio_deep_sleep_hold_dis();
        for (uint8_t pin : {kIrTxPin, kDataPin, kEnablePin})
            gpio_hold_dis(static_cast<gpio_num_t>(pin));
        rtc_gpio_deinit(static_cast<gpio_num_t>(kRunPin));
        pinMode(kRunPin, INPUT_PULLUP);
        if (batteryWaitOff) {
            // Battery sleep wakes first on OFF, never on the existing RUN level.
            if (digitalRead(kRunPin) == HIGH) {
                delay(kDebounceMs);
                if (digitalRead(kRunPin) == HIGH) {
                    batteryWaitOff = 0;
                    enterSleep(LOW);
                }
            }
            enterSleep(HIGH);
        }
        candidateRun_ = digitalRead(kRunPin) == LOW;
        since_ = millis();
        acceptedRun_ = false;
    }

    // Raw OFF immediately blocks application work. Stable OFF enters sleep;
    // stable ON is needed at every boot, including contact bounce on wakeup.
    bool poll() {
        const bool rawRun = digitalRead(kRunPin) == LOW;
        const uint32_t now = millis();
        if (rawRun != candidateRun_) {
            candidateRun_ = rawRun;
            since_ = now;
        }
        if (!rawRun) acceptedRun_ = false;
        if (uint32_t(now - since_) >= kDebounceMs) {
            if (!rawRun) enterOff();
            acceptedRun_ = true;
        }
        return rawRun && acceptedRun_;
    }

    [[noreturn]] void sleepForBattery() {
        batteryWaitOff = 1;
        enterSleep(HIGH); // wait for OFF before waiting for the next RUN
    }

private:
    static constexpr uint32_t kDebounceMs = 40;
    void (*shutdown_)();
    bool candidateRun_ = false;
    bool acceptedRun_ = false;
    uint32_t since_ = 0;

    [[noreturn]] void enterOff() {
        batteryWaitOff = 0;
        enterSleep(LOW);
    }
    [[noreturn]] void enterSleep(int wakeLevel) {
        shutdown_(); // Stop RMT and power down IMU before taking over GPIOs.
        bool ok = true;
        for (uint8_t pin : {kIrTxPin, kDataPin, kEnablePin}) {
            digitalWrite(pin, LOW);
            pinMode(pin, OUTPUT);
            ok = gpio_hold_en(static_cast<gpio_num_t>(pin)) == ESP_OK && ok;
        }
        gpio_deep_sleep_hold_en();
        const gpio_num_t sw = static_cast<gpio_num_t>(kRunPin);
        ok = esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL) == ESP_OK && ok;
        ok = rtc_gpio_init(sw) == ESP_OK && ok;
        ok = rtc_gpio_set_direction(sw, RTC_GPIO_MODE_INPUT_ONLY) == ESP_OK && ok;
        ok = rtc_gpio_pulldown_dis(sw) == ESP_OK && ok;
        ok = rtc_gpio_pullup_en(sw) == ESP_OK && ok;
        // The internal pull-up must remain active while SW1 is open (OFF).
        ok = esp_sleep_pd_config(ESP_PD_DOMAIN_RTC_PERIPH, ESP_PD_OPTION_ON) == ESP_OK && ok;
        ok = esp_sleep_enable_ext0_wakeup(sw, wakeLevel) == ESP_OK && ok;
        if (ok) esp_deep_sleep_start();

        // A wakeup/hold API error must not resume normal operation in OFF.
        Serial.println("ERROR: sleep configuration failed; outputs remain off");
        while (rtc_gpio_get_level(sw) != wakeLevel) delay(10);
        ESP.restart();
        while (true) delay(10);
    }
};
}
