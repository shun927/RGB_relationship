#pragma once
#include <Arduino.h>
#include "V6PixelBuffer.h"
#include "driver/rmt.h"
#include "V6PowerPolicy.h"
#include "V6Pins.h"

// Rev D: LED rail is switched cell voltage, never the XIAO 3V3 output.
// Keep channel 0 for IR TX and 4 for IR RX. No Adafruit show() on this rail.
class V6LedDriver {
public:
    void suspend() { powerOff(); }
    void end() {
        if (installed_) {
            rmt_tx_stop(kChannel);
            rmt_driver_uninstall(kChannel);
            installed_ = false;
        }
        ready_ = false;
        pinMode(kDataPin, OUTPUT);
        digitalWrite(kDataPin, LOW);
        powerOff();
    }
    bool begin() {
        pinMode(kEnablePin, OUTPUT);
        digitalWrite(kEnablePin, LOW);
        pinMode(kRunPin, INPUT_PULLUP);
        pinMode(kBatteryPin, INPUT);
        pinMode(kUsbPin, INPUT);
        analogSetPinAttenuation(kBatteryPin, ADC_11db);
        analogSetPinAttenuation(kUsbPin, ADC_11db);
        delay(25); // Settle the battery divider's 50k / 100nF filter after startup.
        pinMode(kDataPin, OUTPUT);
        digitalWrite(kDataPin, LOW);
        rmt_config_t cfg = RMT_DEFAULT_CONFIG_TX(
            static_cast<gpio_num_t>(kDataPin), kChannel);
        cfg.clk_div = 2;
        cfg.mem_block_num = 1;
        cfg.tx_config.carrier_en = false;
        cfg.tx_config.idle_output_en = true;
        cfg.tx_config.idle_level = RMT_IDLE_LEVEL_LOW;
        if (rmt_config(&cfg) != ESP_OK ||
            rmt_driver_install(kChannel, 0, 0) != ESP_OK) return false;
        installed_ = true;
        uint32_t hz = 0;
        // Refuse a clock that would put the specified waveform outside V6
        // limits. Current ESP32-S3 build uses an 80MHz APB / 2 = 40MHz.
        if (rmt_get_counter_clock(kChannel, &hz) != ESP_OK || hz != 40000000) {
            rmt_driver_uninstall(kChannel);
            installed_ = false;
            return false;
        }
        ready_ = true;
        lastPoll_ = millis() - kPollMs;
        return true;
    }

    void show(V6PixelBuffer &pixels) {
        if (!ready_) return;
        const uint32_t now = millis();
        // OFF and USB are checked on every update; battery measurement is
        // averaged and rate limited. This also works inside the IMU error loop.
        if (now - lastPoll_ >= kPollMs) {
            batteryMv_ = dividerMv(kBatteryPin);
            usbMv_ = dividerMv(kUsbPin);
            lastPoll_ = now;
        }
        if (digitalRead(kRunPin) != LOW ||
            v6::allowLeds(powered_, true, batteryMv_, usbMv_) == false) {
            powerOff();
            return;
        }
        if (!powered_) {
            digitalWrite(kEnablePin, HIGH);
            powered_ = true;
            delay(5);  // Charge the central LED rail capacitor.
        }
        if (!transmit(pixels.getPixels(), pixels.numPixels() * 3)) {
            powerOff();
            ready_ = false;
        }
    }

private:
    static constexpr uint8_t kEnablePin = v6::kEnablePin;
    static constexpr uint8_t kRunPin = v6::kRunPin;
    static constexpr uint8_t kBatteryPin = v6::kBatteryPin;
    static constexpr uint8_t kUsbPin = v6::kUsbPin;
    static constexpr uint8_t kDataPin = v6::kDataPin;
    static constexpr uint32_t kPollMs = 50;
    static constexpr rmt_channel_t kChannel = RMT_CHANNEL_1;
    static_assert(NUM_LEDS == 8, "V6 Rev D is an eight-LED assembly");
    rmt_item32_t items_[NUM_LEDS * 24] = {};
    bool ready_ = false;
    bool installed_ = false;
    bool powered_ = false;
    uint32_t batteryMv_ = 0;
    uint32_t usbMv_ = 0;
    uint32_t lastPoll_ = 0;

    static uint32_t dividerMv(uint8_t pin) {
        (void)analogReadMilliVolts(pin); // Discard first sample after channel change.
        uint32_t sum = 0;
        for (int i = 0; i < 8; ++i) sum += analogReadMilliVolts(pin);
        return (sum + 2) / 4; // Average x 2 for the 100k/100k divider.
    }
    void powerOff() {
        // RMT idle is LOW, including between frames. Cut the rail without
        // transmitting to an unpowered LED, avoiding phantom power via DIN.
        digitalWrite(kEnablePin, LOW);
        powered_ = false;
    }
    bool transmit(const uint8_t *grb, size_t bytes) {
        if (!powered_ || grb == nullptr || bytes != NUM_LEDS * 3) return false;
        size_t n = 0;
        for (size_t i = 0; i < bytes; ++i) {
            for (uint8_t mask = 0x80; mask; mask >>= 1) {
                auto &item = items_[n++];
                const bool one = (grb[i] & mask) != 0;
                item.level0 = 1;
                item.duration0 = (one ? v6::kOneHighNs : v6::kZeroHighNs) / 25;
                item.level1 = 0;
                item.duration1 = (one ? v6::kOneLowNs : v6::kZeroLowNs) / 25;
            }
        }
        const bool ok = rmt_write_items(kChannel, items_, n, true) == ESP_OK;
        delayMicroseconds(v6::kLatchUs);
        return ok;
    }
};
