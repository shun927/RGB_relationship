// Tests the production switch controller with simulated hardware. Not a
// measurement of the board, wakeup reliability, output waveform or current.
#include <algorithm>
#include <cassert>
#include <iostream>
#include "V6SwitchPower.h"
#include "V6PixelBuffer.h"
namespace fake {
uint32_t now = 0;
int levels[49] = {};
bool held[49] = {}, deepHold = false, pullup = false, rtcOn = false;
bool failWake = false, failHold = false, runAfterDelay = false;
bool offAfterDelay = false;
int wakePin = -1, wakeLevel = -1, shutdowns = 0;
std::vector<std::string> events;
}
FakeSerial Serial;
FakeESP ESP;
static void shutdown() { ++fake::shutdowns; fake::events.push_back("shutdown"); }
static void reset(bool run, uint32_t now = 0) {
    fake::now = now; fake::levels[4] = run ? LOW : HIGH;
    fake::events.clear(); fake::shutdowns = 0;
    fake::failWake = fake::failHold = fake::runAfterDelay = false;
    fake::offAfterDelay = false;
}
static void expectSleep(v6::SwitchPower &power) {
    bool slept = false;
    try { power.poll(); } catch (fake::Sleep &) { slept = true; }
    assert(slept && fake::shutdowns == 1);
    assert(fake::wakePin == 4 && fake::wakeLevel == 0);
    assert(fake::pullup && fake::rtcOn && fake::deepHold);
    const auto stop = std::find(fake::events.begin(), fake::events.end(), "shutdown");
    for (int pin : {1, 7, 44}) {
        assert(fake::held[pin] && fake::levels[pin] == LOW);
        assert(stop < std::find(fake::events.begin(), fake::events.end(), "hold:" + std::to_string(pin)));
    }
}
int main() {
    reset(false);
    v6::SwitchPower offBoot(shutdown); offBoot.begin();
    fake::now = 39; assert(!offBoot.poll());
    fake::now = 40; expectSleep(offBoot);

    // Wakeup reinitializes held outputs without raising them. Repeat cycles.
    for (int cycle = 0; cycle < 200; ++cycle) {
        reset(true);
        v6::SwitchPower power(shutdown); power.begin();
        assert(!fake::deepHold);
        for (int pin : {1, 7, 44}) {
            assert(!fake::held[pin] && fake::levels[pin] == LOW);
            assert(std::find(fake::events.begin(), fake::events.end(), "low:" + std::to_string(pin)) <
                   std::find(fake::events.begin(), fake::events.end(), "release:" + std::to_string(pin)));
        }
        assert(!power.poll()); fake::now = 40; assert(power.poll());
        fake::levels[4] = HIGH; assert(!power.poll());
        fake::now = 79; assert(!power.poll());
        fake::now = 80; expectSleep(power);
    }

    reset(true, UINT32_MAX - 15);
    v6::SwitchPower rollover(shutdown); rollover.begin();
    fake::now = 23; assert(!rollover.poll());
    fake::now = 24; assert(rollover.poll());

    reset(true); v6::SwitchPower bounce(shutdown); bounce.begin();
    fake::now = 40; assert(bounce.poll());
    fake::levels[4] = HIGH; assert(!bounce.poll());
    fake::now = 45; fake::levels[4] = LOW; assert(!bounce.poll());
    fake::now = 84; assert(!bounce.poll());
    fake::now = 85; assert(bounce.poll() && fake::shutdowns == 0);

    // Invalid wakeup/hold setup cannot return into the application while OFF.
    for (bool holdFailure : {false, true}) {
        reset(false); v6::SwitchPower bad(shutdown); bad.begin();
        fake::failWake = !holdFailure; fake::failHold = holdFailure;
        fake::runAfterDelay = true; fake::now = 40;
        bool restarted = false;
        try { bad.poll(); } catch (fake::Restart &) { restarted = true; }
        assert(restarted && fake::shutdowns == 1);
        for (int pin : {1, 7, 44}) assert(fake::levels[pin] == LOW);
    }

    TwoWire bus;
#if defined(IMU_LSM6DS3TR_C)
    bus.registers[0x0F] = 0x6A;
    bus.registers[0x10] = 0x4C; bus.registers[0x11] = 0x48;
    assert(v6::powerDownImu(bus));
    assert(bus.registers[0x10] == 0x0C && bus.registers[0x11] == 0x08 && bus.writes == 2);
    bus.registers[0x0F] = 0x68; bus.writes = 0;
    assert(!v6::powerDownImu(bus) && bus.writes == 0);
    bus.registers[0x0F] = 0x6A; bus.failWrite = true;
    assert(!v6::powerDownImu(bus));
    bus.failWrite = false; bus.ignoreWrite = true; bus.registers[0x10] = 0x4C;
    assert(!v6::powerDownImu(bus));
    bus.absent = true; assert(!v6::powerDownImu(bus));
#else
    bus.registers[0x75] = 0x68;
    bus.registers[0x6B] = 0xA9; // CYCLE/reset stale bits must not survive OFF.
    assert(v6::powerDownImu(bus));
    assert(bus.address == 0x68 && bus.lastRequestAddress == 0x68);
    assert(bus.registers[0x6B] == 0x49 && bus.writes == 1);
    // Correct identification is required before writing power registers.
    bus.registers[0x75] = 0x70; bus.writes = 0;
    assert(!v6::powerDownImu(bus) && bus.writes == 0);
    bus.registers[0x75] = 0x68; bus.failWrite = true;
    assert(!v6::powerDownImu(bus));
    bus.failWrite = false; bus.ignoreWrite = true; bus.registers[0x6B] = 0x09;
    assert(!v6::powerDownImu(bus));
    bus.absent = true; assert(!v6::powerDownImu(bus));
#endif
    V6PixelBuffer pixels;
    assert(pixels.numPixels() == 8);
    pixels.setPixelColor(0, pixels.Color(255, 128, 64));
    assert(pixels.getPixels()[0] == 128 && pixels.getPixels()[1] == 255 && pixels.getPixels()[2] == 64);
    pixels.setBrightness(100);
    pixels.setPixelColor(7, pixels.Color(255, 0, 0));
    assert(pixels.getPixels()[21] == 0 && pixels.getPixels()[22] == 100 && pixels.getPixels()[23] == 0);
    pixels.setPixelColor(8, 0xFFFFFF); // Bounds check must leave pixel 7 intact.
    assert(pixels.getPixels()[22] == 100);
    pixels.setBrightness(0); pixels.setPixelColor(7, 0xFFFFFF);
    assert(pixels.getPixels()[21] == 0 && pixels.getPixels()[22] == 0 && pixels.getPixels()[23] == 0);
    // Low battery while RUN is LOW waits for OFF=HIGH, never immediately wakes.
    reset(true); v6::SwitchPower lowBattery(shutdown); lowBattery.begin();
    bool lowSlept=false;
    try { lowBattery.sleepForBattery(); } catch (fake::Sleep &) { lowSlept=true; }
    assert(lowSlept && fake::wakeLevel==HIGH && v6::batteryWaitOff==1);
    // An unexpected wake while still RUN simply sleeps waiting for OFF again.
    reset(true); v6::SwitchPower stillRun(shutdown);
    try { stillRun.begin(); assert(false); } catch (fake::Sleep &) {}
    assert(fake::wakeLevel==HIGH && v6::batteryWaitOff==1);
    // OFF wake arms the second stage, which waits for RUN=LOW.
    reset(false); v6::SwitchPower offAfterLow(shutdown);
    try { offAfterLow.begin(); assert(false); } catch (fake::Sleep &) {}
    assert(fake::wakeLevel==LOW && v6::batteryWaitOff==0);
    reset(true); v6::SwitchPower replacedBattery(shutdown); replacedBattery.begin();
    fake::now+=40; assert(replacedBattery.poll());
    // A failed HIGH wake configuration also keeps outputs off until OFF is seen.
    reset(true); v6::SwitchPower failedBatteryWake(shutdown); failedBatteryWake.begin();
    fake::failWake=true; fake::offAfterDelay=true;
    bool restarted=false;
    try { failedBatteryWake.sleepForBattery(); } catch (fake::Restart &) { restarted=true; }
    assert(restarted && v6::batteryWaitOff==1);
    for (int pin : {1,7,44}) assert(fake::held[pin] && fake::levels[pin]==LOW);
    std::cout << "PASS: OFF boot, 200 wake cycles, holds, bounce, errors, IMU, battery OFF->RUN wake\n";
}
