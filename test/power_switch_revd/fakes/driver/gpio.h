#pragma once
#include <Arduino.h>
using gpio_num_t = int;
constexpr int ESP_OK = 0;
inline int gpio_hold_en(gpio_num_t p) {
    if (fake::failHold) return -1;
    fake::held[p] = true;
    fake::events.push_back("hold:" + std::to_string(p));
    return ESP_OK;
}
inline int gpio_hold_dis(gpio_num_t p) {
    fake::held[p] = false;
    fake::events.push_back("release:" + std::to_string(p));
    return ESP_OK;
}
inline void gpio_deep_sleep_hold_en() { fake::deepHold = true; }
inline void gpio_deep_sleep_hold_dis() { fake::deepHold = false; }
