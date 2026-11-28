#pragma once
#include <stdint.h>

#ifndef ORB_ID
#define ORB_ID 0
#endif
static_assert(ORB_ID >= 0 && ORB_ID <= 2, "ORB_ID must be 0 (red), 1 (green), or 2 (blue)");

namespace orb {
constexpr uint32_t kPourMs = 5000;
constexpr uint32_t kResetMs = 3000;
constexpr uint32_t kSendMs = 500;
constexpr uint32_t kReceiveGapMs = 750;
constexpr uint32_t kMixFadeMs = 180;
// LED light level, % of the full WS2812B drive (255). Changed with the command
// "light <percent>" (USB serial or BLE) and kept in flash. 39 % = the fixed
// level used until 2026-10-27 (100/255). Battery dimming still applies on top.
constexpr uint8_t kLightDefault = 39, kLightMin = 5, kLightMax = 100;
constexpr float kTiltEnter = -8.0f;
constexpr float kTiltExit = -6.0f;
constexpr uint32_t kTiltStableMs = 200;
// Shake = kShakeSwings swings within kShakeWindowMs. A swing is |a| crossing to the
// other side of 1 g: above kShakeHigh, then below kShakeLow, and so on, at least
// kShakeSwingGapMs apart. Raw x y z recorded 2026-10-24 on the green central board
// (validation/motion/green-20261024-0200.csv): a natural shake swings 7-8 times per
// second (|a| 1..34), a slow large one 5; a bump, set-down, tap or carry gives 0-2.
// This rule fired 5/5 shakes (0.34-0.58 s) and 0/9 others. The 2026-10-23 rule
// (3 sample-to-sample steps > 16) missed natural shakes: they change only ~10 per 20 ms.
// Re-check with the orb assembled.
constexpr float kShakeHigh = 16.0f;
constexpr float kShakeLow = 5.0f;
constexpr uint8_t kShakeSwings = 4;
constexpr uint32_t kShakeSwingGapMs = 100;
constexpr uint32_t kShakeWindowMs = 1000;
constexpr uint32_t kShakeCooldownMs = 1000;
// Reset gesture = shake, in any orientation (user rule 2026-10-22: upside down
// is the giving mode, shaking returns to the base colour). If bumps still reset
// the colour on the real orb, raise kShakeSwings; if shakes are missed, lower
// kShakeHigh or raise kShakeLow. Setting
// kShakeNeedsUpsideDown=true would accept a shake only while upside down
// (within kShakeUpsideGraceMs); it is off by default.
constexpr bool kShakeNeedsUpsideDown = false;
constexpr uint32_t kShakeUpsideGraceMs = 400;

// IR range (hardware is fixed, so range is tuned in software). The TSOP38238
// responds less to a lower carrier duty and to a carrier away from 38 kHz.
// Changed values are kept in flash (serial command "ir <duty%> [carrierHz]").
// 2026-10-24, three orbs, no shell, 10 cm apart vs 30 cm (validation/bringup/exchange.md):
// 33 % and 20 % still delivered 80-100 % at 30 cm; 10 % gave 100 % at 10 cm and
// 10 % at 30 cm, the chosen "only when close" range. Re-check with the shell on.
constexpr uint8_t kIrDutyDefault = 10, kIrDutyMin = 1, kIrDutyMax = 50;
constexpr uint32_t kIrCarrierDefault = 38000, kIrCarrierMin = 30000, kIrCarrierMax = 46000;

// GY521 mounting: +1 when the upright orb reads z = +9.8 m/s^2 (chip facing up),
// -1 if the module ends up mounted the other way. Override with -DORB_IMU_Z_SIGN=-1.
#ifndef ORB_IMU_Z_SIGN
#define ORB_IMU_Z_SIGN 1
#endif
static_assert(ORB_IMU_Z_SIGN == 1 || ORB_IMU_Z_SIGN == -1, "ORB_IMU_Z_SIGN must be 1 or -1");
constexpr float kImuZSign = ORB_IMU_Z_SIGN;

// The displayed colour survives OFF and battery sleep (saved to flash at OFF,
// before sleep, and at most this often while running if it changed).
constexpr uint32_t kSaveColorMinMs = 30000;
}
