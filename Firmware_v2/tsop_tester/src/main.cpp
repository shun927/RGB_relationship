// TSOP38238 単体の試験器（2026-10-24）。
// OUT の変化を割り込みで記録し、ひとまとまりの信号（20 ms 以上途切れるまで）ごとに判定を出す。
// TSOP の出力は、赤外線を受けている間 LOW。リモコンなら先頭に長い LOW（NEC は 9000 µs）が来る。
#include <Arduino.h>

constexpr uint8_t kOutPin = D9;          // GPIO8：作品の受信ピンと同じ
constexpr uint32_t kGapUs = 20000;       // これだけ変化がなければ、ひとまとまりの終わり
constexpr size_t kMax = 512;

volatile uint32_t edgeAt[kMax];
volatile uint8_t edgeLevel[kMax];
volatile size_t edges = 0;
volatile uint32_t lastEdge = 0;

void IRAM_ATTR onEdge() {
    const uint32_t now = micros();
    if (edges < kMax) { edgeAt[edges] = now; edgeLevel[edges] = uint8_t(digitalRead(kOutPin)); ++edges; }
    lastEdge = now;
}

void report() {
    // Copy and clear the burst.
    noInterrupts();
    const size_t n = edges;
    static uint32_t at[kMax]; static uint8_t lv[kMax];
    for (size_t i = 0; i < n; ++i) { at[i] = edgeAt[i]; lv[i] = edgeLevel[i]; }
    edges = 0;
    interrupts();
    if (n < 2) return;
    // Durations of the LOW (IR on) and HIGH (IR off) parts.
    uint32_t firstLow = 0, firstHigh = 0, shortest = UINT32_MAX, longest = 0, lows = 0;
    for (size_t i = 0; i + 1 < n; ++i) {
        const uint32_t d = at[i + 1] - at[i];
        if (lv[i] == 0) {          // this part was LOW
            ++lows; if (!firstLow) firstLow = d;
            if (d < shortest) shortest = d;
            if (d > longest) longest = d;
        } else if (firstLow && !firstHigh) firstHigh = d;
    }
    const char *verdict;
    if (firstLow >= 8000 && firstLow <= 10000 && firstHigh >= 2000 && firstHigh <= 5000)
        verdict = "OK：リモコンの信号（NEC 形式）。受光部は生きている";
    else if (shortest >= 200 && longest <= 10000 && lows >= 3)
        verdict = "OK：リモコンらしい信号（NEC 以外）。受光部は生きている";
    else if (longest < 100)
        verdict = "NG：100 µs 未満の細かい乱れだけ。電源・向き・故障を疑う";
    else
        verdict = "？：形が不規則。もう一度、正面から近づけて押す";
    Serial.printf("信号：変化 %u 回、先頭 LOW %lu µs／HIGH %lu µs、LOW の幅 %lu〜%lu µs → %s\n",
                  unsigned(n), (unsigned long)firstLow, (unsigned long)firstHigh,
                  (unsigned long)(shortest == UINT32_MAX ? 0 : shortest), (unsigned long)longest, verdict);
}

void setup() {
    Serial.begin(115200);
    pinMode(kOutPin, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(kOutPin), onEdge, CHANGE);
    delay(500);
    Serial.println("TSOP tester: OUT=D9(GPIO8)");
}

void loop() {
    static uint32_t lastIdle = 0;
    if (edges && micros() - lastEdge > kGapUs) report();
    if (millis() - lastIdle > 3000) {
        lastIdle = millis();
        // Idle OUT should be HIGH. Stuck LOW = reversed, unpowered or broken TSOP (or IR always on).
        Serial.printf("待機：OUT=%s\n", digitalRead(kOutPin) ? "HIGH（正常）" : "LOW（異常：向き・電源・故障を疑う）");
    }
    delay(1);
}
