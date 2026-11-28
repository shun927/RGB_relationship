# 赤外線通信プロトコル仕様書

RGBオーブ間で色情報を交換する通信フォーマットです。通信フォーマット自体は従来仕様を維持しています。全体の新回路での動作確認は今後行います。

## 現在の物理実装

上側の固定筒から、1枚のIR基板Rev Cに載せた赤外線LEDと受信モジュールを外へ向けます。表裏に部品を配置し、中央基板へ4本の線で接続します。

|項目|現在の設計|
|---|---|
|送信|OSI5FU3A11C、GPIO1→2kΩ→LED→GND|
|受信|TSOP38238、38kHz、信号GPIO8|
|電源|受信3.3V、共通GND|
|中央接続|PH4。IR基板側は4線を直接はんだ付け|

現在の機械形状・部品は[システム概要](docs/SYSTEM.md)、IR基板、[CAD](Hardware_v2/CAD/README.md)を参照してください。外装押さえの突出は1〜2mmを目標としています。これはIR部品全体の突出高さとは別です。光軸・遮光・反応距離は試作で確認します。

---

## 基本仕様

| 項目 | 値 | 説明 |
|------|-----|------|
| **変調方式** | 38kHz キャリア波 | 赤外線通信の標準周波数 |
| **時間分解能** | 1µs | 1MHz クロック (RMT) |
| **総シンボル数** | 36シンボル | スタート + データ34bit + ストップ |
| **データ形式** | PWM | Pulse Width Modulation |
| **エンコード方式** | MSBファースト | 最上位ビットから送信 |

---

## データフレーム構造

### 全体構成

```
[スタートビット] + [34ビットデータ] + [ストップビット]
     1シンボル   +   34シンボル     +    1シンボル   = 合計36シンボル
```

### データ構造の詳細

| フィールド | ビット数 | 範囲 | 説明 |
|-----------|---------|------|------|
| スタートビット | - | - | フレーム開始マーカー |
| **ID** | 2bit | 0-3 | オーブの識別子 (0=赤, 1=緑, 2=青, 3=予備) |
| **R値** | 8bit | 0-255 | 赤色の強度 |
| **G値** | 8bit | 0-255 | 緑色の強度 |
| **B値** | 8bit | 0-255 | 青色の強度 |
| **Checksum** | 8bit | 0-255 | データ整合性チェック値 |
| ストップビット | - | - | フレーム終了マーカー |

**合計データ長:** 34ビット (2 + 8 + 8 + 8 + 8)

---

## タイミング仕様

### パルス・スペース定義

```
HIGH (1) = IR LED点灯 (38kHz変調)
LOW  (0) = IR LED消灯
```

### 1. スタートビット

```
┌─────────┐
│ 9000µs  │         4500µs
│  HIGH   │◄────►│  LOW   │
└─────────┘       └────────┘
```

| パラメータ | 時間 | 説明 |
|-----------|------|------|
| PULSE | 9000µs (9ms) | フレーム開始を示す長いパルス |
| SPACE | 4500µs (4.5ms) | 開始パルス後の待機時間 |

**目的:** ノイズと区別し、フレームの開始を明確に識別

---

### 2. データビット (Logic '0')

```
┌───┐
│560│    560µs
│ µs│◄──►│ LOW │
└───┘    └─────┘
```

| パラメータ | 時間 | 説明 |
|-----------|------|------|
| PULSE | 560µs | 短いパルス |
| SPACE | 560µs | 短い待機時間 |
| **合計** | **1120µs** | 約1.12ms |

---

### 3. データビット (Logic '1')

```
┌───┐
│560│         1690µs
│ µs│◄──────►│ LOW │
└───┘        └─────┘
```

| パラメータ | 時間 | 説明 |
|-----------|------|------|
| PULSE | 560µs | 短いパルス (0と同じ) |
| SPACE | 1690µs | **長い待機時間** |
| **合計** | **2250µs** | 約2.25ms |

**判別方法:** SPACE時間の長さで0と1を区別

---

### 4. ストップビット

```
┌───┐
│560│
│ µs│
└───┘
```

| パラメータ | 時間 | 説明 |
|-----------|------|------|
| PULSE | 560µs | 最終パルス |
| SPACE | 0µs | なし (フレーム終了) |

---

### タイミング許容誤差

```cpp
#define TOLERANCE_US 250  // ±250µs
```

受信時、各タイミングに対して **±250µs** の誤差を許容します。

**例:** 560µsのパルスは **310µs～810µs** の範囲で有効

---

## 通信タイミング

### フレーム所要時間

#### 最小時間 (全ビットが'0'の場合)
```
スタートビット:  13500µs
データ34ビット:  38080µs (34 × 1120µs)
ストップビット:     560µs
─────────────────────────
合計:           52140µs ≈ 52ms
```

#### 最大時間 (全ビットが'1'の場合)
```
スタートビット:  13500µs
データ34ビット:  76500µs (34 × 2250µs)
ストップビット:     560µs
─────────────────────────
合計:           90560µs ≈ 90ms
```

### 送信間隔

```cpp
#define IR_SEND_INTERVAL 500  // 500ms
```

**GIVING状態**のオーブは、500msごとに色情報を繰り返し送信します。

---

## チェックサム仕様

### 計算方法

```cpp
uint8_t checksum = (id + r + g + b) & 0xFF;
```

- **方式:** 単純加算の下位8ビット
- **計算:** ID、R、G、Bの値を加算し、255で剰余を取る

### 検証方法

受信側で同じ計算を行い、受信したチェックサム値と比較：

```cpp
uint8_t calculated = (id + r + g + b) & 0xFF;
if (calculated != received_checksum) {
    // データ破損 - フレームを破棄
}
```

### チェックサムの例

| ID | R | G | B | 計算 | Checksum |
|----|---|---|---|------|----------|
| 0 | 255 | 0 | 0 | (0+255+0+0) & 0xFF | 255 |
| 1 | 0 | 255 | 0 | (1+0+255+0) & 0xFF | 0 |
| 2 | 128 | 128 | 64 | (2+128+128+64) & 0xFF | 66 |

---

## 送信データ例

### 例1: 赤オーブが色を送信

**送信データ:**
- ID: `0` (赤)
- R: `255`
- G: `0`
- B: `0`
- Checksum: `255`

**ビット列:**
```
ID:       00        (2bit)
R:        11111111  (8bit)
G:        00000000  (8bit)
B:        00000000  (8bit)
Checksum: 11111111  (8bit)
```

**タイムライン:**
```
[スタート: 9000µs HIGH, 4500µs LOW]
[bit0: 560µs HIGH, 560µs LOW]      ← ID bit1 = 0
[bit1: 560µs HIGH, 560µs LOW]      ← ID bit0 = 0
[bit2: 560µs HIGH, 1690µs LOW]     ← R bit7 = 1
[bit3: 560µs HIGH, 1690µs LOW]     ← R bit6 = 1
... (R の残りのビット、すべて'1')
... (G の8ビット、すべて'0')
... (B の8ビット、すべて'0')
... (Checksum の8ビット、すべて'1')
[ストップ: 560µs HIGH]
```

---

### 例2: 緑オーブが混合色を送信

**送信データ:**
- ID: `1` (緑)
- R: `128`
- G: `255`
- B: `64`
- Checksum: `192`

**ビット列:**
```
ID:       01        (2bit)
R:        10000000  (8bit) = 128
G:        11111111  (8bit) = 255
B:        01000000  (8bit) = 64
Checksum: 11000000  (8bit) = 192
```

**合計時間:** 約73ms

---

## エラー検出・対策

### 1. チェックサム検証

```cpp
if (calculated_checksum != received_checksum) {
    DEBUG_PRINTLN("Checksum mismatch!");
    return;  // フレームを破棄
}
```

**検出可能なエラー:**
- ビット反転
- データ欠落
- ノイズによる誤り

---

### 2. シンボル数チェック

```cpp
if (num_symbols != 36) {
    DEBUG_PRINTLN("Invalid symbol count");
    return;  // フレームを破棄
}
```

**検出可能なエラー:**
- フレームの途中で信号が途切れた
- 余分なパルスが混入した

---

### 3. スタートビット検証

```cpp
if (!check_timing(symbols[0].duration0, START_PULSE_US) || 
    !check_timing(symbols[0].duration1, START_SPACE_US)) {
    DEBUG_PRINTLN("Invalid start bit");
    return;  // フレームを破棄
}
```

**検出可能なエラー:**
- ノイズによる誤検出
- 他のプロトコルとの混同

---

### 4. タイミング許容誤差

```cpp
bool check_timing(uint32_t measured, uint32_t expected) {
    return (measured >= expected - TOLERANCE_US) && 
           (measured <= expected + TOLERANCE_US);
}
```

**対策:**
- クロックのズレ
- 温度変化による影響
- ハードウェアのばらつき

---

### 5. 自己信号の無視

```cpp
if (id == MY_ID) {
    DEBUG_PRINTLN("Ignored (own signal)");
    return;  // 自分の信号は処理しない
}
```

**目的:**
- 反射波による誤検出を防ぐ
- ループバックを防止

---

## 実装詳細

### RMTハードウェア設定

```cpp
// 送信側
rmt_tx_channel_config_t tx_chan_config = {
    .gpio_num = GPIO_NUM_1,
    .clk_src = RMT_CLK_SRC_DEFAULT,
    .resolution_hz = 1000000,  // 1MHz
    .mem_block_symbols = 64,
    .trans_queue_depth = 4,
};

// キャリア設定
rmt_carrier_config_t carrier_cfg = {
    .frequency_hz = 38000,     // 38kHz
    .duty_cycle = 0.33,        // 33% duty cycle
};

// 受信側
rmt_rx_channel_config_t rx_chan_config = {
    .gpio_num = GPIO_NUM_8,
    .clk_src = RMT_CLK_SRC_DEFAULT,
    .resolution_hz = 1000000,  // 1MHz
    .mem_block_symbols = 128,
};
```

---

### エンコード関数

```cpp
void encode_ir_data(rmt_symbol_word_t *symbols, 
                    uint8_t id, uint8_t r, uint8_t g, uint8_t b) {
    // スタートビット
    symbols[0].duration0 = START_PULSE_US;
    symbols[0].level0 = 1;
    symbols[0].duration1 = START_SPACE_US;
    symbols[0].level1 = 0;
    
    // データビット (MSBファースト)
    int idx = 1;
    uint8_t checksum = (id + r + g + b) & 0xFF;
    uint32_t values[] = {id, r, g, b, checksum};
    uint8_t bits[] = {2, 8, 8, 8, 8};
    
    for (int i = 0; i < 5; i++) {
        for (int j = bits[i] - 1; j >= 0; j--) {
            symbols[idx].duration0 = PULSE_US;
            symbols[idx].level0 = 1;
            symbols[idx].duration1 = ((values[i] >> j) & 1) ? 
                                     SPACE_1_US : SPACE_0_US;
            symbols[idx].level1 = 0;
            idx++;
        }
    }
    
    // ストップビット
    symbols[idx].duration0 = STOP_PULSE_US;
    symbols[idx].level0 = 1;
    symbols[idx].duration1 = 0;
    symbols[idx].level1 = 0;
}
```

---

### デコード関数

```cpp
void parse_ir_data(rmt_symbol_word_t *symbols, size_t num_symbols) {
    // 1. シンボル数チェック
    if (num_symbols != 36) return;
    
    // 2. スタートビット検証
    if (!check_timing(symbols[0].duration0, START_PULSE_US) || 
        !check_timing(symbols[0].duration1, START_SPACE_US)) return;
    
    // 3. データデコード
    uint8_t id = 0, r = 0, g = 0, b = 0, checksum = 0;
    uint8_t* ptrs[] = {&id, &r, &g, &b, &checksum};
    uint8_t bits[] = {2, 8, 8, 8, 8};
    int idx = 1;
    
    for (int i = 0; i < 5; i++) {
        uint8_t value = 0;
        for (int j = 0; j < bits[i]; j++) {
            if (check_timing(symbols[idx].duration0, PULSE_US) && 
                check_timing(symbols[idx].duration1, SPACE_1_US)) {
                value |= (1 << (bits[i] - 1 - j));
            }
            idx++;
        }
        *ptrs[i] = value;
    }
    
    // 4. チェックサム検証
    uint8_t calc = (id + r + g + b) & 0xFF;
    if (calc != checksum) return;
    
    // 5. データ処理
    // ...
}
```

---

## プロトコルの利点

### 高信頼性
- チェックサムによるエラー検出
- 複数レベルのバリデーション
- タイミング許容誤差による柔軟性

### 効率性
- 一括送信（R,G,Bを1フレームで送信）
- ハードウェア処理によるCPU負荷削減
- 短いフレーム時間（約50-90ms）

### 拡張性
- ID部分を拡張すれば最大4台対応
- 将来的に追加情報の送信も可能
- 標準的なタイミングで互換性が高い

### デバッグ性
- 明確なフレーム構造
- シリアルモニタでの詳細ログ
- タイミング図による可視化

---
