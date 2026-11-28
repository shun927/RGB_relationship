#pragma once
#include <stddef.h>
#include "OrbController.h"
namespace orb {
// A3 frame (2026-10-22): shorter than A2 (90 bits) so a weak signal is less
// likely to lose the tail of the frame in the TSOP38238's gain control.
//   magic4 + id2 + event12 + step4 (progress / 500 ms, 0..10) + RGB24 + CRC8 = 54 bits
// Progress is always a multiple of kSendMs (see Controller::frame), so the
// 500 ms step carries it exactly. The event counter is compared only for
// equality by the receiver, so its low 12 bits are enough.
constexpr uint8_t kProtocolMagic = 0xB;      // 4 bits; A2 used 0xA2 (8 bits)
constexpr uint32_t kEventMask = 0xFFF;       // 12 bits
constexpr size_t kDataBits = 54;
constexpr size_t kSymbols = kDataBits + 2;   // start + data + stop
static_assert(kPourMs % kSendMs == 0 && kPourMs / kSendMs <= 15, "progress step must fit in 4 bits");
inline uint8_t crcByte(uint8_t crc, uint8_t value) {
    crc ^= value;
    for (int i=0; i<8; ++i) crc = crc & 0x80 ? uint8_t((crc << 1) ^ 0x07) : uint8_t(crc << 1);
    return crc;
}
inline uint8_t checksum(const PourFrame &f) {
    const uint32_t event = f.event & kEventMask;
    uint8_t crc = crcByte(0, uint8_t((kProtocolMagic << 4) | (f.id & 0x3)));
    crc = crcByte(crc, uint8_t(event >> 4));
    crc = crcByte(crc, uint8_t(((event & 0xF) << 4) | (f.progress / kSendMs)));
    crc = crcByte(crc, f.color.r); crc = crcByte(crc, f.color.g); crc = crcByte(crc, f.color.b);
    return crc;
}
inline void pack(const PourFrame &f, uint8_t *bits) {
    size_t index=0;
    auto write = [&](uint32_t value, int count) {
        for (int bit=count-1; bit>=0; --bit) bits[index++] = uint8_t((value >> bit) & 1);
    };
    write(kProtocolMagic,4); write(f.id,2); write(f.event & kEventMask,12); write(f.progress / kSendMs,4);
    write(f.color.r,8); write(f.color.g,8); write(f.color.b,8); write(checksum(f),8);
}
inline bool unpack(const uint8_t *bits, size_t count, PourFrame &f) {
    if (count != kDataBits) return false;
    for (size_t i=0; i<count; ++i) if (bits[i]>1) return false;
    size_t index=0;
    auto read = [&](int length) {
        uint32_t value=0;
        for (int i=0; i<length; ++i) value=(value << 1) | bits[index++];
        return value;
    };
    if (read(4) != kProtocolMagic) return false;
    f.id=uint8_t(read(2)); f.event=read(12);
    const uint32_t step=read(4);
    f.progress=uint16_t(step * kSendMs);
    f.color.r=uint8_t(read(8)); f.color.g=uint8_t(read(8)); f.color.b=uint8_t(read(8));
    const uint8_t crc=uint8_t(read(8));
    return f.id <= 2 && f.progress <= kPourMs && crc == checksum(f);
}
}
