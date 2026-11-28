#pragma once
#include <stdint.h>
#include <string>
#include <vector>
#include <stdexcept>
#include <initializer_list>
#define LOW 0
#define HIGH 1
#define OUTPUT 1
#define INPUT_PULLUP 2
namespace fake {
struct Sleep {};
struct Restart {};
extern uint32_t now;
extern int levels[49];
extern bool held[49], deepHold, pullup, rtcOn, failWake, failHold;
extern bool runAfterDelay;
extern bool offAfterDelay;
extern int wakePin, wakeLevel, shutdowns;
extern std::vector<std::string> events;
}
inline uint32_t millis() { return fake::now; }
inline int digitalRead(uint8_t p) { return fake::levels[p]; }
inline void digitalWrite(uint8_t p, int v) {
    fake::levels[p] = v;
    fake::events.push_back("low:" + std::to_string(p));
}
inline void pinMode(uint8_t, int) {}
inline void delay(uint32_t ms) {
    fake::now += ms;
    if (fake::runAfterDelay) fake::levels[4] = LOW;
    if (fake::offAfterDelay) fake::levels[4] = HIGH;
}
struct FakeSerial { void println(const char *) {} };
extern FakeSerial Serial;
struct FakeESP { [[noreturn]] void restart() { throw fake::Restart{}; } };
extern FakeESP ESP;
