// Independent limits from the selected Akizuki V6 V1.5 p4, after RMT quantization.
#include "V6PowerPolicy.h"
#include <cassert>
#include <iostream>
int main() {
    const unsigned tickNs = 25;
    const unsigned h[] = {v6::kZeroHighNs, v6::kOneHighNs};
    const unsigned l[] = {v6::kZeroLowNs, v6::kOneLowNs};
    for (unsigned bit = 0; bit != 2; ++bit) {
        const unsigned high = (h[bit] / tickNs) * tickNs;
        const unsigned low = (l[bit] / tickNs) * tickNs;
        assert(high == h[bit] && low == l[bit]);
        assert(high >= (bit ? 580U : 220U));
        assert(high <= (bit ? 1000U : 380U));
        assert(low >= 580 && low <= 1000);
        assert(high + low > 1250); // Strict inequality, previously missed.
    }
    assert(v6::kLatchUs > 280);
    assert(!v6::allowLeds(true, true, 3500, 0));
    assert(v6::allowLeds(true, true, 3501, 0));
    assert(!v6::allowLeds(true, true, 4200, 5000));
    std::cout << "PASS: quantized V6 pulse limits, strict bit period, reset and power overrides\n";
}
