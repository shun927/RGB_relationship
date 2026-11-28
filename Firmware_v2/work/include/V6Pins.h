#pragma once
#include <stdint.h>

// Central RevG, normal XIAO ESP32-S3. Keep aligned with U1 PCB pads.
namespace v6 {
constexpr uint8_t kRunPin = 4;       // D3, RTC wakeup, RUN = connected to GND
constexpr uint8_t kEnablePin = 44;   // D7, external 4.7k pull-down
constexpr uint8_t kBatteryPin = 2;   // D1, VBAT / 2
constexpr uint8_t kUsbPin = 9;       // D10, USB VBUS / 2
constexpr uint8_t kDataPin = 7;      // D8, eight NeoPixels
constexpr uint8_t kIrTxPin = 1;      // D0, IR LED through 2k
constexpr uint8_t kIrRxPin = 8;      // D9, TSOP38238 active-low output
constexpr uint8_t kSdaPin = 5;
constexpr uint8_t kSclPin = 6;
}
