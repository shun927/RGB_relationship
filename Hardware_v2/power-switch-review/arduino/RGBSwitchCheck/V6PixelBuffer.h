#pragma once
#include <stdint.h>

// Eight GRB pixels only. No RMT allocation or library startup constructor.
// The V6 driver owns the waveform; IR and V6 both use the same legacy RMT API.
class V6PixelBuffer {
public:
    void begin() {}
    void setBrightness(uint8_t amount) { scale_ = uint16_t(amount) + 1; }
    static uint32_t Color(uint8_t r, uint8_t g, uint8_t b) {
        return (uint32_t(r) << 16) | (uint32_t(g) << 8) | b;
    }
    void setPixelColor(uint16_t index, uint32_t rgb) {
        if (index >= 8) return;
        grb_[index * 3] = scaled(uint8_t(rgb >> 8));
        grb_[index * 3 + 1] = scaled(uint8_t(rgb >> 16));
        grb_[index * 3 + 2] = scaled(uint8_t(rgb));
    }
    uint8_t *getPixels() { return grb_; }
    uint16_t numPixels() const { return 8; }
private:
    uint16_t scale_ = 256;
    uint8_t grb_[24] = {};
    uint8_t scaled(uint8_t value) const { return (uint16_t(value) * scale_) >> 8; }
};
