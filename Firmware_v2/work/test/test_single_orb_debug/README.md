# Single Orb Debug Test

1台だけで配線と主要部品を確認するためのPlatformIOテストです。


> **Hardware v2注意:** このテストのIRループバックは、TXとRXを互いに見える向きへ置くv1/ベンチ確認用です。v2ではIR基板と遮光仕切りにより自己ループバックを意図的に抑えるため、完成状態のIR確認には `test_two_orb_ir_link` を使用します。

## 確認できること

- NeoPixelが `D8(GPIO7)` から点灯する
- MPU6050が `D4(GPIO5)` / `D5(GPIO6)` で読める
- IR LED `D0(GPIO1)` から送信し、同じ本体のIR Receiver `D9(GPIO8)` で受信できる

## 実行

```bash
pio test -e xiao_esp32s3 --filter test_single_orb_debug
```

ポートが自動検出されない場合は、`pio device list` でポート名を確認して指定します。

```bash
pio test -e xiao_esp32s3 --filter test_single_orb_debug --upload-port COMx --test-port COMx
```

ビルドだけ確認する場合:

```bash
pio test -e xiao_esp32s3 --filter test_single_orb_debug --without-uploading --without-testing
```

## 事前準備

- 1台のオーブ基板をUSBで接続する
- NeoPixel、MPU6050、IR LED、IR Receiverを接続する
- IR LEDとIR Receiverが互いに見える向きにする
- シリアル出力を見ながら、NeoPixelが赤、緑、青、白、消灯の順に変化することを目視確認する

## 注意

- IRループバックが失敗した場合は、IR LEDの向き、IR Receiverの向き、2kΩ抵抗、3V3/GND/OUT配線を確認してください。
- このテストは本番ファームではありません。`pio run` / `pio upload` ではなく、`pio test` で使います。
