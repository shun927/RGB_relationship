#pragma once
#include <stdint.h>
#include "V6PowerPolicy.h"
namespace v6 {
// Provisional thresholds: measure ADC error and loaded final-LED voltage.
constexpr uint32_t kDimMv=3650, kRecoverMv=3750, kSleepMv=3500, kEmergencyMv=3200;
constexpr uint32_t kDimConfirmMs=2000, kLowSleepMs=10000, kDimRampMs=5000;
class BatteryPolicy {
public:
    void update(uint32_t mv, uint32_t usbMv, uint32_t now) {
        if (usbMv >= kUsbPresentMv) {
            // USB power: no dimming or sleep, and start from full brightness
            // again when the cable is removed (2026-10-22 fix).
            low_=dim_=sleep_=recovering_=false; scale_=100; return;
        }
        if (mv <= kEmergencyMv || mv > 4400) { sleep_=true; return; }
        if (mv <= kSleepMv) {
            if (!low_) { low_=true; lowSince_=now; }
            if (now-lowSince_ >= kLowSleepMs) sleep_=true;
        } else low_=false;
        if (mv < kDimMv) {
            if (!dim_) { dim_=true; dimSince_=now; }
            if (now-dimSince_ >= kDimConfirmMs) {
                const uint32_t elapsed=now-dimSince_-kDimConfirmMs;
                const uint32_t reduction=elapsed >= kDimRampMs ? 65 : elapsed*65/kDimRampMs;
                // Only ever darker while dimming: a new dip never flashes back to 100%.
                const uint8_t target=uint8_t(100-reduction);
                if (target < scale_) scale_=target;
            }
            recovering_=false;
        } else if (mv >= kRecoverMv) {
            if (!recovering_) { recovering_=true; recoverSince_=now; }
            if (now-recoverSince_ >= 5000) { scale_=100; dim_=false; }
        } else recovering_=false;
    }
    bool shouldSleep() const { return sleep_; }
    uint8_t scalePercent() const { return scale_; }
private:
    bool low_=false, dim_=false, sleep_=false, recovering_=false;
    uint32_t lowSince_=0, dimSince_=0, recoverSince_=0;
    uint8_t scale_=100;
};
}
