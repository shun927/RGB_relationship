#pragma once
#include "driver/gpio.h"
constexpr int ESP_SLEEP_WAKEUP_ALL = 0;
constexpr int ESP_PD_DOMAIN_RTC_PERIPH = 0;
constexpr int ESP_PD_OPTION_ON = 1;
inline int esp_sleep_disable_wakeup_source(int) { return ESP_OK; }
inline int esp_sleep_pd_config(int, int option) { fake::rtcOn = option == ESP_PD_OPTION_ON; return ESP_OK; }
inline int esp_sleep_enable_ext0_wakeup(gpio_num_t pin, int level) {
    fake::wakePin = pin; fake::wakeLevel = level;
    return fake::failWake ? -1 : ESP_OK;
}
[[noreturn]] inline void esp_deep_sleep_start() {
    fake::events.push_back("sleep");
    throw fake::Sleep{};
}
