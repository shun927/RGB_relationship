#pragma once
#include <math.h>
#include <stdint.h>
#include "OrbConfig.h"
namespace orb {
struct Motion { bool upsideDown; bool shake; };
class MotionDetector {
public:
    Motion update(float x, float y, float z, uint32_t now) {
        const bool candidate = tilted_ ? z < kTiltExit : z < kTiltEnter;
        if (candidate != candidate_) { candidate_ = candidate; tiltSince_ = now; }
        if (now - tiltSince_ >= kTiltStableMs) tilted_ = candidate_;
        bool shake = false;
        // Optional gate (off by default): accept a shake only right after being upside down.
        if (z < kTiltExit) { upsideSeen_ = true; upsideAt_ = now; }
        const bool gateOpen = !kShakeNeedsUpsideDown || (upsideSeen_ && now-upsideAt_ <= kShakeUpsideGraceMs);
        if (!gateOpen) swings_ = 0;
        mag_ = sqrtf(x*x+y*y+z*z);
        swung_ = 0;
        // A swing = |a| crosses to the other side of 1 g (above kShakeHigh / below kShakeLow).
        // Ringing closer than kShakeSwingGapMs does not count, so a bump gives 1-2 swings.
        const int8_t side = mag_ > kShakeHigh ? 1 : mag_ < kShakeLow ? -1 : 0;
        if (gateOpen && side != 0 && side != side_ && now-lastSwing_ >= kShakeSwingGapMs) {
            side_ = side; lastSwing_ = now; swung_ = side;
            uint8_t kept = 0;   // drop swings older than the window
            for (uint8_t i = 0; i < swings_; ++i) if (now-swingAt_[i] <= kShakeWindowMs) swingAt_[kept++] = swingAt_[i];
            swings_ = kept;
            if (swings_ == kShakeSwings) { for (uint8_t i = 1; i < swings_; ++i) swingAt_[i-1] = swingAt_[i]; --swings_; }
            swingAt_[swings_++] = now;
            if (swings_ >= kShakeSwings && (!cooled_ || now-lastShake_ >= kShakeCooldownMs)) {
                shake = true; lastShake_ = now; cooled_ = true; swings_ = 0;
            }
        }
        return {tilted_, shake};
    }
    // For tuning the shake rule: |a| of the last sample (m/s^2), and the swing it made
    // (+1 above kShakeHigh, -1 below kShakeLow, 0 none) with the count in the window.
    float magnitude() const { return mag_; }
    int8_t swung() const { return swung_; }
    uint8_t swings() const { return swings_; }
private:
    float mag_=0;
    int8_t side_=0, swung_=0;
    bool tilted_=false, candidate_=false, cooled_=false, upsideSeen_=false;
    uint8_t swings_=0;
    uint32_t swingAt_[kShakeSwings]={}, lastSwing_=0, tiltSince_=0, lastShake_=0, upsideAt_=0;
};
}
