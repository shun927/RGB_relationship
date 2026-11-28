#pragma once
#include <stdint.h>
#include <vector>
class TwoWire {
public:
    uint8_t registers[256] = {};
    bool absent = false, failWrite = false, ignoreWrite = false;
    int writes = 0;
    uint8_t selected = 0;
    uint8_t address = 0;
    uint8_t lastRequestAddress = 0;
    std::vector<uint8_t> tx;
    void beginTransmission(uint8_t device) { address = device; tx.clear(); }
    void write(uint8_t value) { tx.push_back(value); }
    int endTransmission(bool = true) {
        if (absent || (failWrite && tx.size() == 2)) return 2;
        selected = tx.at(0);
        if (tx.size() == 2) {
            ++writes;
            if (!ignoreWrite) registers[selected] = tx[1];
        }
        return 0;
    }
    uint8_t requestFrom(uint8_t device, uint8_t) { lastRequestAddress = device; return absent ? 0 : 1; }
    int read() { return registers[selected]; }
};
