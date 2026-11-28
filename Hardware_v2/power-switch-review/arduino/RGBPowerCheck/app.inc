/**
 * RGBな関係 - メインプログラム
 * 
 * デバイス: XIAO ESP32-S3
 * 機能: 赤外線で色情報を交換するインタラクティブオーブ
 * 
 * ピン配置:
 *   D8  (GPIO7)  - NeoPixel Data
 *   D4  (GPIO5)  - MPU6050 SDA
 *   D5  (GPIO6)  - MPU6050 SCL
 *   D0  (GPIO1)  - IR LED (送信)
 *   D9  (GPIO8)  - IR Receiver (受信)
 */

#include <Arduino.h>
#ifndef WS2812B_V6_DIRECT_BATTERY
#include <Adafruit_NeoPixel.h>
#endif
#ifdef IMU_LSM6DS3TR_C
#include <Adafruit_LSM6DS3TRC.h>
#else
#include <Adafruit_MPU6050.h>
#endif
#include <Adafruit_Sensor.h>
#include <Wire.h>
#include "driver/rmt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"

// =====================================================================
//  設定 — ここを変更してカスタマイズ
// =====================================================================

/** オーブID (0:赤, 1:緑, 2:青) ― 各オーブで異なる値を設定 */
const uint8_t MY_ID = 0;

// --- ピン定義 --------------------------------------------------------
#define PIN_NEOPIXEL    7   // D8  (GPIO7)
#define PIN_SDA         5   // D4  (GPIO5)
#define PIN_SCL         6   // D5  (GPIO6)
#define PIN_IR_TX       1   // D0  (GPIO1)
#define PIN_IR_RX       8   // D9  (GPIO8)

// --- RMT チャンネル ---------------------------------------------------
#define RMT_TX_CHANNEL  RMT_CHANNEL_0
#define RMT_RX_CHANNEL  RMT_CHANNEL_4   // ESP32-S3: RX は CH4-7

// --- LED設定 ---------------------------------------------------------
#ifndef NUM_LEDS
#define NUM_LEDS        12      // 従来実機の既定値。v2はビルド設定で8灯を指定
#endif
#define BRIGHTNESS      100     // 明るさ (0-255)

#ifdef WS2812B_V6_DIRECT_BATTERY
#include "V6LedDriver.h"
#include "V6SwitchPower.h"
V6LedDriver v6Leds;
#endif

// --- 動作タイミング ---------------------------------------------------
#define GIVING_DURATION     5000    // 色を放出しきる時間 (ms)
#define RESETTING_DURATION  3000    // リセットにかかる時間 (ms)
#define IR_SEND_INTERVAL    500     // 赤外線送信間隔 (ms)

// --- センサー感度 -----------------------------------------------------
#define UPSIDE_DOWN_THRESHOLD  -8.0f    // 逆さま判定の閾値
#define SHAKE_THRESHOLD         40.0f   // 振られた判定の閾値

// --- 色 ---------------------------------------------------------------
#define COLOR_MAX_VALUE 255

// =====================================================================
//  IR プロトコル定数 (IR_Protocol.md 準拠)
// =====================================================================

#define START_PULSE_US  9000
#define START_SPACE_US  4500
#define PULSE_US        560
#define SPACE_0_US      560
#define SPACE_1_US      1690
#define STOP_PULSE_US   560
#define TOLERANCE_US    250

#define IR_TOTAL_SYMBOLS 36     // スタート(1) + データ(34) + ストップ(1)
#define IR_MAX_FRAMES_PER_LOOP 3 // 1ループで処理する受信フレーム上限

// =====================================================================
//  デバッグ
// =====================================================================

#define DEBUG_ENABLED 1

#if DEBUG_ENABLED
    #define DEBUG_PRINT(x)      Serial.print(x)
    #define DEBUG_PRINTLN(x)    Serial.println(x)
    #define DEBUG_PRINTF(...)   Serial.printf(__VA_ARGS__)
#else
    #define DEBUG_PRINT(x)
    #define DEBUG_PRINTLN(x)
    #define DEBUG_PRINTF(...)
#endif

// =====================================================================
//  型定義
// =====================================================================

/** RGB 色構造体 */
struct Color {
    uint8_t r;
    uint8_t g;
    uint8_t b;
};

/** 1ループ分のセンサー読み取り結果 */
struct SensorSnapshot {
    float ax;
    float ay;
    float az;
    float accelMag;
    float accelDelta;
};

/** オーブの状態 */
enum OrbState {
    STATE_NORMAL,       // 固有色で待機
    STATE_GIVING,       // 色を放出中 (逆さま)
    STATE_MIXED,        // 色が混ざった状態
    STATE_EMPTY,        // 色が空
    STATE_RESETTING     // 元の色に戻り中
};

// =====================================================================
//  固有色テーブル
// =====================================================================

static const Color BASE_COLORS[] = {
    {255,   0,   0},   // ID 0: 赤
    {  0, 255,   0},   // ID 1: 緑
    {  0,   0, 255},   // ID 2: 青
};

// =====================================================================
//  グローバル変数
// =====================================================================

// --- ハードウェア -----------------------------------------------------
#ifdef WS2812B_V6_DIRECT_BATTERY
V6PixelBuffer strip;
#else
Adafruit_NeoPixel strip(NUM_LEDS, PIN_NEOPIXEL, NEO_GRB + NEO_KHZ800);
#endif
#ifdef IMU_LSM6DS3TR_C
Adafruit_LSM6DS3TRC mpu; // Existing Rev C PCB candidate; not a sourcing decision.
#else
Adafruit_MPU6050 mpu;
#endif

// --- 状態管理 ---------------------------------------------------------
OrbState currentState    = STATE_NORMAL;
Color    myColor         = {0, 0, 0};   // 現在の表示色
Color    baseColor       = {0, 0, 0};   // 固有色 (MY_ID で決定)

// GIVING 用
unsigned long givingStartTime = 0;
Color givingStartColor        = {0, 0, 0};

// RESETTING 用
unsigned long resettingStartTime = 0;
Color resettingStartColor        = {0, 0, 0};

// --- IR 送信 ----------------------------------------------------------
static rmt_item32_t ir_tx_items[IR_TOTAL_SYMBOLS];
unsigned long       lastIRSendTime = 0;

// --- IR 受信 ----------------------------------------------------------
static RingbufHandle_t ir_rx_ringbuf = NULL;
static bool irTxReady = false;
static bool irRxReady = false;

// --- センサー ---------------------------------------------------------
float lastAccelMag = 0.0f;

#ifdef WS2812B_V6_DIRECT_BATTERY
static_assert(PIN_IR_TX == v6::kIrTxPin && PIN_NEOPIXEL == v6::kDataPin &&
              PIN_SDA == v6::kSdaPin && PIN_SCL == v6::kSclPin,
              "Rev D pin assignments disagree");
static void shutdown_for_off() {
    v6Leds.end();
    if (irTxReady) {
        rmt_tx_stop(RMT_TX_CHANNEL);
        rmt_driver_uninstall(RMT_TX_CHANNEL);
        irTxReady = false;
    }
    if (irRxReady) {
        rmt_rx_stop(RMT_RX_CHANNEL);
        rmt_driver_uninstall(RMT_RX_CHANNEL);
        irRxReady = false;
        ir_rx_ringbuf = NULL;
    }
    const bool imuStopped = v6::powerDownImu(Wire);
    DEBUG_PRINTF("OFF: IMU power-down readback=%s\n", imuStopped ? "OK" : "FAILED/ABSENT");
    Wire.end();
    pinMode(PIN_SDA, INPUT);
    pinMode(PIN_SCL, INPUT);
    DEBUG_PRINTLN("OFF: IR stopped, NeoPixel power off, entering deep sleep");
    // TSOP38238 has no shutdown input: its 3.3V supply remains connected.
}
v6::SwitchPower switchPower(shutdown_for_off);
static bool service_power_switch() {
    const bool running = switchPower.poll();
    if (!running) v6Leds.suspend();
    return running;
}
#endif

static void delay_with_power_check(uint32_t duration) {
    const uint32_t start = millis();
    while (uint32_t(millis() - start) < duration) {
#ifdef WS2812B_V6_DIRECT_BATTERY
        service_power_switch();
#endif
        delay(1);
    }
}

// =====================================================================
//  ユーティリティ
// =====================================================================

/** 2色を線形補間する (t: 0.0 → from, 1.0 → to) */
static Color lerp_color(const Color &from, const Color &to, float t) {
    t = constrain(t, 0.0f, 1.0f);
    float inv = 1.0f - t;
    Color c;
    c.r = (uint8_t)(from.r * inv + to.r * t);
    c.g = (uint8_t)(from.g * inv + to.g * t);
    c.b = (uint8_t)(from.b * inv + to.b * t);
    return c;
}

// =====================================================================
//  LED 制御
// =====================================================================

static void update_leds(const Color &c) {
    uint32_t packed = strip.Color(c.r, c.g, c.b);
    for (int i = 0; i < NUM_LEDS; i++) {
        strip.setPixelColor(i, packed);
    }
#ifdef WS2812B_V6_DIRECT_BATTERY
    v6Leds.show(strip);
#else
    strip.show();
#endif
}

// =====================================================================
//  センサー
// =====================================================================

/** MPU6050を1回だけ読み、状態判定に使う値をまとめる */
static SensorSnapshot read_sensor_snapshot() {
    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);

    float mag = sqrtf(a.acceleration.x * a.acceleration.x +
                      a.acceleration.y * a.acceleration.y +
                      a.acceleration.z * a.acceleration.z);
    float delta = fabsf(mag - lastAccelMag);
    lastAccelMag = mag;

    return {
        a.acceleration.x,
        a.acceleration.y,
        a.acceleration.z,
        mag,
        delta,
    };
}

/** Z 軸加速度で逆さま判定 */
static bool is_upside_down(const SensorSnapshot &sensor) {
    return sensor.az < UPSIDE_DOWN_THRESHOLD;
}

/** 加速度の急変で「振り」を判定 */
static bool is_shaken(const SensorSnapshot &sensor) {
    return sensor.accelDelta > SHAKE_THRESHOLD;
}

// =====================================================================
//  IR エンコード / デコード
// =====================================================================

/** ±TOLERANCE_US の範囲でタイミングを検証 */
static bool check_timing(uint32_t measured, uint32_t expected) {
    return (measured >= expected - TOLERANCE_US) &&
           (measured <= expected + TOLERANCE_US);
}

/**
 * 色情報を RMT アイテム列にエンコード
 * フレーム: [START] + ID(2bit) + R(8) + G(8) + B(8) + Checksum(8) + [STOP]
 */
static void encode_ir_data(uint8_t id, uint8_t r, uint8_t g, uint8_t b) {
    int idx = 0;

    // --- スタートビット ---
    ir_tx_items[idx].duration0 = START_PULSE_US;
    ir_tx_items[idx].level0    = 1;
    ir_tx_items[idx].duration1 = START_SPACE_US;
    ir_tx_items[idx].level1    = 0;
    idx++;

    // --- ヘルパー: 1ビット書き込み ---
    auto write_bit = [&](uint8_t bit) {
        ir_tx_items[idx].duration0 = PULSE_US;
        ir_tx_items[idx].level0    = 1;
        ir_tx_items[idx].duration1 = bit ? SPACE_1_US : SPACE_0_US;
        ir_tx_items[idx].level1    = 0;
        idx++;
    };

    // --- ID: 2 bit (MSB first) ---
    write_bit((id >> 1) & 1);
    write_bit((id >> 0) & 1);

    // --- R, G, B, Checksum: 各 8 bit (MSB first) ---
    uint8_t checksum = (id + r + g + b) & 0xFF;
    const uint8_t values[] = {r, g, b, checksum};

    for (int v = 0; v < 4; v++) {
        for (int j = 7; j >= 0; j--) {
            write_bit((values[v] >> j) & 1);
        }
    }

    // --- ストップビット ---
    ir_tx_items[idx].duration0 = STOP_PULSE_US;
    ir_tx_items[idx].level0    = 1;
    ir_tx_items[idx].duration1 = 0;
    ir_tx_items[idx].level1    = 0;
}

/**
 * 受信アイテム列をデコード
 * @return true: 正常デコード, false: エラー
 */
static bool decode_ir_data(const rmt_item32_t *items, size_t num,
                           uint8_t &out_id, uint8_t &out_r,
                           uint8_t &out_g, uint8_t &out_b) {
    // シンボル数チェック
    if (num != IR_TOTAL_SYMBOLS) {
        DEBUG_PRINTF("IR RX: bad symbol count %d\n", (int)num);
        return false;
    }

    // スタートビット検証
    if (!check_timing(items[0].duration0, START_PULSE_US) ||
        !check_timing(items[0].duration1, START_SPACE_US)) {
        DEBUG_PRINTLN("IR RX: bad start bit");
        return false;
    }

    // --- ヘルパー: 1ビット読み出し ---
    int idx = 1;
    auto read_bit = [&](uint8_t &out) -> bool {
        if (!check_timing(items[idx].duration0, PULSE_US)) return false;
        if (check_timing(items[idx].duration1, SPACE_1_US)) {
            out = 1;
        } else if (check_timing(items[idx].duration1, SPACE_0_US)) {
            out = 0;
        } else {
            return false;
        }
        idx++;
        return true;
    };

    // ID: 2 bit
    uint8_t id = 0;
    for (int j = 1; j >= 0; j--) {
        uint8_t bit;
        if (!read_bit(bit)) { DEBUG_PRINTLN("IR RX: ID bit error"); return false; }
        id |= (bit << j);
    }

    // R, G, B, Checksum: 各 8 bit
    uint8_t values[4] = {};
    for (int v = 0; v < 4; v++) {
        for (int j = 7; j >= 0; j--) {
            uint8_t bit;
            if (!read_bit(bit)) { DEBUG_PRINTF("IR RX: data bit error v=%d j=%d\n", v, j); return false; }
            values[v] |= (bit << j);
        }
    }

    // チェックサム検証
    uint8_t calc = (id + values[0] + values[1] + values[2]) & 0xFF;
    if (calc != values[3]) {
        DEBUG_PRINTF("IR RX: checksum NG (calc=%d, recv=%d)\n", calc, values[3]);
        return false;
    }

    out_id = id;
    out_r  = values[0];
    out_g  = values[1];
    out_b  = values[2];
    return true;
}

// =====================================================================
//  IR ハードウェア (レガシー RMT API)
// =====================================================================

/** IR 送信チャネルの初期化 */
static void setup_ir_tx() {
    rmt_config_t tx_cfg = RMT_DEFAULT_CONFIG_TX((gpio_num_t)PIN_IR_TX, RMT_TX_CHANNEL);
    tx_cfg.clk_div = 80;   // 80MHz / 80 = 1MHz → 1tick = 1µs
    tx_cfg.tx_config.carrier_freq_hz  = 38000;   // 38kHz
    tx_cfg.tx_config.carrier_duty_percent = 33;
    tx_cfg.tx_config.carrier_en       = true;
    tx_cfg.tx_config.carrier_level    = RMT_CARRIER_LEVEL_HIGH;
    tx_cfg.tx_config.idle_output_en   = true;
    tx_cfg.tx_config.idle_level       = RMT_IDLE_LEVEL_LOW;

    ESP_ERROR_CHECK(rmt_config(&tx_cfg));
    ESP_ERROR_CHECK(rmt_driver_install(RMT_TX_CHANNEL, 0, 0));
    irTxReady = true;

    DEBUG_PRINTLN("IR TX initialized");
}

/** IR 受信チャネルの初期化 */
static void setup_ir_rx() {
    rmt_config_t rx_cfg = RMT_DEFAULT_CONFIG_RX((gpio_num_t)PIN_IR_RX, RMT_RX_CHANNEL);
    rx_cfg.clk_div = 80;   // 1MHz → 1tick = 1µs
    rx_cfg.rx_config.idle_threshold   = 15000;    // 15ms 無信号でフレーム終了
    rx_cfg.rx_config.filter_en        = true;
    rx_cfg.rx_config.filter_ticks_thresh = 100;   // 100µs 未満のノイズ除去

    ESP_ERROR_CHECK(rmt_config(&rx_cfg));
    ESP_ERROR_CHECK(rmt_driver_install(RMT_RX_CHANNEL, 2048, 0));
    irRxReady = true;

    // リングバッファ取得
    rmt_get_ringbuf_handle(RMT_RX_CHANNEL, &ir_rx_ringbuf);

    // 受信開始
    rmt_rx_start(RMT_RX_CHANNEL, true);

    DEBUG_PRINTLN("IR RX initialized");
}

/** 赤外線で色情報を送信 (非ブロッキング) */
static void ir_send(const Color &c) {
#ifdef WS2812B_V6_DIRECT_BATTERY
    if (!service_power_switch()) return;
#endif
    encode_ir_data(MY_ID, c.r, c.g, c.b);
    rmt_write_items(RMT_TX_CHANNEL, ir_tx_items, IR_TOTAL_SYMBOLS, false);
    DEBUG_PRINTF("IR TX: ID=%d R=%d G=%d B=%d\n", MY_ID, c.r, c.g, c.b);
}

// =====================================================================
//  色の処理
// =====================================================================

/** 受信した色を現在の色に加算混合する */
static void apply_received_color(uint8_t r, uint8_t g, uint8_t b) {
    myColor.r = min((int)COLOR_MAX_VALUE, (int)myColor.r + r / 10);
    myColor.g = min((int)COLOR_MAX_VALUE, (int)myColor.g + g / 10);
    myColor.b = min((int)COLOR_MAX_VALUE, (int)myColor.b + b / 10);
    DEBUG_PRINTF("Color mixed → R=%d G=%d B=%d\n", myColor.r, myColor.g, myColor.b);
}

// =====================================================================
//  IR 受信処理 (メインループから呼ぶ)
// =====================================================================

static bool process_one_ir_frame() {
    if (ir_rx_ringbuf == NULL) return false;

    size_t rx_size = 0;
    rmt_item32_t *items = (rmt_item32_t *)xRingbufferReceive(
        ir_rx_ringbuf, &rx_size, pdMS_TO_TICKS(0));  // ノンブロッキング

    if (items == NULL) return false;

    size_t num_items = rx_size / sizeof(rmt_item32_t);

    uint8_t id, r, g, b;
    bool ok = decode_ir_data(items, num_items, id, r, g, b);

    // リングバッファを解放
    vRingbufferReturnItem(ir_rx_ringbuf, (void *)items);

    if (!ok) return true;

    // 自分のIDは無視 (反射波 / ループバック防止)
    if (id == MY_ID) {
        DEBUG_PRINTLN("IR RX: ignored own signal");
        return true;
    }

    DEBUG_PRINTF("IR RX: ID=%d R=%d G=%d B=%d\n", id, r, g, b);

    // 受信可能な状態でのみ色を取り込む
    if (currentState == STATE_NORMAL ||
        currentState == STATE_EMPTY  ||
        currentState == STATE_RESETTING) {
        apply_received_color(r, g, b);
        currentState = STATE_MIXED;
        DEBUG_PRINTLN("State → MIXED (IR received)");
    }

    return true;
}

static void process_ir_receive() {
    for (int i = 0; i < IR_MAX_FRAMES_PER_LOOP; i++) {
        if (!process_one_ir_frame()) {
            break;
        }
    }
}

static bool should_process_ir_receive() {
    return currentState != STATE_GIVING;
}

// =====================================================================
//  状態名 (デバッグ用)
// =====================================================================

#if DEBUG_ENABLED
static const char *state_name(OrbState s) {
    switch (s) {
        case STATE_NORMAL:    return "NORMAL";
        case STATE_GIVING:    return "GIVING";
        case STATE_MIXED:     return "MIXED";
        case STATE_EMPTY:     return "EMPTY";
        case STATE_RESETTING: return "RESETTING";
        default:              return "???";
    }
}
#endif

// =====================================================================
//  setup
// =====================================================================

void setup() {
#ifdef WS2812B_V6_DIRECT_BATTERY
    switchPower.begin();
    Wire.begin(PIN_SDA, PIN_SCL);
    Wire.setTimeOut(25);
#endif
    Serial.begin(115200);
    delay_with_power_check(1000); // Also accepts OFF during USB CDC startup.
#ifdef WS2812B_V6_DIRECT_BATTERY
    while (!service_power_switch()) delay(1);
    DEBUG_PRINTF("Power: wake cause=%d, RUN accepted\n", int(esp_sleep_get_wakeup_cause()));
#endif

    DEBUG_PRINTLN("=== RGBな関係 ===");
    DEBUG_PRINTF("Orb ID : %d (%s)\n", MY_ID,
                 MY_ID == 0 ? "赤" : MY_ID == 1 ? "緑" : "青");

    // 固有色
    baseColor = BASE_COLORS[MY_ID];
    myColor   = baseColor;

    // --- NeoPixel ---
    strip.begin();
    strip.setBrightness(BRIGHTNESS);
#ifdef WS2812B_V6_DIRECT_BATTERY
    if (!v6Leds.begin()) DEBUG_PRINTLN("ERROR: V6 LED driver disabled");
#endif
    update_leds(myColor);
    DEBUG_PRINTLN("NeoPixel initialized");

    // --- MPU6050 ---
#ifndef WS2812B_V6_DIRECT_BATTERY
    Wire.begin(PIN_SDA, PIN_SCL);
#endif
#ifdef IMU_LSM6DS3TR_C
    const bool imuFound = mpu.begin_I2C(0x6A, &Wire); // PCB SA0 = GND
#else
    const bool imuFound = mpu.begin(MPU6050_I2CADDR_DEFAULT, &Wire);
#endif
    if (!imuFound) {
        DEBUG_PRINTLN("ERROR: configured IMU not found!");
        // エラー表示: 白色点滅
        while (true) {
#ifdef WS2812B_V6_DIRECT_BATTERY
            if (!service_power_switch()) { delay(1); continue; }
#endif
            update_leds({255, 255, 255});
            delay_with_power_check(300);
            update_leds({0, 0, 0});
            delay_with_power_check(300);
        }
    }
#ifdef IMU_LSM6DS3TR_C
    mpu.setAccelRange(LSM6DS_ACCEL_RANGE_16_G);
    mpu.setAccelDataRate(LSM6DS_RATE_52_HZ);
    mpu.setGyroDataRate(LSM6DS_RATE_52_HZ);
#else
    mpu.setAccelerometerRange(MPU6050_RANGE_16_G);
    mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
#endif
    DEBUG_PRINTLN("Configured IMU initialized");

    // --- IR ---
    setup_ir_tx();
    setup_ir_rx();

    DEBUG_PRINTLN("Setup complete — entering main loop\n");
}

// =====================================================================
//  loop — 状態機械
// =====================================================================

void loop() {
#ifdef WS2812B_V6_DIRECT_BATTERY
    if (!service_power_switch()) { delay(1); return; }
#endif
    unsigned long now = millis();

    // --- IR 受信チェック (GIVING中は自己送信の反射を避けるため処理しない) ---
    if (should_process_ir_receive()) {
        process_ir_receive();
    }

    // --- 常時: センサー読み取り (1ループ1回) ---
    SensorSnapshot sensor = read_sensor_snapshot();

    // --- 状態ごとの処理 ---
    switch (currentState) {

        // =============================================================
        //  NORMAL — 固有色で待機。常時 IR 受信。
        // =============================================================
        case STATE_NORMAL: {
            update_leds(myColor);

            if (is_upside_down(sensor)) {
                currentState     = STATE_GIVING;
                givingStartTime  = now;
                givingStartColor = myColor;
                DEBUG_PRINTLN("State → GIVING");
            }
            break;
        }

        // =============================================================
        //  GIVING — 色を放出中。IR 送信、LED は徐々に暗くなる。
        // =============================================================
        case STATE_GIVING: {
            float progress = (float)(now - givingStartTime) / GIVING_DURATION;
            progress = constrain(progress, 0.0f, 1.0f);

            // LED: 徐々に暗く
            static const Color COLOR_OFF = {0, 0, 0};
            Color dimmed = lerp_color(givingStartColor, COLOR_OFF, progress);
            myColor = dimmed;
            update_leds(myColor);

            // IR 送信 (元の色を送る)
            if (now - lastIRSendTime >= IR_SEND_INTERVAL) {
                ir_send(givingStartColor);
                lastIRSendTime = now;
            }

            // 色が完全に空
            if (progress >= 1.0f) {
                myColor = COLOR_OFF;
                currentState = STATE_EMPTY;
                DEBUG_PRINTLN("State → EMPTY");
            }
            // 元に戻した (もう逆さまでない)
            else if (!is_upside_down(sensor)) {
                currentState = STATE_MIXED;
                DEBUG_PRINTLN("State → MIXED (returned upright)");
            }
            break;
        }

        // =============================================================
        //  MIXED — 混合色を表示。逆さまで GIVING、振って RESETTING。
        // =============================================================
        case STATE_MIXED: {
            update_leds(myColor);

            if (is_upside_down(sensor)) {
                currentState     = STATE_GIVING;
                givingStartTime  = now;
                givingStartColor = myColor;
                DEBUG_PRINTLN("State → GIVING");
            } else if (is_shaken(sensor)) {
                currentState       = STATE_RESETTING;
                resettingStartTime = now;
                resettingStartColor = myColor;
                DEBUG_PRINTLN("State → RESETTING");
            }
            break;
        }

        // =============================================================
        //  EMPTY — LED 消灯。振って RESETTING、IR 受信で MIXED。
        // =============================================================
        case STATE_EMPTY: {
            static const Color COLOR_OFF = {0, 0, 0};
            update_leds(COLOR_OFF);

            if (is_shaken(sensor)) {
                currentState        = STATE_RESETTING;
                resettingStartTime  = now;
                resettingStartColor = myColor;
                DEBUG_PRINTLN("State → RESETTING");
            }
            break;
        }

        // =============================================================
        //  RESETTING — 元の固有色へ徐々に遷移 (3秒)。IR 受信で MIXED。
        // =============================================================
        case STATE_RESETTING: {
            float progress = (float)(now - resettingStartTime) / RESETTING_DURATION;
            progress = constrain(progress, 0.0f, 1.0f);

            Color transitioning = lerp_color(resettingStartColor, baseColor, progress);
            update_leds(transitioning);

            if (progress >= 1.0f) {
                myColor      = baseColor;
                currentState = STATE_NORMAL;
                DEBUG_PRINTLN("State → NORMAL");
            }
            break;
        }
    }

    delay_with_power_check(20);  // ~50 Hz; OFF is checked during the wait.
}
