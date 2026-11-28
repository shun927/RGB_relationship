#pragma once
#include <stdint.h>
namespace v6 {
// Per-unit ADC calibration (2026-10-22): measured = raw ADC estimate + offset.
// The offset is set once per orb from a tester reading ("cal <mV>").
constexpr int32_t kCalLimitMv = 300;
inline uint32_t applyOffset(uint32_t rawMv, int32_t offsetMv) {
    const int64_t v = int64_t(rawMv) + offsetMv;
    return v < 0 ? 0 : uint32_t(v);
}
// Offset that makes the raw reading equal the tester value; false if implausible.
inline bool offsetFor(uint32_t rawMv, uint32_t testerMv, int32_t &offsetMv) {
    if (testerMv < 3000 || testerMv > 4400 || rawMv == 0) return false;
    const int32_t o = int32_t(testerMv) - int32_t(rawMv);
    if (o > kCalLimitMv || o < -kCalLimitMv) return false;
    offsetMv = o; return true;
}
// Approximate remaining charge of a 1-cell LiPo (EEMB LP103454) from the
// measured cell voltage, for display only (BLE battery level). The voltage is
// read with the LEDs lit, so it is slightly below the resting voltage; 0 %
// matches the 3.5 V level at which the orb goes to battery sleep. Accuracy is
// about +/-10 %, plus the ADC error of each unit (measure with a tester).
inline uint8_t percentFromMv(uint32_t mv) {
    static const uint16_t kMv[]  = {3500, 3620, 3670, 3700, 3730, 3770, 3810, 3870, 3950, 4050, 4150};
    static const uint8_t  kPct[] = {   0,   10,   20,   30,   40,   50,   60,   70,   80,   90,  100};
    constexpr int n = sizeof(kMv) / sizeof(kMv[0]);
    if (mv <= kMv[0]) return 0;
    if (mv >= kMv[n - 1]) return 100;
    for (int i = 1; i < n; ++i) {
        if (mv <= kMv[i]) {
            const uint32_t span = kMv[i] - kMv[i - 1];
            return uint8_t(kPct[i - 1] + (mv - kMv[i - 1]) * (kPct[i] - kPct[i - 1]) / span);
        }
    }
    return 100;
}
}
