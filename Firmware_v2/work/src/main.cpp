// RGB relationship: working firmware for Central RevG / IR RevE / LED RevG.
// Originals remain in the project root and Firmware_v2/baseline-20261009.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Preferences.h>
#include "driver/rmt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"
#include "esp_system.h"
#include "OrbController.h"
#include "OrbMotion.h"
#include "OrbProtocol.h"
#include "V6LedDriver.h"
#include "V6SwitchPower.h"
#include "BatteryGauge.h"
#include "OrbBle.h"

#if !defined(WS2812B_V6_DIRECT_BATTERY) || !defined(IMU_MPU6050_MODULE)
#error "Use the working v6_module/red/green/blue environment for the current boards."
#endif

namespace {
constexpr rmt_channel_t kTx = RMT_CHANNEL_0, kRx = RMT_CHANNEL_4;
constexpr uint32_t kStartPulse=9000, kStartSpace=4500, kPulse=560, kZero=560, kOne=1690;
constexpr uint32_t kTolerance=250;
V6LedDriver leds;
V6PixelBuffer pixels;
Adafruit_MPU6050 imu;
orb::Controller controller(ORB_ID);
orb::MotionDetector motion;
RingbufHandle_t rxBuffer = nullptr;
rmt_item32_t txItems[orb::kSymbols] = {};
bool txInstalled=false, rxInstalled=false, imuReady=false, fault=false;
bool sentAny=false;
const char *faultReason=nullptr;
uint32_t lastSample=0, lastHealth=0, lastLog=0, session=0;
uint16_t lastProgress=0;
uint32_t received=0, rejected=0, mixed=0, sent=0, selfFrames=0;
unsigned readFailures=0;
float lastZ=0;
bool motionLog=false;   // "motion on": print every shake swing (not saved)
bool motionRaw=false;   // "motion raw": print x y z of every sample, for tuning the shake rule
// Settings and colour kept in flash (NVS namespace "orb").
Preferences prefs;
bool prefsReady=false, colorLoaded=false;
uint8_t irDuty=orb::kIrDutyDefault;
uint32_t irHz=orb::kIrCarrierDefault;
uint8_t lightPct=orb::kLightDefault;
orb::Color savedColor={0,0,0};
bool savedValid=false;
uint32_t lastSave=0;

bool installTx() {
    rmt_config_t tx=RMT_DEFAULT_CONFIG_TX(static_cast<gpio_num_t>(v6::kIrTxPin), kTx);
    tx.clk_div=80;
    tx.tx_config.carrier_freq_hz=irHz;
    tx.tx_config.carrier_duty_percent=irDuty;
    tx.tx_config.carrier_en=true;
    tx.tx_config.carrier_level=RMT_CARRIER_LEVEL_HIGH;
    tx.tx_config.idle_output_en=true;
    tx.tx_config.idle_level=RMT_IDLE_LEVEL_LOW;
    if (rmt_config(&tx)!=ESP_OK || rmt_driver_install(kTx,0,0)!=ESP_OK) return false;
    txInstalled=true;
    uint32_t hz=0;
    return rmt_get_counter_clock(kTx,&hz)==ESP_OK && hz==1000000;
}
void setFault(const char *reason);
void stopTx() {
    if (!txInstalled) return;
    // The legacy driver releases its "TX done" semaphore only from the
    // end-of-frame interrupt, and rmt_tx_stop() does not raise it. After a
    // mid-frame stop, rmt_wait_tx_done() would time out forever and no later
    // pour could be sent. Reinstall the channel to start from a clean state.
    // Uninstall does not block: frames are written with wait_done=false.
    const bool midFrame=rmt_wait_tx_done(kTx,0)==ESP_ERR_TIMEOUT;
    rmt_tx_stop(kTx);
    if (!midFrame) return;
    rmt_driver_uninstall(kTx); txInstalled=false;
    if (!installTx()) setFault("IR TX reinstall failed");
}
// Save the displayed colour. Never before the stored colour has been loaded,
// otherwise an early OFF would overwrite it with the base colour.
void saveColor(bool force) {
    if (!prefsReady || !colorLoaded) return;
    const auto c=controller.color();
    if (savedValid && c.r==savedColor.r && c.g==savedColor.g && c.b==savedColor.b) return;
    if (!force && millis()-lastSave < orb::kSaveColorMinMs) return;
    const uint8_t rgb[3]={c.r,c.g,c.b};
    if (prefs.putBytes("rgb",rgb,3)==3) { savedColor=c; savedValid=true; lastSave=millis(); }
}
void loadSettings() {
    prefsReady=prefs.begin("orb",false);
    if (!prefsReady) { Serial.println("NVS unavailable: defaults, colour not kept"); return; }
    const uint8_t d=prefs.getUChar("irDuty",orb::kIrDutyDefault);
    const uint32_t hz=prefs.getUInt("irHz",orb::kIrCarrierDefault);
    if (d>=orb::kIrDutyMin && d<=orb::kIrDutyMax) irDuty=d;
    if (hz>=orb::kIrCarrierMin && hz<=orb::kIrCarrierMax) irHz=hz;
    const uint8_t lv=prefs.getUChar("light",orb::kLightDefault);
    if (lv>=orb::kLightMin && lv<=orb::kLightMax) lightPct=lv;
    const int32_t ofs=prefs.getInt("batOfs",0);
    if (ofs>=-v6::kCalLimitMv && ofs<=v6::kCalLimitMv) leds.setBatteryOffsetMv(ofs);
    // A XIAO re-flashed as another orb must not restore the old orb's colour.
    if (prefs.getUChar("id",0xFF)!=ORB_ID) { if (prefs.isKey("rgb")) prefs.remove("rgb"); prefs.putUChar("id",ORB_ID); }
    uint8_t rgb[3];
    if (prefs.isKey("rgb") && prefs.getBytesLength("rgb")==3 && prefs.getBytes("rgb",rgb,3)==3) {
        savedColor={rgb[0],rgb[1],rgb[2]}; savedValid=true;
        controller.restore(savedColor);
    }
    colorLoaded=true; lastSave=millis();
}
void shutdown() {
    saveColor(true);
#if ORB_BLE
    orbble::end();
#endif
    leds.end();
    stopTx();
    if (txInstalled) { rmt_driver_uninstall(kTx); txInstalled=false; }
    if (rxInstalled) { rmt_rx_stop(kRx); rmt_driver_uninstall(kRx); rxInstalled=false; rxBuffer=nullptr; }
    const bool stopped = v6::powerDownImu(Wire);
    Serial.printf("OFF: IMU sleep=%s\n", stopped ? "OK" : "FAILED/ABSENT");
    Wire.end();
    pinMode(v6::kSdaPin, INPUT); pinMode(v6::kSclPin, INPUT);
}
v6::SwitchPower switchPower(shutdown);

bool servicePower() {
    if (!switchPower.poll()) { leds.suspend(); return false; }
    leds.poll();
    if (leds.shouldSleep()) {
        Serial.printf("LOW BATTERY: %lumV; wait for OFF then RUN\n", (unsigned long)leds.batteryMv());
        saveColor(true);
#if ORB_BLE
        orbble::end();
#endif
        switchPower.sleepForBattery();
    }
    return true;
}
void powerDelay(uint32_t duration) {
    const uint32_t start=millis();
    while (millis()-start < duration) { servicePower(); delay(1); }
}
void setFault(const char *reason) {
    if (!fault) { Serial.printf("FAULT: %s; outputs stopped, OFF remains available\n", reason); faultReason=reason; }
    fault=true;
    stopTx();
    leds.end();
    if (rxInstalled) rmt_rx_stop(kRx);
    if (imuReady) { v6::powerDownImu(Wire); imuReady=false; }
}
bool initIr() {
    if (!installTx()) return false;
    uint32_t hz=0;
    rmt_config_t rx=RMT_DEFAULT_CONFIG_RX(static_cast<gpio_num_t>(v6::kIrRxPin), kRx);
    rx.clk_div=80;
    rx.mem_block_num=2; // 92 symbols need both 48-word S3 blocks 4 and 5.
    rx.rx_config.idle_threshold=15000;
    rx.rx_config.filter_en=true;
    rx.rx_config.filter_ticks_thresh=100;
    if (rmt_config(&rx)!=ESP_OK || rmt_driver_install(kRx,4096,0)!=ESP_OK) return false;
    rxInstalled=true;
    if (rmt_get_counter_clock(kRx,&hz)!=ESP_OK || hz!=1000000 ||
        rmt_get_ringbuf_handle(kRx,&rxBuffer)!=ESP_OK || !rxBuffer) return false;
    return rmt_rx_start(kRx,true)==ESP_OK;
}
bool within(uint32_t actual, uint32_t expected) {
    return actual>=expected-kTolerance && actual<=expected+kTolerance;
}
// "ir log": print why each received burst was rejected (BAD), for tuning the decoder.
bool irLog=false;
int badAt=-1;   // symbol where decode() gave up: -1 count, 0 start, 1..54 data, 55 stop, 99 CRC/fields
bool decode(const rmt_item32_t *items, size_t count, orb::PourFrame &frame) {
    badAt=-1;
    if (count!=orb::kSymbols) return false;
    badAt=0;
    if (!within(items[0].duration0,kStartPulse) || !within(items[0].duration1,kStartSpace)) return false;
    if (items[0].level0!=0 || items[0].level1!=1) return false; // TSOP is active LOW.
    uint8_t bits[orb::kDataBits];
    for (size_t i=0; i<orb::kDataBits; ++i) {
        const auto &item=items[i+1];
        badAt=int(i+1);
        if (item.level0!=0 || item.level1!=1 || !within(item.duration0,kPulse)) return false;
        if (within(item.duration1,kOne)) bits[i]=1;
        else if (within(item.duration1,kZero)) bits[i]=0;
        else return false;
    }
    const auto &stop=items[count-1];
    badAt=int(count-1);
    if (stop.level0!=0 || !within(stop.duration0,kPulse)) return false;
    badAt=99;
    if (!orb::unpack(bits,orb::kDataBits,frame)) return false;
    badAt=-2;
    return true;
}
bool txBusy() { return txInstalled && rmt_wait_tx_done(kTx,0)==ESP_ERR_TIMEOUT; }
bool transmit(const orb::PourFrame &frame) {
    if (!txInstalled || txBusy()) return false;
    uint8_t bits[orb::kDataBits]; orb::pack(frame,bits);
    txItems[0].duration0=kStartPulse; txItems[0].level0=1;
    txItems[0].duration1=kStartSpace; txItems[0].level1=0;
    for (size_t i=0; i<orb::kDataBits; ++i) {
        auto &item=txItems[i+1];
        item.duration0=kPulse; item.level0=1;
        item.duration1=bits[i] ? kOne : kZero; item.level1=0;
    }
    txItems[orb::kSymbols-1].duration0=kPulse;
    txItems[orb::kSymbols-1].level0=1;
    txItems[orb::kSymbols-1].duration1=0;
    txItems[orb::kSymbols-1].level1=0;
    // Never rewrite this array until TX completes; legacy RMT streams it.
    if (rmt_write_items(kTx,txItems,orb::kSymbols,false)!=ESP_OK) {
        setFault("IR TX failed"); return false;
    }
    ++sent;
    return true;
}
void receive(uint32_t now) {
    if (!rxBuffer) return;
    // Drain every loop, including outgoing pours and resets.
    for (int i=0; i<12; ++i) {
        size_t bytes=0;
        auto *items=static_cast<rmt_item32_t *>(xRingbufferReceive(rxBuffer,&bytes,0));
        if (!items) break;
        orb::PourFrame frame;
        const bool valid=bytes%sizeof(rmt_item32_t)==0 && decode(items,bytes/sizeof(rmt_item32_t),frame);
        // At most 4 lines a second: a noisy receiver floods the USB link and stalls it.
        static uint32_t logSecond=0; static uint8_t logged=0;
        if (now/1000!=logSecond) { logSecond=now/1000; logged=0; }
        if (!valid && irLog && logged<4) {
            ++logged;
            const size_t n=bytes/sizeof(rmt_item32_t);
            const int at = badAt>=0 && size_t(badAt)<n ? badAt : 0;
            Serial.printf("IRBAD n=%u at=%d sym=%u/%u %u/%u",(unsigned)n,badAt,items[at].level0,items[at].duration0,
                          items[at].level1,items[at].duration1);
            for (size_t k=0; k<n && k<4; ++k) Serial.printf(" [%u,%u]",items[k].duration0,items[k].duration1);
            Serial.println();
        }
        vRingbufferReturnItem(rxBuffer,items);
        if (!valid) { ++rejected; continue; }
        if (frame.id==ORB_ID) { ++selfFrames; continue; } // own reflection, not a contact
        ++received;
        if (controller.receive(frame,now)) ++mixed;
    }
}
bool readAcceleration(float &x, float &y, float &z) {
    // Checked burst: the library's getEvent() always returns true.
    Wire.beginTransmission(0x68); Wire.write(uint8_t(0x3B));
    if (Wire.endTransmission(false)!=0 || Wire.requestFrom(uint8_t(0x68),uint8_t(14))!=14) return false;
    uint8_t raw[14]; for (auto &b:raw) b=uint8_t(Wire.read());
    auto axis=[&](int i) { return int16_t((uint16_t(raw[i])<<8)|raw[i+1])*(9.80665f/2048.0f); };
    x=axis(0); y=axis(2); z=axis(4)*orb::kImuZSign;
    return isfinite(x) && isfinite(y) && isfinite(z);
}
bool healthCheck() {
    uint8_t who=0, range=0, power=0;
    return v6::readImuRegister(Wire,0x75,who) && who==0x68 &&
           v6::readImuRegister(Wire,0x1C,range) && (range&0x18)==0x18 &&
           v6::readImuRegister(Wire,0x6B,power) && !(power&0x40);
}
void render() {
    pixels.setBrightness(uint8_t(255u*lightPct*leds.brightnessPercent()/10000u));
    const auto color=controller.color();
    for (int i=0; i<8; ++i) pixels.setPixelColor(i,pixels.Color(color.r,color.g,color.b));
    leds.show(pixels);
    if (!leds.ready()) setFault("LED driver failed");
}
const char *stateName() {
    switch(controller.state()) {
        case orb::State::Normal:return "NORMAL";
        case orb::State::Giving:return "GIVING";
        case orb::State::Mixed:return "MIXED";
        case orb::State::Empty:return "EMPTY";
        case orb::State::Resetting:return "RESETTING";
    }
    return "UNKNOWN";
}
// Change the IR carrier at run time and keep it in flash.
bool applyIr(unsigned duty, uint32_t hz) {
    if (duty<orb::kIrDutyMin || duty>orb::kIrDutyMax || hz<orb::kIrCarrierMin || hz>orb::kIrCarrierMax) return false;
    irDuty=uint8_t(duty); irHz=hz;
    if (prefsReady) { prefs.putUChar("irDuty",irDuty); prefs.putUInt("irHz",irHz); }
    if (txInstalled) { rmt_tx_stop(kTx); rmt_driver_uninstall(kTx); txInstalled=false; }
    if (!fault && !installTx()) { setFault("IR TX reinstall failed"); return false; }
    return true;
}
// Why the chip last started: shows a crash (PANIC/WDT) or brown-out in the boot line.
const char *resetName() {
    switch (esp_reset_reason()) {
        case ESP_RST_POWERON: return "power-on";
        case ESP_RST_EXT: return "reset-pin";
        case ESP_RST_SW: return "software";
        case ESP_RST_PANIC: return "PANIC";
        case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "WATCHDOG";
        case ESP_RST_DEEPSLEEP: return "wake";
        case ESP_RST_BROWNOUT: return "BROWNOUT";
        case ESP_RST_USB: return "usb";
        case ESP_RST_JTAG: return "jtag";
        default: return "other";
    }
}
const char *orbName() { return ORB_ID==0 ? "red" : ORB_ID==1 ? "green" : "blue"; }
// One status line for the log and for BLE.
void formatStatus(char *out, size_t size) {
    if (fault) {
        const int head=snprintf(out,size,"FAULT(%s) ",faultReason ? faultReason : "?");
        if (head<0 || size_t(head)>=size) return;
        out+=head; size-=size_t(head);
    }
    snprintf(out,size,"%s %s BAT=%lumV %u%% USB=%lumV light=%u%% z=%.1f IR=%u%%/%luHz TX=%lu RX=%lu MIX=%lu SELF=%lu BAD=%lu rgb=%02X%02X%02X up=%lus lv=%u%%",
      orbName(),stateName(),(unsigned long)leds.batteryMv(),v6::percentFromMv(leds.batteryMv()),(unsigned long)leds.usbMv(),
      leds.brightnessPercent(),lastZ,irDuty,(unsigned long)irHz,(unsigned long)sent,(unsigned long)received,
      (unsigned long)mixed,(unsigned long)selfFrames,(unsigned long)rejected,
      controller.color().r,controller.color().g,controller.color().b,(unsigned long)(millis()/1000),lightPct);
}
// Text commands from USB serial or BLE: ir [duty% [Hz]], light [%], status, forget. Writes the reply to out.
void runCommand(const char *line, char *out, size_t size) {
    unsigned duty=0, lv=0; unsigned long hz=0;
    const int n=sscanf(line,"ir %u %lu",&duty,&hz);
    if (n>=1) {
        if (applyIr(duty, n>=2 ? uint32_t(hz) : irHz))
            snprintf(out,size,"IR set: duty=%u%% carrier=%luHz (saved)",irDuty,(unsigned long)irHz);
        else snprintf(out,size,"IR unchanged: duty %u..%u%%, carrier %lu..%luHz",orb::kIrDutyMin,orb::kIrDutyMax,
                      (unsigned long)orb::kIrCarrierMin,(unsigned long)orb::kIrCarrierMax);
    } else if (!strcmp(line,"ir")) snprintf(out,size,"IR duty=%u%% carrier=%luHz",irDuty,(unsigned long)irHz);
    else if (!strcmp(line,"light")) snprintf(out,size,"Light %u%% (battery dimming %u%%)",lightPct,leds.brightnessPercent());
    else if (sscanf(line,"light %u",&lv)==1) {
        if (lv>=orb::kLightMin && lv<=orb::kLightMax) {
            lightPct=uint8_t(lv); if (prefsReady) prefs.putUChar("light",lightPct);
            snprintf(out,size,"Light set: %u%% (saved)",lightPct);
        } else snprintf(out,size,"Light unchanged: %u..%u%%",orb::kLightMin,orb::kLightMax);
    }
    else if (!strcmp(line,"cal"))
        snprintf(out,size,"BAT raw=%lumV offset=%ldmV -> %lumV (send \"cal <tester mV>\" measured at J1 now)",
                 (unsigned long)leds.rawBatteryMv(),(long)leds.batteryOffsetMv(),(unsigned long)leds.batteryMv());
    else if (!strcmp(line,"cal reset")) {
        leds.setBatteryOffsetMv(0); if (prefsReady) prefs.putInt("batOfs",0);
        snprintf(out,size,"BAT offset cleared (raw=%lumV)",(unsigned long)leds.rawBatteryMv());
    }
    else if (!strncmp(line,"cal ",4)) {
        unsigned long tester=0; int32_t ofs=0;
        if (sscanf(line+4,"%lu",&tester)==1 && v6::offsetFor(leds.rawBatteryMv(),uint32_t(tester),ofs)) {
            leds.setBatteryOffsetMv(ofs); if (prefsReady) prefs.putInt("batOfs",ofs);
            snprintf(out,size,"BAT calibrated: raw=%lumV tester=%lumV offset=%ldmV (saved)",
                     (unsigned long)leds.rawBatteryMv(),tester,(long)ofs);
        } else snprintf(out,size,"cal refused: tester 3000..4400mV and |offset| <= %ldmV (raw=%lumV)",
                        (long)v6::kCalLimitMv,(unsigned long)leds.rawBatteryMv());
    }
    else if (!strcmp(line,"status")) formatStatus(out,size);
    else if (!strcmp(line,"motion on")||!strcmp(line,"motion off")||!strcmp(line,"motion raw")) {
        motionLog=line[8]=='n'; motionRaw=line[7]=='r';
        snprintf(out,size,"Motion log %s%s (shake = %u swings |a|>%.0f / <%.0f m/s^2 within %lu ms)",motionLog?"on":motionRaw?"raw":"off",motionRaw?" x y z":"",
                 orb::kShakeSwings,orb::kShakeHigh,orb::kShakeLow,(unsigned long)orb::kShakeWindowMs);
    }
    else if (!strcmp(line,"ir log on")||!strcmp(line,"ir log off")) {
        irLog=line[8]=='n';
        snprintf(out,size,"IR log %s (each rejected burst: count, failing symbol, first symbols in us)",irLog?"on":"off");
    }
    else if (!strcmp(line,"forget")) {
        if (prefsReady && prefs.isKey("rgb")) prefs.remove("rgb");
        savedValid=false; controller.restore(controller.base());
        snprintf(out,size,"Saved colour cleared; back to the base colour");
    } else snprintf(out,size,"Commands: ir | ir <duty%%> [carrierHz] | ir log on|off | light | light <%%> | cal | cal <tester mV> | cal reset | status | motion on|raw|off | forget");
}
void handleSerial() {
    static char line[48]; static size_t len=0;
    while (Serial.available()) {
        const char c=char(Serial.read());
        if (c!='\n' && c!='\r') { if (len<sizeof(line)-1) line[len++]=c; continue; }
        if (!len) continue;
        line[len]=0; len=0;
        char reply[200]; runCommand(line,reply,sizeof(reply)); Serial.println(reply);
    }
}
#if ORB_BLE
bool bleOn=false;
uint32_t lastBle=0;
char bleReply[200]={0};
uint32_t bleReplyUntil=0;
void serviceBle(uint32_t now) {
    // Status goes out as soon as something visible changes (state, colour, counters, fault), at most every 150 ms,
    // and at least every second while a phone is connected (2 s otherwise). A command reply is sent once and
    // kept for 1.5 s, so the panel stays in step with the orb (2026-10-27; it used to wait 2 s and hold replies 10 s).
    if (!bleOn) return;
    static uint32_t lastKey=0;
    char cmd[48];
    if (orbble::takeCommand(cmd,sizeof(cmd))) {
        runCommand(cmd,bleReply,sizeof(bleReply)); bleReplyUntil=now+1500;
        Serial.printf("BLE command \"%s\": %s\n",cmd,bleReply);
        orbble::publish(v6::percentFromMv(leds.batteryMv()),bleReply);
        lastBle=now; return;
    }
    if (int32_t(bleReplyUntil-now) > 0) return;
    const auto c=controller.color();
    const uint32_t key = (uint32_t(controller.state())*2654435761u) ^ (uint32_t(c.r)<<16 | uint32_t(c.g)<<8 | c.b)
                       ^ (sent*40503u) ^ (received*9973u) ^ (mixed*7919u) ^ (rejected*104729u) ^ (fault ? 0x80000000u : 0u) ^ (uint32_t(lightPct)<<24);
    const uint32_t every = orbble::connected() ? 1000 : 2000;
    const bool changed = key!=lastKey;
    if (!(changed && now-lastBle >= 150) && now-lastBle < every) return;
    lastBle=now; lastKey=key;
    char text[200];
    formatStatus(text,sizeof(text));
    orbble::publish(v6::percentFromMv(leds.batteryMv()),text);
}
#endif
}

void setup() {
    switchPower.begin();
    Wire.begin(v6::kSdaPin,v6::kSclPin); Wire.setTimeOut(25);
    Serial.begin(115200);
    if (!leds.begin()) setFault("LED initialization failed");
    powerDelay(1000);
    while (!servicePower()) delay(1);
    controller=orb::Controller(ORB_ID,esp_random());
    loadSettings();
    Serial.printf("RGB working firmware: ID=%d, protocol=A3, 8 LEDs, IR %u%%/%luHz, colour %s, start=%s\n",ORB_ID,
                  irDuty,(unsigned long)irHz,savedValid ? "restored" : "base",resetName());
#if ORB_BLE
    {   // Started before the IMU/IR so the battery and any fault stay visible on the phone.
        char name[24]; snprintf(name,sizeof(name),"RGB-Orb-%s",orbName());
        bleOn=orbble::begin(name);
        Serial.printf("BLE %s: %s\n",bleOn ? "advertising" : "FAILED",name);
    }
#endif
    if (fault) return; // LED failure: do not start the IMU and IR (A3 fix)
    if (!imu.begin(0x68,&Wire)) { setFault("MPU6050 absent"); return; }
    imuReady=true;
    imu.setAccelerometerRange(MPU6050_RANGE_16_G);
    imu.setFilterBandwidth(MPU6050_BAND_21_HZ);
    if (!healthCheck()) { setFault("MPU6050 configuration/readback failed"); return; }
    if (!initIr()) { setFault("IR initialization failed"); return; }
    render();
}

void loop() {
    if (!servicePower()) { delay(1); return; }
    handleSerial();
    const uint32_t now=millis();
    if (fault) {
        leds.suspend(); powerDelay(20);
#if ORB_BLE
        serviceBle(millis());
#endif
        return;
    }
    if (now-lastSample < 20) { delay(1); return; }
    lastSample=now;
    float x,y,z;
    if (!readAcceleration(x,y,z)) {
        stopTx(); leds.suspend();
        if (++readFailures>=3) setFault("MPU6050 read failed 3 times");
        powerDelay(20); return;
    }
    readFailures=0;
    lastZ=z;
    if (now-lastHealth>=1000) {
        lastHealth=now;
        if (!healthCheck()) { setFault("MPU6050 health check failed"); return; }
    }
    const auto gesture=motion.update(x,y,z,now);
    if (motionRaw) Serial.printf("RAW %lu %.2f %.2f %.2f\n",(unsigned long)now,x,y,z);
    if (motionLog && (motion.swung() || gesture.shake))
        Serial.printf("SWING t=%lu a=%.1f %s n=%u%s\n",(unsigned long)now,motion.magnitude(),motion.swung()>0?"high":"low",motion.swings(),gesture.shake?" SHAKE":"");
    const auto before=controller.state();
    controller.tick(now,gesture.upsideDown,gesture.shake);
    if (before==orb::State::Giving && controller.state()!=orb::State::Giving) stopTx();
    if (controller.state()==orb::State::Giving) {
        const auto frame=controller.frame(now);
        if (session!=frame.event) { session=frame.event; sentAny=false; }
        if (!sentAny || frame.progress>lastProgress) {
            if (transmit(frame)) {
                sentAny=true; lastProgress=frame.progress;
                if (frame.progress==orb::kPourMs) controller.finishPour();
            }
        }
    }
    receive(now);
    if (!fault) render();
    if (controller.settled(now)) saveColor(false);
    if (now-lastLog>=2000) { lastLog=now; char text[200]; formatStatus(text,sizeof(text)); Serial.println(text); }
#if ORB_BLE
    serviceBle(now);
#endif
}
