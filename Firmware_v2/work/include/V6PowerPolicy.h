#pragma once
#include <stdint.h>

// Rev C thresholds are conservative initial values; calibrate against the
// loaded voltage at the final LED before releasing hardware.
namespace v6 {
constexpr uint32_t kStopMv = 3500;
constexpr uint32_t kRestartMv = 3700;
constexpr uint32_t kUsbPresentMv = 3000;
// Akizuki WS2812B-V6 V1.5 p4 requires TDATA > 1.25us.
// Use 1.30us per bit, with each pulse an exact 25ns RMT clock multiple.
constexpr uint32_t kZeroHighNs = 325;
constexpr uint32_t kZeroLowNs = 975;
constexpr uint32_t kOneHighNs = 650;
constexpr uint32_t kOneLowNs = 650;
constexpr uint32_t kLatchUs = 300;

constexpr bool allowLeds(bool wasOn, bool run, uint32_t batteryMv,
                      uint32_t usbMv) {
    return run && usbMv < kUsbPresentMv && batteryMv <= 4400 &&
           batteryMv >= (wasOn ? kStopMv + 1 : kRestartMv);
}
// Low-voltage latch: only a cut caused by the battery itself requires the
// 3.7V restart level. Other short power-offs (switch bounce, an IMU read
// error, start-up) may re-enable the rail as soon as the cell is above 3.5V.
constexpr bool nextLowLatch(bool latched, uint32_t batteryMv) {
    return batteryMv <= kStopMv ? true : (batteryMv >= kRestartMv ? false : latched);
}
constexpr bool allowLedsLatched(bool lowLatched, bool run, uint32_t batteryMv,
                                uint32_t usbMv) {
    return allowLeds(!lowLatched, run, batteryMv, usbMv);
}
}  // namespace v6
