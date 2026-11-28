#pragma once
#include <stdint.h>

// Rev C thresholds are conservative initial values; calibrate against the
// loaded voltage at the final LED before releasing hardware.
namespace v6 {
constexpr uint32_t kStopMv = 3500;
constexpr uint32_t kRestartMv = 3700;
constexpr uint32_t kUsbPresentMv = 3000;
constexpr uint32_t kZeroHighNs = 300;
constexpr uint32_t kZeroLowNs = 950;
constexpr uint32_t kOneHighNs = 650;
constexpr uint32_t kOneLowNs = 600;
constexpr uint32_t kLatchUs = 300;

constexpr bool allowLeds(bool wasOn, bool run, uint32_t batteryMv,
                      uint32_t usbMv) {
    return run && usbMv < kUsbPresentMv && batteryMv <= 4400 &&
           batteryMv >= (wasOn ? kStopMv + 1 : kRestartMv);
}
}  // namespace v6
