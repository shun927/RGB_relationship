#pragma once
#include "gpio.h"
constexpr int RTC_GPIO_MODE_INPUT_ONLY = 0;
inline int rtc_gpio_deinit(gpio_num_t) { return ESP_OK; }
inline int rtc_gpio_init(gpio_num_t) { return ESP_OK; }
inline int rtc_gpio_set_direction(gpio_num_t, int) { return ESP_OK; }
inline int rtc_gpio_pulldown_dis(gpio_num_t) { return ESP_OK; }
inline int rtc_gpio_pullup_en(gpio_num_t p) { fake::pullup = p == 4; return ESP_OK; }
inline int rtc_gpio_get_level(gpio_num_t p) { return fake::levels[p]; }
