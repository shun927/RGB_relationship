#include <Arduino.h>
#include <Wire.h>
#include <math.h>

// XIAO ESP32-S3: D4/GPIO5=SDA, D5/GPIO6=SCL. Supply GY521 from 3V3.
constexpr uint8_t ADDR = 0x68;
bool identified = false;
bool sleeping = false;
uint32_t lastSample = 0;

bool readBytes(uint8_t reg, uint8_t *out, uint8_t count) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(ADDR, count) != count) {
    while (Wire.available()) Wire.read();
    return false;
  }
  for (uint8_t i = 0; i < count; ++i) out[i] = Wire.read();
  return true;
}

bool writeReg(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool setSleep(bool wantSleep) {
  uint8_t value = 0;
  if (!readBytes(0x6B, &value, 1)) return false;
  value &= ~uint8_t(0x60); // clear CYCLE and SLEEP; preserve clock selection
  if (wantSleep) value |= 0x40;
  if (!writeReg(0x6B, value)) return false;
  uint8_t actual = 0;
  if (!readBytes(0x6B, &actual, 1)) return false;
  Serial.printf("PWR_MGMT_1=0x%02X\n", actual);
  if ((actual & 0x60) != (wantSleep ? 0x40 : 0)) return false;
  sleeping = wantSleep;
  delay(100);
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(2500);
  Wire.begin(5, 6);
  Wire.setClock(100000);
  Wire.setTimeOut(25);
  Serial.println("GY521 pre-order check. Send s=sleep, r=resume. AD0 must be GND.");
  for (uint8_t addr = 0x68; addr <= 0x69; ++addr) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) Serial.printf("I2C found 0x%02X\n", addr);
  }
  uint8_t who = 0;
  identified = readBytes(0x75, &who, 1) && who == 0x68;
  Serial.printf("WHO_AM_I=0x%02X: %s\n", who, identified ? "PASS" : "FAIL");
  if (!identified) return; // do not configure an unidentified device
  identified = writeReg(0x6B, 0x01) && writeReg(0x6C, 0x00) &&
               writeReg(0x1C, 0x00) && writeReg(0x1A, 0x03) && writeReg(0x19, 9);
  Serial.println(identified ? "INIT PASS; accelerometer +/-2g" : "INIT FAIL");
  delay(100);
}

void loop() {
  while (Serial.available()) {
    const char c = Serial.read();
    if (identified && (c == 's' || c == 'r')) {
      bool ok = setSleep(c == 's');
      Serial.printf("%s %s (register readback only)\n", c == 's' ? "SLEEP" : "RESUME", ok ? "PASS" : "FAIL");
    }
  }
  if (millis() - lastSample < 500) return;
  lastSample = millis();
  if (!identified) { Serial.println("FAIL: check wiring/address; reset after fixing with power disconnected."); return; }
  if (sleeping) { Serial.println("SLEEP: measurements paused; send r to resume."); return; }
  uint8_t data[6];
  if (!readBytes(0x3B, data, 6)) { Serial.println("READ FAIL"); return; }
  float g[3];
  for (uint8_t i = 0; i < 3; ++i) {
    const uint16_t raw = (uint16_t(data[2*i]) << 8) | data[2*i+1];
    const int32_t signedRaw = raw >= 32768 ? int32_t(raw) - 65536 : raw;
    g[i] = signedRaw / 16384.0f;
  }
  Serial.printf("X=%.3fg Y=%.3fg Z=%.3fg norm=%.3fg\n", g[0], g[1], g[2],
                sqrtf(g[0]*g[0] + g[1]*g[1] + g[2]*g[2]));
}
