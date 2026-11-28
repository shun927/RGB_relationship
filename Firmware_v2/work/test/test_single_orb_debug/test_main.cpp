#include <Arduino.h>
#include <unity.h>
#include <Adafruit_NeoPixel.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <Wire.h>
#include "driver/rmt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"

// Single-orb hardware debug firmware.
// Run with: pio test -e xiao_esp32s3 --filter test_single_orb_debug

#define PIN_NEOPIXEL    7   // D8  (GPIO7)
#define PIN_SDA         5   // D4  (GPIO5)
#define PIN_SCL         6   // D5  (GPIO6)
#define PIN_IR_TX       1   // D0  (GPIO1)
#define PIN_IR_RX       8   // D9  (GPIO8)

#define RMT_TX_CHANNEL  RMT_CHANNEL_1
#define RMT_RX_CHANNEL  RMT_CHANNEL_4

#ifndef NUM_LEDS
#define NUM_LEDS        12
#endif
#define BRIGHTNESS      80

#define START_PULSE_US  9000
#define START_SPACE_US  4500
#define PULSE_US        560
#define SPACE_0_US      560
#define SPACE_1_US      1690
#define STOP_PULSE_US   560
#define TOLERANCE_US    300

#define IR_TOTAL_SYMBOLS 36
#define IR_LOOPBACK_ATTEMPTS 8
#define IR_LOOPBACK_TIMEOUT_MS 250

struct Color {
    uint8_t r;
    uint8_t g;
    uint8_t b;
};

static Adafruit_NeoPixel strip(NUM_LEDS, PIN_NEOPIXEL, NEO_GRB + NEO_KHZ800);
static Adafruit_MPU6050 mpu;
static rmt_item32_t ir_tx_items[IR_TOTAL_SYMBOLS];
static RingbufHandle_t ir_rx_ringbuf = NULL;
static bool mpu_ok = false;

static void set_all_leds(const Color &c) {
    uint32_t packed = strip.Color(c.r, c.g, c.b);
    for (int i = 0; i < NUM_LEDS; i++) {
        strip.setPixelColor(i, packed);
    }
    strip.show();
}

static bool check_timing(uint32_t measured, uint32_t expected) {
    return (measured >= expected - TOLERANCE_US) &&
           (measured <= expected + TOLERANCE_US);
}

static void encode_ir_data(uint8_t id, uint8_t r, uint8_t g, uint8_t b) {
    int idx = 0;

    ir_tx_items[idx].duration0 = START_PULSE_US;
    ir_tx_items[idx].level0 = 1;
    ir_tx_items[idx].duration1 = START_SPACE_US;
    ir_tx_items[idx].level1 = 0;
    idx++;

    auto write_bit = [&](uint8_t bit) {
        ir_tx_items[idx].duration0 = PULSE_US;
        ir_tx_items[idx].level0 = 1;
        ir_tx_items[idx].duration1 = bit ? SPACE_1_US : SPACE_0_US;
        ir_tx_items[idx].level1 = 0;
        idx++;
    };

    write_bit((id >> 1) & 1);
    write_bit((id >> 0) & 1);

    uint8_t checksum = (id + r + g + b) & 0xFF;
    const uint8_t values[] = {r, g, b, checksum};
    for (int v = 0; v < 4; v++) {
        for (int j = 7; j >= 0; j--) {
            write_bit((values[v] >> j) & 1);
        }
    }

    ir_tx_items[idx].duration0 = STOP_PULSE_US;
    ir_tx_items[idx].level0 = 1;
    ir_tx_items[idx].duration1 = 0;
    ir_tx_items[idx].level1 = 0;
}

static bool decode_ir_data(const rmt_item32_t *items, size_t num,
                           uint8_t &out_id, uint8_t &out_r,
                           uint8_t &out_g, uint8_t &out_b) {
    if (num != IR_TOTAL_SYMBOLS) {
        Serial.printf("IR RX: bad symbol count %d\n", (int)num);
        return false;
    }

    if (!check_timing(items[0].duration0, START_PULSE_US) ||
        !check_timing(items[0].duration1, START_SPACE_US)) {
        Serial.printf("IR RX: bad start d0=%u d1=%u l0=%u l1=%u\n",
                      items[0].duration0, items[0].duration1,
                      items[0].level0, items[0].level1);
        return false;
    }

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

    uint8_t id = 0;
    for (int j = 1; j >= 0; j--) {
        uint8_t bit = 0;
        if (!read_bit(bit)) return false;
        id |= bit << j;
    }

    uint8_t values[4] = {};
    for (int v = 0; v < 4; v++) {
        for (int j = 7; j >= 0; j--) {
            uint8_t bit = 0;
            if (!read_bit(bit)) return false;
            values[v] |= bit << j;
        }
    }

    uint8_t calc = (id + values[0] + values[1] + values[2]) & 0xFF;
    if (calc != values[3]) {
        Serial.printf("IR RX: checksum NG calc=%u recv=%u\n", calc, values[3]);
        return false;
    }

    out_id = id;
    out_r = values[0];
    out_g = values[1];
    out_b = values[2];
    return true;
}

static void setup_ir_tx() {
    rmt_config_t tx_cfg = RMT_DEFAULT_CONFIG_TX((gpio_num_t)PIN_IR_TX, RMT_TX_CHANNEL);
    tx_cfg.clk_div = 80;
    tx_cfg.tx_config.carrier_freq_hz = 38000;
    tx_cfg.tx_config.carrier_duty_percent = 33;
    tx_cfg.tx_config.carrier_en = true;
    tx_cfg.tx_config.carrier_level = RMT_CARRIER_LEVEL_HIGH;

    TEST_ASSERT_EQUAL(ESP_OK, rmt_config(&tx_cfg));
    TEST_ASSERT_EQUAL(ESP_OK, rmt_driver_install(RMT_TX_CHANNEL, 0, 0));
}

static void setup_ir_rx() {
    rmt_config_t rx_cfg = RMT_DEFAULT_CONFIG_RX((gpio_num_t)PIN_IR_RX, RMT_RX_CHANNEL);
    rx_cfg.clk_div = 80;
    rx_cfg.rx_config.idle_threshold = 15000;
    rx_cfg.rx_config.filter_en = true;
    rx_cfg.rx_config.filter_ticks_thresh = 100;

    TEST_ASSERT_EQUAL(ESP_OK, rmt_config(&rx_cfg));
    TEST_ASSERT_EQUAL(ESP_OK, rmt_driver_install(RMT_RX_CHANNEL, 2048, 0));
    TEST_ASSERT_EQUAL(ESP_OK, rmt_get_ringbuf_handle(RMT_RX_CHANNEL, &ir_rx_ringbuf));
    TEST_ASSERT_NOT_NULL(ir_rx_ringbuf);
    TEST_ASSERT_EQUAL(ESP_OK, rmt_rx_start(RMT_RX_CHANNEL, true));
}

static void clear_ir_rx_buffer() {
    if (ir_rx_ringbuf == NULL) return;
    while (true) {
        size_t rx_size = 0;
        rmt_item32_t *items = (rmt_item32_t *)xRingbufferReceive(
            ir_rx_ringbuf, &rx_size, pdMS_TO_TICKS(0));
        if (items == NULL) return;
        vRingbufferReturnItem(ir_rx_ringbuf, (void *)items);
    }
}

static void print_i2c_scan() {
    Serial.println("I2C scan:");
    bool found = false;
    for (uint8_t address = 1; address < 127; address++) {
        Wire.beginTransmission(address);
        if (Wire.endTransmission() == 0) {
            Serial.printf("  found 0x%02X\n", address);
            found = true;
        }
    }
    if (!found) {
        Serial.println("  no devices found");
    }
}

void test_neopixel_visual_sequence() {
    Serial.println("NeoPixel visual check: red, green, blue, white, off");
    set_all_leds({255, 0, 0});
    delay(500);
    set_all_leds({0, 255, 0});
    delay(500);
    set_all_leds({0, 0, 255});
    delay(500);
    set_all_leds({80, 80, 80});
    delay(500);
    set_all_leds({0, 0, 0});
    TEST_ASSERT_TRUE_MESSAGE(true, "Confirm LEDs changed color visually.");
}

void test_mpu6050_reading() {
    TEST_ASSERT_TRUE_MESSAGE(mpu_ok, "MPU6050 not found. Check 3V3/GND/SDA/SCL wiring.");
    if (!mpu_ok) return;

    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);

    float mag = sqrtf(a.acceleration.x * a.acceleration.x +
                      a.acceleration.y * a.acceleration.y +
                      a.acceleration.z * a.acceleration.z);

    Serial.printf("MPU6050 accel x=%.2f y=%.2f z=%.2f |mag|=%.2f\n",
                  a.acceleration.x, a.acceleration.y, a.acceleration.z, mag);
    TEST_ASSERT_GREATER_THAN(1.0f, mag);
    TEST_ASSERT_LESS_THAN(30.0f, mag);
}

void test_ir_loopback() {
    Serial.println("IR loopback: point IR LED toward IR receiver on this device.");
    clear_ir_rx_buffer();

    const uint8_t expected_id = 3;
    const uint8_t expected_r = 64;
    const uint8_t expected_g = 128;
    const uint8_t expected_b = 192;
    encode_ir_data(expected_id, expected_r, expected_g, expected_b);

    bool decoded = false;
    uint8_t id = 0;
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;

    for (int attempt = 0; attempt < IR_LOOPBACK_ATTEMPTS && !decoded; attempt++) {
        Serial.printf("IR TX attempt %d\n", attempt + 1);
        TEST_ASSERT_EQUAL(ESP_OK, rmt_write_items(RMT_TX_CHANNEL, ir_tx_items, IR_TOTAL_SYMBOLS, true));

        unsigned long start = millis();
        while (millis() - start < IR_LOOPBACK_TIMEOUT_MS && !decoded) {
            size_t rx_size = 0;
            rmt_item32_t *items = (rmt_item32_t *)xRingbufferReceive(
                ir_rx_ringbuf, &rx_size, pdMS_TO_TICKS(20));
            if (items == NULL) continue;

            size_t num_items = rx_size / sizeof(rmt_item32_t);
            decoded = decode_ir_data(items, num_items, id, r, g, b);
            vRingbufferReturnItem(ir_rx_ringbuf, (void *)items);
        }
        delay(150);
    }

    TEST_ASSERT_TRUE_MESSAGE(decoded, "IR receiver did not decode the local IR LED. Check orientation, distance, resistor, and receiver wiring.");
    TEST_ASSERT_EQUAL(expected_id, id);
    TEST_ASSERT_EQUAL(expected_r, r);
    TEST_ASSERT_EQUAL(expected_g, g);
    TEST_ASSERT_EQUAL(expected_b, b);
}

void setup() {
    Serial.begin(115200);
    delay(8000);
    Serial.println("Starting single orb debug test...");

    UNITY_BEGIN();

    strip.begin();
    strip.setBrightness(BRIGHTNESS);
    set_all_leds({0, 0, 0});

    Wire.begin(PIN_SDA, PIN_SCL);
    print_i2c_scan();
    mpu_ok = mpu.begin(MPU6050_I2CADDR_DEFAULT, &Wire);
    if (mpu_ok) {
        mpu.setAccelerometerRange(MPU6050_RANGE_16_G);
        mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
    } else {
        Serial.println("MPU6050 init failed before tests.");
    }

    setup_ir_tx();
    setup_ir_rx();

    RUN_TEST(test_neopixel_visual_sequence);
    RUN_TEST(test_mpu6050_reading);
    RUN_TEST(test_ir_loopback);

    set_all_leds({0, 0, 0});
    UNITY_END();
}

void loop() {
}
