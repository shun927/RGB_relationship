#ifdef POWER_SWITCH_BENCH
#include <Arduino.h>
#include <Wire.h>
#include "V6SwitchPower.h"

// Bare XIAO + SW1 first. Do not connect the eight-LED chain in this test.
// GPIO44 is a 3.3V logic test output, never a supply for the LEDs.
RTC_DATA_ATTR uint32_t benchBootCount = 0;
static uint32_t lastPrint = 0;

static void stopForBench() {
    digitalWrite(v6::kEnablePin, LOW);
    const bool imuStopped = v6::powerDownImu(Wire);
    Serial.printf("OFF: IMU readback %s (bare XIAO: ABSENT is expected)\n",
                  imuStopped ? "OK" : "FAILED/ABSENT");
    Wire.end();
    pinMode(v6::kSdaPin, INPUT);
    pinMode(v6::kSclPin, INPUT);
    Serial.println("OFF: GPIO44/7/1 LOW, going to deep sleep; RUN wakes GPIO4");
}
static v6::SwitchPower power(stopForBench);

void setup() {
    power.begin();
    Wire.begin(v6::kSdaPin, v6::kSclPin);
    Wire.setTimeOut(25);
    Serial.begin(115200);
    const uint32_t start = millis();
    while (uint32_t(millis() - start) < 1000 || !power.poll()) {
        power.poll();
        delay(1);
    }
    ++benchBootCount;
    Serial.printf("RUN: boot=%lu, ext0_wake=%s; GPIO44 is a logic probe only\n",
                  static_cast<unsigned long>(benchBootCount),
                  esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT0 ? "YES" : "NO");
}

void loop() {
    if (!power.poll()) {
        digitalWrite(v6::kEnablePin, LOW);
        delay(1);
        return;
    }
    digitalWrite(v6::kEnablePin, HIGH);
    if (uint32_t(millis() - lastPrint) >= 1000) {
        Serial.printf("RUN: GPIO4=%d, GPIO44=%d, boot=%lu\n",
                      digitalRead(v6::kRunPin), digitalRead(v6::kEnablePin),
                      static_cast<unsigned long>(benchBootCount));
        lastPrint = millis();
    }
    delay(1);
}
#endif
